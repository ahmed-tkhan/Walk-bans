"""Draw the pack board schematic from spec.py.

Each page places its parts and draws the local wires. Every pin that is still
open afterwards gets a labelled stub, a no-connect mark, or a supply symbol.
Before anything reaches EasyEDA, the wires are traced and the result is compared
with spec.py, so a stray or missing connection stops the script.

    python designs/pack-board/schematic.py              check all pages
    python designs/pack-board/schematic.py --ops DIR    also write one operations file per page

Units are EasyEDA schematic units (0.01 inch), y up. The sheet is A4 landscape.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec  # noqa: E402

SYMBOLS = json.loads((Path(__file__).resolve().parent / "symbols.json").read_text(encoding="utf-8"))
SUPPLY = {"+5V", "+3V3", "+3V3A", "+1V8", "+12V", "CAM_V", "CAM_5V", "ETH_5V", "ETH_3V3", "ETH_1V0",
          "ETH_1V0U", "OSC_3V3", "MICBIAS"}
NAMES = {"C25076": "={Value}"}   # this library record prints no value
CHAR = 4.75                      # width of one label character
OUT = {"left": (-1, 0), "right": (1, 0), "top": (0, 1), "bottom": (0, -1)}


def turn(x, y, rot):
    for _ in range((rot // 90) % 4):
        x, y = -y, x
    return x, y


class Page:
    def __init__(self, name):
        self.name, self.parts, self.lines, self.flags, self.notes, self.moved = name, {}, [], [], [], []

    # -- placing -----------------------------------------------------------
    def put(self, ref, x, y, rot=0, mir=False):
        part, pins = spec.PARTS[ref], {}
        for number, _, px, py, side in SYMBOLS[part["lcsc"]]["pins"]:
            dx, dy = OUT[side]
            if mir:
                px, dx = -px, -dx
            px, py = turn(px, py, rot)
            dx, dy = turn(dx, dy, rot)
            pins[number] = (round(x + px), round(y + py), dx, dy)
        x0, y0, x1, y1 = SYMBOLS[part["lcsc"]]["body"]
        corners = [turn(-cx if mir else cx, cy, rot) for cx in (x0, x1) for cy in (y0, y1)]
        body = (x + min(c[0] for c in corners), y + min(c[1] for c in corners),
                x + max(c[0] for c in corners), y + max(c[1] for c in corners))
        if ref in self.parts:
            raise SystemExit("placed twice: " + ref)
        self.parts[ref] = {"x": x, "y": y, "rot": rot, "mir": mir, "pins": pins, "body": body}
        return self

    def _two(self, ref, x, y, first, want):
        """Two-pin part with pin `first` facing `want`, pins centred on x, y."""
        if want[1] == 0:             # mirror rather than turn upside down, so the text stays clear of the symbol
            pins = SYMBOLS[spec.PARTS[ref]["lcsc"]]["pins"]
            side = [p[4] for p in pins if p[0] == str(first)][0]
            if OUT[side] == (1, 0) and sum(p[2] for p in pins) == 0:
                return self.put(ref, x, round(y - pins[0][3]), 0, True)
        for rot in (0, 90, 180, 270):
            pin = [p for p in SYMBOLS[spec.PARTS[ref]["lcsc"]]["pins"] if p[0] == str(first)][0]
            if turn(*OUT[pin[4]], rot) == want:
                pts = [turn(p[2], p[3], rot) for p in SYMBOLS[spec.PARTS[ref]["lcsc"]]["pins"]]
                ox = sum(p[0] for p in pts) / 2 if want[0] == 0 else 0
                oy = sum(p[1] for p in pts) / 2 if want[1] == 0 else 0
                return self.put(ref, round(x - ox), round(y - oy), rot)
        raise SystemExit("cannot orient " + ref)

    def V(self, ref, x, y, top=1):
        return self._two(ref, x, y, top, (0, 1))

    def H(self, ref, x, y, left=1):
        return self._two(ref, x, y, left, (-1, 0))

    # -- wiring ------------------------------------------------------------
    def at(self, p):
        if isinstance(p, str):
            ref, pin = p.split(".")
            return self.parts[ref]["pins"][pin][:2]
        return p

    def w(self, *points):
        pts = [self.at(p) for p in points]
        for a, b in zip(pts, pts[1:]):
            if a[0] != b[0] and a[1] != b[1]:
                raise SystemExit("%s: slanted wire %s %s" % (self.name, a, b))
        self.lines.append([pts[0]] + [b for a, b in zip(pts, pts[1:]) if a != b])
        return self

    def flag(self, p, net, rot=0):
        """Supply symbol at a wire end."""
        x, y = self.at(p)
        self.flags.append((x, y, net, rot))
        return self

    def up(self, p, net):
        x, y = self.at(p)
        return self.w((x, y), (x, y + 10)).flag((x, y + 10), net)

    def gnd(self, p):
        x, y = self.at(p)
        return self.w((x, y), (x, y - 10)).flag((x, y - 10), "GND")

    def side_gnd(self, p):
        x, y = self.at(p)
        return self.w((x, y), (x + 10, y)).flag((x + 10, y), "GND", 90)

    def stub(self, p, direction, net):
        """Straight wire long enough to carry its label."""
        x, y = self.at(p)
        length = 5 * round((2 * CHAR * len(net) + 4) / 5 + 0.49)
        return self.w((x, y), (x + direction[0] * length, y + direction[1] * length))

    def bank(self, refs, x, y, net, pitch=55):
        """Decoupling capacitors sharing one supply symbol and one ground symbol."""
        for i, ref in enumerate(refs):
            self.V(ref, x + i * pitch, y)
            self.w(ref + ".1", (x + i * pitch, y + 30)).w(ref + ".2", (x + i * pitch, y - 30))
        if len(refs) > 1:
            self.w((x, y + 30), (x + (len(refs) - 1) * pitch, y + 30))
            self.w((x, y - 30), (x + (len(refs) - 1) * pitch, y - 30))
        return self.up((x, y + 30), net).gnd((x, y - 30))

    def text(self, x, y, words, size=None):
        self.notes.append((x, y, words, size))
        return self

    def label_at(self, ref, key, x, y):
        """Move the part's Designator or Name text."""
        self.moved.append((ref, key, x, y))
        return self

    def title(self, x, y, words):
        return self.text(x, y, words, 14)

    # -- checking and output -----------------------------------------------
    def finish(self):
        done = {p for line in self.lines for p in (line[0], line[-1])}
        for ref, part in self.parts.items():
            for number, (x, y, dx, dy) in part["pins"].items():
                net = spec.PARTS[ref]["pins"][number]
                if net != spec.NC and (x, y) not in done:
                    self.stub((x, y), (dx, dy), net)
        return self

    def _split(self):
        """Cut every wire where a pin, a symbol or another wire ends on it."""
        ends = {(x, y) for x, y, _, _ in self.flags}
        for line in self.lines:
            ends |= {line[0], line[-1]}
        for part in self.parts.values():
            ends |= {p[:2] for p in part["pins"].values()}
        pieces = []
        for line in self.lines:
            run = [line[0]]
            for a, b in zip(line, line[1:]):
                hits = sorted((p for p in ends if p not in (a, b) and _inside(p, a, b)),
                              key=lambda p: abs(p[0] - a[0]) + abs(p[1] - a[1]))
                for p in hits:
                    pieces.append(run + [p])
                    run = [p]
                run.append(b)
                if b in ends and b != line[-1]:
                    pieces.append(run)
                    run = [b]
            if len(run) > 1:
                pieces.append(run)
        return pieces

    def solve(self):
        """Return drawing operations after proving the wiring matches spec.py."""
        errors, pieces, group = [], self._split(), {}

        def find(p):
            while group.setdefault(p, p) != p:
                p = group[p]
            return p

        for line in pieces:
            group[find(line[0])] = find(line[-1])
        nets = defaultdict(set)
        for ref, part in self.parts.items():
            for number, pin in part["pins"].items():
                want = spec.PARTS[ref]["pins"][number]
                if want == spec.NC:
                    if pin[:2] in group:
                        errors.append("%s.%s must stay open but is wired" % (ref, number))
                elif pin[:2] not in group:
                    errors.append("%s.%s is not wired" % (ref, number))
                else:
                    nets[find(pin[:2])].add(want)
        flagged = {}
        for x, y, net, _ in self.flags:
            if (x, y) not in group:
                errors.append("symbol %s at %s touches no wire" % (net, (x, y)))
            else:
                nets[find((x, y))].add(net)
                flagged[find((x, y))] = net
        for root, names in nets.items():
            if len(names) != 1:
                errors.append("shorted together near %s: %s" % (root, sorted(names)))
        for line in pieces:
            if not nets.get(find(line[0])):
                errors.append("wire goes nowhere: %s" % line)
        # two wires of different nets must not run on top of each other
        segments = [(a, b, find(line[0])) for line in pieces for a, b in zip(line, line[1:])]
        for i, (a, b, g) in enumerate(segments):
            for c, d, h in segments[i + 1:]:
                if g != h and _overlap(a, b, c, d):
                    errors.append("wires overlap: %s-%s and %s-%s" % (a, b, c, d))
        boxes = list(self.parts.items())
        for i, (r1, p1) in enumerate(boxes):
            for r2, p2 in boxes[i + 1:]:
                a, b = p1["body"], p2["body"]
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    errors.append("parts overlap: %s and %s" % (r1, r2))
            for a, b, _ in segments:
                x0, x1, y0, y1 = min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])
                box = p1["body"]
                if x0 < box[2] - 1 and x1 > box[0] + 1 and y0 < box[3] - 1 and y1 > box[1] + 1:
                    errors.append("wire %s-%s crosses %s" % (a, b, r1))

        ops = []
        for ref, part in self.parts.items():
            s = spec.PARTS[ref]
            props = {} if s["fit"] else {"Add into BOM": "no"}
            if s["lcsc"] in NAMES:
                props["Name"] = NAMES[s["lcsc"]]
            ops.append({"op": "place", "ref": ref, "name": s["name"], "x": part["x"], "y": part["y"],
                        "rot": part["rot"], "mir": part["mir"], **({"props": props} if props else {})})
        named = {}
        for i, line in enumerate(pieces):
            root = find(line[0])
            if root in flagged:
                continue
            for a, b in zip(line, line[1:]):
                size = abs(b[0] - a[0]) * 1.0 + abs(b[1] - a[1]) * 0.6
                if size > named.get(root, (0,))[0]:
                    named[root] = (size, i, a, b)
        # EasyEDA joins wires only inside one wire group, so every connected net becomes one group.
        # The label sits on the first segment, drawn left to right or bottom to top.
        groups = defaultdict(list)
        for i, line in enumerate(pieces):
            root, run = find(line[0]), [line[0]]
            for a, b in zip(line, line[1:]):
                if root in named and named[root][1:] == (i, a, b):
                    if len(run) > 1:
                        groups[root].append(_flat(run))
                    groups[root].insert(0, _flat(sorted((a, b))))
                    run = [b]
                else:
                    run.append(b)
            if len(run) > 1:
                groups[root].append(_flat(run))
        for root, lines in groups.items():
            label = {"net": next(iter(nets[root]))} if root in named and nets.get(root) else {}
            ops.append({"op": "wire", "line": lines, **label})
        ops += [{"op": "flag", "t": "G" if net == "GND" else "P", "net": net, "x": x, "y": y, "rot": rot}
                for x, y, net, rot in self.flags]
        for ref in self.parts:
            for number, net in spec.PARTS[ref]["pins"].items():
                if net == spec.NC:
                    ops.append({"op": "nc", "ref": ref, "pin": number})
        ops += [{"op": "attr", "ref": ref, "key": key, "x": x, "y": y} for ref, key, x, y in self.moved]
        ops += [{"op": "text", "x": x, "y": y, "text": words, "size": size} for x, y, words, size in self.notes]
        self.crowded = self._crowding(ops, segments, find)
        errors += self._style(segments)
        return ops, errors

    def _style(self, segments):
        """Drawing rules that ERC does not know: junctions, crossings, and which way supplies point."""
        bad, arms = [], defaultdict(set)
        for a, b, _ in segments:
            step = ((b[0] > a[0]) - (b[0] < a[0]), (b[1] > a[1]) - (b[1] < a[1]))
            arms[a].add(step)
            arms[b].add((-step[0], -step[1]))
        for part in self.parts.values():
            for x, y, dx, dy in part["pins"].values():
                if (x, y) in arms:
                    arms[x, y].add((-dx, -dy))
        bad += ["four wires meet at %s" % (p,) for p, d in arms.items() if len(d) > 3]
        self.tees = sum(len(d) == 3 for d in arms.values())
        self.crossings = sum(g != h and _cross(a, b, c, d) for i, (a, b, g) in enumerate(segments) for c, d, h in segments[i + 1:])
        for x, y, net, rot in self.flags:
            arm = next(iter(arms[x, y]))
            if net == "GND" and arm not in ((0, 1), (-1, 0)) or net != "GND" and arm != (0, -1):
                bad.append("supply symbol %s at %s points the wrong way" % (net, (x, y)))
        return bad

    def _crowding(self, ops, segments, find):
        """Labels that run into something else on the page. Cosmetic, but it makes a sheet hard to read."""
        boxes, found = [], []
        for op in ops:
            if op["op"] == "wire" and "net" in op:
                x0, y0, x1, y1 = op["line"][0]
                long = CHAR * len(op["net"])
                if y0 == y1:
                    box = ((x0 + x1) / 2, y0 + 1, (x0 + x1) / 2 + long, y0 + 8)
                else:
                    box = (x0 - 8, (y0 + y1) / 2, x0 - 1, (y0 + y1) / 2 + long)
                boxes.append(("label " + op["net"], box))
        for x, y, net, rot in self.flags:
            if rot == 0:
                boxes.append(("symbol %s" % net, (x - 10, y - 24, x + 10, y) if net == "GND"
                              else (x - 2.6 * len(net), y, x + 2.6 * len(net), y + 14)))
        for x, y, words, size in self.notes:
            boxes.append(("title %r" % words[:18], (x, y - (14 if size else 8), x + len(words) * (6.0 if size else 4.4), y)))
        solid = [(ref, p["body"]) for ref, p in self.parts.items()]
        solid += [("wire", (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))) for a, b, _ in segments]
        for i, (n1, a) in enumerate(boxes):
            for n2, b in boxes[i + 1:] + (solid if not n1.startswith("symbol") else solid[:len(self.parts)]):
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    found.append("%s runs into %s" % (n1, n2))
        return found


