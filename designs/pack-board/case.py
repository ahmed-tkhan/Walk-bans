"""The sheet for whoever makes the case: what sticks out where, and how high.

    python designs/pack-board/case.py

Writes to designs/pack-board/case/:
    pack-board-rev-a-case.pdf   page 1 the drawing, page 2 a full-size paper template
    pack-board-rev-a-case.dxf   the view from above, one layer per kind of thing
    drawing.png                 page 1 as a picture

Millimetres. x runs from the left edge and y from the front edge, seen from above. z starts at the top
face of the pack board. Positions come from layout.py, sizes from the makers' drawings. Needs pymupdf.
"""

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import layout  # noqa: E402
from layout import ANTENNA, BOARD, HOLES, PLACE, box, pad_box, pads  # noqa: E402

OUT, NAME = HERE / "case", "pack-board-rev-a-case"
CORNER, HOLE = 3.0, 2.7
THICK = 1.6                                 # the pack board
SOCKET, PLASTIC = 8.5, 2.5                  # J2's body, and the plastic of the Pi's own pin header
PI_TOP = -(THICK + SOCKET + PLASTIC)        # top face of the Pi's board
PI_BELOW = 4.0                              # allowance: the Pi's board and the pin tips under it
PI = (65.0, 30.0)
PI_FRONT = [("HDMI", 12.4, 10.9, 0.55), ("USB", 41.4, 7.5, 1.2), ("PWR", 54.0, 7.5, 1.2)]     # name, middle, width, how far it sticks out
PI_CARD = (1.65, 10.9, 13.1, 22.9)          # microSD slot on the left edge


def edge(ref, numbers, side):
    """Outer end of a connector's shell or tab pads: side 1 for the back edge, -1 for the front edge."""
    ends = [pad_box(p) for p in pads(ref) if p[0] in numbers]
    return max(b[3] for b in ends) if side > 0 else min(b[1] for b in ends)


def middle_of(ref, numbers, side):
    ys = [p[2] for p in pads(ref) if p[0] in numbers]
    return max(ys) if side > 0 else min(ys)


# Connectors: middle x, front face y, back face y, width, top z, middle z of the mouth, plug (width, end y).
usb_c = middle_of("J1", ("3", "4"), 1) + 2.60           # shell tabs to mouth
micro = middle_of("J6", ("6",), -1) - 2.15              # the flared lip adds 0.53
camera, audio = edge("J4", ("9", "10"), 1) - 0.10, edge("J5", ("11", "12"), 1) - 0.25
CONNECTORS = {
    "J1": ("USB-C 5V IN", PLACE["J1"][0], usb_c, usb_c - 7.35, 8.94, 3.26, 1.67, None),
    "J4": ("CAMERA", PLACE["J4"][0], camera, camera - 4.05, 13.25, 4.35, 2.2, (11.25, camera + 3.10)),
    "J5": ("AUDIO", PLACE["J5"][0], audio, audio - 4.05, 15.75, 4.35, 2.2, (13.75, audio + 3.10)),
    "J6": ("TO PI USB", PLACE["J6"][0], micro - 0.53, micro + 5.0, 8.05, 2.73, 1.24, None),
}
TALL = {"J3": 9.0, "T1": 6.2, "C3": 5.8, "BZ1": 5.5, "L1": 4.5}         # above the board, with the maker's tolerance
LIGHTS = {"LED1": "5 V", "LED2": "camera", "LED5": "status", "LED6": "Ethernet", "LED7": "", "LED3": "", "LED4": ""}
BUTTON = (*PLACE["SW1"][:2], 2.0, 1.5)      # x, y, diameter, height

INK, PART, UNDER, KEEP, DIM = (0, 0, 0), (.05, .28, .62), (.45, .45, .45), (.78, .1, .1), (.3, .3, .3)
LOOK = {"BOARD": (INK, 1.1, None), "HOLES": (INK, .8, None), "CONNECTORS": (PART, .9, None), "PLUGS": (PART, .5, "[2 2] 0"), "PI": (UNDER, .7, "[4 2] 0"),
        "PI_PINS": (UNDER, .5, None), "TALL_PARTS": (INK, .5, None), "LIGHTS_BUTTON": (PART, .7, None), "NO_METAL": (KEEP, .8, "[3 2] 0"), "TEXT": (INK, 0, None)}


