"""Check the routed copper of the pack board without EasyEDA.

    python designs/pack-board/check_copper.py                 check routes.json
    python designs/pack-board/check_copper.py --png FILE      also draw the top and bottom copper
    python designs/pack-board/check_copper.py --lengths       also print the length of each fast pair

routes.json holds the finished copper: the routes drawn by hand in layout.py, what
the EasyEDA autorouter added, and the ground stitching vias. It also holds the middle
of each printed part number (x, y, rotation). Units are mm, y up.
Layers are 1 (top), 2 (ground plane), 3 (5 V plane) and 4 (bottom).

Checked here: copper clearance, distance to the board edge, keep-out areas, distance
between holes, vias in pads, and whether every net is joined. Poured areas are not
part of routes.json. EasyEDA's own design rule check covers those.

Needs shapely, and Pillow for the picture.
"""

import json
import math
import sys
from pathlib import Path

from shapely import affinity
from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import layout  # noqa: E402
import spec  # noqa: E402

CLEARANCE, EDGE, HOLE_GAP = 0.15, 0.5, 0.5
SLACK = 1e-3                                   # EasyEDA rounds to 0.0001 inch
PLANES = {"GND": 2, "+5V": 3}
PAIRS = {"USB": ("USB_DP", "USB_DN"), "MDI0": ("MDI0_P", "MDI0_N"), "MDI1": ("MDI1_P", "MDI1_N"),
         "CAM_TX": ("CAM_TXP", "CAM_TXN"), "CAM_RX": ("CAM_RXP", "CAM_RXN")}
ALL = (1, 2, 3, 4)
THERMAL_PADS = {("U6", "33"), ("U7", "9"), ("U8", "9"), ("U9", "25")}      # vias belong in these
U6_VIAS = [(-1.2, 0), (0, -1.2), (0, 0), (0, 1.2), (1.2, 0)]                            # part of its footprint, 0.6 mm


def pad_shape(x, y, w, h, angle, kind):
    if kind in "EO" and abs(w - h) < 1e-6:
        return Point(x, y).buffer(w / 2)
    if kind in "EO":
        short, half = min(w, h), abs(w - h) / 2
        ends = [(-half, 0), (half, 0)] if w > h else [(0, -half), (0, half)]
        shape = LineString(ends).buffer(short / 2)
    else:
        shape = box(-w / 2, -h / 2, w / 2, h / 2)
    return affinity.translate(affinity.rotate(shape, angle, origin=(0, 0)), x, y)


def net_of(ref, pin):
    net = spec.PARTS[ref]["pins"].get(pin, spec.NC)
    return None if net == spec.NC else net


def load(routes):
    """Every piece of copper as (kind, net, layers, shape, label)."""
    items = []
    for ref in layout.PLACE:
        for num, x, y, w, h, angle, kind, drill in layout.pads(ref):
            items.append(("pad", net_of(ref, num), ALL if drill else (1,),
                          pad_shape(x, y, w, h, angle, kind), "%s.%s" % (ref, num)))
    for name, (net, x, y, _) in layout.TEST.items():
        items.append(("pad", net, (1,), Point(x, y).buffer(layout.TEST_PAD / 2), name))
    for i, (x, y) in enumerate(layout.FIDUCIALS, 1):
        items.append(("pad", None, (1,), Point(x, y).buffer(1.0), "FID%d" % i))       # with its bare ring
    for dx, dy in U6_VIAS:
        items.append(("via", "GND", ALL, Point(layout.PLACE["U6"][0] + dx, layout.PLACE["U6"][1] + dy).buffer(0.3), "U6 footprint via"))
    for net, layer, width, points in routes["tracks"]:
        items.append(("track", net, (layer,), LineString(points).buffer(width / 2),
                      "%s on L%d at (%.2f, %.2f)" % (net, layer, *points[0])))
    for net, x, y, size, _ in routes["vias"]:
        items.append(("via", net, ALL, Point(x, y).buffer(size / 2), "%s via at (%.2f, %.2f)" % (net, x, y)))
    return items


