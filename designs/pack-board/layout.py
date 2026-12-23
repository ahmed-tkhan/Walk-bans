"""Pack board layout: where each part sits, and the checks that go with it.

    python designs/pack-board/layout.py                 check the placement
    python designs/pack-board/layout.py --png FILE      also draw it
    python designs/pack-board/layout.py --ops FILE      write it for the EasyEDA scripts

Millimetres, origin at the bottom left corner, seen from the top. Rotation is
counter-clockwise. The Raspberry Pi lies underneath, along the bottom edge.
"""

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import spec  # noqa: E402

FOOT = json.loads((HERE / "footprints.json").read_text(encoding="utf-8"))
BOARD = (65.0, 56.5)
HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 26.5), (61.5, 26.5), (3.5, 53.0), (61.5, 53.0)]   # M2.5, 2.7 mm, not plated
HOLE_KEEPOUT = 3.0                          # radius
ANTENNA = (20.0, 0.0, 36.0, 8.0)            # no copper on any layer: the Pi's antenna is below
EDGE_PARTS = {"J1", "J4", "J5", "J6"}       # connectors that sit on or over the edge

PLACE = {
    # connectors: cables along the top edge, the Pi's USB jumper at the bottom
    "J1": (12.5, 51.93, 180), "J4": (28.0, 53.05, 180), "J5": (46.7, 53.05, 180), "J6": (41.4, 2.80, 0),
    "J2": (32.5, 26.5, 0), "J3": (17.4, 31.4, 0),

    # power in: J1 -> F1 -> D1 -> R3 -> +5V
    "F1": (12.5, 44.6, 270), "D1": (5.2, 44.9, 90), "R3": (12.5, 38.6, 270), "R1": (16.8, 47.4, 0), "R2": (7.9, 47.4, 180),
    "R4": (15.0, 39.7, 0), "R5": (15.0, 37.5, 0), "C1": (16.72, 38.6, 270), "U1": (19.6, 38.6, 180), "C2": (18.4, 35.9, 180),
    "C3": (4.4, 36.4, 270), "C4": (9.0, 33.1, 90), "C11": (12.35, 30.6, 270), "C12": (10.75, 30.5, 270), "C13": (4.5, 22.4, 180),
    "R14": (15.0, 34.1, 0), "R15": (18.4, 34.1, 180), "R6": (9.0, 3.2, 0), "LED1": (9.0, 1.7, 180),

    # camera supply: switch, boost, and the 12 V / 5 V link
    "U3": (10.0, 16.0, 90), "L1": (8.8, 10.7, 0), "D2": (16.35, 12.6, 180), "C9": (14.6, 14.9, 180),
    "C7": (15.2, 16.8, 180), "C8": (15.2, 19.3, 180), "R9": (11.3, 19.6, 180), "R10": (10.4, 18.3, 180),
    "C6": (7.2, 16.2, 90), "U2": (3.4, 15.9, 90), "C5": (2.2, 11.8, 270), "R8": (4.2, 18.4, 180), "R7": (2.0, 19.6, 0),
    "R12": (7.6, 21.9, 0), "R11": (13.6, 22.0, 180), "D3": (36.5, 50.6, 90), "C10": (36.5, 47.6, 0),
    "R13": (13.4, 3.2, 0), "LED2": (13.4, 1.7, 180),

    # USB Ethernet
    "U9": (42.0, 14.5, 270), "Y1": (42.0, 20.6, 180), "C66": (38.5, 19.8, 180), "C65": (45.7, 21.4, 0),
    "R42": (37.8, 17.4, 180), "C59": (40.2, 17.9, 180), "C55": (37.9, 16.0, 180),
    "C61": (42.1, 10.4, 270), "C56": (43.3, 10.4, 270), "C54": (44.5, 10.4, 270), "C63": (45.66, 11.95, 0),
    "C62": (43.4, 8.2, 270), "C57": (45.0, 7.9, 270), "C53": (47.0, 7.9, 90), "C64": (46.2, 10.15, 0), "FB10": (47.3, 5.4, 180),
    "C58": (46.2, 13.11, 0), "R45": (46.2, 14.27, 180), "C60": (46.2, 15.42, 0), "R43": (46.2, 16.57, 180),
    "R46": (44.6, 17.95, 180), "R44": (46.7, 17.95, 180), "R47": (46.7, 19.2, 0),
    "LED6": (49.4, 14.2, 90), "LED7": (49.4, 18.0, 90), "R48": (48.4, 21.1, 0), "R49": (48.4, 22.4, 0),
    "D5": (41.0, 7.6, 0),
    "T1": (28.0, 43.0, 0), "D6": (24.83, 33.0, 0), "D7": (31.17, 33.0, 0), "C68": (24.83, 36.4, 270), "C67": (31.17, 36.4, 270),
    "C69": (19.8, 44.5, 270), "R50": (19.8, 48.6, 180), "R51": (19.8, 49.9, 180),

    # speaker amplifiers: U8 right, U7 left
    "U8": (37.3, 37.0, 0), "R38": (36.6, 31.9, 0), "R39": (38.8, 33.15, 180), "R40": (39.75, 37.0, 270), "R37": (38.7, 31.9, 180),
    "C45": (40.8, 33.15, 180), "C44": (40.7, 31.9, 180), "C46": (36.3, 33.15, 180), "C47": (37.3, 40.7, 180), "C48": (40.5, 39.7, 270),
    "U7": (43.7, 37.0, 0), "R34": (43.0, 31.9, 0), "R35": (45.2, 33.15, 180), "R36": (46.15, 37.0, 270), "R33": (45.1, 31.9, 180),
    "C40": (47.2, 33.15, 180), "C39": (47.1, 31.9, 180), "C41": (42.72, 33.15, 180), "C42": (43.7, 40.7, 180), "C43": (40.5, 42.9, 90),
    "FB9": (36.3, 43.1, 90), "FB8": (38.3, 43.1, 90), "FB7": (42.7, 43.1, 90), "FB6": (44.7, 43.1, 90),
    "C52": (36.72, 45.3, 0), "C51": (38.72, 45.3, 0), "C50": (42.28, 45.3, 180), "C49": (44.28, 45.3, 180),
    "D8": (41.0, 47.9, 0), "D9": (45.4, 47.9, 0), "R41": (42.7, 30.6, 0),

    # microphones, right then left
    "D10": (49.3, 47.9, 0), "D11": (53.2, 47.9, 0),
    "FB5": (48.35, 44.4, 270), "FB4": (50.25, 44.4, 270), "FB3": (52.25, 44.4, 270), "FB2": (54.15, 44.4, 270),
    "C38": (48.77, 42.0, 0), "C37": (50.7, 42.0, 0), "C36": (52.65, 42.0, 0), "C35": (54.57, 42.0, 0),
    "R32": (48.8, 40.7, 0), "R31": (50.86, 40.7, 180), "R30": (52.92, 40.7, 0), "R29": (54.98, 40.7, 180),
    "C34": (50.8, 38.5, 270), "C33": (52.07, 38.5, 270), "C32": (53.34, 38.5, 270), "C31": (54.61, 38.5, 270),

    # codec, its clock and supplies
    "U6": (52.2, 34.6, 180), "C23": (48.8, 35.85, 90), "C24": (48.8, 33.2, 90), "C25": (47.6, 38.9, 180),
    "C21": (49.7, 31.15, 180), "C22": (49.7, 29.9, 180), "C26": (54.9, 31.2, 0), "C27": (54.9, 29.95, 0), "C30": (53.3, 30.3, 270),
    "C19": (56.6, 36.5, 0), "C20": (56.6, 37.75, 0), "R24": (56.7, 32.85, 0), "R25": (56.7, 34.05, 0), "R26": (56.7, 35.25, 0),
    "R27": (56.9, 30.2, 180), "R28": (59.1, 29.9, 0), "R23": (57.0, 31.6, 180),
    "X1": (60.3, 32.4, 180), "C28": (63.5, 32.2, 90), "C29": (63.5, 34.2, 90), "FB1": (63.2, 36.7, 270),
    "U4": (60.6, 44.6, 0), "C15": (63.6, 43.2, 270), "C16": (57.6, 43.4, 180), "U5": (60.6, 39.9, 0), "C17": (63.6, 39.3, 270), "C18": (57.7, 39.3, 180),

    # beacon, button, status
    "BZ1": (56.5, 17.3, 0), "D4": (56.5, 10.8, 180), "Q1": (51.0, 10.0, 0), "R16": (53.9, 8.9, 180), "R17": (53.9, 7.6, 0),
    "LED3": (62.6, 9.0, 270), "LED4": (60.5, 9.0, 270), "R18": (62.6, 11.4, 0), "R19": (60.2, 11.4, 0),
    "SW1": (53.0, 3.4, 0), "R21": (57.2, 2.0, 90), "R20": (57.2, 4.2, 90), "C14": (57.4, 6.9, 0),
    "LED5": (47.6, 1.6, 180), "R22": (47.6, 3.1, 0),
}

