"""Measure the finished pack board beyond what a design rule check covers.

    python designs/pack-board/review_layout.py FOLDER                 print the report
    python designs/pack-board/review_layout.py FOLDER --out FILE      also save it
    python designs/pack-board/review_layout.py FOLDER --only planes   one section, or several with commas

FOLDER holds the Gerber and drill files that EasyEDA exports. Copper shapes come from
those files, so the poured areas are the real ones. Tracks and vias come from routes.json.

Sections: tracks, corners, planes, ground, pours, surface, decoupling, spacing, and one
voltage drop and track heating solve per supply path. A line with a limit ends in OK or BROKEN,
and the script exits with 1 if any limit is broken. Lines without a limit are for reading.

Needs shapely, numpy and scipy. Sections run side by side and take about a minute.
"""

import json
import math
import os
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from shapely import clip_by_rect, contains_xy, line_merge, prepare
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_copper as cc  # noqa: E402
import check_gerbers as cg  # noqa: E402
import layout  # noqa: E402
import spec  # noqa: E402

WIDTH, HEIGHT = layout.BOARD
POURS = {1: ("GND", "+5V", "+12V", "CAM_V", "CAM_5V", "VBUS_F", "VBUS_IN"), 2: ("GND",), 3: ("+5V",), 4: ("GND",)}
SUPPLIES = {"GND", "+5V", "+3V3", "+3V3A", "+1V8", "+12V", "CAM_V", "CAM_5V", "ETH_3V3", "ETH_5V", "ETH_1V0", "ETH_1V0U",
            "VBUS_F", "VBUS_IN", "OSC_3V3"}
CLOCKS = {"MCLK", "OSC_OUT", "COD_BCLK", "COD_WCLK", "COD_DOUT", "COD_DIN", "I2S_BCLK", "I2S_WCLK", "I2S_DOUT", "I2S_DIN",
          "CAM_SW", "ETH_X1", "ETH_X2"}
BUSY = CLOCKS | {"SDA", "SCL", "BEACON", "BEACON_D", "UART_TX", "UART_RX"} | {n for p in cc.PAIRS.values() for n in p} | {
    n for n in spec.nets() if n.startswith(("AMPL_O", "AMPR_O"))}
QUIET = {n for n in spec.nets() if n.startswith(("MIC", "LOUT", "AMPL_IN", "AMPR_IN", "AMPL_C", "AMPR_C", "AMPL_BYP", "AMPR_BYP",
                                                 "INA_", "CAM_FB", "ETH_RSET"))}
NOT_SUPPLY_PINS = {("U3", "4"), ("U4", "3"), ("U5", "3"), ("U6", "15")}    # enables tied to a supply, and the bias output


# -- loading ------------------------------------------------------------------

def polygons(shape):
    return [] if shape.is_empty else [p for p in getattr(shape, "geoms", [shape]) if p.geom_type == "Polygon"]


def load(folder):
    """Routes, and {layer: [(net, polygon)]} with the net of each piece found from the pads and tracks on it."""
    routes = json.loads((HERE / "routes.json").read_text(encoding="utf-8"))
    seeds = [(net, layers, x, y) for _, net, layers, x, y in cg.pads_wanted() if net]
    seeds += [(net, cc.ALL, x, y) for net, x, y, _, _ in routes["vias"]]
    seeds += [(net, (layer,), *points[0]) for net, layer, _, points in routes["tracks"]]
    copper = {}
    for layer, name in cg.COPPER.items():
        shapes = cg.islands(cg.gerber(Path(folder) / name))
        tree, nets = STRtree(shapes), [set() for _ in shapes]
        for net, layers, x, y in seeds:
            if layer in layers:
                for k in tree.query(Point(x, y).buffer(0.03), predicate="intersects"):
                    nets[int(k)].add(net)
        copper[layer] = [("/".join(sorted(n)) or None, s) for n, s in zip(nets, shapes)]
    return routes, copper


def of_net(copper, layer, net):
    return [s for n, s in copper[layer] if n == net]


def ground_holes(routes):
    """Every plated hole on ground."""
    out = [(x, y) for net, x, y, _, _ in routes["vias"] if net == "GND"]
    out += [(layout.PLACE["U6"][0] + a, layout.PLACE["U6"][1] + b) for a, b in cc.U6_VIAS]
    return out + [(p[1], p[2]) for r in layout.PLACE for p in layout.pads(r) if p[7] and cc.net_of(r, p[0]) == "GND"]


def lines_of(routes):
    return [(net, layer, w, LineString(p)) for net, layer, w, p in routes["tracks"] if len({tuple(q) for q in p}) > 1]


def shape_of(pad):
    return cc.pad_shape(*pad[1:7])


class Report:
    def __init__(self, title):
        self.lines, self.broken = ["", title, "-" * len(title)], []

    def note(self, text):
        self.lines.append("  " + text)

    def row(self, name, value, limit="", ok=None):
        self.lines.append("  %-52s %-34s %-22s %s" % (name, value, limit, "" if ok is None else "OK" if ok else "BROKEN"))
        if ok is False:
            self.broken.append(name)


# -- sections -----------------------------------------------------------------