def check(routes):
    items, bad = load(routes), []
    tree, parent = STRtree([i[3] for i in items]), list(range(len(items)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    keep = [(box(*layout.ANTENNA), "the antenna area")]
    keep += [(Point(x, y).buffer(layout.HOLE_KEEPOUT), "the screw head at (%.1f, %.1f)" % (x, y)) for x, y in layout.HOLES]
    for i, (kind, net, layers, shape, label) in enumerate(items):
        for j in tree.query(shape.buffer(CLEARANCE)):
            if j <= i or not set(layers) & set(items[j][2]):
                continue
            other_kind, other, _, other_shape, other_label = items[j]
            if net is not None and net == other:
                if shape.intersects(other_shape):
                    parent[find(i)] = find(j)
                if {kind, other_kind} == {"via", "pad"} and shape.intersects(other_shape):
                    ref, _, pin = (label if kind == "pad" else other_label).partition(".")
                    if len(items[i if kind == "pad" else j][2]) == 1 and (ref, pin) not in THERMAL_PADS:
                        bad.append("%s and %s: via in a pad" % (label, other_label))
            elif not (kind == other_kind == "pad"):
                gap = shape.distance(other_shape)
                if gap < CLEARANCE - SLACK:
                    bad.append("%s and %s are %.3f mm apart" % (label, other_label, gap))
        if kind == "pad":
            continue
        x0, y0, x1, y1 = shape.bounds
        if min(x0, y0, layout.BOARD[0] - x1, layout.BOARD[1] - y1) < EDGE - SLACK:
            bad.append("%s is too close to the board edge" % label)
        bad += ["%s is inside %s" % (label, name) for area, name in keep if shape.intersects(area)]

    vias = [(x, y, hole, "%s via at (%.2f, %.2f)" % (net, x, y)) for net, x, y, _, hole in routes["vias"]]
    drills = vias + [(p[1], p[2], p[7], "%s.%s" % (ref, p[0])) for ref in layout.PLACE for p in layout.pads(ref) if p[7]]
    for i, (x, y, hole, label) in enumerate(vias):
        for x2, y2, hole2, label2 in drills[i + 1:]:
            gap = math.dist((x, y), (x2, y2)) - (hole + hole2) / 2
            if gap < HOLE_GAP - SLACK:
                bad.append("%s and %s: holes %.2f mm apart" % (label, label2, gap))

    groups = {}
    for i, (kind, net, layers, _, label) in enumerate(items):
        if net:
            groups.setdefault(net, {}).setdefault(find(i), []).append((kind, layers, label))
    joined = 0
    for net, parts in groups.items():
        with_pads = [g for g in parts.values() if any(kind == "pad" for kind, _, _ in g)]
        if net not in PLANES:
            joined += len(with_pads) == 1
            if len(with_pads) != 1:
                bad.append("%s is in %d pieces: %s" % (net, len(with_pads), [[p[2] for p in g if p[0] == "pad"][:4] for g in with_pads]))
            continue
        for group in with_pads:                # a plane net is joined by anything that goes through the board
            if not any(len(layers) == 4 for _, layers, _ in group):
                bad.append("%s does not reach its plane: %s" % (net, [p[2] for p in group if p[0] == "pad"]))
    return items, bad, joined, len(groups) - len(PLANES)


def lengths(routes):
    for name, pair in PAIRS.items():
        length = [sum(math.dist(a, b) for net, _, _, pts in routes["tracks"] if net == n for a, b in zip(pts, pts[1:])) for n in pair]
        print("  %-7s %5.1f and %5.1f mm, difference %.1f mm, vias %d" % (
            name, *length, abs(length[0] - length[1]), sum(v[0] in pair for v in routes["vias"])))


def draw(items, target, scale=27):
    from PIL import Image, ImageDraw
    width, height = layout.BOARD
    image = Image.new("RGB", (int((width + 2) * scale), int((height + 2) * scale)), (22, 24, 28))
    pen = ImageDraw.Draw(image, "RGBA")

    def fill(shape, colour):
        pen.polygon([((x + 1) * scale, (height + 1 - y) * scale) for x, y in shape.exterior.coords], fill=colour)

    fill(box(0, 0, width, height), (32, 36, 42))
    for x, y in layout.HOLES:
        fill(Point(x, y).buffer(1.35), (0, 0, 0))
    for want, colour in ((4, (70, 110, 230, 200)), (1, (215, 60, 60, 200))):
        for kind, _, layers, shape, _ in items:
            if kind == "track" and want in layers:
                fill(shape, colour)
    for kind, net, _, shape, _ in items:
        if kind == "pad":
            fill(shape, (200, 150, 70, 235) if net else (95, 95, 95, 235))
    for kind, _, _, shape, _ in items:
        if kind == "via":
            fill(shape, (170, 200, 170, 240))
            fill(shape.centroid.buffer(0.15), (20, 20, 20))
    image.save(target)


def main():
    routes = json.loads((HERE / "routes.json").read_text(encoding="utf-8"))
    items, bad, joined, total = check(routes)
    print("tracks %d, vias %d, nets joined %d of %d plus %d plane nets, problems %d" % (
        len(routes["tracks"]), len(routes["vias"]), joined, total, len(PLANES), len(bad)))
    for line in bad:
        print("  " + line)
    if "--lengths" in sys.argv:
        lengths(routes)
    if "--png" in sys.argv:
        draw(items, sys.argv[sys.argv.index("--png") + 1])
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