# Copper that exists only on the board. Test points are bare 1.0 mm pads on the top side: name -> (net, x, y, label).
TEST = {
    "TP1": ("VBUS_F", 9.5, 41.2, "VBUS"), "TP2": ("+5V", 9.5, 38.5, "5V"), "TP3": ("GND", 9.5, 35.8, "GND"),
    "TP4": ("+3V3", 21.2, 34.9, "3V3"), "TP5": ("CAM_5V", 7.2, 19.4, "CAM5"), "TP6": ("+12V", 19.2, 18.6, "12V"),
    "TP7": ("GND", 19.2, 15.6, "GND"), "TP8": ("CAM_V", 17.4, 22.0, "CAMV"), "TP9": ("ETH_3V3", 35.4, 17.6, "E3V3"),
    "TP10": ("ETH_1V0", 43.45, 6.1, "E1V0"), "TP11": ("GND", 35.4, 11.0, "GND"), "TP12": ("+3V3A", 57.4, 45.3, "3V3A"),
    "TP13": ("+1V8", 57.6, 41.35, "1V8"), "TP14": ("GND", 63.3, 46.6, "GND"),
}
TEST_PAD = 1.0
FIDUCIALS = [(18.4, 6.4), (8.55, 45.0), (56.8, 48.0)]      # 1.0 mm copper, 2.0 mm mask opening