def tracks(folder, routes, copper):
    r = Report("Tracks and vias")
    fixed = [(net, layers, shape) for kind, net, layers, shape, _ in cc.load(routes) if kind != "track" and net]
    fixed_tree = STRtree([f[2] for f in fixed])
    items = [(net, layer, w, [tuple(p) for p in pts]) for net, layer, w, pts in routes["tracks"]]
    shapes = [(LineString(p) if len(set(p)) > 1 else Point(p[0])).buffer(w / 2) for _, _, w, p in items]
    tree = STRtree(shapes)
    areas = defaultdict(list)
    for _, net, layer, points in layout.AREAS:
        areas[net, layer].append(Polygon(points))

    def joined(i, end):
        net, layer, w, _ = items[i]
        cap = Point(end).buffer(w / 2)                      # a wide track may end between the vias it covers
        return (any(fixed[int(k)][0] == net and layer in fixed[int(k)][1] for k in fixed_tree.query(cap, predicate="intersects"))
                or any(int(k) != i and items[int(k)][:2] == (net, layer) for k in tree.query(Point(end), predicate="intersects"))
                or any(a.contains(Point(end)) for a in areas[net, layer]))

    loose = ["%s L%d %s" % (t[0], t[1], end) for i, t in enumerate(items) for end in (t[3][0], t[3][-1]) if not joined(i, end)]
    r.row("Track ends that join nothing", len(loose), "0", not loose)

    idle = []
    for net, x, y, d, _ in routes["vias"]:
        ring = Point(x, y).buffer(d / 2 + 0.06).difference(Point(x, y).buffer(d / 2 + 0.01))
        if sum(any(s.intersects(ring) and s.intersection(ring).area > 0.002 for s in of_net(copper, l, net)) for l in cc.ALL) < 2:
            idle.append((net, x, y))
    r.row("Vias that join fewer than two layers", len(idle), "0", not idle)

    loops = []
    for net in sorted({t[0] for t in items} - SUPPLIES):
        pieces = [(l, p) for l in cc.ALL for g in [unary_union(of_net(copper, l, net))] for p in polygons(g)]
        if any(Polygon(ring).area > 0.01 for _, p in pieces for ring in p.interiors):
            loops.append(net)
            continue
        parent, edges, nodes = list(range(len(pieces))), 0, set()

        def find(i):
            while parent[i] != i:
                i = parent[i]
            return i

        for name, x, y, _, _ in routes["vias"]:             # a bare via pad is not a branch
            here = [i for i, (_, p) in enumerate(pieces) if name == net and p.area > 0.3 and p.intersects(Point(x, y))]
            for i in here[1:]:
                edges += 1
                nodes.update((here[0], i))
                parent[find(here[0])] = find(i)
        if edges - len(nodes) + len({find(n) for n in nodes}) > 0:
            loops.append(net)
    r.row("Signal nets that form a ring", len(loops), "0", not loops)

    between = set()
    for ref in layout.PLACE:
        pads = layout.pads(ref)
        if len(pads) == 2 and ref[0] in "RCFLD":
            both = unary_union([shape_of(p) for p in pads])
            gap, own = both.convex_hull.difference(both), {cc.net_of(ref, p[0]) for p in pads}
            between |= {(ref, items[int(k)][0]) for k in tree.query(gap, predicate="intersects")
                        if items[int(k)][1] == 1 and items[int(k)][0] not in own and shapes[int(k)].intersection(gap).area > 0.005}
    r.row("Other nets' tracks between a small part's two pads", len(between), "0", not between)

    pad, hole = min(v[3] for v in routes["vias"]), max(v[4] for v in routes["vias"])
    r.row("Vias", "%d, all %.2f mm with a %.2f mm hole" % (len(routes["vias"]), pad, hole), "0.45 / 0.2 mm or more",
          pad >= 0.45 and min(v[4] for v in routes["vias"]) >= 0.2)
    return r


def corner_angle(piece, rings, spot):
    """The sharpest bare corner of a copper piece near a spot, from its edges 0.1 mm to either side."""
    sharpest = 180
    tree, lines = rings
    close, around = spot.buffer(0.03), spot.buffer(0.25)
    for i in tree.query(close, predicate="intersects"):
        local = lines[int(i)].intersection(around)
        local = line_merge(local) if local.geom_type == "MultiLineString" else local
        for line in getattr(local, "geoms", [local]):
            near = line.intersection(close)
            for part in getattr(near, "geoms", [near]):
                if part.geom_type != "LineString" or part.length < 0.02:
                    continue
                for k in range(int(part.length / 0.01) + 1):
                    q = part.interpolate(k * 0.01)
                    at = line.project(q)
                    a, b = ((line.interpolate((at + d) % line.length) if line.is_ring else line.interpolate(max(0, at + d))) for d in (-0.1, 0.1))
                    if not contains_xy(piece, (a.x + b.x) / 2, (a.y + b.y) / 2):
                        u, v = (a.x - q.x, a.y - q.y), (b.x - q.x, b.y - q.y)
                        c = (u[0] * v[0] + u[1] * v[1]) / max(1e-9, math.hypot(*u) * math.hypot(*v))
                        sharpest = min(sharpest, math.degrees(math.acos(max(-1, min(1, c)))))
    return sharpest