def _flat(points):
    return [c for p in points for c in p]


def _inside(p, a, b):
    if a[0] == b[0] == p[0]:
        return min(a[1], b[1]) < p[1] < max(a[1], b[1])
    if a[1] == b[1] == p[1]:
        return min(a[0], b[0]) < p[0] < max(a[0], b[0])
    return False


def _cross(a, b, c, d):
    """One wire passes straight over the other."""
    if a[0] == b[0] and c[1] == d[1]:
        return _inside((a[0], c[1]), a, b) and _inside((a[0], c[1]), c, d)
    if a[1] == b[1] and c[0] == d[0]:
        return _inside((c[0], a[1]), a, b) and _inside((c[0], a[1]), c, d)
    return False


def _overlap(a, b, c, d):
    if a[0] == b[0] == c[0] == d[0]:
        return max(min(a[1], b[1]), min(c[1], d[1])) < min(max(a[1], b[1]), max(c[1], d[1]))
    if a[1] == b[1] == c[1] == d[1]:
        return max(min(a[0], b[0]), min(c[0], d[0])) < min(max(a[0], b[0]), max(c[0], d[0]))
    return False


# --------------------------------------------------------------------------
def power():
    p = Page("1_Power")
    p.title(30, 805, "Power in: 5 V from a USB-C power bank")
    p.put("J1", 75, 690, mir=True)
    for pin in "432":
        p.w("J1." + pin, (30, p.at("J1." + pin)[1]))
    p.w("J1.1", (30, 635), (30, 625)).w((30, 665), (30, 635)).flag((30, 625), "GND")
    p.w("J1.B1A12", (120, 635), (120, 625)).flag((120, 625), "GND")
    p.H("F1", 250, 765).w("J1.A4B9", (190, 735), (190, 765), "F1.1")
    p.V("R2", 225, 635).w("J1.B5", "R2.1").gnd("R2.2")
    p.V("R1", 285, 635).w("J1.A5", (285, 715), "R1.1").gnd("R1.2")
    p.V("D1", 350, 725).w("D1.1", (350, 765)).gnd("D1.2")
    p.H("R3", 450, 765).w("F1.2", "R3.1")
    p.w("R3.2", (690, 765)).up((500, 765), "+5V")
    p.V("C3", 540, 725).w("C3.1", (540, 765)).gnd("C3.2")
    p.V("C4", 620, 725).w("C4.1", (620, 765)).gnd("C4.2")
    p.text(440, 650, "C3 is a polymer type. An ordinary one lets")
    p.text(440, 638, "+5V overshoot when a live cable is plugged in.")
    p.V("R6", 690, 725).w("R6.1", (690, 765))
    p.V("LED1", 690, 615).w("R6.2", "LED1.1").gnd("LED1.2")

    p.title(780, 805, "Camera output: fit R11 for 12 V or R12 for 5 V, never both")
    p.H("R11", 860, 745).H("R12", 860, 700)
    p.w("R11.2", (1100, 745)).w("R12.2", (920, 700), (920, 745)).up((950, 745), "CAM_V")
    p.V("D3", 980, 705).w("D3.1", (980, 745)).gnd("D3.2")
    p.V("C10", 1040, 705).w("C10.1", (1040, 745)).gnd("C10.2")
    p.V("R13", 1100, 705).w("R13.1", (1100, 745))
    p.V("LED2", 1100, 595).w("R13.2", "LED2.1").gnd("LED2.2")

    p.title(30, 563, "Current monitor: 10 mΩ shunt, I2C address 0x40")
    p.H("R4", 140, 535).V("C1", 220, 515).w("R4.2", "C1.1")
    p.put("U1", 380, 490).w("C1.1", (300, 535), (300, 505), "U1.1")
    p.H("R5", 140, 495).w("R5.2", "C1.2").w("C1.2", "U1.2")
    p.bank(["C2"], 530, 490, "+3V3")

    p.title(30, 430, "Camera supply: switched, 1.7 A limit, boosted to 12.4 V")
    p.put("U2", 200, 355, rot=90)
    p.w((70, 345), "U2.5").up((70, 345), "+5V")
    p.V("C5", 70, 305).w("C5.1", (70, 345)).gnd("C5.2")
    p.H("R7", 210, 280).side_gnd("R7.2")
    p.H("R8", 210, 240).side_gnd("R8.2")
    p.V("C6", 360, 305).w("U2.1", (440, 345)).w("C6.1", (360, 345)).gnd("C6.2")
    p.put("U3", 560, 320, mir=True).H("L1", 560, 375)
    p.w((440, 345), (440, 375), "L1.1").w((440, 345), (440, 320), "U3.5").w("U3.4", (480, 310), (480, 320))
    p.H("D2", 710, 375, left=2).w("L1.2", "D2.2").w("U3.1", (650, 330), (650, 375))
    p.w("D2.1", (1010, 375)).up((760, 375), "+12V")
    p.V("C7", 810, 335).w("C7.1", (810, 375)).gnd("C7.2")
    p.V("C8", 870, 335).w("C8.1", (870, 375)).gnd("C8.2")
    p.V("C9", 930, 330).w("C9.1", (930, 375)).gnd("C9.2")
    p.V("R9", 1010, 340).w("R9.1", (1010, 375))
    p.V("R10", 1010, 270).w("R9.2", (1010, 305)).w((1010, 305), "R10.1").gnd("R10.2")
    p.w((1010, 305), (1075, 305))
    return p