def rot(x, y, a):
    a = math.radians(a)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def pads(ref):
    """[(number, x, y, width, height, angle, shape, drill)] on the board."""
    x, y, a = PLACE[ref]
    out = []
    for p in FOOT[spec.PARTS[ref]["lcsc"]]["pads"]:
        px, py = rot(p[1], p[2], a)
        out.append((p[0], round(x + px, 4), round(y + py, 4), p[3], p[4], (p[5] + a) % 180, p[6], p[7] if len(p) > 7 else 0))
    return out


def pin(ref, number):
    """Centre of a pad. For a number that appears twice, the first one."""
    return next((p[1], p[2]) for p in pads(ref) if p[0] == str(number))


def box(ref):
    x, y, a = PLACE[ref]
    b = FOOT[spec.PARTS[ref]["lcsc"]]["box"]
    c = [rot(px, py, a) for px in (b[0], b[2]) for py in (b[1], b[3])]
    return (x + min(p[0] for p in c), y + min(p[1] for p in c), x + max(p[0] for p in c), y + max(p[1] for p in c))


def pad_box(p):
    w, h = (p[3], p[4]) if p[5] % 180 < 45 or p[5] % 180 > 135 else (p[4], p[3])
    return p[1] - w / 2, p[2] - h / 2, p[1] + w / 2, p[2] + h / 2


def gap(a, b):
    """Distance between two boxes, negative when they overlap."""
    dx, dy = max(a[0] - b[2], b[0] - a[2]), max(a[1] - b[3], b[1] - a[3])
    return math.hypot(max(dx, 0), max(dy, 0)) if max(dx, dy) > 0 else max(dx, dy)


# (capacitor, supply pin it serves, limit in mm between the two pads)
NEAR = [
    ("C2", "U1.4", 2.5), ("C5", "U2.5", 2.5), ("C6", "U3.5", 2.0),
    ("C19", "U6.7", 2.0), ("C23", "U6.18", 1.0), ("C24", "U6.24", 1.0), ("C21", "U6.25", 1.0), ("C26", "U6.32", 1.0),
    ("C42", "U7.6", 2.0), ("C47", "U8.6", 2.0), ("C41", "U7.2", 2.0), ("C46", "U8.2", 2.0),
    ("C55", "U9.1", 2.0), ("C61", "U9.9", 2.0), ("C56", "U9.10", 2.0), ("C54", "U9.11", 2.0), ("C63", "U9.12", 2.0),
    ("C58", "U9.13", 2.0), ("C60", "U9.16", 2.0), ("C59", "U9.23", 2.0),
    ("C15", "U4.1", 2.0), ("C16", "U4.5", 2.0), ("C17", "U5.1", 2.0), ("C18", "U5.5", 2.0), ("C28", "X1.4", 2.0),
    ("C67", "T1.7", 2.0), ("C68", "T1.2", 2.0), ("C65", "Y1.1", 3.0), ("C66", "Y1.3", 3.0),
]
SILK_GAP, PAD_GAP = 0.0, 0.30               # mm between two outlines, and between pads of two parts


