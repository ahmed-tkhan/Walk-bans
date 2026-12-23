"""Check the factory files of the pack board against spec.py and layout.py.

    python designs/pack-board/check_gerbers.py FOLDER              check the files
    python designs/pack-board/check_gerbers.py FOLDER --png DIR    also draw every layer

FOLDER holds the Gerber and drill files that EasyEDA exports. Nothing here asks
EasyEDA what it thinks is connected. The copper is rebuilt from the Gerber files,
the layers are joined through the plated holes in the drill files, and the result
has to give exactly the nets in spec.py: no two nets touching, no net in pieces.

Also checked: the smallest gap between two nets on each layer, the copper ring
around each plated hole, the solder mask openings, and printed text on pads.

Needs shapely, and Pillow for the pictures.
"""

import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points, unary_union
from shapely.strtree import STRtree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import layout  # noqa: E402
import spec  # noqa: E402

COPPER = {1: "Gerber_TopLayer.GTL", 2: "Gerber_InnerLayer1.G1", 3: "Gerber_InnerLayer2.G2", 4: "Gerber_BottomLayer.GBL"}
SILK, MASK, PASTE, EDGE = ("Gerber_TopSilkscreenLayer.GTO", "Gerber_TopSolderMaskLayer.GTS",
                           "Gerber_TopPasteMaskLayer.GTP", "Gerber_BoardOutlineLayer.GKO")
PLATED, BARE = ("Drill_PTH_Through.DRL", "Drill_PTH_Through_Via.DRL"), ("Drill_NPTH_Through.DRL",)
MIN_GAP, MIN_RING, MIN_DAM = 0.127, 0.13, 0.1       # mm
ARC = 0.05                                          # radians per step


# -- reading Gerber -------------------------------------------------------

def value(text, params):
    """A macro expression such as 0-$2."""
    text = re.sub(r"\$(\d+)", lambda m: "(%r)" % params[int(m.group(1)) - 1], text).replace("x", "*")
    if not re.fullmatch(r"[\d.eE+\-*/() ]+", text):
        raise ValueError("unexpected macro expression " + text)
    return float(eval(text, {"__builtins__": {}}))  # digits and operators only, checked above


def macro(body, params):
    shapes = []
    for part in body:
        v = [value(x, params) for x in part.split(",")]
        code, on, v = int(v[0]), v[1], v[2:]
        if not on:
            raise ValueError("clear macro parts are not supported")
        if code == 1:
            shapes.append(Point(v[1], v[2]).buffer(v[0] / 2))
        elif code == 20:
            shapes.append(affinity.rotate(LineString([(v[1], v[2]), (v[3], v[4])]).buffer(v[0] / 2, cap_style="flat"), v[5], origin=(0, 0)))
        elif code == 4:
            points = v[1:1 + 2 * (int(v[0]) + 1)]
            shapes.append(affinity.rotate(Polygon(list(zip(points[::2], points[1::2]))).buffer(0), v[-1], origin=(0, 0)))
        else:
            raise ValueError("macro part %d is not supported" % code)
    return unary_union(shapes)


def aperture(kind, params, macros):
    if kind == "C":
        return Point(0, 0).buffer(params[0] / 2), params[0]
    if kind == "R":
        return box(-params[0] / 2, -params[1] / 2, params[0] / 2, params[1] / 2), min(params)
    if kind == "O":
        w, h = params[:2]
        half, short = abs(w - h) / 2, min(w, h)
        if half < 1e-6:
            return Point(0, 0).buffer(w / 2), w
        return LineString([(-half, 0), (half, 0)] if w > h else [(0, -half), (0, half)]).buffer(short / 2), short
    return macro(macros[kind], params), None