def corners(folder, routes, copper):
    r = Report("Corners in the copper")
    r.note("Bare corners and slots between edges of one net, where etchant can sit. Found by filling every gap under 0.2 mm.")
    r.note("Drawn copper is tracks, pads and vias. Poured edges are the ones EasyEDA makes round pads, spokes and other nets.")
    for l in cc.ALL:
        items = [(net, line.buffer(w / 2)) for net, layer, w, line in lines_of(routes) if layer == l]
        items += [(v[0], Point(v[1], v[2]).buffer(v[3] / 2)) for v in routes["vias"]]
        items += [(cc.net_of(ref, p[0]), shape_of(p)) for ref in layout.PLACE for p in layout.pads(ref) if l == 1 or p[7]]
        items += [(net, Point(x, y).buffer(layout.TEST_PAD / 2)) for net, x, y, _ in layout.TEST.values() if l == 1]
        tree = STRtree([shape for _, shape in items])
        drawn, poured, holes = [], [], 0
        for net, piece in ((net, p) for net, s in copper[l] for p in polygons(s)):
            prepare(piece)
            lines = [LineString(ring.coords) for ring in [piece.exterior, *piece.interiors]]
            holes += sum(Polygon(ring).area < 0.01 for ring in piece.interiors)
            rings = STRtree(lines), lines
            for spot in polygons(piece.buffer(0.1, quad_segs=12).buffer(-0.1005, quad_segs=12).difference(piece)):
                angle = corner_angle(piece, rings, spot) if spot.area >= 0.0015 else 180    # a right angle leaves 0.002
                if angle < 89.5:
                    edge = clip_by_rect(piece, *spot.buffer(0.02).bounds).intersection(spot.buffer(0.015))
                    own = [items[int(k)][1] for k in tree.query(spot.buffer(0.02), predicate="intersects") if items[int(k)][0] == net]
                    bare = edge.difference(unary_union(own).buffer(0.004)).area if own else edge.area
                    (poured if bare > 0.15 * edge.area else drawn).append((angle, spot.centroid.x, spot.centroid.y))
        if l in (1, 4):
            r.row("L%d drawn corners under 90 degrees" % l, "%d%s" % (len(drawn), ", sharpest %.0f at (%.1f, %.1f)" % min(drawn) if drawn else ""), "0", not drawn)
        r.row("L%d sharpest poured corner" % l, "%.0f degrees at (%.1f, %.1f)" % min(poured) if poured else "none under 90 degrees", "60 degrees", not poured or min(poured)[0] >= 60)
        if poured:
            r.note("poured corners under 90 degrees: %d, of them under 75: %d" % (len(poured), sum(a[0] < 75 for a in poured)))
        r.row("L%d pinholes, under 0.1 x 0.1 mm" % l, "%d" % holes, "0", not holes)
    return r


def planes(folder, routes, copper):
    r = Report("Planes")
    board = cg.outline(folder)
    plane = {(l, n): unary_union(of_net(copper, l, n)) for l, n in ((1, "GND"), (2, "GND"), (3, "+5V"), (4, "GND"))}
    for (layer, net), shape in plane.items():
        pieces = len(polygons(shape))
        r.row("L%d %s covers" % (layer, net), "%.1f %% of the board, %d piece%s" % (100 * shape.area / board.area, pieces, "s" * (pieces > 1)),
              "1 piece" if layer in (2, 3) else "", pieces == 1 if layer in (2, 3) else None)
    header = unary_union([shape_of(p) for p in layout.pads("J2")]).envelope.buffer(0.5)
    for layer, net in ((2, "GND"), (3, "+5V")):
        sizes = []
        for p in polygons(plane[layer, net]):
            for ring in p.interiors:
                q = Polygon(ring)
                c = list(q.minimum_rotated_rectangle.exterior.coords)
                a, b = sorted((math.dist(c[0], c[1]), math.dist(c[1], c[2])), reverse=True)
                if not q.intersects(header):
                    sizes.append((a, b, q.centroid.x, q.centroid.y))
        r.row("L%d largest opening away from the header" % layer, "%.1f x %.1f mm at (%.1f, %.1f)" % max(sizes))
    pair_nets = {n: name for name, p in cc.PAIRS.items() for n in p}
    bare, runs = defaultdict(float), lines_of(routes)
    for net, layer, _, line in runs:
        if net in pair_nets or net in CLOCKS:
            own = unary_union([Point(v[1], v[2]).buffer(0.6) for v in routes["vias"] if v[0] == net] or [Point(-9, -9)])
            bare[net] += line.difference(plane[2, "GND"] if layer == 1 else plane[3, "+5V"]).difference(own).length
    worst = max((v, n) for n, v in bare.items() if n in pair_nets)
    r.row("Pair tracks over an opening in the ground plane", "%.2f mm, %s" % worst, "0.25 mm", worst[0] <= 0.25)
    r.note("0.25 mm is the relief gap round a header ground pin.")
    r.note("Clock and data tracks over an opening, mm, apart from their own vias: " + (
        ", ".join("%s %.1f" % (n, v) for n, v in sorted(bare.items(), key=lambda b: -b[1]) if v > 0.05 and n not in pair_nets) or "none"))
    holes = np.array(ground_holes(routes))
    far = sorted(((float(np.min(np.hypot(holes[:, 0] - x, holes[:, 1] - y))), n, x, y) for n, x, y, _, _ in routes["vias"]
                  if n in CLOCKS | {"SCL", "SDA"}), reverse=True)
    r.row("Clock, data and I2C vias to the nearest ground hole", "%d vias, %d within 1 mm, worst %.1f" % (len(far), sum(f[0] <= 1 for f in far), far[0][0]))
    r.note("Over 1.5 mm: " + ", ".join("%s (%.1f, %.1f) %.1f" % (n, x, y, d) for d, n, x, y in far if d > 1.5))
    edge = LineString([(1, 1), (WIDTH - 1, 1), (WIDTH - 1, HEIGHT - 1), (1, HEIGHT - 1), (1, 1)])
    near = sorted(edge.project(Point(p)) for p in ground_holes(routes) if min(p[0], p[1], WIDTH - p[0], HEIGHT - p[1]) < 3.2)
    gaps = [(b - a, edge.interpolate(((a + b) / 2) % edge.length)) for a, b in zip(near, near[1:] + [near[0] + edge.length])]
    gap, at = max(gaps, key=lambda g: g[0])
    r.row("Ground holes along the edge", "%d, widest gap %.1f mm at (%.0f, %.0f)" % (len(near), gap, at.x, at.y))
    return r