def outline(w, h, r):
    """A rounded rectangle as lines and arcs: ("line", x, y, x, y) and ("arc", middle x, y, radius, from, to in degrees)."""
    return [("line", r, 0, w - r, 0), ("line", w, r, w, h - r), ("line", w - r, h, r, h), ("line", 0, h - r, 0, r),
            ("arc", w - r, r, r, 270, 360), ("arc", w - r, h - r, r, 0, 90), ("arc", r, h - r, r, 90, 180), ("arc", r, r, r, 180, 270)]


def rect(x0, y0, x1, y1):
    return [("line", x0, y0, x1, y0), ("line", x1, y0, x1, y1), ("line", x1, y1, x0, y1), ("line", x0, y1, x0, y0)]


def from_above():
    """Everything in the view from above: layer -> shapes."""
    out = {k: [] for k in LOOK}
    out["BOARD"] = outline(*BOARD, CORNER)
    out["HOLES"] = [("circle", x, y, HOLE / 2) for x, y in HOLES]
    out["PI"] = [s for s in outline(*PI, CORNER) if s[2] > CORNER or s[0] == "arc"] + rect(*PI_CARD)
    for _, x, w, d in PI_FRONT:
        out["PI"] += [("line", x - w / 2, 0, x - w / 2, -d), ("line", x - w / 2, -d, x + w / 2, -d), ("line", x + w / 2, -d, x + w / 2, 0)]
    out["PI_PINS"] = [("circle", p[1], p[2], .5) for p in pads("J2")]
    for ref, (name, x, front, back, w, *_, plug) in CONNECTORS.items():
        out["CONNECTORS"] += rect(x - w / 2, min(front, back), x + w / 2, max(front, back))
        if plug:
            out["PLUGS"] += rect(x - plug[0] / 2, front, x + plug[0] / 2, plug[1])
    out["TALL_PARTS"] = [s for ref in TALL for s in rect(*box(ref))]
    out["LIGHTS_BUTTON"] = [("circle", *PLACE[r][:2], .8) for r in LIGHTS] + [("circle", *BUTTON[:2], BUTTON[2] / 2)]
    out["NO_METAL"] = rect(*ANTENNA)
    return out


# -- the DXF --------------------------------------------------------------------

