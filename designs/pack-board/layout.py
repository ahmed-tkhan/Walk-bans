"""Pack board layout: where each part sits, and the checks that go with it.

    python designs/pack-board/layout.py                 check the placement
    python designs/pack-board/layout.py --png FILE      also draw it
    python designs/pack-board/layout.py --parts FILE    draw the assembly drawing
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
NO_TRACKS = [("Under T1", 1, (22.0, 39.8, 33.2, 45.4)), ("Under Y1", 4, (39.4, 18.2, 44.6, 22.9)), ("Under L1", 4, (4.9, 7.5, 12.7, 14.0))]
EDGE_PARTS = {"J1", "J4", "J5", "J6"}       # connectors that sit on or over the edge

PLACE = {
    # connectors: cables along the top edge, the Pi's USB jumper at the bottom
    "J1": (12.5, 51.93, 180), "J4": (28.0, 53.05, 180), "J5": (46.7, 53.05, 180), "J6": (41.4, 2.80, 0),
    "J2": (32.5, 26.5, 0), "J3": (17.4, 31.4, 0),

    # power in: J1 -> F1 -> D1 -> R3 -> +5V
    "F1": (12.5, 44.3, 270), "D1": (5.2, 44.9, 90), "R3": (12.5, 38.6, 270), "R1": (13.45, 48.0, 180), "R2": (11.2, 48.0, 0),
    "R4": (15.0, 39.7, 0), "R5": (15.0, 37.5, 0), "C1": (16.72, 38.6, 270), "U1": (19.6, 38.6, 180), "C2": (18.4, 35.9, 180),
    "C3": (4.4, 36.4, 270), "C4": (9.0, 33.1, 90), "C11": (12.35, 30.6, 270), "C12": (10.75, 30.5, 270), "C13": (4.5, 22.4, 180),
    "R14": (15.5, 34.6, 0), "R15": (18.4, 34.6, 180), "R6": (9.0, 3.2, 0), "LED1": (9.0, 1.7, 180),

    # camera supply: switch, boost, and the 12 V / 5 V link
    "U3": (10.0, 16.0, 90), "L1": (8.8, 10.7, 0), "D2": (16.35, 12.6, 180), "C9": (14.6, 14.9, 180),
    "C7": (15.2, 16.8, 180), "C8": (15.2, 19.3, 180), "R9": (11.3, 19.6, 180), "R10": (10.4, 18.3, 180),
    "C6": (7.2, 16.2, 90), "U2": (3.4, 15.9, 90), "C5": (2.2, 11.8, 270), "R8": (4.2, 18.4, 180), "R7": (2.0, 19.6, 0),
    "R12": (7.6, 21.9, 0), "R11": (13.6, 22.0, 180), "D3": (36.5, 50.6, 90), "C10": (36.85, 47.6, 0),
    "R13": (13.4, 3.2, 0), "LED2": (13.4, 1.7, 180),

    # USB Ethernet
    "U9": (42.0, 14.5, 270), "Y1": (42.0, 20.6, 180), "C66": (38.5, 19.8, 180), "C65": (45.7, 21.4, 0),
    "R42": (37.8, 17.4, 180), "C59": (40.2, 17.9, 180), "C55": (37.9, 16.0, 180),
    "C61": (42.5, 10.4, 270), "C56": (43.7, 10.4, 270), "C54": (44.85, 10.4, 270), "C63": (45.95, 11.95, 0),
    "C62": (43.6, 8.1, 270), "C57": (45.1, 7.4, 270), "C53": (47.0, 7.9, 90), "C64": (46.5, 10.15, 0), "FB10": (47.55, 5.4, 180),
    "C58": (46.2, 13.11, 0), "R45": (46.2, 14.27, 180), "C60": (46.69, 15.42, 0), "R43": (46.2, 16.57, 180),
    "R46": (44.6, 17.95, 180), "R44": (46.7, 17.95, 180), "R47": (46.7, 19.2, 0),
    "LED6": (49.4, 14.2, 90), "LED7": (49.4, 18.0, 90), "R48": (48.4, 21.1, 0), "R49": (48.4, 22.4, 0),
    "D5": (41.0, 7.6, 0),
    "T1": (28.0, 43.0, 0), "D6": (24.83, 33.0, 0), "D7": (31.17, 33.0, 0), "C68": (24.83, 36.87, 270), "C67": (31.17, 36.87, 270),
    "C69": (19.8, 44.5, 270), "R50": (19.8, 48.6, 180), "R51": (19.8, 49.9, 180),

    # speaker amplifiers: U8 right, U7 left
    "U8": (37.3, 37.0, 0), "R38": (36.6, 31.65, 0), "R39": (38.8, 33.15, 180), "R40": (39.75, 37.0, 270), "R37": (38.7, 31.65, 180),
    "C45": (40.8, 33.15, 180), "C44": (40.7, 31.65, 180), "C46": (36.3, 33.15, 180), "C47": (37.4, 40.7, 180), "C48": (40.5, 39.7, 270),
    "U7": (43.7, 37.0, 0), "R34": (43.0, 31.65, 0), "R35": (45.2, 33.15, 180), "R36": (46.15, 37.0, 270), "R33": (45.1, 31.65, 180),
    "C40": (47.2, 33.15, 180), "C39": (47.1, 31.65, 180), "C41": (42.72, 33.15, 180), "C42": (43.8, 40.7, 180), "C43": (40.5, 42.9, 90),
    "FB9": (36.3, 43.1, 90), "FB8": (38.3, 43.1, 90), "FB7": (42.7, 43.1, 90), "FB6": (44.7, 43.1, 90),
    "C52": (36.72, 45.3, 0), "C51": (38.72, 45.3, 0), "C50": (42.28, 45.3, 180), "C49": (44.28, 45.3, 180),
    "D8": (41.0, 47.9, 0), "D9": (45.4, 47.9, 0), "R41": (42.7, 30.5, 0),

    # microphones, right then left
    "D10": (49.3, 47.9, 0), "D11": (53.2, 47.9, 0),
    "FB5": (48.35, 44.4, 270), "FB4": (50.25, 44.4, 270), "FB3": (52.25, 44.4, 270), "FB2": (54.15, 44.4, 270),
    "C38": (48.77, 42.15, 0), "C37": (50.7, 42.15, 0), "C36": (52.65, 42.15, 0), "C35": (54.57, 42.15, 0),
    "R32": (48.8, 40.85, 0), "R31": (50.86, 40.85, 180), "R30": (52.92, 40.85, 0), "R29": (54.98, 40.85, 180),
    "C34": (50.8, 38.75, 270), "C33": (52.07, 38.75, 270), "C32": (53.34, 38.75, 270), "C31": (54.61, 38.75, 270),

    # codec, its clock and supplies
    "U6": (52.2, 34.6, 180), "C23": (48.8, 35.85, 90), "C24": (48.8, 33.2, 90), "C25": (47.6, 38.9, 180),
    "C21": (49.7, 31.15, 180), "C22": (49.7, 29.9, 180), "C26": (54.9, 31.2, 0), "C27": (54.9, 29.95, 0), "C30": (53.3, 30.3, 270),
    "C19": (56.6, 36.5, 0), "C20": (56.6, 37.75, 0), "R24": (56.7, 32.85, 0), "R25": (56.7, 34.05, 0), "R26": (56.7, 35.25, 0),
    "R27": (56.9, 30.2, 180), "R28": (59.1, 29.9, 0), "R23": (57.0, 31.6, 180),
    "X1": (60.3, 32.4, 180), "C28": (63.5, 32.2, 90), "C29": (63.5, 34.2, 90), "FB1": (63.2, 36.7, 270),
    "U4": (60.6, 44.6, 0), "C15": (63.6, 43.2, 270), "C16": (57.6, 43.4, 180), "U5": (60.6, 39.9, 0), "C17": (63.75, 39.3, 270), "C18": (57.7, 39.3, 180),

    # beacon, button, status
    "BZ1": (56.5, 17.3, 0), "D4": (56.5, 10.8, 180), "Q1": (51.0, 10.0, 0), "R16": (53.9, 8.9, 180), "R17": (53.9, 7.6, 0),
    "LED3": (62.6, 9.0, 270), "LED4": (60.5, 9.0, 270), "R18": (62.6, 11.4, 0), "R19": (60.2, 11.4, 0),
    "SW1": (53.0, 3.4, 0), "R21": (57.2, 2.0, 90), "R20": (57.2, 4.2, 90), "C14": (57.4, 6.9, 0),
    "LED5": (47.6, 1.6, 180), "R22": (47.6, 3.1, 0),
}

# Copper that exists only on the board. Test points are bare 1.0 mm pads on the top side: name -> (net, x, y, printed
# label). TP10 and TP16 have no room for a label.
TEST = {
    "TP1": ("VBUS_F", 9.5, 41.2, "VIN"), "TP2": ("+5V", 9.5, 38.5, "5V"), "TP3": ("GND", 16.6, 42.6, "GND"),
    "TP4": ("+3V3", 21.2, 34.9, "3V3"), "TP5": ("CAM_5V", 7.2, 19.4, "C5V"), "TP6": ("+12V", 19.2, 18.6, "12V"),
    "TP7": ("GND", 20.7, 12.6, "GND"), "TP8": ("CAM_V", 20.9, 21.9, "CAMV"), "TP9": ("ETH_3V3", 35.4, 17.6, "E3V3"),
    "TP10": ("ETH_1V0", 43.45, 6.1, ""), "TP11": ("GND", 35.4, 11.0, "GND"), "TP12": ("+3V3A", 57.4, 45.3, "3V3A"),
    "TP13": ("+1V8", 59.2, 37.5, "1V8"), "TP14": ("GND", 63.3, 46.6, "GND"), "TP15": ("GND", 5.0, 21.0, "GND"),
    "TP16": ("VBUS_IN", 9.65, 46.0, ""), "TP17": ("ETH_5V", 34.8, 16.2, "E5V"),
}
TEST_PAD = 1.0

# Printed text that is not a part number: text, middle x, middle y, size in mil, line width in mil, rotation.
# Size 59 gives capitals 1.0 mm tall, the smallest height JLCPCB publishes.
LABELS = [
    ("5V IN>", 4.65, 49.2, 59, 6, 0), ("CAM", 36.3, 54.6, 59, 6, 0), ("<AUDIO", 57.4, 55.5, 59, 6, 0), ("TO PI USB>", 32.2, 1.6, 59, 6, 0),
    ("G", 14.86, 33.4, 59, 6, 0), ("TX", 17.4, 33.4, 59, 6, 0), ("RX", 20.4, 33.4, 59, 6, 0), ("UART", 22.15, 31.2, 59, 6, 90),
    ("1", 6.2, 24.3, 59, 6, 0), ("2", 6.0, 28.7, 59, 6, 0), ("39", 59.3, 23.7, 59, 6, 0),
    ("VIN", 8.7, 42.4, 59, 6, 0), ("5V", 9.5, 37.3, 59, 6, 0), ("GND", 16.6, 43.85, 59, 6, 0), ("3V3", 22.83, 36.0, 59, 6, 0),
    ("C5V", 5.1, 19.75, 59, 6, 0), ("12V", 21.1, 18.6, 59, 6, 0), ("GND", 21.0, 11.35, 59, 6, 0), ("CAMV", 20.9, 23.15, 59, 6, 0),
    ("E3V3", 32.9, 17.6, 59, 6, 0), ("E5V", 32.5, 16.2, 59, 6, 0), ("GND", 33.3, 11.0, 59, 6, 0), ("3V3A", 55.85, 44.9, 59, 6, 90), ("1V8", 61.05, 37.5, 59, 6, 0),
    ("GND", 61.1, 46.9, 59, 6, 0), ("GND", 3.0, 21.0, 59, 6, 0), ("5V", 9.0, 4.5, 59, 6, 0), ("CAM", 13.4, 4.5, 59, 6, 0), ("ETH", 48.55, 11.65, 59, 6, 0),
    ("BEACON", 61.5, 6.8, 59, 6, 0), ("BTN", 50.8, 7.2, 59, 6, 0),
    ("CAMERA SUPPLY", 29.7, 22.9, 59, 6, 0), ("FIT R12 FOR 5V", 29.7, 21.5, 59, 6, 0), ("OR R11 FOR 12V", 29.7, 20.1, 59, 6, 0),
    ("WALK-BANS", 28.3, 13.1, 85, 9, 0), ("PACK BOARD REV A", 28.0, 9.3, 59, 6, 0), ("2026-12-22", 28.0, 7.6, 59, 6, 0),
    ("PI ANTENNA BELOW", 28.0, 5.2, 59, 6, 0), ("KEEP METAL AWAY", 28.0, 3.7, 59, 6, 0),
]
LABELS_BELOW = [                                # on the underside, readable from there
    ("THIS SIDE FACES THE PI", 32.5, 21.0, 70, 8, 0), ("J2 SOCKET SITS HERE", 32.5, 31.5, 70, 8, 0),
    ("SOLDER IT ON THE OTHER SIDE", 32.5, 33.6, 59, 6, 0), ("PIN 1", 6.6, 22.9, 59, 6, 0),
    ("JLCJLCJLCJLC", 32.5, 18.6, 59, 6, 0),     # JLCPCB prints its order number here when told to use the marked position
]
HOLE_RING = (2.5, 0.15)                         # radius and line of the ring printed round each screw hole, both sides: an M2.5 screw head
NUMBER_AT = {"R11": (17.0, 22.0, 0), "R12": (9.0, 20.2, 0)}      # these two choose the camera voltage: keep each number beside its part
FIDUCIALS = [(18.4, 6.4), (8.0, 45.0), (56.8, 48.0)]      # 1.0 mm copper in a bare 2.0 mm circle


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


# ---------------------------------------------------------------------------------------------------------
# Copper drawn by hand. The router fills in the rest and leaves this alone. Layers: 1 top, 2 ground plane,
# 3 +5V plane, 4 bottom.

def beside(points, d):
    """The same path shifted sideways: to the left of the direction of travel for a positive distance."""
    out = []
    for i, (x, y) in enumerate(points):
        dirs = []
        for (ax, ay), (bx, by) in ([(points[i - 1], (x, y))] if i else []) + ([((x, y), points[i + 1])] if i + 1 < len(points) else []):
            n = math.hypot(bx - ax, by - ay)
            dirs.append(((bx - ax) / n, (by - ay) / n))
        (ux, uy), (vx, vy) = dirs[0], dirs[-1]
        nx, ny = -(uy + vy), ux + vx
        k = d * 2 / (nx * nx + ny * ny)
        out.append((round(x + nx * k, 4), round(y + ny * k, 4)))
    return out


USB_W, USB_P = 0.15, 0.33                   # 90 ohm: width, and pitch (width + 0.18 gap)
ETH_W, ETH_P = 0.13, 0.33                   # 100 ohm: width, and pitch (width + 0.20 gap)
VIA = (0.6, 0.3)                            # pad, hole


def hand_tracks():
    p = pin
    out = []

    def t(net, width, *points, layer=1):
        out.append((net, layer, width, [tuple(round(v, 4) for v in q) for q in points]))

    # USB, chip to clamp to connector: 8 mm in all, spread around the clamp
    t("USB_DN", USB_W, p("U9", 7), (40.75, 11.2), (40.05, 10.5), p("D5", 6), p("D5", 1), (40.05, 5.75), (40.75, 5.05), p("J6", 2))
    t("USB_DP", USB_W, p("U9", 8), (41.25, 11.2), (41.95, 10.5), p("D5", 4), p("D5", 3), (41.95, 5.6), (41.4, 5.05), p("J6", 3))
    # Ethernet, chip to clamp to transformer: left out of the chip, up between two pin columns of J2
    h = ETH_P / 2
    for n, y, x, top, clamp, a, b in (("0", 15.0, 32.5, [(32.5, 28.65), (31.17, 29.98), (31.17, 30.2)], "D7", 6, 8), ("1", 14.0, 24.86, [(24.86, 30.2)], "D6", 1, 3)):
        mid = [(39.35, y), (x + 0.6, y), (x, y + 0.6)] + top
        pos, neg = beside(mid, -h), beside(mid, h)
        cn, cp, tn, tp = p(clamp, 1), p(clamp, 3), p("T1", a), p("T1", b)
        i = 2 if n == "0" else 4
        t("MDI%s_P" % n, ETH_W, p("U9", i), (39.435, y + 0.25), *pos, (cp[0], pos[-1][1] + cp[0] - pos[-1][0]), p(clamp, 4), (cp[0], 37.3), (tp[0], 37.3 + abs(tp[0] - cp[0])), tp)
        t("MDI%s_N" % n, ETH_W, p("U9", i + 1), (39.435, y - 0.25), *neg, (cn[0], neg[-1][1] + neg[-1][0] - cn[0]), p(clamp, 6), (cn[0], 37.3), (tn[0], 37.3 + abs(tn[0] - cn[0])), tn)
    # Ethernet, transformer to the camera connector
    t("CAM_TXP", ETH_W, p("T1", 9), (32.45, 48.35), (31.55, 49.25), (28.05, 49.25), (27.38, 49.92), p("J4", 5))
    t("CAM_TXN", ETH_W, p("T1", 11), (29.91, 48.35), (29.34, 48.92), (26.75, 48.92), (26.13, 49.54), p("J4", 6))
    t("CAM_RXP", ETH_W, p("T1", 14), (26.09, 48.5), (24.88, 49.71), p("J4", 7))
    t("CAM_RXN", ETH_W, p("T1", 16), (23.55, 49.9), (23.63, 49.98), p("J4", 8))
    # crystal
    t("ETH_X2", 0.15, p("U9", 22), (41.75, 18.6), (41.3, 19.05), (41.3, 19.8), p("C66", 1))
    t("ETH_X1", 0.15, p("U9", 21), (42.25, 18.6), (42.0, 18.85), (42.0, 21.2), (42.2, 21.4), p("Y1", 1), p("C65", 1))
    t("GND", 0.4, p("Y1", 2), (40.9, 22.55))
    t("GND", 0.4, p("Y1", 4), (44.4, 19.8))
    # Ethernet chip supplies, pin to small capacitor to large one
    t("ETH_1V0", 0.2, p("U9", 9), (41.75, 11.9), (42.5, 11.15), p("C61", 1))
    t("ETH_1V0", 0.25, p("C61", 1), (42.8, 10.82), (43.05, 10.57), (43.05, 8.77), (43.3, 8.52), p("C62", 1))
    t("GND", 0.3, p("C56", 2), (43.66, 9.27))
    t("ETH_1V0", 0.25, p("C62", 1), (43.2, 8.52), (42.9, 8.22), (42.9, 6.65), (43.45, 6.1))
    t("ETH_3V3", 0.2, p("U9", 10), (42.25, 11.95), (43.38, 10.82), p("C56", 1))
    t("ETH_3V3", 0.25, p("C56", 1), (44.08, 10.82), (44.28, 10.62), (44.28, 8.64), p("C57", 1))
    t("ETH_5V", 0.2, p("U9", 11), (42.75, 11.95), (43.05, 11.65), (44.35, 11.65), (44.85, 11.15), p("C54", 1))
    t("ETH_5V", 0.2, p("C54", 1), (45.27, 10.82), (45.47, 10.62), (45.47, 9.7), (46.15, 9.02), (46.15, 7.5), (46.45, 7.2), p("C53", 1))
    t("ETH_5V", 0.5, p("FB10", 2), p("C53", 1))
    t("GND", 0.3, p("C54", 2), (44.9, 9.33))
    t("ETH_1V0U", 0.2, p("U9", 12), (43.5, 12.25), (45.23, 12.25), p("C63", 1))
    t("ETH_1V0U", 0.25, p("C63", 1), (45.53, 11.32), (46.08, 10.77), p("C64", 1))
    t("ETH_3V3", 0.2, p("U9", 13), (45.64, 13.25), p("C58", 1))
    t("ETH_1V0", 0.2, p("U9", 16), (44.75, 14.75), (45.42, 15.42), p("C60", 1))
    t("ETH_1V0", 0.4, (41.8, 11.6), (45.62, 15.42), layer=4)       # pin 9 to pin 16 below: the chip's real ground pad is wider than its footprint
    t("ETH_LED0", 0.15, p("U9", 15), (44.75, 14.25), (45.35, 14.85), (47.9, 14.85), (49.3, 13.45), p("LED6", 2))
    t("ETH_LED1", 0.15, p("U9", 17), (44.65, 15.25), (45.4, 16.0), (47.4, 16.0), (48.65, 17.25), p("LED7", 2))
    t("ETH_XTALDET", 0.15, p("U9", 18), (44.6, 15.74), (45.43, 16.57), p("R43", 2))
    t("ETH_1V0", 0.2, p("U9", 23), (41.25, 17.27), p("C59", 1))
    t("ETH_3V3", 0.2, p("U9", 1), (38.57, 15.75), p("C55", 1))
    t("ETH_RSET", 0.15, p("U9", 24), (40.75, 17.05), (40.55, 17.25), (38.6, 17.25), p("R42", 1))
    # pins that the copper above would otherwise box in
    t("GND", 0.3, p("D5", 2), (41.0, 7.6))
    t("ETH_5V", 0.3, p("D5", 5), (41.0, 9.75))
    for d, c in (("D6", "C68"), ("D7", "C67")):
        x = p(d, 2)[0]
        t("GND", 0.3, p(d, 2), (x, 33.0))
        t("ETH_5V", 0.3, p(d, 5), (x, 35.1))
        t("GND", 0.3, p(c, 2), (x, 35.9))
    t("SDA", 0.15, p("U6", 9), (53.95, 37.25), (55.3, 37.25))
    t("SCL", 0.15, p("U6", 8), (55.28, 36.35), (55.35, 36.42))
    t("+3V3", 0.2, p("U6", 7), (55.6, 35.85), (56.18, 36.43), p("C19", 1))
    # amplifier feedback around the left side of each chip, and the enable pins next to it
    t("AMPR_ON", 0.2, (p("U8", 8)[0], 38.7), (35.9, 38.7), (35.0, 37.8), (35.0, 32.0), (35.35, 31.65), p("R38", 1))
    t("AMPL_ON", 0.2, (p("U7", 8)[0], 38.7), (42.3, 38.7), (41.3, 37.7), (41.3, 34.0), (41.76, 33.54), (41.76, 32.05), (42.16, 31.65), p("R34", 1))
    for u, k, bn, bp, r_f, r_i, c in (("U8", "R", "FB9", "FB8", "R38", "R37", "C46"), ("U7", "L", "FB7", "FB6", "R34", "R33", "C41")):
        x8, x5, x3 = p(u, 8)[0], p(u, 5)[0], p(u, 3)[0]
        t("AMP%s_ON" % k, 0.4, p(u, 8), (x8 - 0.04, 41.9), p(bn, 1))                       # outputs straight up to their filters
        t("AMP%s_OP" % k, 0.4, p(u, 5), (x5, 39.4), (x5 + 0.17, 39.7), (x5 + 0.17, 41.9), p(bp, 1))
        t("AMP%s_INP" % k, 0.15, p(u, 3), (x3, 31.65))
        t("AMP%s_INP" % k, 0.15, p(r_f, 2), p(r_i, 2))
        t("GND", 0.3, p(c, 2), (p(c, 2)[0] + 0.05, 32.4))
    t("AMP_EN", 0.15, p("U8", 1), (35.6, 34.87))
    t("AMP_EN", 0.15, p("U7", 1), (42.05, 34.87))
    # microphone inputs, coupling capacitors to codec
    t("MIC1LP", 0.15, p("U6", 10), (53.45, 37.5), (53.65, 37.7), (54.05, 37.7), p("C31", 2))
    t("MIC1LM", 0.15, p("U6", 11), (52.95, 37.65), (53.34, 38.04), p("C32", 2))
    t("MIC1RP", 0.15, p("U6", 12), (52.45, 37.65), (52.07, 38.03), p("C33", 2))
    t("MIC1RM", 0.15, p("U6", 13), (51.95, 37.5), (51.75, 37.7), (51.36, 37.7), p("C34", 2))

    # power in
    t("VBUS_IN", 0.6, p("J1", "B4A9"), (10.1, 48.75), (9.75, 48.1))
    t("VBUS_IN", 1.0, (9.65, 47.9), (9.65, 46.15), (11.3, 46.15))
    t("VBUS_IN", 0.6, p("J1", "A4B9"), (14.9, 48.75), (14.95, 48.1))
    t("VBUS_IN", 1.0, (15.0, 47.9), (15.0, 46.15), (13.7, 46.15))
    t("CC1", 0.2, p("J1", "A5"), (13.75, 48.0))
    t("CC2", 0.2, p("J1", "B5"), (10.75, 48.0))
    t("GND", 0.3, p("R2", 2), p("R1", 2))
    t("GND", 0.3, (12.32, 48.0), (12.32, 47.33))
    t("GND", 0.8, (15.9, 49.65), (16.8, 49.65))                # connector ground pins, through its plated shell tabs
    t("GND", 0.8, (9.1, 49.65), (8.2, 49.65))
    t("GND", 1.2, p("D1", 2), (6.6, 47.1))
    t("GND", 0.6, (6.7, 46.3), (6.7, 47.9))
    t("+5V", 0.8, p("BZ1", 1), (61.0, 15.2))
    t("GND", 0.6, p("D3", 2), (36.5, 53.3))
    t("GND", 0.6, (36.05, 53.3), (36.95, 53.3))
    t("VBUS_F", 1.7, p("F1", 2), p("R3", 1))
    t("VBUS_F", 1.4, p("F1", 2), (12.25, 42.7), p("D1", 1))
    t("VBUS_F", 0.5, p("D1", 1), (9.5, 42.7), (9.5, 41.2))
    t("+5V", 1.7, p("R3", 2), (12.5, 36.05), (8.1, 36.05))
    t("+5V", 1.2, (8.1, 36.05), (5.55, 38.6), (4.4, 38.6))
    t("+5V", 0.5, (9.5, 38.5), (9.5, 36.05))
    # current sense, taken from the inner edges of the shunt
    t("VBUS_F", 0.2, (13.1, 39.7), p("R4", 1))
    t("+5V", 0.2, (13.1, 37.5), p("R5", 1))
    t("INA_P", 0.2, p("R4", 2), (17.63, 39.7), (17.75, 39.58), p("U1", 1))
    t("INA_P", 0.2, (16.72, 39.7), p("C1", 1))
    t("INA_N", 0.2, p("R5", 2), (16.04, 37.5), p("C1", 2), (17.0, 38.18), (17.5, 38.68), (17.5, 38.79), (17.63, 38.92), p("U1", 2))

    # camera supply: the switch and its capacitor share one +5V area with five vias
    t("+5V", 1.0, p("U2", 5), (2.25, 13.9))
    t("+5V", 0.8, p("C5", 1), (2.25, 13.9))
    t("+5V", 0.5, (0.85, 13.85), (1.4, 13.85))
    t("+5V", 0.5, (1.35, 12.5), p("C5", 1))
    t("CAM_5V", 0.6, p("U2", 1), (6.8, 14.95))
    t("CAM_5V", 2.0, (6.2, 12.6), (6.2, 14.2))
    t("GND", 0.5, p("U3", 2), (12.3, 16.0))
    t("CAM_5V", 1.5, (6.2, 12.3), (7.0, 13.7), (7.15, 14.9))
    t("CAM_5V", 0.5, (7.4, 15.45), (7.95, 16.0), p("U3", 5), p("U3", 4), (8.7, 18.5), (7.8, 19.4), (7.2, 19.4))
    t("CAM_5V", 0.8, (7.2, 19.4), (6.6, 20.0), p("R12", 1))
    t("CAM_SW", 0.8, p("U3", 1), (11.15, 14.0), (11.3, 12.8))
    t("CAM_SW", 1.6, (11.8, 12.3), p("D2", 2))
    t("CAM_FB", 0.2, p("U3", 3), (11.15, 18.06), p("R10", 1), (10.91, 19.48), p("R9", 2))
    t("+12V", 1.4, p("D2", 1), (18.55, 14.9), (16.8, 16.65), p("C7", 1), p("C8", 1))
    t("+12V", 0.5, p("C9", 1), (18.4, 14.9))
    t("+12V", 1.2, p("C8", 1), (16.8, 21.2), (16.0, 22.0), p("R11", 1))
    t("+12V", 0.5, (16.8, 18.6), (19.2, 18.6))
    t("+12V", 0.2, p("R9", 1), (11.81, 20.3), (12.26, 20.75), (14.3, 20.75), (14.6, 21.05), (14.6, 21.6))
    t("CAM_V", 1.2, p("R12", 2), (12.6, 21.9))
    t("CAM_V", 0.5, (20.9, 21.9), (21.95, 21.9))
    t("GND", 0.5, (16.6, 42.6), (16.6, 41.5))
    t("+1V8", 0.4, (59.2, 37.5), (59.2, 38.9), p("U5", 5))
    t("CAM_V", 1.2, (9.8, 21.9), (33.4, 21.9), layer=4)
    t("CAM_V", 0.44, (33.4, 21.9), (35.04, 23.54), (35.04, 29.7), layer=4)                      # two necks between header pins
    t("CAM_V", 0.44, (33.4, 21.9), (35.94, 21.9), (37.58, 23.54), (37.58, 28.95), (36.6, 29.93), (35.15, 29.93), layer=4)
    t("CAM_V", 1.2, (34.3, 30.2), (35.1, 30.2), layer=4)
    t("CAM_V", 1.2, (34.6, 30.2), (34.0, 30.8), (34.0, 47.1), (35.9, 49.0), p("D3", 1))
    t("CAM_V", 0.3, (20.4, 21.9), (20.4, 8.9), (19.0, 7.5), (19.0, 4.4), (12.89, 4.4), layer=4)      # its indicator, clear of the boost
    t("CAM_V", 0.3, (12.89, 4.4), p("R13", 1))
    t("CAM_V", 0.7, p("J4", 1), (32.38, 50.0))
    t("CAM_V", 0.7, p("J4", 2), (31.13, 50.0))
    t("CAM_V", 0.8, (31.13, 50.0), (35.4, 50.0), (36.3, 49.1), p("D3", 1))
    t("CAM_V", 0.45, (36.45, 49.0), (36.45, 47.6))
    t("+3V3", 0.3, p("U1", 4), (17.7, 37.625), (17.5, 37.425), (17.5, 36.65))
    t("+3V3", 0.4, (63.2, 36.8), (63.2, 37.4))
    t("+5V", 0.4, (59.6, 11.4), (59.6, 9.95))
    t("+5V", 0.5, p("D4", 1), (59.6, 10.8))
    t("SPKL_N", 0.5, (42.7, 45.3), (42.7, 45.75), (43.7, 46.75), p("D9", 1))
    t("BTN_SW", 0.15, (50.0, 5.3), (55.6, 5.3), (55.6, 4.033), p("R21", 2))
    t("GND", 0.3, (42.65, 4.15), (42.65, 5.65))
    t("GND", 0.4, p("C57", 2), (44.4, 6.7), (44.4, 5.95))
    t("GND", 0.3, p("C62", 2), (43.95, 7.681), (44.15, 7.481), (44.15, 6.7), (44.4, 6.7))
    t("GND", 0.5, p("C60", 2), (48.05, 15.42))
    t("GND", 0.5, (20.7, 12.6), (20.7, 11.95), (21.35, 11.95))
    t("GND", 0.5, p("C10", 2), (38.35, 47.6))
    t("GND", 0.4, (5.0, 21.0), (4.1, 20.95))
    t("GND", 0.3, p("C17", 2), (64.0, 38.63), (64.0, 37.5))
    t("ETH_3V3", 0.4, (44.3, 10.9), (46.05, 10.9), layer=4)
    t("GND", 0.5, p("C52", 2), (37.14, 44.7), (37.3, 44.55))
    t("+3V3", 0.4, (62.85, 45.55), (62.2, 44.9), (62.2, 38.45), (64.0, 36.65), layer=4)       # leaves room for a ground via at U5
    return out


HAND_VIAS = [("GND", 12.32, 47.33), ("GND", 16.6, 41.5), ("CAM_V", 21.95, 21.9)] \
    + [("+5V", x, 35.45) for x in (7.6, 8.85, 10.1, 11.35, 12.6)] + [("+5V", x, 36.6) for x in (6.98, 8.23, 9.48, 10.73)] \
    + [("CAM_V", x, 21.9) for x in (9.8, 10.6, 11.4)] + [("CAM_V", 34.25, 29.93), ("CAM_V", 35.1, 29.93), ("CAM_V", 34.67, 30.7), ("CAM_V", 12.89, 4.4)] \
    + [("GND", 6.7, y) for y in (46.3, 47.1, 47.9)] + [("GND", x, 53.3) for x in (36.05, 36.95)] + [("+5V", 61.0, 15.1), ("GND", 44.9, 9.33)] + [("GND", 29.25, 50.05)] \
    + [("+5V", 0.85, 13.85), ("+5V", 1.35, 12.5), ("+5V", 2.05, 13.75), ("+5V", 3.15, 14.4), ("+5V", 3.15, 13.1), ("ETH_1V0", 41.8, 11.6), ("ETH_1V0", 45.62, 15.42)] \
    + [("GND", 12.3, y) for y in (15.7, 16.5)] + [("GND", 13.6, 18.05), ("GND", 12.55, 14.85)] \
    + [("GND", 41.0, 7.6), ("ETH_5V", 41.0, 9.75), ("SDA", 55.3, 37.25), ("SCL", 55.35, 36.42), ("AMP_EN", 35.55, 34.87), ("AMP_EN", 42.0, 34.87), ("GND", 35.93, 32.4), ("GND", 42.35, 32.4), ("GND", 43.66, 9.27), ("GND", 40.9, 22.55), ("GND", 44.4, 19.8)] \
    + [(n, x, y) for x in (24.83, 31.17) for n, y in (("GND", 33.0), ("ETH_5V", 35.1), ("GND", 35.9))] \
    + [("GND", x + dx, y + dy) for x, y, sx, sy in ((37.3, 37.0, .5, .4), (43.7, 37.0, .5, .4), (42.0, 14.5, .5, .5)) for dx in (-sx, sx) for dy in (-sy, sy)]

# Filled areas, poured in this order: name, net, layer, outline. The last four cover the whole board.
FULL = [(0.5, 0.5), (64.5, 0.5), (64.5, 56.0), (0.5, 56.0)]
AREAS = [
    ("USB-C input", "VBUS_IN", 1, [(8.95, 45.0), (15.6, 45.0), (15.6, 48.55), (15.25, 48.7), (15.25, 50.15), (14.55, 50.15), (14.55, 47.05), (10.1, 47.05), (10.1, 48.5), (10.45, 48.75), (10.45, 50.15), (9.8, 50.15), (9.8, 48.55), (8.95, 48.55)]),
    ("After the fuse", "VBUS_F", 1, [(4.0, 43.8), (14.4, 43.8), (14.4, 40.9), (13.6, 40.0), (11.4, 40.0), (10.9, 40.5), (8.7, 40.5), (7.9, 41.5), (4.0, 41.5)]),
    ("5 V entry", "+5V", 1, [(3.6, 41.0), (5.2, 41.0), (5.2, 39.3), (10.9, 39.3), (10.9, 37.2), (13.6, 37.2), (13.6, 34.95), (7.2, 34.95), (5.6, 36.6), (3.6, 36.6)]),
    ("Camera switch input", "+5V", 1, [(0.55, 12.05), (3.45, 12.05), (3.45, 15.3), (1.2, 15.3), (0.55, 14.65)]),
    ("Camera 5 V", "CAM_5V", 1, [(3.85, 15.3), (5.9, 15.3), (5.9, 16.1), (8.2, 16.1), (8.2, 17.4), (9.5, 17.4), (9.5, 15.6), (8.1, 15.6), (8.1, 13.4), (7.55, 13.4), (7.55, 8.1), (4.85, 8.1), (4.85, 13.6), (3.85, 14.3)]),
    ("12 V", "+12V", 1, [(17.4, 11.4), (19.7, 11.4), (19.7, 22.85), (13.9, 22.85), (13.9, 21.1), (15.9, 20.5), (15.9, 15.5), (14.6, 15.5), (14.6, 14.4), (17.4, 14.4)]),
    ("Camera supply", "CAM_V", 1, [(7.9, 21.05), (13.3, 21.05), (13.3, 22.8), (7.9, 22.8)]),
    ("Ground top", "GND", 1, FULL), ("Ground plane", "GND", 2, FULL), ("5 V plane", "+5V", 3, FULL), ("Ground bottom", "GND", 4, FULL),
]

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


def draw_parts(path, scale=56):
    """The assembly drawing: every part number at its part, for the ones that are not printed on the board."""
    import site
    sys.path.append(site.getusersitepackages())
    from PIL import Image, ImageDraw, ImageFont
    left, right, low, high = 1.5, 1.5, 5.6, 1.5
    size = (int((BOARD[0] + left + right) * scale), int((BOARD[1] + low + high) * scale))
    image = Image.new("RGB", size, (255, 255, 255))
    pen = ImageDraw.Draw(image)
    spot = lambda x, y: ((x + left) * scale, (BOARD[1] + high - y) * scale)
    font = lambda mm: ImageFont.truetype("arial.ttf", max(8, int(mm * scale)))

    def area(b, **style):
        pen.rectangle([*spot(b[0], b[3]), *spot(b[2], b[1])], **style)

    pen.rounded_rectangle([*spot(0, BOARD[1]), *spot(BOARD[0], 0)], radius=3 * scale, outline=(0, 0, 0), width=4)
    for x, y in HOLES:
        pen.ellipse([*spot(x - 1.35, y + 1.35), *spot(x + 1.35, y - 1.35)], outline=(0, 0, 0), width=3)
    for ref in PLACE:
        part, b = spec.PARTS[ref], box(ref)
        area(b, outline=(60, 60, 60) if part["fit"] else (200, 40, 40), width=3, fill=(247, 247, 243) if part["fit"] else (255, 232, 232))
        for i, p in enumerate(pads(ref)):
            area(pad_box(p), fill=(150, 165, 185) if p[0] == "1" and len(pads(ref)) > 2 and ref != "J1" else (222, 222, 222))
    for ref in PLACE:
        b = box(ref)
        w, h = b[2] - b[0], b[3] - b[1]
        mm = min(1.5, 0.92 * min(w, h), 1.55 * max(w, h) / len(ref))
        text = Image.new("RGBA", (int(len(ref) * mm * scale), int(1.3 * mm * scale)), (0, 0, 0, 0))
        ImageDraw.Draw(text).text((text.width / 2, text.height / 2), ref, fill=(0, 0, 0) if spec.PARTS[ref]["fit"] else (180, 0, 0), font=font(mm), anchor="mm")
        if h > 1.25 * w:
            text = text.rotate(90, expand=True)
        x, y = spot((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
        image.paste(text, (int(x - text.width / 2), int(y - text.height / 2)), text)
    for name, (net, x, y, _) in TEST.items():
        pen.ellipse([*spot(x - .5, y + .5), *spot(x + .5, y - .5)], fill=(255, 226, 150), outline=(0, 0, 0), width=2)
        pen.text(spot(x, y), name[2:], fill=(0, 0, 0), font=font(.62), anchor="mm")
    for x, y in FIDUCIALS:
        pen.ellipse([*spot(x - 1, y + 1), *spot(x + 1, y - 1)], outline=(120, 120, 120), width=2)
        pen.ellipse([*spot(x - .5, y + .5), *spot(x + .5, y - .5)], fill=(120, 120, 120))
    pen.text(spot(0, -2.6), "Walk-bans pack board, rev A, top side. Red: position left empty. Blue pad: pin 1. Yellow circle: test point TP1 to TP%d." % len(TEST), fill=(0, 0, 0), font=font(1.25), anchor="lm")
    pen.text(spot(0, -4.3), "J2: put the socket on the underside and solder it from this side. It is not machine-placed.", fill=(0, 0, 0), font=font(1.25), anchor="lm")
    image.quantize(24, dither=Image.Dither.NONE).save(path, optimize=True)


def ops():
    """Everything the editor needs, in millimetres."""
    return {"board": BOARD, "holes": HOLES, "rings": [[x, y, *HOLE_RING] for x, y in HOLES], "antenna": ANTENNA, "no_tracks": NO_TRACKS, "place": PLACE, "test": TEST, "test_pad": TEST_PAD, "fiducials": FIDUCIALS,
            "tracks": hand_tracks(), "vias": HAND_VIAS, "via": VIA, "areas": AREAS,
            "pads": {r: [[p[0], p[1], p[2], spec.PARTS[r]["pins"].get(p[0], "")] for p in pads(r)] for r in PLACE}}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    found = check()
    print("placed %d of %d, problems %d" % (len(PLACE), len(spec.PARTS), len(found)))
    for line in found:
        print("  ", line)
    if "--png" in sys.argv:
        draw(sys.argv[sys.argv.index("--png") + 1])
    if "--parts" in sys.argv:
        draw_parts(sys.argv[sys.argv.index("--parts") + 1])
    if "--ops" in sys.argv:
        Path(sys.argv[sys.argv.index("--ops") + 1]).write_text(json.dumps(ops()), encoding="utf-8")
    sys.exit(1 if found else 0)