def arc(start, end, centre, clockwise):
    a, b = (math.atan2(p[1] - centre[1], p[0] - centre[0]) for p in (start, end))
    if clockwise and b >= a - 1e-9:
        b -= 2 * math.pi
    if not clockwise and b <= a + 1e-9:
        b += 2 * math.pi
    r, n = math.dist(start, centre), max(2, int(abs(b - a) / ARC))
    return [(centre[0] + r * math.cos(a + (b - a) * i / n), centre[1] + r * math.sin(a + (b - a) * i / n)) for i in range(1, n)] + [end]


def gerber(path):
    """Every drawn shape in one file, as a list of polygons in mm."""
    text = Path(path).read_text(encoding="utf-8")
    macros, apertures, shapes = {}, {}, []
    for block in re.findall(r"%([^%]*)%", text):
        parts = [p for p in block.replace("\n", "").split("*") if p]
        if parts[0].startswith("AM"):
            macros[parts[0][2:]] = parts[1:]
        elif parts[0].startswith("ADD"):
            m = re.fullmatch(r"ADD(\d+)([A-Za-z_][\w]*)(?:,(.*))?", parts[0])
            apertures[int(m.group(1))] = aperture(m.group(2), [float(v) for v in (m.group(3) or "").split("X") if v], macros)
        elif parts[0] not in ("FSLAX45Y45", "MOMM"):
            raise ValueError("%s: %s is not supported" % (path, parts[0]))
    at, mode, tool, region, contour, centre_ok = (0.0, 0.0), 1, None, False, [], False

    def close():
        if len(contour) > 2:
            shapes.append(Polygon(contour).buffer(0))

    for line in re.sub(r"%[^%]*%", "", text).replace("\n", "").split("*"):
        if not line or line.startswith("G04") or line in ("M02", "G01", "G70", "G71", "G90"):
            continue
        if line == "G75":
            centre_ok = True
        elif line == "G36":
            region, contour = True, []
        elif line == "G37":
            close()
            region, contour = False, []
        elif re.fullmatch(r"(G54)?D\d\d+", line):
            tool = int(line.split("D")[1])
        else:
            m = re.fullmatch(r"(?:G0?([123]))?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?(?:D0?([123]))?", line)
            if not m:
                raise ValueError("%s: cannot read %r" % (path, line))
            g, x, y, i, j, d = m.groups()
            mode = int(g) if g else mode
            to = (int(x) / 1e5 if x else at[0], int(y) / 1e5 if y else at[1])
            if d == "3":
                shapes.append(affinity.translate(apertures[tool][0], *to))
            elif d == "2":
                if region:
                    close()
                    contour = [to]
            elif d == "1":
                if mode == 1:
                    points = [to]
                elif centre_ok:
                    points = arc(at, to, (at[0] + int(i or 0) / 1e5, at[1] + int(j or 0) / 1e5), mode == 2)
                else:
                    raise ValueError("arc before G75")
                if region:
                    contour += points
                else:
                    width = apertures[tool][1]
                    path_points = [at] + points
                    shapes.append((LineString(path_points) if len(set(path_points)) > 1 else Point(at)).buffer(width / 2))
            at = to
    return shapes


def drill(path):
    """Holes as (x, y, diameter, shape). A slot is routed with G85."""
    tools, size, holes = {}, None, []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = re.fullmatch(r"T(\d+)C([\d.]+)", line)
        if m:
            tools[m.group(1)] = float(m.group(2))
        elif re.fullmatch(r"T\d+", line):
            size = tools.get(line[1:])
        elif line.startswith("X"):
            n = [float(v) for v in re.findall(r"[XY](-?[\d.]+)", line)]
            ends = list(zip(n[::2], n[1::2]))
            shape = (LineString(ends) if len(ends) > 1 else Point(ends[0])).buffer(size / 2)
            holes.append((sum(p[0] for p in ends) / len(ends), sum(p[1] for p in ends) / len(ends), size, shape))
    return holes


# -- checking -------------------------------------------------------------

def islands(shapes):
    joined = unary_union(shapes)
    return list(joined.geoms) if hasattr(joined, "geoms") else [joined]


