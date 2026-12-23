"""Music board (left arm): every part, every pin, every net.

    python spec.py            check it and print a summary
    python spec.py --json     dump it for the drawing scripts

Module U1 is on the outer side of the board, everything else on the head side.
"""

import json
import sys
from collections import OrderedDict, defaultdict
from pathlib import Path

NC = "NC"

# LCSC number -> (EasyEDA library name, manufacturer, manufacturer part, package)
# Keys that do not start with "C" are not bought at JLCPCB.
LIB = {
    "MODULE": ("see module-footprint.json", "IOT747", "IDC777-1", "22.2x11.8 half holes"),
    "PAD": ("bare pad", "", "", "1 mm pad"),
    "C7717": ("TPA2012D2RTJR", "Texas Instruments", "TPA2012D2RTJR", "QFN-20 4x4"),
    "C5227677": ("not in EasyEDA library, draw VQFN-20", "Microchip", "ATTINY1626-MUR", "VQFN-20 3x3"),
    "C5142805": ("TPS7A0233DBVR", "Texas Instruments", "TPS7A0233DBVR", "SOT-23-5"),
    "C19725033": ("BQ25185DLHR", "Texas Instruments", "BQ25185DLHR", "WSON-10 2.2x2"),
    "C55136": ("SY6280AAC_C55136", "Silergy", "SY6280AAC", "SOT-23-5"),
    "C140921": ("DRV5032FADBZR", "Texas Instruments", "DRV5032FADBZR", "SOT-23"),
    "C110293": ("SKRTLAE010", "Alps Alpine", "SKRTLAE010", "side push 4.5x3.4"),
    "C262659": ("AFC01-S10FCA-00", "JUSHUO", "AFC01-S10FCA-00", "FPC 10P 0.5 mm"),
    "C25503345": ("XL-1005SURC", "XINGLIGHT", "XL-1005SURC", "0402"),
    "C54560803": ("HNTC-502F3950FB", "R+O", "HNTC-502F3950FB", "leaded bead, 5k B3950"),
    "C76815": ("MPZ1608S221ATA00", "TDK", "MPZ1608S221ATA00", "0603"),
}

# Short names for the 0402 passives.
R = {"560R": "C25126", "820R": "C25135", "1k": "C11702", "2.49k": "C25884", "8.2k": "C25924",
     "10k": "C25744", "18k": "C25762", "100k": "C25741", "1M": "C26083"}
C = {"1nF": "C1523", "4.7nF": "C1538", "6.8nF": "C1542", "100nF": "C1525", "1uF": "C52923", "10uF": "C15525"}
for value, number in R.items():
    LIB[number] = (value, "UNI-ROYAL", value + " 1%", "0402")
for value, number in C.items():
    LIB[number] = (value, "", value, "0402")

# Pins of every package, from tools/libpart.py and the data sheets (ATtiny: data sheet only).
PIN_COUNT = {"MODULE": 60, "PAD": 1, "C7717": 21, "C5227677": 21, "C5142805": 5, "C19725033": 11,
             "C55136": 5, "C140921": 3, "C110293": 5, "C262659": 12, "C25503345": 2,
             "C54560803": 2, "C76815": 2}

PARTS = OrderedDict()


def part(ref, lcsc, value, block, pins, why="", fit=True):
    if ref in PARTS:
        raise SystemExit("duplicate reference " + ref)
    PARTS[ref] = {
        "lcsc": lcsc, "name": LIB[lcsc][0], "value": value, "block": block,
        "pins": OrderedDict((str(k), v) for k, v in pins.items()), "why": why, "fit": fit,
    }


def res(ref, value, block, a, b, why=""):
    part(ref, R[value], value, block, {1: a, 2: b}, why)


def cap(ref, value, block, a, b="GND", why=""):
    part(ref, C[value], value, block, {1: a, 2: b}, why)


def pad(ref, net, why, block="PADS"):
    part(ref, "PAD", net, block, {1: net}, why)


# --- Charger and power path -------------------------------------------------
part("U2", "C19725033", "BQ25185", "PWR", {
    1: "VSYS", 2: "VBAT", 3: "STAT2", 4: "GND", 5: "GND", 6: "TS", 7: "ILIM", 8: "ISET",
    9: "STAT1", 10: "VBUS", 11: "GND"}, "4.2 V, 120 mA, input limit 500 mA; CE# low = enabled")