def pi():
    p = Page("2_Pi")
    p.title(30, 805, "Raspberry Pi Zero 2 W header. The Pi is powered through pins 2 and 4")
    p.put("J2", 250, 660)
    names = {3: "GPIO2", 5: "GPIO3", 8: "GPIO14", 10: "GPIO15", 11: "GPIO17", 12: "GPIO18", 13: "GPIO27",
             15: "GPIO22", 18: "GPIO24", 35: "GPIO19", 36: "GPIO16", 37: "GPIO26", 38: "GPIO20", 40: "GPIO21"}
    for number, name in names.items():
        x, y = p.at("J2.%d" % number)
        p.text(60 if number % 2 else 400, y + 4, name)
    p.bank(["C11", "C12"], 520, 700, "+5V", 65)
    p.bank(["C13"], 660, 700, "+3V3")

    p.title(760, 805, "Serial console, 3.3 V")
    p.H("R14", 880, 750).H("R15", 880, 700).label_at("R14", "Name", 870, 735).label_at("R15", "Name", 870, 685).put("J3", 1060, 725)
    p.w("R14.2", (985, 750), (985, 725), "J3.2").w("R15.2", (1000, 700), (1000, 715), "J3.3")

    p.title(30, 500, "Beacon: sounder and light, off while the Pi boots")
    p.w((170, 430), (410, 430)).up((280, 430), "+5V")
    p.V("D4", 170, 380).w("D4.1", (170, 430)).w("D4.2", (170, 265))
    p.put("BZ1", 245, 380).w("BZ1.1", (215, 390), (215, 430)).w("BZ1.2", (215, 370), (215, 265))
    p.V("R18", 330, 400).V("LED3", 330, 300).w("R18.1", (330, 430)).w("R18.2", "LED3.1").w("LED3.2", (330, 265))
    p.V("R19", 410, 400).V("LED4", 410, 300).w("R19.1", (410, 430)).w("R19.2", "LED4.1").w("LED4.2", (410, 265))
    p.w((170, 265), (410, 265))
    p.put("Q1", 260, 225).w("Q1.3", (270, 265)).gnd("Q1.2")
    p.H("R16", 130, 225).label_at("R16", "Name", 120, 210).w("R16.2", "Q1.1")
    p.H("R17", 130, 180).side_gnd("R17.2")

    p.title(540, 500, "Button")
    p.w((565, 370), (670, 370)).V("R20", 670, 410).up("R20.1", "+3V3").w("R20.2", (670, 370))
    p.V("C14", 610, 330).w("C14.1", (610, 370)).gnd("C14.2")
    p.H("R21", 740, 370).w((670, 370), "R21.1").put("SW1", 860, 360).w("R21.2", "SW1.1")
    p.w("SW1.3", (820, 340), (820, 330)).flag((820, 330), "GND")
    p.w("SW1.4", (920, 340), (920, 330)).flag((920, 330), "GND")

    p.title(1000, 500, "Status LED")
    p.V("R22", 1080, 400).w("R22.1", (1080, 435), (1015, 435))
    p.V("LED5", 1080, 280).w("R22.2", "LED5.1").gnd("LED5.2")
    return p


