"""Draw the close-ups for eye-check.md.

    python designs/pack-board/eye_pictures.py FOLDER              all pictures, into evidence/eye/
    python designs/pack-board/eye_pictures.py FOLDER 2-shunt      only the named ones

FOLDER holds the Gerber files that EasyEDA exports. Copper shapes come from those files, and
part names and nets from layout.py and spec.py. Needs shapely, numpy, scipy and Pillow.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from shapely import clip_by_rect  # noqa: E402
from shapely.geometry import Point, box  # noqa: E402

import check_copper as cc  # noqa: E402
import check_gerbers as cg  # noqa: E402
import layout  # noqa: E402
import review_layout as rl  # noqa: E402
import spec  # noqa: E402

ORANGE, SKY, GREEN, YELLOW, RED, PINK = (240, 165, 30), (90, 180, 240), (30, 185, 135), (245, 232, 80), (235, 95, 40), (220, 135, 185)
EMPTY, GROUND, OTHER, INK, PAPER = (17, 19, 23), (50, 62, 58), (104, 108, 116), (245, 245, 245), (255, 255, 255)
PLANE, PASTE, BARE = (132, 160, 146), (205, 210, 216), (200, 140, 50)
SMOOTH = 2                                                  # drawn this much larger, then scaled down
BLOCKS = {"PWR": (PINK, "power in"), "CAM": (SKY, "camera supply"), "ETH": (YELLOW, "Ethernet and USB"), "COD": (GREEN, "codec"),
          "AMP": (ORANGE, "amplifiers"), "PI": (RED, "Pi header, beacon, button")}


def font(size):
    return ImageFont.load_default(size * SMOOTH)


def lighter(colour, by=0.38):
    return tuple(round(v + (255 - v) * by) for v in colour)


def bounds(ref):
    b = layout.box(ref)
    return b.bounds if hasattr(b, "bounds") else b


def middle(ref):
    b = bounds(ref)
    return (b[0] + b[2]) / 2, (b[1] + b[3]) / 2


def inside(window):
    return [r for r in layout.PLACE if window[0] < middle(r)[0] < window[2] and window[1] < middle(r)[1] < window[3]]


def colours(*groups):
    """{net: colour} from (colour, first letters, ...) groups."""
    return {n: c for c, *starts in groups for n in spec.nets() if n.startswith(tuple(starts))}


class Canvas:
    def __init__(self, window, width):
        self.window, self.scale = window, width * SMOOTH / (window[2] - window[0])
        self.image = Image.new("RGB", (width * SMOOTH, round((window[3] - window[1]) * self.scale)), EMPTY)
        self.draw = ImageDraw.Draw(self.image)

    def at(self, point):
        return (point[0] - self.window[0]) * self.scale, (self.window[3] - point[1]) * self.scale

    def fill(self, shape, colour):
        for p in rl.polygons(shape):
            if p.interiors:
                mask = Image.new("L", self.image.size, 0)
                pen = ImageDraw.Draw(mask)
                pen.polygon([self.at(q) for q in p.exterior.coords], fill=255)
                for ring in p.interiors:
                    pen.polygon([self.at(q) for q in ring.coords], fill=0)
                self.image.paste(colour, (0, 0), mask)
            else:
                self.draw.polygon([self.at(q) for q in p.exterior.coords], fill=colour)

    def name(self, text, point, size=15):
        self.draw.text(self.at(point), text, font=font(size), fill=INK, anchor="mm", stroke_width=3 * SMOOTH, stroke_fill=EMPTY)


def copper_view(board, window, width, colour, layer=1, names=()):
    """Copper of one layer. Nets in `colour` stand out, pads are lighter than tracks, holes are black."""
    routes, copper = board
    c = Canvas(window, width)
    plain = lambda net: colour.get(net, GROUND if net == "GND" else OTHER)
    for net, shape in sorted(copper[layer], key=lambda s: 0 if s[0] == "GND" else 2 if s[0] in colour else 1):
        c.fill(clip_by_rect(shape, *window), plain(net))
    near = box(*window).buffer(1)
    for ref in layout.PLACE:
        for pad in layout.pads(ref):
            shape = rl.shape_of(pad)
            if layer == 1 and shape.intersects(near):
                c.fill(shape, lighter(plain(cc.net_of(ref, pad[0]))))
            if pad[7] and shape.intersects(near):
                c.fill(Point(pad[1], pad[2]).buffer(0.5), (0, 0, 0))
    for _, x, y, _, hole in routes["vias"]:
        if near.contains(Point(x, y)):
            c.fill(Point(x, y).buffer(hole / 2), (0, 0, 0))
    for ref in names:
        c.name(ref, middle(ref))
    return c.image


def placement_view(window, width):
    c = Canvas(window, width)
    d = c.draw
    d.rounded_rectangle([*c.at((0, layout.BOARD[1])), *c.at((layout.BOARD[0], 0))], round(3 * c.scale), fill=(40, 50, 47))
    a = layout.ANTENNA.bounds if hasattr(layout.ANTENNA, "bounds") else layout.ANTENNA
    d.rectangle([*c.at((a[0], a[3])), *c.at((a[2], a[1]))], outline=INK, width=2 * SMOOTH)
    c.name("Pi antenna below", ((a[0] + a[2]) / 2, (a[1] + a[3]) / 2), 14)
    for hole in layout.HOLES:
        c.fill(Point(hole).buffer(1.35), EMPTY)
    for ref in layout.PLACE:
        b = bounds(ref)
        d.rectangle([*c.at((b[0], b[3])), *c.at((b[2], b[1]))], fill=BLOCKS[spec.PARTS[ref]["block"]][0], outline=EMPTY, width=SMOOTH)
        if min(b[2] - b[0], b[3] - b[1]) * c.scale > 18 * SMOOTH and font(13).getlength(ref) < (b[2] - b[0]) * c.scale:
            d.text(c.at(middle(ref)), ref, font=font(13), fill=(15, 15, 15), anchor="mm")
    return c.image


def paste_view(folder, window, width):
    c = Canvas(window, width)
    for file, colour in ((cg.MASK, BARE), (cg.PASTE, PASTE)):
        for shape in cg.gerber(Path(folder) / file):
            c.fill(shape, colour)
    return c.image


def save(path, panels, legend, titles=()):
    """Panels side by side, titles above, legend below."""
    gap, top = 14 * SMOOTH, 30 * SMOOTH if titles else 0
    width, height = sum(p.width for p in panels) + gap * (len(panels) - 1), max(p.height for p in panels)
    rows, x = [[]], 0
    for colour, text in legend:
        need = font(15).getlength(text) + 48 * SMOOTH
        if x + need > width:
            rows.append([])
            x = 0
        rows[-1].append((x, colour, text))
        x += need
    sheet = Image.new("RGB", (width, top + height + (12 + 28 * len(rows)) * SMOOTH), PAPER)
    d, x = ImageDraw.Draw(sheet), 0
    for i, p in enumerate(panels):
        if titles:
            d.text((x, 4 * SMOOTH), titles[i], font=font(17), fill=(25, 25, 25))
        sheet.paste(p, (x, top))
        x += p.width + gap
    for i, row in enumerate(rows):
        y = top + height + (12 + 28 * i) * SMOOTH
        for x, colour, text in row:
            d.rounded_rectangle([x, y + 2 * SMOOTH, x + 22 * SMOOTH, y + 18 * SMOOTH], 4 * SMOOTH, fill=colour)
            d.text((x + 30 * SMOOTH, y + 10 * SMOOTH), text, font=font(15), fill=(25, 25, 25), anchor="lm")
    small = sheet.resize((sheet.width // SMOOTH, sheet.height // SMOOTH), Image.LANCZOS)
    small.quantize(230, dither=Image.Dither.NONE).save(path, optimize=True)
    print(path.name, small.size, path.stat().st_size)


def main():
    folder, wanted = sys.argv[1], sys.argv[2:]
    out = HERE / "evidence" / "eye"
    out.mkdir(parents=True, exist_ok=True)
    board = rl.load(folder)
    rest = [(GROUND, "ground"), (OTHER, "other nets")]
    whole = (0, 0, *layout.BOARD)

    def view(window, width, colour, names=None, layer=1):
        return copper_view(board, window, width, colour, layer, inside(window) if names is None else names)

    pictures = {
        "1-boost": lambda: ([view((2.5, 5.5, 20.5, 23.5), 900, {"CAM_SW": RED, "+12V": ORANGE, "CAM_5V": SKY, "CAM_FB": PINK, "+5V": GREEN, "CAM_ILIM": YELLOW},
                                  ["U2", "U3", "L1", "D2", "C5", "C6", "C7", "C8", "C9", "R8", "R9", "R10"])],
                            [(RED, "switching node"), (ORANGE, "12 V"), (SKY, "camera 5 V"), (PINK, "feedback"), (YELLOW, "current limit"), (GREEN, "5 V")] + rest),
        "2-shunt": lambda: ([view((8.5, 34.0, 23.5, 43.0), 900, {"VBUS_F": ORANGE, "+5V": GREEN, "INA_P": RED, "INA_N": SKY, "+3V3": YELLOW},
                                  ["R3", "R4", "R5", "C1", "U1", "C2"])],
                            [(ORANGE, "before the shunt"), (GREEN, "5 V, after it"), (RED, "sense +"), (SKY, "sense -"), (YELLOW, "3.3 V")] + rest),
        "3-power-in": lambda: ([view((2.0, 36.0, 21.0, 56.5), 520, {"VBUS_IN": RED, "VBUS_F": ORANGE, "+5V": GREEN}, ["J1", "F1", "D1", "C3", "R3"]),
                                view((38.0, 0.0, 48.0, 10.8), 520, {"USB_DP": SKY, "USB_DN": SKY, "ETH_5V": ORANGE}, ["J6", "D5"])],
                               [(RED, "USB-C 5 V"), (ORANGE, "after the fuse, and Ethernet 5 V"), (GREEN, "5 V"), (SKY, "USB pair")] + rest,
                               ["USB-C input", "USB to the Pi"]),
        "4-head-cables": lambda: ([view((28.5, 45.7, 38.5, 56.5), 420, {**colours((SKY, "CAM_T"), (PINK, "CAM_R")), "CAM_V": ORANGE}, ["J4", "D3", "C10"]),
                                   view((38.5, 44.0, 58.5, 56.5), 672, {**colours((RED, "SPK"), (PINK, "MIC")), "+5V": GREEN, "+3V3A": YELLOW},
                                        ["J5", "D8", "D9", "D10", "D11"])],
                                  [(ORANGE, "camera supply"), (SKY, "camera pair out"), (PINK, "camera pair in, and microphones"), (RED, "speakers"),
                                   (GREEN, "5 V"), (YELLOW, "codec 3.3 V")] + rest, ["Camera", "Audio"]),
        "5-planes": lambda: ([view(whole, 560, {"GND": PLANE}, (), 2), view(whole, 560, {"+5V": GREEN}, (), 3)],
                             [(PLANE, "ground"), (GREEN, "5 V"), (OTHER, "other nets, and the six screw holes")], ["Layer 2", "Layer 3"]),
        "6-codec": lambda: ([view((42.0, 27.6, 64.6, 47.2), 1000, {**colours((SKY, "COD_", "I2S_", "MCLK", "OSC_OUT"), (PINK, "MIC"), (GREEN, "LOUT"), (RED, "SCL", "SDA")),
                                                                   "+3V3A": ORANGE, "+1V8": YELLOW})],
                            [(SKY, "clocks and data"), (RED, "I2C"), (PINK, "microphones"), (GREEN, "line outputs"), (ORANGE, "codec 3.3 V"), (YELLOW, "codec 1.8 V")] + rest),
        "7-ethernet": lambda: ([view((35.5, 4.0, 55.0, 24.0), 960, {**colours((RED, "ETH_X1", "ETH_X2"), (SKY, "USB_"), (PINK, "MDI")),
                                                                    "ETH_5V": ORANGE, "ETH_3V3": YELLOW, "ETH_1V0": GREEN})],
                               [(RED, "crystal"), (SKY, "USB pair"), (PINK, "Ethernet pairs"), (ORANGE, "5 V"), (YELLOW, "3.3 V"), (GREEN, "1.05 V")] + rest),
        "8-pairs": lambda: ([view((19.0, 11.0, 42.0, 56.5), 640, colours((SKY, "MDI0"), (PINK, "MDI1"), (ORANGE, "CAM_T"), (RED, "CAM_R")), ["U9", "D6", "D7", "T1", "J4"])],
                            [(SKY, "pair 0"), (PINK, "pair 1"), (ORANGE, "camera pair out"), (RED, "camera pair in")] + rest),
        "9-amplifiers": lambda: ([view((36.0, 28.6, 51.0, 50.6), 900, {**colours((RED, "AMPL_O", "AMPR_O"), (ORANGE, "SPK"), (SKY, "LOUT"),
                                                                                (PINK, "AMPL_IN", "AMPR_IN", "AMPL_C", "AMPR_C", "AMPL_BYP", "AMPR_BYP")), "+5V": GREEN})],
                                 [(SKY, "from the codec"), (PINK, "amplifier inputs"), (RED, "amplifier outputs"), (ORANGE, "speaker lines"), (GREEN, "5 V")] + rest),
        "10-placement": lambda: ([placement_view((-1, -2, 66, 58), 1000)], list(BLOCKS.values())),
        "11-paste": lambda: ([paste_view(folder, whole, 1000)], [(PASTE, "paste"), (BARE, "open in the solder mask, no paste")]),
    }
    unknown = set(wanted) - set(pictures)
    if unknown:
        sys.exit("no such picture: " + ", ".join(sorted(unknown)))
    for name, make in pictures.items():
        if not wanted or name in wanted:
            save(out / (name + ".png"), *make())


if __name__ == "__main__":
    main()