cap("C1", "1uF", "PWR", "VBUS", why="charger input, 25 V part")
cap("C2", "1uF", "PWR", "VBAT", why="cell pin")
cap("C3", "10uF", "PWR", "VSYS", why="system output")
res("R1", "18k", "PWR", "ILIM", "GND", "4.2 V and 500 mA input limit")
res("R2", "2.49k", "PWR", "ISET", "GND", "300/2490 = 120 mA")
res("R3", "820R", "PWR", "TS", "NTC", "moves the hot limit to 45 C")
part("TH1", "C54560803", "5k NTC B3950", "PWR", {1: "NTC", 2: "GND"}, "taped to the cell, on wires")
res("R4", "100k", "PWR", "VBUS", "VBUS_SENSE", "divide by 2")
res("R5", "100k", "PWR", "VBUS_SENSE", "GND", "also empties VBUS after unplugging")
res("R6", "1M", "PWR", "VBAT", "VBAT_SENSE", "divide by 2, 2 uA")
res("R7", "1M", "PWR", "VBAT_SENSE", "GND")
cap("C4", "100nF", "PWR", "VBAT_SENSE", why="ADC source")

# --- 3.3 V ------------------------------------------------------------------
part("U3", "C5142805", "3.3 V LDO", "PWR", {1: "VSYS", 2: "GND", 3: "VSYS", 4: NC, 5: "V3V3"})
cap("C5", "1uF", "PWR", "VSYS", why="LDO input")
cap("C6", "1uF", "PWR", "V3V3", why="LDO output")

# --- Camera supply ----------------------------------------------------------
part("U4", "C55136", "SY6280AAC", "CAM", {1: "VCAM", 2: "GND", 3: "CAM_ISET", 4: "CAM_EN", 5: "VSYS"})
res("R8", "8.2k", "CAM", "CAM_ISET", "GND", "6800/8200 = 0.83 A typical")
res("R9", "100k", "CAM", "CAM_EN", "GND", "camera off while PB0 floats")
cap("C7", "10uF", "CAM", "VSYS", why="switch input")
cap("C8", "10uF", "CAM", "VCAM", why="switch output")

# --- Controller -------------------------------------------------------------
part("U5", "C5227677", "ATtiny1626", "MCU", {
    1: "STAT1",        # PA2
    2: "STAT2",        # PA3
    3: "GND",
    4: "V3V3",
    5: "VBUS_SENSE",   # PA4
    6: "VBAT_SENSE",   # PA5
    7: "HALL",         # PA6
    8: "LED",          # PA7
    9: "MCU_RST",      # PB5
    10: "SYS_CTRL",    # PB4
    11: "MOD_TX",      # PB3, from the module
    12: "MCU_TX",      # PB2
    13: "AMP_EN",      # PB1
    14: "CAM_EN",      # PB0
    15: "BTN_DOWN",    # PC0
    16: "BTN_PLAY",    # PC1
    17: "BTN_UP",      # PC2
    18: "PLAYING",     # PC3
    19: "UPDI",        # PA0
    20: "LINK",        # PA1
    21: "GND"})
cap("C9", "100nF", "MCU", "V3V3", why="at the controller")
res("R10", "10k", "MCU", "LINK", "V3V3", "LINK pull-up")
res("R11", "1k", "MCU", "MCU_TX", "MOD_RX", "limits current into the module when it is off")
res("R12", "1k", "MCU", "MCU_RST", "MOD_RST", "limits current if RST# is pulled above 3.3 V")
res("R13", "100k", "MCU", "SYS_CTRL", "GND", "no pull inside the module")
part("U6", "C140921", "Hall switch", "MCU", {1: "V3V3", 2: "HALL", 3: "GND"}, "low near a magnet")
cap("C10", "100nF", "MCU", "V3V3", why="at the Hall switch")
for ref, net in (("SW1", "BTN_DOWN"), ("SW2", "BTN_PLAY"), ("SW3", "BTN_UP")):
    part(ref, "C110293", "side button", "MCU", {1: "GND", 2: net, 3: "GND", 4: "GND", 5: "GND"})
part("D1", "C25503345", "red", "MCU", {1: "GND", 2: "LED_A"}, "status light; pad 1 is the cathode")
res("R14", "1k", "MCU", "LED", "LED_A", "about 1.2 mA")

# --- Music module -----------------------------------------------------------
module = {n: NC for n in range(1, 61)}
module.update({n: "GND" for n in (1, 12, 18, 19, 21, 22, 27, 34, 35, 41, 51, 56, 58, 59, 60)})
module.update({4: "PLAYING", 10: "USB_N", 11: "USB_P", 13: "SYS_CTRL", 23: "PIO3", 30: "VSYS",
               31: "VSYS", 32: "V3V3", 36: "MOD_RST", 38: "MOD_TX", 39: "MOD_RX",
               42: "HPR_P", 43: "HPR_N", 44: "HPL_N", 45: "HPL_P"})