def codec():
    p = Page("3_Codec")
    p.title(30, 805, "Clock and data resistors")
    for i, ref in enumerate(("R24", "R25", "R26", "R27")):
        p.H(ref, 135, 770 - 35 * i)
    p.title(30, 630, "Reset, held low until the driver loads")
    p.H("R28", 175, 600).side_gnd("R28.2").H("C30", 175, 565).side_gnd("C30.2")

    p.title(420, 805, "Stereo codec, I2C address 0x18")
    p.put("U6", 520, 660)
    for pin in ("33", "17", "26", "21"):
        p.w("U6." + pin, (640, p.at("U6." + pin)[1]))
    p.w("U6.6", (640, 555), (640, 545)).w((640, 595), (640, 555)).flag((640, 545), "GND")

    p.title(780, 805, "Codec supply capacitors")
    p.bank(["C19", "C20"], 800, 720, "+3V3").bank(["C26", "C27"], 960, 720, "+1V8")
    p.bank(["C21", "C22", "C23", "C24", "C25"], 800, 570, "+3V3A")

    p.title(30, 500, "Codec regulators: 3.3 V analog, then 1.8 V core")
    p.put("U4", 200, 435).w((80, 445), "U4.1").up((80, 445), "+5V")
    p.V("C15", 80, 400).w("C15.1", (80, 445)).gnd("C15.2")
    p.put("U5", 480, 425).label_at("U5", "Designator", 450, 453).label_at("U5", "Name", 490, 382).w("U4.5", "U5.1").up((325, 440), "+3V3A")
    p.V("C16", 290, 400).w("C16.1", (290, 440)).gnd("C16.2")
    p.V("C17", 360, 400).w("C17.1", (360, 440)).gnd("C17.2")
    p.w("U5.3", (425, 420), (425, 440)).gnd("U5.2")
    p.w("U5.5", (570, 440)).up((570, 440), "+1V8")
    p.V("C18", 570, 400).w("C18.1", (570, 440)).gnd("C18.2")

    p.title(700, 480, "Audio clock, 12.288 MHz = 256 × 48 kHz")
    p.H("FB1", 760, 420).w((720, 420), "FB1.1").up((720, 420), "+3V3")
    p.V("C28", 820, 380).V("C29", 875, 380).put("X1", 990, 365)
    p.w("FB1.2", (1070, 420), (1070, 370), "X1.4").w("C28.1", (820, 420)).w("C29.1", (875, 420))
    p.w("X1.1", (925, 370), (925, 420)).gnd("C28.2").gnd("C29.2")
    p.w("X1.2", (925, 360), (925, 345)).flag((925, 345), "GND")
    p.H("R23", 1010, 270).w("X1.3", (1070, 360), (1070, 300), (950, 300), (950, 270), "R23.1")
    return p