def check():
    bad = []
    missing = sorted(set(spec.PARTS) - set(PLACE), key=spec.ref_key)
    if missing:
        bad.append("not placed (%d): %s" % (len(missing), " ".join(missing)))
    refs = list(PLACE)
    boxes = {r: box(r) for r in refs}
    for i, a in enumerate(refs):
        for b in refs[i + 1:]:
            if "J2" in (a, b):                      # the header body is on the other side, only its pads count
                other = b if a == "J2" else a
                g = min(gap(boxes[other], pad_box(p)) for p in pads("J2"))
            else:
                g = gap(boxes[a], boxes[b])
            if g < SILK_GAP - 0.005:
                bad.append("%s and %s overlap by %.2f mm" % (a, b, -g))
            elif g < PAD_GAP:
                g = min(gap(pad_box(p), pad_box(q)) for p in pads(a) for q in pads(b))
                if g < PAD_GAP:
                    bad.append("pads of %s and %s are %.2f mm apart" % (a, b, g))
        x0, y0, x1, y1 = boxes[a]
        if a not in EDGE_PARTS and min(x0, y0, BOARD[0] - x1, BOARD[1] - y1) < 0.5:
            bad.append("%s is %.2f mm from the edge" % (a, min(x0, y0, BOARD[0] - x1, BOARD[1] - y1)))
        for p in pads(a):
            q = pad_box(p)
            if min(q[0], q[1], BOARD[0] - q[2], BOARD[1] - q[3]) < 0.5:
                bad.append("pad %s.%s is %.2f mm from the edge" % (a, p[0], min(q[0], q[1], BOARD[0] - q[2], BOARD[1] - q[3])))
        for hx, hy in HOLES:
            g = gap(boxes[a], (hx, hy, hx, hy))
            if g < HOLE_KEEPOUT:
                bad.append("%s is %.2f mm from the hole at %s" % (a, g, (hx, hy)))
        if gap(boxes[a], ANTENNA) < 0:
            bad.append("%s is over the antenna" % a)
    spots = [(n, (x - .6, y - .6, x + .6, y + .6)) for n, (_, x, y, _) in TEST.items()]
    spots += [("fiducial %d" % (i + 1), (x - 1, y - 1, x + 1, y + 1)) for i, (x, y) in enumerate(FIDUCIALS)]
    for name, b in spots:
        for ref in refs:
            g = min(gap(b, pad_box(p)) for p in pads("J2")) if ref == "J2" else gap(b, boxes[ref])
            if g < 0.1:
                bad.append("%s is %.2f mm from %s" % (name, g, ref))
        if gap(b, ANTENNA) < 0.2 or min(gap(b, (x, y, x, y)) for x, y in HOLES) < HOLE_KEEPOUT:
            bad.append("%s is in a keep-out" % name)
    for cap, target, limit in NEAR:
        ref, number = target.split(".")
        if cap in PLACE and ref in PLACE:
            net = spec.PARTS[ref]["pins"][number]
            mine = [p for p in pads(cap) if spec.PARTS[cap]["pins"][p[0]] == net]
            g = min(gap(pad_box(a), pad_box(b)) for a in mine for b in pads(ref) if b[0] == number)
            if g > limit:
                bad.append("%s is %.1f mm from %s (limit %.1f)" % (cap, g, target, limit))
    return bad