part("U1", "MODULE", "IDC777-1", "BT", module, "outer side; hand soldered")
cap("C11", "10uF", "BT", "VSYS", why="module VBAT")
cap("C12", "100nF", "BT", "VSYS", why="module VBAT")
cap("C13", "100nF", "BT", "V3V3", why="module VDD_PADS")
res("R15", "1k", "BT", "PIO3", "GND", "high at boot would factory reset the module")

# --- Audio: 30 kHz low-pass, high-pass, amplifier ---------------------------
FILTERS = (("L", "R16", "R17", "C14", "C15", "C16"), ("R", "R18", "R19", "C17", "C18", "C19"))
for ch, rp, rn, shunt, cp, cn in FILTERS:
    res(rp, "560R", "AMP", "HP%s_P" % ch, "F%s_P" % ch)
    res(rn, "560R", "AMP", "HP%s_N" % ch, "F%s_N" % ch)
    cap(shunt, "4.7nF", "AMP", "F%s_P" % ch, "F%s_N" % ch, "30 kHz low-pass")
    cap(cp, "6.8nF", "AMP", "F%s_P" % ch, "IN%s_P" % ch, "about 820 Hz high-pass")
    cap(cn, "6.8nF", "AMP", "F%s_N" % ch, "IN%s_N" % ch, "about 820 Hz high-pass")
part("U7", "C7717", "TPA2012D2", "AMP", {
    1: "GND", 2: "OUTL_P", 3: "VSYS", 4: "GND", 5: "OUTL_N", 6: NC, 7: "AMP_EN", 8: "AMP_EN",
    9: "VSYS", 10: NC, 11: "OUTR_N", 12: "GND", 13: "VSYS", 14: "OUTR_P", 15: "GND",
    16: "INR_P", 17: "INR_N", 18: "GND", 19: "INL_N", 20: "INL_P", 21: "GND"}, "G1 G0 = 00: 6 dB")
res("R20", "100k", "AMP", "AMP_EN", "GND", "amplifier off while PB1 floats")
cap("C20", "1uF", "AMP", "VSYS", why="PVDD pin 3")
cap("C21", "1uF", "AMP", "VSYS", why="PVDD pin 13")
cap("C22", "100nF", "AMP", "VSYS", why="AVDD pin 9")
cap("C23", "10uF", "AMP", "VSYS", why="amplifier bulk")
for i, (src, dst) in enumerate((("OUTL_P", "SPK_L_P"), ("OUTL_N", "SPK_L_N"),
                                ("OUTR_P", "SPK_R_P"), ("OUTR_N", "SPK_R_N"))):
    part("FB%d" % (i + 1), "C76815", "220R@100MHz", "AMP", {1: src, 2: dst})
    cap("C%d" % (24 + i), "1nF", "AMP", dst)

# --- Connector and pads -----------------------------------------------------
part("J1", "C262659", "harness", "CON", {
    1: "VBUS", 2: "VBUS", 3: "GND", 4: "GND", 5: "GND", 6: "VCAM", 7: "VCAM",
    8: "SPK_R_P", 9: "SPK_R_N", 10: "LINK", 11: NC, 12: NC}, "contacts 11, 12 hold it down")
for i, (net, why) in enumerate((
        ("VBUS", "wire harness"), ("GND", "wire harness"), ("VCAM", "wire harness"),
        ("SPK_R_P", "wire harness"), ("SPK_R_N", "wire harness"), ("LINK", "wire harness"),
        ("VBAT", "cell +"), ("GND", "cell -"), ("SPK_L_P", "left speaker"), ("SPK_L_N", "left speaker"),
        ("UPDI", "programming"), ("V3V3", "programming"), ("GND", "programming"),
        ("MOD_TX", "module serial"), ("MOD_RX", "module serial"), ("MOD_RST", "module reset"),
        ("USB_N", "module firmware"), ("USB_P", "module firmware"), ("VSYS", "test"))):
    pad("TP%d" % (i + 1), net, why)

# Every supply pin and the net it must be on.
SUPPLY = {
    "U1": {30: "VSYS", 31: "VSYS", 32: "V3V3"}, "U2": {10: "VBUS", 2: "VBAT", 1: "VSYS", 5: "GND", 11: "GND"},
    "U3": {1: "VSYS", 2: "GND", 5: "V3V3"}, "U4": {5: "VSYS", 2: "GND", 1: "VCAM"},
    "U5": {4: "V3V3", 3: "GND", 21: "GND"}, "U6": {1: "V3V3", 3: "GND"},
    "U7": {3: "VSYS", 9: "VSYS", 13: "VSYS", 4: "GND", 12: "GND", 18: "GND", 21: "GND"},
}
# Controller package pin -> port pin, VQFN-20, and the net that architecture.md gives each port pin.
PORT = {1: "PA2", 2: "PA3", 5: "PA4", 6: "PA5", 7: "PA6", 8: "PA7", 9: "PB5", 10: "PB4", 11: "PB3",
        12: "PB2", 13: "PB1", 14: "PB0", 15: "PC0", 16: "PC1", 17: "PC2", 18: "PC3", 19: "PA0", 20: "PA1"}