def microphones():
    p = Page("4_Microphones")
    for x, ch, ref in ((30, "L", ("C31", "R29", "C35", "FB2", "C32", "R30", "C36", "FB3")),
                       (470, "R", ("C33", "R31", "C37", "FB4", "C34", "R32", "C38", "FB5"))):
        p.title(x, 805, "%s microphone, balanced electret" % ("Left" if ch == "L" else "Right"))
        cp, rp, fp, bp, cn, rn, fn, bn = ref
        p.H(cp, x + 85, 690, left=2).V(rp, x + 175, 725).V(fp, x + 235, 650).H(bp, x + 310, 690, left=2)
        p.w(cp + ".1", bp + ".2").w(rp + ".2", (x + 175, 690)).up(rp + ".1", "MICBIAS")
        p.w(fp + ".1", (x + 235, 690)).gnd(fp + ".2")
        p.H(cn, x + 85, 560, left=2).V(rn, x + 175, 520).V(fn, x + 235, 520).H(bn, x + 310, 560, left=2)
        p.w(cn + ".1", bn + ".2").w(rn + ".1", (x + 175, 560)).gnd(rn + ".2")
        p.w(fn + ".1", (x + 235, 560)).gnd(fn + ".2")

    p.title(880, 805, "To the head unit: audio cable")
    p.put("J5", 1010, 680)
    p.w("J5.11", (1025, 755), (1110, 755), (1110, 745)).flag((1110, 745), "GND").w("J5.12", (1025, 605)).gnd((1025, 605))

    p.title(30, 440, "Amplifier output filters")
    for x, fb, c in ((50, "FB6", "C49"), (340, "FB7", "C50"), (630, "FB8", "C51"), (920, "FB9", "C52")):
        p.H(fb, x + 95, 410).w(fb + ".2", (x + 235, 410)).V(c, x + 165, 375).w(c + ".1", (x + 165, 410)).gnd(c + ".2")

    p.title(30, 318, "Static protection")
    for x, ref in ((190, "D11"), (465, "D10"), (740, "D9"), (1015, "D8")):
        p.put(ref, x, 255)
    return p