def dxf(path):
    code = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "0", "ENDSEC", "0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER", "70", str(len(LOOK))]
    colour = {INK: 7, PART: 5, UNDER: 8, KEEP: 1}
    for name, (ink, _, _) in LOOK.items():
        code += ["0", "LAYER", "2", name, "70", "0", "62", str(colour[ink]), "6", "CONTINUOUS"]
    code += ["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    n = lambda v: "%.4f" % v
    for layer, shapes in from_above().items():
        for kind, *v in shapes:
            code += ["0", kind.upper(), "8", layer, "10", n(v[0]), "20", n(v[1]), "30", "0.0"]
            code += ["11", n(v[2]), "21", n(v[3]), "31", "0.0"] if kind == "line" else ["40", n(v[2])] + (["50", n(v[3]), "51", n(v[4])] if kind == "arc" else [])
    for text, x, y in [("Walk-bans pack board rev A, seen from above, millimetres", 0, -8)] + [(ref + " " + c[0], c[1] - 5, (c[2] + c[3]) / 2) for ref, c in CONNECTORS.items()]:
        code += ["0", "TEXT", "8", "TEXT", "10", n(x), "20", n(y), "30", "0.0", "40", "1.5", "1", text]
    path.write_text("\n".join(code + ["0", "ENDSEC", "0", "EOF", ""]), encoding="ascii", newline="\r\n")


# -- the PDF --------------------------------------------------------------------

class View:
    """One view on a page. Shapes in mm of the real thing, `at` is where 0, 0 lands in mm from the page's bottom left."""

    def __init__(self, page, at, scale, mirror=False):
        self.page, self.at, self.scale, self.sign = page, at, scale, -1 if mirror else 1

    def spot(self, x, y):
        k = 72 / 25.4
        return ((self.at[0] + self.sign * x * self.scale) * k, self.page.rect.height - (self.at[1] + y * self.scale) * k)

    def line(self, a, b, ink=INK, width=.5, dashes=None):
        self.page.draw_line(self.spot(*a), self.spot(*b), color=ink, width=width, dashes=dashes, lineCap=1)

    def draw(self, shapes, ink=INK, width=.5, dashes=None):
        for kind, *v in shapes:
            if kind == "line":
                self.line(v[:2], v[2:], ink, width, dashes)
            else:
                a, b = (0, 360) if kind == "circle" else v[3:]
                n = max(6, int((b - a) / 7.5))
                points = [self.spot(v[0] + v[2] * math.cos(math.radians(a + (b - a) * i / n)), v[1] + v[2] * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]
                self.page.draw_polyline(points, color=ink, width=width, dashes=dashes)

    def block(self, x0, z0, x1, z1, ink=INK, fill=None, width=.6, dashes=None):
        (ax, ay), (bx, by) = self.spot(x0, z0), self.spot(x1, z1)
        self.page.draw_rect((min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)), color=ink, fill=fill, width=width, dashes=dashes)

    def text(self, x, y, words, size=6.5, ink=INK, align="middle", shift=(0, 0), upright=False, bold=False):
        """`shift` moves the text by mm on the paper. `upright` turns it to read from the right."""
        import pymupdf
        font = "hebo" if bold else "helv"
        long = pymupdf.get_text_length(words, font, size)
        back = {"left": 0, "middle": long / 2, "right": long}[align]
        px, py = self.spot(x, y)
        px, py = px + shift[0] * 72 / 25.4, py - shift[1] * 72 / 25.4
        if upright:
            self.page.insert_text((px + size * .36, py + back), words, fontsize=size, fontname=font, color=ink, rotate=90)
        else:
            self.page.insert_text((px - back, py + size * .36), words, fontsize=size, fontname=font, color=ink)

    def across(self, values, y, start, reach=6.0):
        """Positions along x, each measured from x = 0: a thin line from `start` to `y` and the number at its end."""
        way, last = 1 if y > start else -1, None
        for v in sorted(values, key=lambda v: self.sign * v):
            here = self.sign * v * self.scale
            put = here if last is None or here - last >= 2.7 else last + 2.7           # keep the numbers apart on the paper
            last = put
            slide = self.sign * (put - here) / self.scale
            self.line((v, start), (v, y), DIM, .3)
            self.line((v, y), (v + slide, y + way * 2 / self.scale), DIM, .3)
            self.text(v + slide, y + way * 2 / self.scale, "%g" % round(v, 2), 6, DIM, "left" if way > 0 else "right", (0, way * .6), upright=True)

    def up(self, values, x, start):
        """Positions along y or z, the same way."""
        way, last = 1 if (x - start) * self.sign > 0 else -1, None
        for v, words in sorted(values.items()):
            here = v * self.scale
            put = here if last is None or here - last >= 2.6 else last + 2.6
            last = put
            slide = (put - here) / self.scale
            self.line((start, v), (x, v), DIM, .3)
            self.line((x, v), (x + self.sign * way * 2 / self.scale, v + slide), DIM, .3)
            self.text(x + self.sign * way * 2 / self.scale, v + slide, ("%g " % round(v, 2) + words).strip(), 6, DIM, "left" if way > 0 else "right", (way * .6, 0))


def stack(view, along, low=0.0):
    """The two boards seen from the side: from `low` to `along` for the pack board, and the Pi under it."""
    view.block(low, -THICK, along, 0, fill=(.86, .93, .86), width=.8)


def sheet(page):
    k = 1.5
    title = View(page, (0, 0), 1)
    title.text(12, 204, "Walk-bans pack board, revision A: what the case has to leave room for", 12, align="left", bold=True)
    title.text(12, 198.5, "Millimetres, drawn at 1.5 : 1. x from the left edge, y from the front edge, z from the top face of the pack board. Dashed grey: the Pi underneath. Dashed blue: the cable plugs.", 7, DIM, "left")

    # from above
    v = View(page, (34, 84), k)
    for layer, shapes in from_above().items():
        ink, width, dashes = LOOK[layer]
        v.draw(shapes, ink, width, dashes)
    for ref, (name, x, front, back, *_) in CONNECTORS.items():
        y = (max(front, 0) + back) / 2
        v.text(x, y, ref, 7, PART, shift=(0, 1.2 if ref != "J6" else 0), bold=True)
        v.text(x, y if ref != "J6" else back, name, 5.2, PART, shift=(0, -1.6 if ref != "J6" else 1.4))
    for ref, height in TALL.items():
        b = box(ref)
        name, words = {"J3": ((0, .1), (12.5, .1)), "L1": ((-4, -2.3), (1.4, -2.3))}.get(ref, ((0, 1.2), (0, -1.4)))      # J3 is too flat for two lines, and an edge of the Pi's card slot crosses L1
        v.text((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, ref, 6.5, shift=name, bold=True)
        v.text((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, "%.1f high" % height, 5.5, shift=words)
    v.text(28, 5.2, "no metal here:", 6, KEEP)
    v.text(28, 5.2, "the Pi's antenna", 6, KEEP, shift=(0, -2.6))
    v.text(*BUTTON[:2], "button", 5.5, PART, shift=(0, 3))
    v.text(61.55, 9, "beacon", 5.5, PART, shift=(0, 2.6))
    v.text(7.4, 20.6, "microSD slot", 5.5, UNDER)
    v.text(7.4, 19.0, "of the Pi", 5.5, UNDER)
    v.text(32.5, 22.6, "J2, the socket for the Pi, is on the underside", 5.5, UNDER)
    for ref, words in LIGHTS.items():
        v.text(*PLACE[ref][:2], words, 5.2, PART, shift=(0, 2.3) if ref != "LED6" else (-6.2, 0))
    v.text(PLACE["LED7"][0], PLACE["LED7"][1], "lights", 5.2, PART, shift=(-5, 0))
    v.across([0, 3.5, *[c[1] for r, c in CONNECTORS.items() if r != "J6"], 61.5, BOARD[0]], 61.3, BOARD[1] + .4)
    v.across([0, 3.5, ANTENNA[0], ANTENNA[2], CONNECTORS["J6"][1], BUTTON[0], PLACE["LED4"][0], PLACE["LED3"][0], BOARD[0]], -3.6, -.3)
    v.up({0: "", 3.5: "", 26.5: "", PI[1]: "", 53.0: "", BOARD[1]: ""}, -2.5, -.3)
    v.up({ANTENNA[3]: "antenna area", PLACE["LED3"][1]: "beacon lights", BUTTON[1]: "button", PLACE["BZ1"][1]: "sounder", CONNECTORS["J1"][2]: "J1 mouth", CONNECTORS["J5"][7][1]: "plugs end"}, 67.2, 65.3)

    # from the front
    f = View(page, (34, 44), k)
    f.text(32.5, 11, "From the front", 8, bold=True)
    stack(f, BOARD[0])
    f.block(0, PI_TOP - 1.4, PI[0], PI_TOP, UNDER, (.93, .93, .93))
    f.block(box("J2")[0], -THICK - SOCKET, box("J2")[2], -THICK, UNDER, (.97, .97, .97))
    f.block(8.0, PI_TOP, 57.0, PI_TOP + PLASTIC, UNDER, (.97, .97, .97))
    f.text(32.5, -THICK - SOCKET / 2, "J2", 6.5, UNDER, bold=True)
    name, x, front, back, w, top, mid, _ = CONNECTORS["J6"]
    f.block(x - w / 2, 0, x + w / 2, 2.41, PART, (1, 1, 1))
    f.text(x, 1.2, "J6", 6, PART, bold=True)
    for name, x, w, _ in PI_FRONT:
        f.block(x - w / 2, PI_TOP, x + w / 2, PI_TOP + (3.3 if name == "HDMI" else 2.4), UNDER, (1, 1, 1))
        f.text(x, PI_TOP + 1.2, name, 5.2, UNDER)
    f.block(BUTTON[0] - 1, 0, BUTTON[0] + 1, BUTTON[3], PART)
    b = box("T1")
    f.block(b[0], 0, b[2], TALL["T1"], INK, None, .5, "[2 2] 0")
    f.text((b[0] + b[2]) / 2, 3, "T1", 6)
    f.up({TALL["J3"]: "J3's pins", TALL["T1"]: "T1", 0: "pack board, top", -THICK: "underside", PI_TOP: "Pi, top", PI_TOP - PI_BELOW: "allow down to here"}, 67.2, 65.3)
    f.across([12.4, 41.4, 54.0], PI_TOP - 4.6, PI_TOP - 1.7)

    # from the right-hand side
    s = View(page, (170, 44), k)
    s.text(28, 11, "From the right", 8, bold=True)
    stack(s, BOARD[1])
    s.block(0, PI_TOP - 1.4, PI[1], PI_TOP, UNDER, (.93, .93, .93))
    s.block(24.0, -THICK - SOCKET, 29.0, -THICK, UNDER, (.97, .97, .97))
    s.block(24.0, PI_TOP, 29.0, PI_TOP + PLASTIC, UNDER, (.97, .97, .97))
    s.text(26.5, -THICK - SOCKET / 2, "J2", 6.5, UNDER, bold=True)
    s.block(audio - 4.05, 0, audio, 4.35, PART, (1, 1, 1))
    s.block(audio, .2, audio + 3.10, 4.35, PART, None, .5, "[2 2] 0")
    s.text(audio - 2, 2.2, "J5", 6, PART, bold=True)
    s.block(micro - .53, 0, micro + 5, 2.41, PART, (1, 1, 1))
    s.text(micro + 2.4, 1.2, "J6", 6, PART, bold=True)
    s.block(-1.2, PI_TOP, 4.0, PI_TOP + 2.4, UNDER, (1, 1, 1))
    for ref in ("T1", "BZ1"):
        b = box(ref)
        s.block(b[1], 0, b[3], TALL[ref], INK, None, .5, "[2 2] 0")
        s.text((b[1] + b[3]) / 2, 3, ref, 6)
    for y in (3.5, 53.0):
        s.block(y - 2.25, PI_TOP if y < 30 else PI_TOP - PI_BELOW, y + 2.25, -THICK, UNDER, None, .5, "[1 2] 0")
    s.text(3.5, -7, "11", 6, UNDER)
    s.text(53, -7.5, "post", 6, UNDER)
    s.across([micro - .53, 3.5, 26.5, PI[1], 53.0, BOARD[1], audio + 3.10], PI_TOP - PI_BELOW - 1, PI_TOP - 1.7)

    # from behind
    r = View(page, (174 + BOARD[0] * k, 156), k, mirror=True)
    r.text(32.5, 13.5, "From behind (x runs from right to left)", 8, bold=True, shift=(0, 9))
    stack(r, BOARD[0])
    for ref in ("J1", "J4", "J5"):
        name, x, front, back, w, top, mid, plug = CONNECTORS[ref]
        r.block(x - w / 2, 0, x + w / 2, top, PART, (1, 1, 1))
        if plug:
            r.block(x - plug[0] / 2, .2, x + plug[0] / 2, top, PART, None, .5, "[2 2] 0")
        else:
            r.block(x - 4.17, mid - 1.28, x + 4.17, mid + 1.28, PART, None, .4)
        r.text(x, mid, ref, 7, PART, bold=True)
        r.text(x, -THICK, name + (", plug %g x 4.15" % plug[0] if plug else ", %.1f x %.1f" % (w, top)), 5.5, PART, shift=(0, -2))
    r.across([0, *[CONNECTORS[c][1] for c in ("J1", "J4", "J5")], BOARD[0]], 5.6, 4.6)
    r.up({0: "", -THICK: "", 1.67: "J1 middle", 4.35: "J4, J5 top"}, 67.2, 65.3)

    words = View(page, (170, 0), 1)
    for i, t in enumerate([
        "Screws M2.5, holes 2.7 mm, heads up to 5 mm wide. 11 mm spacers between the boards.",
        "J1 sticks out %.1f mm. Make its opening as large as the housing of your cable's plug." % (usb_c - BOARD[1]),
        "J4 and J5 end %.2f mm inside the board. Clamp both cables to the case: the plugs only click in." % (BOARD[1] - audio),
        "J6 sticks out %.1f mm. The jumper to the Pi's USB port needs room in front of the boards." % -(micro - .53),
        "Leave the Pi's PWR port shut: the pack board feeds the Pi.",
        "The button is only 1.5 mm high and faces up, as do all the lights and the sounder's port.",
        "Leave 7 mm above the board, or 9.5 mm with J3 fitted.",
    ]):
        words.text(0, 122 - 6 * i, t, 6.8, align="left")
        words.block(-3.2, 121.5 - 6 * i, -2.2, 122.5 - 6 * i, INK, INK)


def template(page):
    head = View(page, (0, 0), 1)
    head.text(12, 204, "Full-size paper template", 12, align="left", bold=True)
    for i, t in enumerate([
        "Print at 100 %, not \"fit to page\", and measure the line below: it has to be 100 mm long.",
        "Lay the Pi on the lower half, top side up, front edge down. Its four screw holes and its 40 pins have to match.",
        "Then hold your cables' plugs against J1, J4, J5 and J6, and see how much room they need.",
    ]):
        head.text(12, 197 - 5 * i, t, 8, DIM, "left")
    head.line((90, 40), (190, 40), INK, .8)
    for x in range(90, 191, 10):
        head.line((x, 40), (x, 42.5 if x % 50 == 40 else 41.5), INK, .6)
    head.text(140, 40, "100 mm", 8, shift=(0, -3))
    v = View(page, (107, 85), 1)
    for layer, shapes in from_above().items():
        ink, width, dashes = LOOK[layer]
        v.draw(shapes, ink, width, dashes)
    for x, y in HOLES:
        v.line((x - 2.5, y), (x + 2.5, y), INK, .3)
        v.line((x, y - 2.5), (x, y + 2.5), INK, .3)
    for ref, (_, x, front, back, *_) in CONNECTORS.items():
        v.text(x, (front + back) / 2, ref, 6.5, PART, bold=True)
    for ref in TALL:
        b = box(ref)
        v.text((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, ref, 6)
    v.text(32.5, 62, "back", 7, DIM)
    v.text(32.5, -4, "front", 7, DIM)


def main():
    import site
    sys.path.append(site.getusersitepackages())
    import pymupdf
    OUT.mkdir(exist_ok=True)
    dxf(OUT / (NAME + ".dxf"))
    paper = pymupdf.open()
    for draw in (sheet, template):
        draw(paper.new_page(width=279.4 * 72 / 25.4, height=215.9 * 72 / 25.4))
    paper.set_metadata({"title": "Walk-bans pack board, revision A, case drawing"})
    paper.save(OUT / (NAME + ".pdf"), garbage=3, deflate=True, no_new_id=True)
    paper[0].get_pixmap(dpi=220).save(OUT / "drawing.png")
    for ref, c in CONNECTORS.items():
        print("%s %-12s middle x %.1f, y %.2f to %.2f, %.2f wide, %.2f high" % (ref, c[0], c[1], *sorted(c[2:4]), c[4], c[5]))
    print("From the top of T1 to the lowest point allowed for: %.1f mm, with J3 fitted %.1f mm" % (TALL["T1"] - PI_TOP + PI_BELOW, TALL["J3"] - PI_TOP + PI_BELOW))


if __name__ == "__main__":
    main()