def draw(path, scale=26, wires=True, tracks=()):
    import site
    sys.path.append(site.getusersitepackages())
    from PIL import Image, ImageDraw, ImageFont
    pad = 1.5
    W, H = int((BOARD[0] + 2 * pad) * scale), int((BOARD[1] + 2 * pad) * scale)
    im = Image.new("RGB", (W, H), (24, 26, 30))
    d = ImageDraw.Draw(im, "RGBA")
    X = lambda v: (v + pad) * scale
    Y = lambda v: H - (v + pad) * scale
    rect = lambda b, **k: d.rectangle([X(b[0]), Y(b[3]), X(b[2]), Y(b[1])], **k)
    small, big = (ImageFont.truetype("arial.ttf", s) for s in (11, 15))
    rect((0, 0) + BOARD, fill=(36, 60, 44), outline=(230, 220, 90), width=2)
    rect(ANTENNA, fill=(120, 40, 40, 110))
    for x, y in HOLES:
        rect((x - 3, y - 3, x + 3, y + 3), outline=(120, 120, 120))
        d.ellipse([X(x - 1.35), Y(y + 1.35), X(x + 1.35), Y(y - 1.35)], fill=(10, 10, 10))
    power = {"GND", "+5V", "+3V3", "+3V3A", "+1V8", "+12V", "CAM_V", "CAM_5V", "ETH_3V3", "ETH_5V", "ETH_1V0", "ETH_1V0U", "VBUS_F", "VBUS_IN"}
    tint = {"GND": (110, 110, 120), "+5V": (215, 70, 60), "+3V3": (240, 150, 50), "+3V3A": (240, 200, 60), "+1V8": (190, 230, 90),
            "+12V": (230, 60, 160), "CAM_V": (200, 90, 220), "CAM_5V": (230, 110, 110), "ETH_3V3": (250, 170, 90), "ETH_5V": (230, 100, 80),
            "ETH_1V0": (120, 210, 140), "ETH_1V0U": (90, 200, 200), "VBUS_F": (170, 40, 40), "VBUS_IN": (140, 30, 30)}
    ends = {}
    for ref in PLACE:
        fit = spec.PARTS[ref]["fit"]
        rect(box(ref), outline=(215, 215, 215) if fit else (120, 120, 200), width=1)
        for p in pads(ref):
            net = spec.PARTS[ref]["pins"].get(p[0], spec.NC)
            b = pad_box(p)
            rect(b, fill=tint.get(net, (90, 150, 235) if net != spec.NC else (60, 60, 60)))
            if net not in power and net != spec.NC:
                ends.setdefault(net, []).append((p[1], p[2]))
            if b[2] - b[0] > 0.9 or b[3] - b[1] > 0.9 or len(pads(ref)) < 5:
                d.text((X(p[1]), Y(p[2])), p[0][:3], fill=(255, 255, 255), font=small, anchor="mm")
        b = box(ref)
        d.text((X((b[0] + b[2]) / 2), Y((b[1] + b[3]) / 2)), ref, fill=(255, 255, 160), font=big if b[2] - b[0] > 2.5 else small, anchor="mm")
    for name, (net, x, y, label) in TEST.items():
        d.ellipse([X(x - .5), Y(y + .5), X(x + .5), Y(y - .5)], fill=tint.get(net, (90, 150, 235)))
        d.text((X(x), Y(y + .9)), label, fill=(255, 255, 255), font=small, anchor="mm")
    for x, y in FIDUCIALS:
        d.ellipse([X(x - 1), Y(y + 1), X(x + 1), Y(y - 1)], outline=(255, 255, 255))
        d.ellipse([X(x - .5), Y(y + .5), X(x + .5), Y(y - .5)], fill=(255, 255, 255))
    if wires:
        for net, pts in ends.items():               # shortest tree over the signal pads
            todo, tree = pts[1:], pts[:1]
            while todo:
                a, b = min(((a, b) for a in tree for b in todo), key=lambda q: math.dist(*q))
                d.line([X(a[0]), Y(a[1]), X(b[0]), Y(b[1])], fill=(120, 200, 255, 150), width=1)
                tree.append(b)
                todo.remove(b)
    im.save(path)


def ops():
    """Everything the editor needs, in millimetres."""
    return {"board": BOARD, "holes": HOLES, "antenna": ANTENNA, "place": PLACE, "test": TEST, "test_pad": TEST_PAD, "fiducials": FIDUCIALS,
            "pads": {r: [[p[0], p[1], p[2], spec.PARTS[r]["pins"].get(p[0], "")] for p in pads(r)] for r in PLACE}}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    found = check()
    print("placed %d of %d, problems %d" % (len(PLACE), len(spec.PARTS), len(found)))
    for line in found:
        print("  ", line)
    if "--png" in sys.argv:
        draw(sys.argv[sys.argv.index("--png") + 1])
    if "--ops" in sys.argv:
        Path(sys.argv[sys.argv.index("--ops") + 1]).write_text(json.dumps(ops()), encoding="utf-8")
    sys.exit(1 if found else 0)
