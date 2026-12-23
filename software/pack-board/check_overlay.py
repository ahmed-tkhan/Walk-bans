"""Compare the overlay with the board: pins, addresses, supplies, clock and shunt.

    python software/pack-board/check_overlay.py bcm2710-rpi-zero-2-w.dtb

The argument is the Pi's own device tree, from /boot/firmware on the Pi. The overlay is compiled and
applied to it the way the Pi does, and the result is compared with designs/pack-board/spec.py.
Needs the programs dtc and fdtoverlay.
"""

import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "designs" / "pack-board"))
import spec  # noqa: E402

HEADER = {2: 3, 3: 5, 4: 7, 5: 29, 6: 31, 7: 26, 8: 24, 9: 21, 10: 19, 11: 23, 12: 32, 13: 33, 14: 8, 15: 10, 16: 36,
          17: 11, 18: 12, 19: 35, 20: 38, 21: 40, 22: 15, 23: 16, 24: 18, 25: 22, 26: 37, 27: 13}     # GPIO: header pin
GPIOS = {"/pack-keys/button": ("gpios", "BTN", 1), "/pack-outputs/status": ("gpios", "STATUS", 0),
         "/pack-outputs/beacon": ("gpios", "BEACON", 0), "/pack-outputs/camera": ("gpios", "CAM_EN", 0),
         "/pack-outputs/amplifiers": ("gpios", "AMP_EN", 0), "codec@18": ("reset-gpios", "CODEC_RST_N", 1)}
SUPPLIES = {"IOVDD": 7, "AVDD": 25, "DRVDD": 18, "DVDD": 32}    # codec supply: pin of U6
VOLTS = {"+3V3": 3300000, "+3V3A": 3300000, "+1V8": 1800000}


def read_tree(blob):
    """{path: {property: bytes}} of a compiled device tree."""
    _, _, at, names = struct.unpack(">4I", blob[:16])
    tree, path = {}, []
    while True:
        token, = struct.unpack_from(">I", blob, at)
        at += 4
        if token == 1:
            end = blob.index(b"\0", at)
            path.append(blob[at:end].decode())
            tree["/".join(path) or "/"] = {}
            at = end + 4 & ~3
        elif token == 2:
            path.pop()
        elif token == 3:
            size, name = struct.unpack_from(">2I", blob, at)
            end = blob.index(b"\0", names + name)
            tree["/".join(path) or "/"][blob[names + name:end].decode()] = blob[at + 8:at + 8 + size]
            at += 8 + size + 3 & ~3
        elif token == 9:
            return tree


def cells(value):
    return struct.unpack(f">{len(value) // 4}I", value)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory() as folder:
        overlay, merged = Path(folder) / "pack.dtbo", Path(folder) / "merged.dtb"
        subprocess.run(["dtc", "-@", "-I", "dts", "-O", "dtb", "-o", str(overlay), str(HERE / "walk-bans-pack-overlay.dts")], check=True)
        subprocess.run(["fdtoverlay", "-i", sys.argv[1], "-o", str(merged), str(overlay)], check=True)
        tree = read_tree(merged.read_bytes())
    where = {cells(p["phandle"])[0]: path for path, p in tree.items() if "phandle" in p}
    symbol = {n: v.rstrip(b"\0").decode() for n, v in tree["/__symbols__"].items()}
    node = lambda end: next(p for p in tree if p.endswith(end))
    text = lambda path, name: tree[path][name].rstrip(b"\0").decode()
    number = lambda path, name: cells(tree[path][name])[0]
    results = []

    def check(what, got, want):
        results.append(got == want)
        print(f"  {'ok  ' if got == want else 'WRONG'} {what}: {got}" + ("" if got == want else f", expected {want}"))

    header, chip = ({int(pin): net for pin, net in spec.PARTS[ref]["pins"].items()} for ref in ("J2", "U6"))
    codec, monitor, card = node("codec@18"), node("current-monitor@40"), symbol["sound"]
    for path, (prop, net, low) in GPIOS.items():
        bank, pin, flag = cells(tree[node(path)][prop])
        check(f"{path.split('/')[-1]} on GPIO{pin}, active {'low' if flag else 'high'}", (where[bank], header[HEADER[pin]], flag), (symbol["gpio"], net, low))
    pins = cells(tree[where[number(symbol["i2s"], "pinctrl-0")]]["brcm,pins"])
    check(f"I2S on GPIO{pins}", tuple(header[HEADER[p]] for p in pins), ("I2S_BCLK", "I2S_WCLK", "I2S_DOUT", "I2S_DIN"))
    for ref, path in (("U6", codec), ("U1", monitor)):
        check(f"{ref} I2C address", hex(number(path, "reg")), re.search(r"0x[0-9a-f]+", spec.PARTS[ref]["why"])[0])
        check(f"{ref} bus", path.rsplit("/", 1)[0], symbol["i2c1"])
    for name, pin in SUPPLIES.items():
        check(f"codec {name} on {chip[pin]}, µV", number(where[number(codec, name + "-supply")], "regulator-min-microvolt"), VOLTS[chip[pin]])
    check("shunt, µΩ", number(monitor, "shunt-resistor"), 1000 * int(re.match(r"(\d+)mR", spec.PARTS["R3"]["value"])[1]))
    dai = card + "/simple-audio-card,codec"
    check("codec clock, Hz", number(dai, "system-clock-frequency"), round(1e6 * float(spec.PARTS["X1"]["value"].removesuffix("MHz"))))
    check("sound card's codec", where[number(dai, "sound-dai")], codec)
    check("sound card's Pi side", where[number(card + "/simple-audio-card,cpu", "sound-dai")], symbol["i2s_clk_consumer"])
    for role in ("bitclock", "frame"):
        check(f"{role} made by", where[number(card, f"simple-audio-card,{role}-master")], dai)
    for path in (card, symbol["i2s"], symbol["i2c1"]):
        check(f"{path} turned on", text(path, "status"), "okay")
    print(f"{results.count(False)} of {len(results)} wrong")
    return False in results


if __name__ == "__main__":
    sys.exit(main())