def ground(folder, routes, copper):
    r = Report("Ground and supply pads")
    holes = [Point(p).buffer(0.31) for p in ground_holes(routes)]
    own = {(l, n): (STRtree(v), v) for l in cc.ALL for n in {c[0] for c in copper[l]} for v in [of_net(copper, l, n)]}
    single, none, weakest, islands = [], [], [], defaultdict(int)
    for ref in layout.PLACE:
        for pad in layout.pads(ref):
            net, layers = cc.net_of(ref, pad[0]), cc.ALL if pad[7] else (1,)
            if net != "GND" and net not in SUPPLIES:
                continue
            ring = shape_of(pad).buffer(0.13).difference(shape_of(pad).buffer(0.11))
            joints = 0
            for l in layers:
                tree, shapes = own.get((l, net), (None, []))
                touch = unary_union([shapes[int(k)] for k in tree.query(ring, predicate="intersects")]) if tree else Point(-9, -9)
                found = [p.area / 0.02 for p in polygons(touch.intersection(ring)) if p.area > 0.0004]
                joints += len(found)
                if len(layers) == 1 and found:
                    weakest.append((sum(found), ref + "." + pad[0], len(found)))
                    if len(found) == 1 and net == "GND":
                        single.append((found[0], ref + "." + pad[0]))
            if not joints:
                none.append(ref + "." + pad[0])
    r.row("Ground and supply pads with no joint", len(none), "0", not none)
    r.row("Ground pads joined on one side only", "%d, narrowest %.2f mm at %s" % (len(single), *min(single)), "0.25 mm", min(single)[0] >= 0.25)
    r.note("These are pads where a drawn track of at least 0.3 mm is the joint, not a cut-off thermal spoke.")
    r.note("Narrowest joints of all: " + ", ".join("%s %.2f mm" % (name, w) for w, name, _ in sorted(weakest)[:8]))
    for l in (1, 4):
        for s in of_net(copper, l, "GND"):
            islands[min(2, sum(s.intersects(h) for h in holes))] += 1
    r.row("Ground pieces on the outer layers with no hole", islands[0], "0", not islands[0])
    r.note("Pieces with one hole: %d, with more: %d. Each piece with one hole is a pad and its own via." % (islands[1], islands[2]))
    holes = np.array(ground_holes(routes))
    for l in (1, 4):
        g = unary_union(of_net(copper, l, "GND"))
        xs, ys = (a.ravel() for a in np.meshgrid(np.arange(0, WIDTH, 0.25), np.arange(0, HEIGHT, 0.25)))
        inside = contains_xy(g, xs, ys)
        d = np.min(np.hypot(xs[inside][:, None] - holes[None, :, 0], ys[inside][:, None] - holes[None, :, 1]), axis=1)
        r.row("L%d ground copper, farthest from a hole" % l, "%.1f mm, %.0f %% beyond 3 mm" % (d.max(), 100 * (d > 3).mean()))
    for ref, pin in sorted(cc.THERMAL_PADS):
        pad = shape_of(next(p for p in layout.pads(ref) if p[0] == pin))
        n = sum(pad.contains(Point(x, y)) for x, y in {(round(x, 3), round(y, 3)) for x, y in ground_holes(routes)})
        r.row("%s heat pad, ground vias in it" % ref, n, "4", n >= 4)
    return r


def pours(folder, routes, copper):
    r = Report("Poured copper")
    for layer, nets in POURS.items():
        drawn = unary_union([line.buffer(w / 2 + 0.03) for _, l, w, line in lines_of(routes) if l == layer] or [Point(-9, -9)])
        thin = 0
        for net, s in copper[layer]:
            if net in nets and s.area >= 0.5:
                left = s.difference(s.buffer(-0.099, join_style="mitre").buffer(0.106, join_style="mitre")).difference(drawn)
                for p in polygons(left):
                    c = list(p.minimum_rotated_rectangle.exterior.coords)
                    thin += p.area > 0.004 and max(math.dist(c[0], c[1]), math.dist(c[1], c[2])) >= 0.2
        r.row("L%d strips narrower than 0.2 mm" % layer, int(thin), "0", not thin)
    return r


def letters(silk, tree, text, x, y, size, rot):
    """The letters of one printed text that stand alone. One that touches other print is not found."""
    k = size / 59
    w, h = (0.47 * len(text) + 0.12) * k, 0.6 * k
    area = box(x - w, y - h, x + w, y + h) if rot % 180 == 0 else box(x - h, y - w, x + h, y + w)
    found = [silk[int(i)] for i in tree.query(area, predicate="intersects")]
    return [s for s in found if s.centroid.within(area) and max(s.bounds[2] - s.bounds[0], s.bounds[3] - s.bounds[1]) < 1.35 * k]