def amplifiers():
    p = Page("5_Amplifiers")
    for ch, y, u, c, r in (("L", 0, "U7", 39, 33), ("R", -275, "U8", 44, 37)):
        p.title(30, 805 + y, "%s speaker amplifier: gain 2, 1 W into 8 Ω at full scale" % ("Left" if ch == "L" else "Right"))
        C, R = (lambda i: "C%d" % (c + i)), (lambda i: "R%d" % (r + i))
        p.put(u, 600, 660 + y)
        p.H(C(0), 140, 730 + y).H(R(0), 260, 730 + y).w(C(0) + ".2", R(0) + ".1")
        p.w(R(0) + ".2", (420, 730 + y), (420, 660 + y), u + ".3")
        p.H(R(1), 600, 760 + y, left=2).w(R(1) + ".2", (380, 760 + y), (380, 730 + y))
        p.w(R(1) + ".1", (740, 760 + y), (740, 680 + y)).w(u + ".8", (740, 680 + y)).w((740, 680 + y), (830, 680 + y))
        p.H(C(1), 140, 600 + y).H(R(2), 260, 600 + y).w(C(1) + ".2", R(2) + ".1")
        p.w(R(2) + ".2", (430, 600 + y), (430, 650 + y), u + ".4")
        p.H(R(3), 600, 570 + y, left=2).w(R(3) + ".2", (380, 570 + y), (380, 600 + y))
        p.w(R(3) + ".1", (760, 570 + y), (760, 650 + y)).w(u + ".5", (760, 650 + y)).w((760, 650 + y), (850, 650 + y))
        p.V(C(2), 930, 690 + y).w(C(2) + ".1", (930, 720 + y), (1015, 720 + y)).gnd(C(2) + ".2")
        p.bank([C(3), C(4)], 1070, 690 + y, "+5V")
    p.title(30, 235, "Amplifiers stay off until the Pi asks")
    p.H("R41", 135, 195).side_gnd("R41.2")
    return p