CONTRACT = {"PA0": "UPDI", "PA1": "LINK", "PA2": "STAT1", "PA3": "STAT2", "PA4": "VBUS_SENSE",
            "PA5": "VBAT_SENSE", "PA6": "HALL", "PA7": "LED", "PB0": "CAM_EN", "PB1": "AMP_EN",
            "PB2": "MCU_TX", "PB3": "MOD_TX", "PB4": "SYS_CTRL", "PB5": "MCU_RST",
            "PC0": "BTN_DOWN", "PC1": "BTN_PLAY", "PC2": "BTN_UP", "PC3": "PLAYING"}

# Rough board area of one part including clearance, mm2 (head side only, passives 1.6).
# Pads go on the outer side, behind and above the module. TH1 is not on the board.
AREA = {"C7717": 23, "C5227677": 14, "C5142805": 10, "C19725033": 8, "C55136": 10, "C140921": 10,
        "C110293": 19, "C262659": 42, "C25503345": 1.8, "C54560803": 0, "C76815": 3, "PAD": 0}
BOARD = (26.0, 14.4)
KEEPOUT = 8.0 * 4.44


def nets():
    out = defaultdict(list)
    for ref, p in PARTS.items():
        for pin, net in p["pins"].items():
            if net != NC:
                out[net].append("%s.%s" % (ref, pin))
    return dict(sorted(out.items()))


def module_problems():
    fp = json.loads((Path(__file__).parent / "module-footprint.json").read_text())
    pads = fp["pads"]
    bad = []
    if sorted(int(p["pad"]) for p in pads) != list(range(1, 61)):
        bad.append("footprint does not have pads 1 to 60")
    for i, a in enumerate(pads):
        for b in pads[i + 1:]:
            if (abs(a["x"] - b["x"]) < (a["width"] + b["width"]) / 2 - 1e-6
                    and abs(a["y"] - b["y"]) < (a["height"] + b["height"]) / 2 - 1e-6):
                bad.append("footprint pads %s and %s overlap" % (a["pad"], b["pad"]))
    return bad


def problems():
    bad = module_problems()
    for net, pins in nets().items():
        if len(pins) < 2:
            bad.append("net %s has one pin: %s" % (net, pins[0]))
    for ref, p in PARTS.items():
        want = {str(i) for i in range(1, PIN_COUNT.get(p["lcsc"], 2) + 1)}
        if set(p["pins"]) != want:
            bad.append("%s: pins listed %d, package has %d" % (ref, len(p["pins"]), len(want)))
    for ref, pins in SUPPLY.items():
        for pin, net in pins.items():
            if PARTS[ref]["pins"][str(pin)] != net:
                bad.append("%s.%d must be on %s" % (ref, pin, net))
    for pin, port in PORT.items():
        if PARTS["U5"]["pins"][str(pin)] != CONTRACT[port]:
            bad.append("%s is not on %s" % (port, CONTRACT[port]))
    groups = defaultdict(list)
    for ref in PARTS:
        head = ref.rstrip("0123456789")
        groups[head].append(int(ref[len(head):]))
    for prefix, numbers in groups.items():
        missing = sorted(set(range(1, max(numbers) + 1)) - set(numbers))
        if missing:
            bad.append("%s numbering has gaps: %s" % (prefix, missing))
    for lcsc in LIB:
        if not any(p["lcsc"] == lcsc for p in PARTS.values()):
            bad.append("library entry %s is not used" % lcsc)
    return bad


def area():
    return sum(AREA.get(p["lcsc"], 1.6) for ref, p in PARTS.items() if ref != "U1")


def main():
    if "--json" in sys.argv:
        print(json.dumps({"lib": LIB, "parts": PARTS, "nets": nets()}, indent=1))
        return
    bad = problems()
    bought = [p for p in PARTS.values() if p["lcsc"] != "PAD"]
    print("%d parts (%d pads extra), %d nets, %d LCSC numbers" % (
        len(bought), len(PARTS) - len(bought), len(nets()),
        len({p["lcsc"] for p in bought if p["lcsc"].startswith("C")})))
    usable = BOARD[0] * BOARD[1] - KEEPOUT
    print("head side: about %.0f mm2 of parts, %.0f mm2 usable (%.0f %%)" % (area(), usable, 100 * area() / usable))
    for line in bad:
        print("PROBLEM:", line)
    print("checks passed" if not bad else "%d problems" % len(bad))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