def outline(folder):
    """The board shape: the middle of the stroke in the outline file."""
    stroke = unary_union(gerber(Path(folder) / EDGE))
    inner, outer = Polygon(stroke.interiors[0]), Polygon(stroke.exterior)
    return inner.buffer((outer.bounds[2] - inner.bounds[2]) / 2)


def pads_wanted():
    """Every pad with a net: (label, net, layers, x, y)."""
    for ref in layout.PLACE:
        for num, x, y, _, _, _, _, hole in layout.pads(ref):
            net = spec.PARTS[ref]["pins"].get(num, spec.NC)
            yield "%s.%s" % (ref, num), (None if net == spec.NC else net), ((1, 2, 3, 4) if hole else (1,)), x, y
    for name, (net, x, y, _) in layout.TEST.items():
        yield name, net, (1,), x, y


def check(folder):
    folder, bad, facts = Path(folder), [], {}
    pieces = [(layer, shape) for layer, name in COPPER.items() for shape in islands(gerber(folder / name))]
    trees = {n: STRtree([s for layer, s in pieces if layer == n]) for n in COPPER}
    first = {n: next(i for i, (layer, _) in enumerate(pieces) if layer == n) for n in COPPER}
    parent = list(range(len(pieces)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def at(layer, shape):
        return [first[layer] + int(k) for k in trees[layer].query(shape, predicate="intersects")]

    plated, ring = {}, []
    for name in PLATED:
        for x, y, size, shape in drill(folder / name):
            plated[round(x, 2), round(y, 2)] = (size, shape)
    for (x, y), (size, shape) in plated.items():
        touching = [i for layer in COPPER for i in at(layer, shape)]
        for i in touching[1:]:
            parent[find(i)] = find(touching[0])
        for layer in (1, 4):
            hit = [i for i in at(layer, shape)]
            room = max((pieces[i][1].exterior.distance(shape) if pieces[i][1].contains(shape) else 0 for i in hit), default=0)
            ring.append((room, layer, x, y, size))
    facts["plated holes"] = len(plated)
    facts["narrowest copper ring, mm"] = round(min(ring)[0], 3)
    bad += ["ring of %.3f mm on L%d around the %.2f mm hole at (%.2f, %.2f)" % (r, l, s, x, y) for r, l, x, y, s in ring if r < MIN_RING - 2e-3]

    nets, where = defaultdict(set), defaultdict(set)
    count = 0
    for label, net, layers, x, y in pads_wanted():
        for layer in layers:
            hit = at(layer, Point(x, y).buffer(0.05))
            if not hit:
                if layer in (1, 4):
                    bad.append("%s has no copper on L%d" % (label, layer))
                continue
            count += 1
            nets[find(hit[0])].add(net or "(no net) " + label)
            if net:
                where[net].add(find(hit[0]))
    facts["pads found in the copper"] = count
    bad += ["short between " + " and ".join(sorted(n)) for n in nets.values() if len(n) > 1]
    bad += ["%s is in %d pieces" % (net, len(g)) for net, g in where.items() if len(g) > 1]
    facts["nets joined"] = "%d of %d" % (sum(len(g) == 1 for g in where.values()), len(where))
    alone = [(l, s) for i, (l, s) in enumerate(pieces) if find(i) not in nets]
    facts["copper with no net"] = ["L%d at (%.1f, %.1f), %.2f mm2" % (l, *s.centroid.coords[0], s.area) for l, s in alone]

    for n in COPPER:
        shapes = [s for layer, s in pieces if layer == n]
        closest = (9, None)
        for i, shape in enumerate(shapes):
            for k in trees[n].query(shape.buffer(0.2)):
                if k > i:
                    closest = min(closest, (shape.distance(shapes[k]), tuple(round(v, 2) for v in nearest_points(shape, shapes[k])[0].coords[0])))
        facts["smallest gap on L%d, mm" % n] = round(closest[0], 3)
        if closest[0] < MIN_GAP - 2e-3:
            bad.append("gap of %.3f mm on L%d near %s" % (closest[0], n, closest[1]))

    board = outline(folder)
    facts["board, mm"] = [round(v, 2) for v in board.bounds]
    facts["copper to board edge, mm"] = round(min(board.exterior.distance(s) for _, s in pieces), 3)
    bad += ["copper outside the board on L%d" % layer for layer, s in pieces if not board.contains(s)]

    for x, y in layout.FIDUCIALS:
        ring = Point(x, y).buffer(1.0).difference(Point(x, y).buffer(0.55))
        if any(layer == 1 and s.intersects(ring) for layer, s in pieces):
            bad.append("copper inside the bare circle of the fiducial at (%.1f, %.1f)" % (x, y))

    openings = unary_union(gerber(folder / MASK))
    dams = list(openings.geoms)
    tree, narrow = STRtree(dams), []
    for i, a in enumerate(dams):
        for k in tree.query(a.buffer(MIN_DAM)):
            if k > i and a.distance(dams[k]) < MIN_DAM - 1e-3:
                narrow.append((round(a.distance(dams[k]), 3), tuple(round(v, 2) for v in a.centroid.coords[0])))
    facts["mask openings"], facts["mask strips under %.1f mm" % MIN_DAM] = len(dams), sorted(narrow)[:20]
    print_on_pads = unary_union(gerber(folder / SILK)).intersection(openings)
    facts["printed area over mask openings, mm2"] = round(print_on_pads.area, 3)
    return facts, bad


def draw(folder, target, scale=30):
    from PIL import Image, ImageDraw
    Path(target).mkdir(parents=True, exist_ok=True)
    width, height = layout.BOARD
    size = (int((width + 2) * scale), int((height + 2) * scale))

    def fill(pen, shape, colour, back):
        for s in getattr(shape, "geoms", [shape]):
            if s.is_empty or s.geom_type != "Polygon":
                continue
            pen.polygon([((x + 1) * scale, (height + 1 - y) * scale) for x, y in s.exterior.coords], fill=colour)
            for ring in s.interiors:
                pen.polygon([((x + 1) * scale, (height + 1 - y) * scale) for x, y in ring.coords], fill=back)

    holes = [h for name in PLATED + BARE for h in drill(Path(folder) / name)]
    for name, colour in ((COPPER[1], (200, 80, 60)), (COPPER[2], (120, 160, 80)), (COPPER[3], (200, 150, 60)), (COPPER[4], (80, 120, 220))):
        image = Image.new("RGB", size, (24, 26, 30))
        pen = ImageDraw.Draw(image)
        fill(pen, unary_union(gerber(Path(folder) / name)), colour, (24, 26, 30))
        for _, _, _, shape in holes:
            fill(pen, shape, (0, 0, 0), (0, 0, 0))
        image.save(Path(target) / (Path(name).stem + ".png"))
    image = Image.new("RGB", size, (24, 26, 30))          # the board as it will look from the top
    pen = ImageDraw.Draw(image)
    fill(pen, outline(folder), (20, 82, 48), None)
    copper = unary_union(gerber(Path(folder) / COPPER[1]))
    fill(pen, copper, (30, 104, 62), (20, 82, 48))
    mask = unary_union(gerber(Path(folder) / MASK))
    fill(pen, mask, (176, 160, 110), (176, 160, 110))
    fill(pen, copper.intersection(mask), (226, 200, 120), (176, 160, 110))
    for _, _, _, shape in holes:
        fill(pen, shape, (12, 12, 12), (12, 12, 12))
    for shape in gerber(Path(folder) / SILK):
        fill(pen, shape, (245, 245, 245), (20, 82, 48))
    image.save(Path(target) / "board-top.png")


def main():
    facts, bad = check(sys.argv[1])
    print(json.dumps(facts, indent=1))
    print("problems %d" % len(bad))
    for line in bad[:60]:
        print("  " + line)
    if "--png" in sys.argv:
        draw(sys.argv[1], sys.argv[sys.argv.index("--png") + 1])
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