def surface(folder, routes, copper):
    r = Report("Solder mask, paste, print and test pads")
    folder = Path(folder)
    mask, paste = (polygons(unary_union(cg.gerber(folder / n))) for n in (cg.MASK, cg.PASTE))
    below = polygons(unary_union(cg.gerber(folder / "Gerber_BottomSolderMaskLayer.GBS")))
    mask_tree, paste_tree = STRtree(mask), STRtree(paste)
    heat = unary_union([shape_of(next(p for p in layout.pads(ref) if p[0] == pin)).buffer(0.1) for ref, pin in cc.THERMAL_PADS])
    vias = [Point(x, y) for _, x, y, _, _ in routes["vias"]]
    bare = [v for v in vias if not heat.contains(v) and any(mask[int(k)].contains(v) for k in mask_tree.query(v))]
    r.row("Vias not covered by solder mask, top", len(bare), "0 outside heat pads", not bare)
    r.row("Vias not covered by solder mask, bottom", sum(any(p.contains(v) for p in below) for v in vias), "0",
          not any(p.contains(v) for p in below for v in vias))
    close = [mask[int(k)].distance(v.buffer(0.15)) for v in vias if not heat.contains(v) for k in mask_tree.query(v.buffer(0.4))]
    r.row("Via hole to the nearest mask opening", "%.2f mm" % min(close), "over 0", min(close) > 0)
    on_test = sum(len(paste_tree.query(Point(v[1], v[2]).buffer(0.3), predicate="intersects")) for v in layout.TEST.values())
    on_test += sum(len(paste_tree.query(Point(p).buffer(0.3), predicate="intersects")) for p in layout.FIDUCIALS)
    r.row("Paste on test pads or fiducials", on_test, "0", not on_test)
    dry = [r_ + "." + p[0] for r_ in layout.PLACE for p in layout.pads(r_)
           if not p[7] and not len(paste_tree.query(shape_of(p), predicate="intersects"))]
    r.row("Surface pads without paste", len(dry), "0", not dry)
    for ref, pin in sorted(cc.THERMAL_PADS):
        pad = shape_of(next(p for p in layout.pads(ref) if p[0] == pin))
        share = 100 * sum(paste[int(k)].intersection(pad).area for k in paste_tree.query(pad, predicate="intersects")) / pad.area
        r.row("%s heat pad, share covered with paste" % ref, "%.0f %%" % share)
    r.note("Over 80 %: ask the assembler to window the opening. The library footprint sets it, and EasyEDA does not keep a change made on the board.")
    marks = polygons(unary_union(cg.gerber(folder / cg.SILK)))
    gaps = sorted(min((m.distance(mask[int(k)]) for k in mask_tree.query(m.buffer(0.15))), default=9) for m in marks)
    r.row("Printed shapes nearer than 0.15 mm to a mask opening", "%d of %d" % (sum(g < 0.149 for g in gaps), len(gaps)))
    r.note("of these, %d nearer than 0.06 mm and %d touching. They are part outlines from the library." % (sum(g < 0.06 for g in gaps), sum(g == 0 for g in gaps)))
    prints = [(marks, mask, [(t, v[0], v[1], 59, v[2]) for t, v in routes["part numbers"].items()] + [(v[0], v[1], v[2], v[3], v[5]) for v in layout.LABELS]),
              (polygons(unary_union(cg.gerber(folder / "Gerber_BottomSilkscreenLayer.GBO"))), below, [(v[0], v[1], v[2], v[3], v[5]) for v in layout.LABELS_BELOW])]
    touching, apart, open_, small, rings = [], [], [], [], []
    for silk, holes_in_mask, texts in prints:
        tree, open_tree = STRtree(silk), STRtree(holes_in_mask)
        for t, x, y, size, rot in texts:
            mine = letters(silk, tree, t, x, y, size, rot)
            if len(mine) != len(t.replace(" ", "")):
                touching.append(t)
                continue
            whole = unary_union(mine)
            apart.append((min((whole.distance(silk[int(k)]) for k in tree.query(whole.buffer(1)) if not any(silk[int(k)] is m for m in mine)), default=1), t))
            open_.append((min((whole.distance(holes_in_mask[int(k)]) for k in open_tree.query(whole.buffer(1))), default=1), t))
            b = max(mine, key=lambda m: m.area).bounds
            small.append((max(b[2] - b[0], b[3] - b[1]) if t in ("1", "2") else (b[3] - b[1] if rot % 180 == 0 else b[2] - b[0]), t))
        ring = 2 * layout.HOLE_RING[0] + layout.HOLE_RING[1]
        rings.append(sum(any(abs(s.bounds[2] - s.bounds[0] - ring) < 0.02 and s.distance(Point(h)) > 2 for s in silk if s.envelope.contains(Point(h))) for h in layout.HOLES))
    r.row("Texts with a letter touching other print", "%d of %d%s" % (len(touching), sum(len(p[2]) for p in prints), ": " + ", ".join(touching) if touching else ""), "0", not touching)
    r.row("Text to other print, closest", "%.2f mm, %s" % min(apart))
    r.row("Text to a solder mask opening, closest", "%.2f mm, %s" % min(open_), "0.1 mm", min(open_)[0] >= 0.1)
    r.row("Text height, smallest", "%.2f mm, %s" % min(small), "1.0 mm", min(small)[0] >= 1)
    r.row("Screw holes with a printed ring", "%d on top, %d below" % tuple(rings), "6 and 6", rings == [6, 6])
    pads = [(n, v[0], v[1], v[2]) for n, v in layout.TEST.items()]
    pair = min(math.dist(a[2:], b[2:]) for i, a in enumerate(pads) for b in pads[i + 1:])
    r.row("Test pads, closest two", "%.1f mm" % pair, "1.27 mm", pair >= 1.27)
    edge = min((min(x, y, WIDTH - x, HEIGHT - y), n) for n, _, x, y in pads)
    r.row("Test pads, closest to the board edge", "%.1f mm, %s" % edge)
    reach = max((min(math.dist((x, y), g[2:]) for g in pads if g[1] == "GND"), n) for n, net, x, y in pads if net in SUPPLIES - {"GND"})
    r.row("Supply test pad to a ground test pad, farthest", "%.1f mm, %s" % reach, "10 mm", reach[0] <= 10.05)
    r.note("Supplies with a test pad: " + ", ".join(sorted({net for _, net, _, _ in pads if net in SUPPLIES - {"GND"}})))
    r.note("Supplies without one: " + ", ".join(sorted((SUPPLIES | {"MICBIAS"}) - {net for _, net, _, _ in pads})))
    return r