def ethernet():
    p = Page("6_Ethernet")
    p.title(30, 805, "USB to 100 Mb Ethernet")
    p.put("U9", 330, 590)
    p.title(560, 805, "25 MHz crystal")
    p.put("Y1", 720, 740)
    p.w("Y1.1", (640, 730)).w((640, 730), (570, 730)).V("C65", 640, 690).w("C65.1", (640, 730)).gnd("C65.2")
    p.w("Y1.3", (800, 750)).w((800, 750), (870, 750)).V("C66", 800, 705).w("C66.1", (800, 750)).gnd("C66.2")

    p.title(900, 805, "Straps and reference")
    for i, ref in enumerate(("R43", "R44", "R45", "R46")):
        p.H(ref, 1000, 775 - 35 * i)
    p.H("R47", 1000, 635).side_gnd("R47.2").H("R42", 1000, 600).side_gnd("R42.2")

    p.title(570, 600, "Link and activity LEDs")
    for ref, led, y in (("R48", "LED6", 565), ("R49", "LED7", 500)):
        p.H(ref, 640, y).H(led, 740, y).w(ref + ".2", led + ".1")
        p.label_at(led, "Designator", 735, y + 20).label_at(led, "Name", 735, y - 20)

    p.title(30, 405, "Ethernet supply")
    p.H("FB10", 100, 340).w((50, 340), "FB10.1").up((50, 340), "+5V").w("FB10.2", (225, 340)).up((190, 340), "ETH_5V")
    p.V("C53", 160, 300).w("C53.1", (160, 340)).gnd("C53.2").V("C54", 225, 300).w("C54.1", (225, 340)).gnd("C54.2")
    p.bank(["C55", "C56", "C57", "C58"], 320, 310, "ETH_3V3")
    p.bank(["C59", "C60", "C61", "C62"], 580, 310, "ETH_1V0")
    p.bank(["C63", "C64"], 840, 310, "ETH_1V0U")
    return p