def decoupling(folder, routes, copper):
    r = Report("Decoupling")
    holes = [Point(p) for p in ground_holes(routes)]
    caps = [c for c in layout.PLACE if c[0] == "C" and spec.PARTS[c]["fit"]]
    rows = []
    for u in (u for u in layout.PLACE if u[0] in "UX"):
        for pad in layout.pads(u):
            net = cc.net_of(u, pad[0])
            if net not in SUPPLIES - {"GND"} or (u, pad[0]) in NOT_SUPPLY_PINS:
                continue
            near = sorted((shape_of(pad).distance(shape_of(q)), c, spec.PARTS[c]["value"]) for c in caps for q in layout.pads(c) if cc.net_of(c, q[0]) == net)
            rows.append((near[0][0], u, pad[0], net, near[0][1], near[0][2]))
    r.row("Supply pins checked", len(rows))
    r.row("Pin to its nearest capacitor, farthest", "%.2f mm, %s pin %s to %s" % (max(rows)[0], max(rows)[1], max(rows)[2], max(rows)[4]), "about 2 mm", max(rows)[0] < 2.1)
    for d, u, pin, net, c, value in sorted(rows, reverse=True)[:6]:
        r.note("%-4s pin %-3s %-9s %.2f mm to %s, %s" % (u, pin, net, d, c, value))
    far = sorted(((min(shape_of(q).distance(h) for h in holes), c) for c in caps for q in layout.pads(c) if cc.net_of(c, q[0]) == "GND"), reverse=True)
    r.row("Capacitor ground pad to a ground hole, middle value", "%.2f mm" % far[len(far) // 2][0])
    r.note("Farthest: " + ", ".join("%s %.1f mm" % (c, d) for d, c in far[:8]))
    return r


def spacing(folder, routes, copper):
    r = Report("Pairs, clocks and quiet nets")
    items = lines_of(routes)
    length = defaultdict(float)
    for net, _, _, line in items:
        length[net] += line.length
    for name, (p, n) in cc.PAIRS.items():
        vias = sum(v[0] in (p, n) for v in routes["vias"])
        r.row("%s length" % name, "%.1f and %.1f mm, %d vias" % (length[p], length[n], vias), "differ under 1.27 mm", abs(length[p] - length[n]) <= 1.27)
        mine, near = [i for i in items if i[0] in (p, n)], {}
        for net, l, w, line in items:
            if net in (p, n, "GND"):
                continue
            for _, ml, mw, m in mine:
                gap = line.distance(m) - (w + mw) / 2
                if ml == l and gap < 0.45:
                    old = near.get(net, (9, 0))
                    near[net] = (min(old[0], gap), old[1] + line.intersection(m.buffer(mw / 2 + w / 2 + 0.45)).length)
        r.note("closer than 0.45 mm: " + (", ".join("%s %.2f mm for %.1f mm" % (k, *v) for k, v in sorted(near.items(), key=lambda v: v[1][0])) or "nothing"))

    def beside(first, second, reach, least):
        out = []
        for a in sorted(first):
            for b in sorted(second):
                if a == b or a[:4] == b[:4] and a[:3] in ("USB", "MDI", "AMP", "CAM"):
                    continue
                run, close = 0.0, 9.0
                for n1, l1, w1, g1 in items:
                    if n1 != a:
                        continue
                    for n2, l2, w2, g2 in items:
                        if n2 == b and l1 == l2 and g1.distance(g2) < reach:
                            run, close = run + g1.intersection(g2.buffer(reach)).length, min(close, g1.distance(g2) - (w1 + w2) / 2)
                if run > least:
                    out.append((run, close, a, b))
        return sorted(out, reverse=True)

    quiet = beside(QUIET, BUSY, 1.0, 1.5)
    worst = max([v for v in quiet if v[1] < 0.3] or [(0, 9, "", "")])
    r.row("Quiet net within 0.3 mm of a busy one, longest", "%.1f mm" % worst[0], "10 mm", worst[0] <= 10)
    for run, close, a, b in quiet:
        r.note("%s beside %s: %.1f mm, %.2f mm apart" % (a, b, run, close))
    r.note("Busy nets side by side over 4 mm: " + ", ".join("%s and %s %.1f mm, %.2f mm apart" % (a, b, run, close)
           for i, (run, close, a, b) in enumerate(beside(BUSY - {"CAM_SW"}, BUSY - {"CAM_SW"}, 0.6, 4)) if a < b))
    border = box(0, 0, WIDTH, HEIGHT).exterior
    edge = min((line.distance(border) - w / 2, net) for net, _, w, line in items if net in CLOCKS)
    r.row("Clock and data tracks to the board edge", "%.1f mm, %s" % edge, "3 mm", edge[0] >= 3)
    r.note("Lengths: " + ", ".join("%s %.1f mm" % (n, length[n]) for n in sorted(CLOCKS, key=lambda n: -length[n])))
    return r


# -- voltage drop and track heating -------------------------------------------

RHO = 1.72e-5 * 1.2                                    # ohm mm, copper at about 70 degrees C
THICK = {1: 0.035, 2: 0.0152, 3: 0.0152, 4: 0.035}     # finished copper of JLC04161H-3313, mm
DEPTH = {1: 0.0, 2: 0.134, 3: 1.449, 4: 1.584}         # middle of each layer
PLATING = 0.018
SPREAD, SINK = 0.39, 0.0003 / 0.0994                   # W/mm K along copper, W/mm2 K through 0.0994 mm of FR-4 at an assumed 0.3 W/m K
PATHS = {  # name: [(title, net, source pad, {load pad: amps}, cell size)]; everything at its maximum at once
    "drop: input": [("USB-C to fuse", "VBUS_IN", "F1.1", {"J1.A4B9": 1.65, "J1.B4A9": 1.65}, 0.05),
                    ("Fuse to shunt", "VBUS_F", "F1.2", {"R3.1": 3.3}, 0.05),
                    ("Camera switch to boost", "CAM_5V", "U2.1", {"L1.1": 1.3, "U3.5": 0.01}, 0.05),
                    ("Boost to its link", "+12V", "D2.1", {"R11.1": 0.46}, 0.05)],
    "drop: camera": [("5 V link to the camera", "CAM_V", "R12.2", {"J4.1": 0.65, "J4.2": 0.65}, 0.1),
                     ("12 V link to the camera", "CAM_V", "R11.2", {"J4.1": 0.23, "J4.2": 0.23}, 0.1)],
    "drop: 5 V": [("Shunt to every 5 V load", "+5V", "R3.2", {"J2.2": 0.6, "J2.4": 0.6, "U2.5": 1.31, "U7.6": 0.325, "U8.6": 0.325, "FB10.1": 0.085,
                   "U4.1": 0.015, "BZ1.1": 0.03, "R18.1": 0.01, "R19.1": 0.01}, 0.2)],
    "drop: ground": [("Every load back to USB-C", "GND", "J1.A1B12", {**{"J2.%d" % n: 0.15 for n in (6, 9, 14, 20, 25, 30, 34, 39)},
                      "J4.3": 0.65, "J4.4": 0.65, "U7.9": 0.325, "U8.9": 0.325, "U9.25": 0.085, "Q1.2": 0.05}, 0.2)],
    "drop: speakers": [("Amplifier to filter", "AMPL_OP", "U7.5", {"FB6.1": 0.5}, 0.05), ("Speaker, left +", "SPKL_P", "FB6.2", {"J5.6": 0.5}, 0.05),
                       ("Speaker, left -", "SPKL_N", "FB7.2", {"J5.7": 0.5}, 0.05), ("Speaker, right +", "SPKR_P", "FB8.2", {"J5.8": 0.5}, 0.05),
                       ("Speaker, right -", "SPKR_N", "FB9.2", {"J5.9": 0.5}, 0.05), ("Boost switch node", "CAM_SW", "U3.1", {"L1.2": 1.4}, 0.05)],
}


def solve(routes, copper, net, terminals, cell):
    """Node voltages for currents drawn from a net's copper. The first terminal is the 0 V reference."""
    import scipy.sparse as sp
    import scipy.sparse.linalg as sl
    xs, ys = np.arange(cell / 2, WIDTH, cell), np.arange(cell / 2, HEIGHT, cell)
    X, Y = np.meshgrid(xs, ys)
    grid, count, I, J, G = {}, 0, [], [], []

    def link(a, b, g):
        I.append(np.atleast_1d(a))
        J.append(np.atleast_1d(b))
        G.append(np.broadcast_to(np.asarray(g, float), np.shape(np.atleast_1d(b))))

    for l in cc.ALL:
        shape = unary_union(of_net(copper, l, net))
        if shape.is_empty:
            continue
        inside = contains_xy(shape, X.ravel(), Y.ravel()).reshape(X.shape)
        index = -np.ones(X.shape, int)
        index[inside] = np.arange(count, count + inside.sum())
        count += int(inside.sum())
        grid[l] = index
        for a, b in ((index[:, :-1], index[:, 1:]), (index[:-1], index[1:])):
            both = (a >= 0) & (b >= 0)
            link(a[both], b[both], THICK[l] / RHO)

    def cells(l, shape):
        if l not in grid:
            return np.array([], int)
        x0, y0, x1, y1 = shape.bounds
        i, j = slice(*np.searchsorted(xs, [x0, x1])), slice(*np.searchsorted(ys, [y0, y1]))
        sub = grid[l][j, i]
        return sub[contains_xy(shape, X[j, i].ravel(), Y[j, i].ravel()).reshape(sub.shape) & (sub >= 0)]

    holes = [(x, y, d, hole) for n, x, y, d, hole in routes["vias"] if n == net]
    if net == "GND":
        holes += [(layout.PLACE["U6"][0] + a, layout.PLACE["U6"][1] + b, 0.6, 0.3) for a, b in cc.U6_VIAS]
    holes += [(p[1], p[2], min(p[3], p[4]), p[7]) for r in layout.PLACE for p in layout.pads(r) if p[7] and cc.net_of(r, p[0]) == net]
    barrels = []
    for x, y, d, hole in holes:
        above = None
        for l in sorted(grid):
            spot = cells(l, Point(x, y).buffer(d / 2))
            if not len(spot):
                continue
            link(np.full(len(spot), count), spot, 1e5)
            if above:
                g = math.pi * (hole + PLATING) * PLATING / (RHO * (DEPTH[l] - DEPTH[above[1]]))
                link(above[0], count, g)
                if hole < 0.35:
                    barrels.append((above[0], count, g, x, y))
            above, count = (count, l), count + 1
    node = {}
    for name, layers, shape, _ in terminals:
        node[name] = count
        for l in layers:
            spot = cells(l, shape)
            link(np.full(len(spot), count), spot, 1e5)
        count += 1
    i, j, g = map(np.concatenate, (I, J, G))
    matrix = sp.coo_matrix((np.r_[g, g, -g, -g], (np.r_[i, j, i, j], np.r_[i, j, j, i])), shape=(count, count)).tocsr()
    amps = np.zeros(count)
    for name, _, _, a in terminals[1:]:
        amps[node[name]] = a
    start = node[terminals[0][0]]
    _, part = sp.csgraph.connected_components(matrix, directed=False)
    keep = np.setdiff1d(np.where(part == part[start])[0], [start])
    volts = np.zeros(count)
    volts[keep] = sl.spsolve(matrix[keep][:, keep].tocsc(), amps[keep], permc_spec="MMD_AT_PLUS_A")
    lost = [name for name, k in node.items() if part[k] != part[start]]
    warm = []
    for l, index in grid.items():                          # heat made in each cell, spread along the copper, sunk into the next layer
        first, size = index[index >= 0].min(), int((index >= 0).sum())
        made, I, J = np.zeros(size), [], []
        for a, b in ((index[:, :-1], index[:, 1:]), (index[:-1], index[1:])):
            both = (a >= 0) & (b >= 0)
            a, b = a[both] - first, b[both] - first
            half = (volts[a + first] - volts[b + first]) ** 2 * THICK[l] / RHO / 2
            made += np.bincount(a, half, size) + np.bincount(b, half, size)
            I.append(a)
            J.append(b)
        i, j = np.concatenate(I), np.concatenate(J)
        g = np.full(len(i), SPREAD * THICK[l])
        heat = sp.coo_matrix((np.r_[g, g, -g, -g], (np.r_[i, j, i, j], np.r_[i, j, j, i])), shape=(size, size)).tocsr() + sp.identity(size) * SINK * cell ** 2
        rise = sl.cg(heat, made)[0]
        spot = np.argwhere(index == first + int(rise.argmax()))[0]
        warm.append((float(rise.max()), l, xs[spot[1]], ys[spot[0]]))
    return {name: abs(volts[k]) for name, k in node.items()}, [(abs(volts[a] - volts[b]) * g, x, y) for a, b, g, x, y in barrels], lost, max(warm)


def neck(routes, copper, net, a, b):
    """Narrowest width on the widest route between two pads: the widest disc that can slide from one to the other.
    Only copper within 6 mm of the box around both pads counts."""
    area = box(*unary_union([a[1], b[1]]).bounds).buffer(6, join_style="mitre")
    own = {l: polygons(unary_union([s.intersection(area) for s in of_net(copper, l, net)])) for l in cc.ALL}
    vias = [Point(v[1], v[2]).buffer(v[3] / 2) for v in routes["vias"] if v[0] == net]

    def fits(w):
        pieces = [(l, p) for l in cc.ALL for s in own[l] for p in polygons(s.buffer(1e-4 - w / 2))]
        parent, tree = list(range(len(pieces) + len(vias) + 2)), STRtree([p for _, p in pieces])

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for n, (layers, shape) in enumerate([a, b] + [(cc.ALL, v) for v in vias], len(pieces)):
            for k in tree.query(shape.buffer(w / 2 + 1e-3), predicate="intersects"):
                if pieces[int(k)][0] in layers:
                    parent[find(int(k))] = find(n)
        return find(len(pieces)) == find(len(pieces) + 1)

    low, high = 0.05, 4.0
    while high - low > 0.01:
        low, high = ((low + high) / 2, high) if fits((low + high) / 2) else (low, (low + high) / 2)
    return low


def ipc_2152(amps, width, layer=1):
    """Temperature rise of a long track in still air with no plane near it, from a published fit of the standard's general chart
    (smps.us/pcb-calculator.html)."""
    area, low, high = width * THICK[layer] / 0.0254 ** 2, 0.01, 1000.0
    for _ in range(50):
        t = math.sqrt(low * high)
        low, high = (t, high) if (117.555 * t ** -0.913 + 1.15) * amps ** (0.84 * t ** -0.108 + 1.159) > area else (low, t)
    return low


def drops(name, folder, routes, copper):
    r = Report("Voltage drop and track heating: " + name.split(": ")[1])
    for title, net, source, loads, cell in PATHS[name]:
        def terminal(pin, amps):
            ref, num = pin.split(".")
            pad = next(p for p in layout.pads(ref) if p[0] == num)
            return pin, cc.ALL if pad[7] else (1,), shape_of(pad), amps
        ends = [terminal(source, 0)] + [terminal(k, a) for k, a in loads.items()]
        volts, barrels, lost, (rise, l, x, y) = solve(routes, copper, net, ends, cell)
        r.row("%s, %.2f A" % (title, sum(loads.values())), "%.1f mV, %.0f mW" % (1e3 * max(volts[k] for k in loads), 1e3 * sum(volts[k] * a for k, a in loads.items())),
              "every pad joined", not lost)
        if barrels and max(barrels)[0] > 0.05:
            r.row("  busiest via", "%.2f A at (%.1f, %.1f)" % max(barrels), "1 A", max(barrels)[0] <= 1)
        r.row("  warmest copper, above the plane next to it", "%.1f °C, L%d at (%.1f, %.1f)" % (rise, l, x, y), "10 °C", rise <= 10)
        big = max((e for e in ends[1:] if len(e[1]) == 1), key=lambda e: e[3], default=None)
        if big and net != "GND":
            w = neck(routes, copper, net, ends[0][1:3], big[1:3])
            r.row("  narrowest copper on the way to %s" % big[0], "%.2f mm for %.2f A" % (w, big[3]))
            t = ipc_2152(big[3], w)
            r.note("  By IPC-2152 a long track that wide, in open air with no plane, warms by %s °C." % ("%.0f" % t if t >= 1 else "under 1"))
    return r


SECTIONS = {f.__name__: f for f in (tracks, corners, planes, ground, pours, surface, decoupling, spacing)}


def run(job):
    name, folder, routes, copper = job
    return SECTIONS[name](folder, routes, copper) if name in SECTIONS else drops(name, folder, routes, copper)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    folder = sys.argv[1]
    names = list(SECTIONS) + list(PATHS)
    if "--only" in sys.argv:
        names = [n for n in names if n.split(":")[0] in sys.argv[sys.argv.index("--only") + 1].split(",")]
    routes, copper = load(folder)
    slow_first = sorted(names, key=lambda n: n not in ("drop: 5 V", "drop: ground", "corners", "tracks"))
    with ProcessPoolExecutor(min(len(names), max(2, (os.cpu_count() or 4) // 2))) as pool:
        done = dict(zip(slow_first, pool.map(run, [(n, folder, routes, copper) for n in slow_first])))
    broken = [b for n in names for b in done[n].broken]
    lines = ["Pack board layout review", "Measured on the exported factory files."] + [line for n in names for line in done[n].lines]
    lines += ["", "%d limits broken%s" % (len(broken), ": " + "; ".join(broken) if broken else "")]
    text = "\n".join(line.rstrip() for line in lines) + "\n"
    print(text)
    if "--out" in sys.argv:
        Path(sys.argv[sys.argv.index("--out") + 1]).write_text(text, encoding="utf-8", newline="\n")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