def camera():
    p = Page("7_CameraUSB")
    p.title(30, 805, "Static protection")
    p.put("D6", 180, 720).put("D7", 180, 570)
    p.title(400, 805, "Isolation magnetics")
    p.put("T1", 500, 660).text(450, 545, "H1102NL")
    p.w("D6.6", (380, 750), (380, 700), "T1.1").w("D6.4", (345, 690), (345, 660), "T1.3")
    p.w("D7.6", "T1.6").w("D7.4", (345, 540), (345, 560), "T1.8")
    p.title(690, 805, "Cable-side termination")
    p.H("R51", 740, 680).w("T1.15", "R51.1").H("R50", 740, 580).w("T1.10", "R50.1")
    p.w("R51.2", (850, 680), (850, 580)).w("R50.2", (850, 580)).V("C69", 850, 535).w("C69.1", (850, 580)).gnd("C69.2")

    p.title(960, 805, "To the head unit: camera cable")
    p.put("J4", 1050, 680).label_at("J4", "Designator", 1066, 710).label_at("J4", "Name", 1066, 700)
    p.w("J4.10", (1060, 750), (1105, 750), (1105, 740)).flag((1105, 740), "GND").w("J4.9", (1060, 620)).gnd((1060, 620))

    p.title(400, 480, "Centre taps, chip side")
    p.V("C68", 440, 410).w("C68.1", (440, 440), (515, 440)).gnd("C68.2")
    p.V("C67", 570, 410).w("C67.1", (570, 440), (645, 440)).gnd("C67.2")

    p.title(30, 400, "USB, by a short jumper to the Pi's data port")
    p.put("J6", 130, 310, mir=True).label_at("J6", "Name", 95, 266).put("D5", 370, 305)
    p.w("J6.2", (245, 310), (245, 335), "D5.1").w("J6.3", (225, 300), (225, 275), "D5.3")
    p.w("J6.6", (70, 320), (70, 290)).w("J6.5", (70, 290)).gnd((70, 290))
    return p


PAGES = (power, pi, codec, microphones, amplifiers, ethernet, camera)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    out = Path(sys.argv[sys.argv.index("--ops") + 1]) if "--ops" in sys.argv else None
    seen, failed = {}, False
    for make in PAGES:
        page = make().finish()
        ops, errors = page.solve()
        for ref in page.parts:
            if ref in seen:
                errors.append("%s is also on %s" % (ref, seen[ref]))
            seen[ref] = page.name
        count = defaultdict(int)
        for op in ops:
            count[op["op"]] += 1
        print(page.name, dict(count), "T-junctions %d, crossings %d" % (page.tees, page.crossings), "" if not errors else "%d errors" % len(errors))
        for e in errors[:12] + ["(cosmetic) " + c for c in page.crowded]:
            print("   ", e)
        failed |= bool(errors)
        if out:
            out.mkdir(parents=True, exist_ok=True)
            (out / (page.name + ".json")).write_text(json.dumps({"page": page.name, "ops": ops}, ensure_ascii=False), encoding="utf-8")
    missing = sorted(set(spec.PARTS) - set(seen), key=spec.ref_key)
    if missing:
        print("not on any page:", ", ".join(missing))
    sys.exit(1 if failed or missing else 0)


if __name__ == "__main__":
    main()
