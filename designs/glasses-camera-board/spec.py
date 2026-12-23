"""Camera board (right arm): every part, every pin, every net.

    python spec.py          check it and print a summary
    python spec.py --json   dump it for the drawing scripts

Circuit around the RV1103G1 follows the public Luckfox Pico Mini schematic.
"""

import json
import sys
from collections import OrderedDict, defaultdict

NC = "NC"
BOARD = (50.0, 14.4)

# LCSC number -> (EasyEDA library name, manufacturer, manufacturer part, package,
#                 pin numbers of the library symbol, area on the board in mm2)
LIB = {}


def lib(lcsc, name, maker, mpn, package, pins, area):
    LIB[lcsc] = (name, maker, mpn, package, tuple(str(p) for p in pins), area)


def run(n):
    return range(1, n + 1)


lib("C5307358", "RV1103G1", "Rockchip", "RV1103G1", "QFN-88 9x9", run(89), 100)
lib("C570857", "EA3036CQBR", "Everanalog", "EA3036CQBR", "WQFN-20 3x3", run(21), 16)
lib("C88868", "W25N01GVZEIG_C88868", "Winbond", "W25N01GVZEIG", "WSON-8 6x8", run(9), 56)
lib("C585350", "1040310811", "Molex", "1040310811", "microSD push-pull 1.42 mm", run(14), 154)
lib("C2919499", "0.5K-HX-24PWB", "HDGC", "0.5K-HX-24PWB", "FFC 24 x 0.5", run(26), 70)
lib("C5362168", "05B20L10P", "HanElectricity", "05B20L10P", "FFC 10 x 0.5", run(12), 43)
lib("C165948", "TYPE-C-31-M-12", "HRO", "TYPE-C-31-M-12", "USB-C 16P",
    ["A1B12", "A4B9", "B8", "A5", "B7", "A6", "A7", "B6", "A8", "B5", "B4A9", "B1A12", 1, 2, 3, 4], 72)
lib("C7519", "USBLC6-2SC6_C7519", "STMicroelectronics", "USBLC6-2SC6", "SOT-23-6", run(6), 10)
lib("C33002", "TPS3700DDCR", "Texas Instruments", "TPS3700DDCR", "SOT-23-6", run(6), 10)
lib("C882783", "LP5907SNX-2.8/NOPB", "Texas Instruments", "LP5907SNX-2.8/NOPB", "X2SON-4 1x1", run(5), 2.5)
lib("C139378", "LP5907SNX-1.8/NOPB", "Texas Instruments", "LP5907SNX-1.8/NOPB", "X2SON-4 1x1", run(5), 2.5)
lib("C2867150", "TLV75512PDQNR", "Texas Instruments", "TLV75512PDQNR", "X2SON-4 1x1", run(5), 2.5)
lib("C481302", "ZTS6216", "Zilltek", "ZTS6216", "MEMS 2.75x1.85", run(4), 8)
lib("C967633", "LSM6DS3TR-C", "STMicroelectronics", "LSM6DS3TR-C", "LGA-14 2.5x3", run(14), 12)
lib("C393942", "TS24CA", "SHOU HAN", "TS24CA", "side switch 4.7x3.5", run(4), 18)
lib("C2875806", "PNM3FD20V1E", "Prisemi", "PNM3FD20V1E", "DFN1006-3", run(3), 1.5)
lib("C27636108", "RB521S30T1G-DW", "DOWO", "RB521S30T1G-DW", "SOD-523", run(2), 2)
lib("C5265838", "HY24MSMD2016FA1R30", "Huiyuan", "HY24MSMD2016FA1R30", "2016 24 MHz 12 pF", run(4), 5)
lib("C97017", "WPN201610U1R5MT", "Sunlord", "WPN201610U1R5MT", "0806 1.5 uH 2 A", run(2), 4)
lib("C20613596", "XL-1005UWC_C20613596", "Xinglight", "XL-1005UWC", "0402 white LED", run(2), 1.2)
lib("C25503345", "XL-1005SURC", "Xinglight", "XL-1005SURC", "0402 red LED", run(2), 1.2)

R = {"0R": "C17168", "1R": "C25086", "22R": "C25092", "100R": "C25076", "240R 1%": "C25094",
     "330R": "C25104", "1k": "C11702", "4.7k": "C25900", "5.1k": "C25905", "6.04k 1%": "C25913",
     "9.1k 1%": "C25926", "10k": "C25744", "40.2k 1%": "C25893", "47k 1%": "C25792",
     "75k 1%": "C25798", "100k 1%": "C25741", "300k 1%": "C25774", "200k 1%": "C25764",
     "620k 1%": "C270590", "1M": "C26083"}
C = {"18pF": "C1549", "220pF": "C1530", "1nF": "C1523", "100nF": "C1525", "1uF": "C52923",
     "2.2uF": "C12530", "4.7uF": "C23733", "10uF": "C15525", "10uF 10V 0603": "C19702"}
for value, code in R.items():
    lib(code, value, "UNI-ROYAL", value, "0402 resistor", run(2), 1.2)
for value, code in C.items():
    big = "0603" in value
    lib(code, value, "Samsung/FH", value, "0603" if big else "0402", run(2), 2.5 if big else 1.2)

# A is the chip side (towards the outer wall), B the head side.
PARTS = OrderedDict()
COUNT = defaultdict(int)


def part(prefix, lcsc, value, pins, why="", side="A", fit=True):
    COUNT[prefix] += 1
    ref = "%s%d" % (prefix, COUNT[prefix])
    PARTS[ref] = {"lcsc": lcsc, "name": LIB[lcsc][0] if lcsc else "TESTPAD", "value": value,
                  "pins": OrderedDict((str(k), v) for k, v in pins.items()),
                  "why": why, "side": side, "fit": fit}
    return ref


def res(value, a, b, why="", side="A"):
    part("R", R[value], value, {1: a, 2: b}, why, side)


def cap(value, a, b="GND", why="", side="A"):
    part("C", C[value], value, {1: a, 2: b}, why, side)


def pad(net, why="", side="A"):
    part("TP", None, net, {1: net}, why, side)


# --- RV1103G1 ----------------------------------------------------------------
soc = {
    1: "MCLK_SOC", 2: "CAM_RST", 3: "CAM_ON", 4: "CAM_SCL", 5: "CAM_SDA", 6: "+0V9",
    7: "+3V3", 8: "SD_DET", 9: "SD_D1", 10: "SD_D0", 11: "SD_CLK_SOC", 12: "SD_CMD", 13: "SD_D3",
    14: "SD_D2", 15: "VCAM_SENSE", 16: "RECOVERY", 17: "AVDD_USB", 18: "USB_DM", 19: "USB_DP",
    20: "+3V3", 21: NC, 22: "CODEC_VCM", 23: "+1V8_CODEC", 24: "MIC0_IN", 25: "MICBIAS",
    26: "MIC1_IN", 27: "+3V3", 28: "FSPI_D3", 29: "FSPI_D0", 30: "FSPI_D1", 31: "FSPI_D2",
    32: "FSPI_CS", 33: "FSPI_CLK_SOC", 34: "+1V8", 35: "+1V8", 36: "+0V9", 37: "DRAM_ZQ",
    38: "+1V8", 39: "+0V9", 40: "+1V8", 41: "GND", 42: NC, 43: "+3V3", 44: "+0V9", 45: "XIN",
    46: "XOUT_SOC", 47: "+1V8", 48: "STATUS_LED", 49: "UART2_TX_SOC", 50: "UART2_RX_SOC",
    51: "+3V3", 52: "IMU_INT", 53: "USB_SENSE", 54: "IMU_SCL", 55: "IMU_SDA", 56: "LINK_IO",
    57: "LINK_TX", 58: "+0V9", 59: "+3V3", 66: "+1V8", 67: NC, 68: NC, 69: NC, 70: NC,
    71: "+3V3", 72: "FEPHY_REXT", 73: "+0V9", 74: "+0V9", 75: "+0V9", 82: "CSI_D1_N",
    83: "CSI_D1_P", 84: "CSI_CLK_N", 85: "CSI_CLK_P", 86: "CSI_D0_N", 87: "CSI_D0_P",
    88: "AVDD_MIPI", 89: "GND",
}
for n in list(range(60, 66)) + list(range(76, 82)):
    soc[n] = NC
part("U", "C5307358", "RV1103G1", OrderedDict(sorted(soc.items())), "Camera computer")

# --- Regulator ----------------------------------------------------------------
part("U", "C570857", "EA3036C", {
    1: "GND", 2: "FB_1V8", 3: "FB_0V9", 4: "GND", 5: "GND", 6: "LX_0V9", 7: "VCAM", 8: "EN_0V9",
    9: "EN_3V3", 10: "VCAM", 11: "LX_3V3", 12: "GND", 13: "GND", 14: "FB_3V3", 15: "GND",
    16: "VCAM", 17: "GND", 18: "EN_1V8", 19: "VCAM", 20: "LX_1V8", 21: "GND",
}, "Three bucks: 3.3, 0.9, 1.8 V")
for lx, rail, fb, top, bottom in (("LX_3V3", "+3V3", "FB_3V3", "40.2k 1%", "9.1k 1%"),
                                  ("LX_0V9", "+0V9", "FB_0V9", "47k 1%", "100k 1%"),
                                  ("LX_1V8", "+1V8", "FB_1V8", "200k 1%", "100k 1%")):
    part("L", "C97017", "1.5uH", {1: lx, 2: rail})
    res(top, rail, fb)
    res(bottom, fb, "GND")
    cap("220pF", rail, fb, "feed-forward")
for _ in range(3):
    cap("10uF 10V 0603", "VCAM", why="regulator input")
cap("1uF", "VCAM", why="regulator VCC")
for value in ("4.7uF", "4.7uF"):
    cap(value, "+3V3")
for value in ("10uF", "10uF"):
    cap(value, "+0V9")
for value in ("4.7uF", "10uF"):
    cap(value, "+1V8")
cap("10uF", "+3V3")
cap("100nF", "+3V3")
res("200k 1%", "VCAM", "EN_3V3", "third to start")
cap("100nF", "EN_3V3")
res("10k", "VCAM", "EN_0V9", "first to start")
res("100k 1%", "VCAM", "EN_1V8", "second to start")
cap("100nF", "EN_1V8")

# --- Decoupling at the chip ----------------------------------------------------
# CPU pin 74, then the other 0.9 V pins
for value in ("10uF", "1uF", "100nF"):
    cap(value, "+0V9", why="pin 74")
for value in ("10uF",) * 3 + ("1uF",) * 2 + ("100nF",) * 4:
    cap(value, "+0V9", why="pins 6,36,39,44,58,73,75")
for value in ("10uF", "10uF", "1uF", "100nF"):
    cap(value, "+1V8", why="memory pins 34,35,40")
for value in ("1uF", "100nF"):
    cap(value, "+1V8", why="pin 38")
for pin in (47, 66):
    cap("100nF", "+1V8", why="pin %d" % pin)
for pin in (7, 20, 27, 43, 51, 59, 71):
    cap("100nF", "+3V3", why="pin %d" % pin)
res("1R", "+1V8", "AVDD_USB")
cap("100nF", "AVDD_USB", why="pin 17")
res("1R", "+1V8", "AVDD_MIPI")
cap("100nF", "AVDD_MIPI", why="pin 88")
res("240R 1%", "DRAM_ZQ", "GND", "memory reference")
res("6.04k 1%", "FEPHY_REXT", "GND", "Ethernet reference")

# --- Crystal -------------------------------------------------------------------
part("Y", "C5265838", "24MHz", {1: "XIN", 2: "GND", 3: "XOUT", 4: "GND"})
res("22R", "XOUT_SOC", "XOUT")
res("1M", "XOUT_SOC", "XIN")
cap("18pF", "XIN")
cap("18pF", "XOUT")

# --- SPI NAND ------------------------------------------------------------------
part("U", "C88868", "W25N01GVZEIG", {
    1: "FSPI_CS", 2: "FSPI_D1", 3: "FSPI_D2", 4: "GND", 5: "FSPI_D0", 6: "FSPI_CLK",
    7: "FSPI_D3", 8: "+3V3", 9: "GND"}, "System flash")
res("22R", "FSPI_CLK_SOC", "FSPI_CLK")
res("10k", "+3V3", "FSPI_D2")
res("10k", "+3V3", "FSPI_D3")
cap("1uF", "+3V3", why="flash")
cap("100nF", "+3V3", why="flash")

# --- microSD --------------------------------------------------------------------
part("J", "C585350", "microSD", {
    1: "SD_D2", 2: "SD_D3", 3: "SD_CMD", 4: "+3V3", 5: "SD_CLK", 6: "GND", 7: "SD_D0",
    8: "SD_D1", 9: "GND", 10: "GND", 11: "SD_CD", 12: "GND", 13: "GND", 14: "GND",
}, "11/12 are the card switch, closed with a card in", side="B")
res("22R", "SD_CLK_SOC", "SD_CLK")
res("100R", "SD_CD", "SD_DET")
cap("10uF", "+3V3", why="card", side="B")
cap("100nF", "+3V3", why="card", side="B")

# --- Recovery, console, status light ---------------------------------------------
res("10k", "+1V8", "RECOVERY", "pin 16 must be pulled up")
cap("1nF", "RECOVERY")
res("100R", "RECOVERY", "RECOVERY_PAD")
pad("RECOVERY_PAD", "short to GND while plugging in: load over USB")
res("100R", "UART2_TX_SOC", "CONSOLE_TX")
res("100R", "UART2_RX_SOC", "CONSOLE_RX")
pad("CONSOLE_TX")
pad("CONSOLE_RX")
res("1k", "STATUS_LED", "STATUS_A")
part("D", "C25503345", "red", {1: "GND", 2: "STATUS_A"}, "status light")

# --- Recording light and camera interlock -----------------------------------------
res("330R", "VCAM", "LED_A", "sets the light current")
part("D", "C20613596", "white, at the window", {1: "LED_K", 2: "LED_A"},
     "recording light, on two wires beside the camera; Vf must be 3.1 V or less", fit=False)
pad("LED_A", "wire to the light")
pad("LED_K", "wire to the light")
part("Q", "C2875806", "PNM3FD20V1E", {1: "CAM_ON", 2: "GND", 3: "LED_K"},
     "gate, source, drain. Dark unless the camera is requested; open = LED_A at VCAM = camera off")
res("620k 1%", "LED_A", "WIN_HI", "window divider, top")
res("75k 1%", "WIN_HI", "WIN_LO", "window divider, middle")
res("100k 1%", "WIN_LO", "GND", "window divider, bottom")
part("U", "C33002", "TPS3700", {
    1: "CAM_EN", 2: "GND", 3: "WIN_HI", 4: "WIN_LO", 5: "VCAM", 6: "CAM_EN",
}, "holds CAM_EN low unless 1.8 V < LED voltage < 3.2 V")
cap("100nF", "VCAM", why="supervisor")
res("10k", "CAM_ON", "CAM_EN", "software request")
res("100k 1%", "CAM_EN", "GND")

# --- Camera supplies and connector -------------------------------------------------
for code, value, vin, out in (("C882783", "2.8V", "VCAM", "CAM_2V8"),
                              ("C139378", "1.8V", "VCAM", "CAM_1V8"),
                              ("C2867150", "1.2V", "+1V8", "CAM_1V2")):
    part("U", code, value, {1: out, 2: "GND", 3: "CAM_EN", 4: vin, 5: "GND"}, "camera " + value)
    cap("1uF", vin, why="LDO in")
    cap("1uF", out, why="LDO out")
cam = {n: NC for n in (1, 2, 13, 14, 15, 16)}
cam.update({3: "CAM_PWDN", 4: "CAM_RST", 5: "CAM_SDA", 6: "CAM_SCL", 7: "GND", 8: "GND",
            9: "CSI_D0_N", 10: "CSI_D0_P", 11: "CSI_D1_N", 12: "CSI_D1_P", 17: "GND",
            18: "CSI_CLK_N", 19: "CSI_CLK_P", 20: "GND", 21: "MCLK", 22: "CAM_1V8",
            23: "CAM_1V2", 24: "CAM_2V8", 25: "GND", 26: "GND"})
part("J", "C2919499", "camera", OrderedDict(sorted(cam.items())),
     "GC2053 2053-50-V1; contact order to be checked on the real module", side="B")
res("22R", "MCLK_SOC", "MCLK")
res("4.7k", "CAM_1V8", "CAM_SCL")
res("4.7k", "CAM_1V8", "CAM_SDA")
res("10k", "CAM_PWDN", "GND", "power-down off")
part("R", R["0R"], "0R, not fitted", {1: "CAM_1V8", 2: "CAM_PWDN"}, "only if the module needs PWDN high", fit=False)
for rail in ("CAM_2V8", "CAM_1V8", "CAM_1V2"):
    cap("100nF", rail, why="at the connector", side="B")

# --- Sound ---------------------------------------------------------------------
part("U", "C139378", "1.8V codec", {1: "+1V8_CODEC", 2: "GND", 3: "+1V8", 4: "VCAM", 5: "GND"},
     "own quiet regulator for pin 23, starts after +1V8")
cap("1uF", "VCAM", why="LDO in")
cap("1uF", "+1V8_CODEC", why="LDO out")
cap("4.7uF", "+1V8_CODEC", why="pin 23")
cap("100nF", "+1V8_CODEC", why="pin 23")
cap("4.7uF", "CODEC_VCM", why="pin 22")
for n in (0, 1):
    part("MK", "C481302", "ZTS6216", {1: "MIC%d_OUT" % n, 2: "GND", 3: "GND", 4: "MICBIAS"},
         "microphone %d" % n)
    cap("100nF", "MICBIAS", why="at the microphone")
    cap("2.2uF", "MIC%d_OUT" % n, "MIC%d_IN" % n, "DC block")

# --- Motion sensor ----------------------------------------------------------------
part("U", "C967633", "LSM6DS3TR-C", {
    1: "GND", 2: "GND", 3: "GND", 4: "IMU_INT", 5: "+3V3", 6: "GND", 7: "GND", 8: "+3V3",
    9: NC, 10: NC, 11: NC, 12: "+3V3", 13: "IMU_SCL", 14: "IMU_SDA"}, "I2C address 0x6A", side="B")
res("4.7k", "+3V3", "IMU_SCL", side="B")
res("4.7k", "+3V3", "IMU_SDA", side="B")
cap("100nF", "+3V3", why="VDD", side="B")
cap("100nF", "+3V3", why="VDDIO", side="B")

# --- USB ------------------------------------------------------------------------
part("J", "C165948", "USB-C", {
    "A1B12": "GND", "B1A12": "GND", "A4B9": "VBUS", "B4A9": "VBUS", "A5": "CC1", "B5": "CC2",
    "A6": "USB_CON_DP", "B6": "USB_CON_DP", "A7": "USB_CON_DM", "B7": "USB_CON_DM",
    "A8": NC, "B8": NC, 1: "GND", 2: "GND", 3: "GND", 4: "GND"}, "data and charging", side="B")
res("5.1k", "CC1", "GND", side="B")
res("5.1k", "CC2", "GND", side="B")
part("U", "C7519", "USBLC6-2SC6", {1: "USB_CON_DM", 2: "GND", 3: "USB_CON_DP", 4: "USB_DP",
                                    5: "VBUS", 6: "USB_DM"}, "ESD", side="B")
cap("2.2uF", "VBUS", why="USB", side="B")
res("200k 1%", "VBUS", "USB_SENSE")
res("300k 1%", "USB_SENSE", "GND")

# --- VCAM sense, LINK, record button --------------------------------------------
res("200k 1%", "VCAM", "VCAM_SENSE")
res("100k 1%", "VCAM_SENSE", "GND")
cap("1nF", "VCAM_SENSE")
part("Q", "C2875806", "PNM3FD20V1E", {1: "+3V3", 2: "LINK_IO", 3: "LINK"}, "gate, source, drain")
res("4.7k", "+3V3", "LINK_IO")
part("D", "C27636108", "RB521S30", {1: "LINK_TX", 2: "LINK_IO"}, "TX can only pull low (1 = cathode)")
part("SW", "C393942", "record", {1: "BTN", 2: "GND", 3: NC, 4: NC}, "side press, top edge")
res("330R", "LINK", "BTN")

# --- Harness, speaker, motion IRQ, test pads -------------------------------------
part("J", "C5362168", "harness", {
    1: "VBUS", 2: "VBUS", 3: "GND", 4: "GND", 5: "GND", 6: "VCAM", 7: "VCAM",
    8: "SPK_R_P", 9: "SPK_R_N", 10: "LINK", 11: "GND", 12: "GND"}, "to the left arm", side="B")
for net in ("SPK_R_P", "SPK_R_N"):
    pad(net, "right speaker wire")
for net in ("VCAM", "+3V3", "+0V9", "+1V8", "+1V8_CODEC", "CAM_2V8", "CAM_1V8", "CAM_1V2",
            "CAM_EN", "VBUS", "LINK", "GND", "GND"):
    pad(net, "test", side="B")

# pin -> net that must be there
SUPPLY = {
    "U1": {6: "+0V9", 7: "+3V3", 17: "AVDD_USB", 20: "+3V3", 23: "+1V8_CODEC", 27: "+3V3",
           34: "+1V8", 35: "+1V8", 36: "+0V9", 38: "+1V8", 39: "+0V9", 40: "+1V8", 41: "GND",
           43: "+3V3", 44: "+0V9", 47: "+1V8", 51: "+3V3", 58: "+0V9", 59: "+3V3", 66: "+1V8",
           71: "+3V3", 73: "+0V9", 74: "+0V9", 75: "+0V9", 88: "AVDD_MIPI", 89: "GND"},
}


def nets():
    out = defaultdict(list)
    for ref, p in PARTS.items():
        for pin, net in p["pins"].items():
            if net != NC:
                out[net].append("%s.%s" % (ref, pin))
    return dict(sorted(out.items()))


def window():
    """LED voltage limits in volts that let the camera run: (low, high) for worst-case parts."""
    out = []
    for ref, tol in ((0.396, -0.01), (0.404, 0.01)):
        top, mid, bot = 620 * (1 + tol), 75 * (1 - tol), 100 * (1 - tol)
        total = top + mid + bot
        out.append((ref * total / (mid + bot), ref * total / bot))
    lows, highs = zip(*out)
    return (min(lows), max(lows)), (min(highs), max(highs))


def problems():
    bad = []
    for ref, p in PARTS.items():
        want = set(LIB[p["lcsc"]][4]) if p["lcsc"] else {"1"}
        if set(p["pins"]) != want:
            bad.append("%s: pins missing %s, extra %s" % (ref, sorted(want - set(p["pins"])),
                                                        sorted(set(p["pins"]) - want)))
    for net, pins in nets().items():
        if len(pins) < 2:
            bad.append("net %s has one pin: %s" % (net, pins[0]))
    for lcsc in LIB:
        if not any(p["lcsc"] == lcsc for p in PARTS.values()):
            bad.append("library entry %s is not used" % lcsc)
    for ref, want in SUPPLY.items():
        for pin, net in want.items():
            if PARTS[ref]["pins"][str(pin)] != net:
                bad.append("%s.%s should be on %s" % (ref, pin, net))
    # every supply net has a source and at least one capacitor
    sources = {"+3V3": "L", "+0V9": "L", "+1V8": "L", "+1V8_CODEC": "U", "CAM_2V8": "U",
               "CAM_1V8": "U", "CAM_1V2": "U", "VCAM": "J", "VBUS": "J"}
    for net, prefix in sources.items():
        refs = [x.split(".")[0] for x in nets().get(net, [])]
        if not any(r.startswith(prefix) for r in refs):
            bad.append("%s has no source" % net)
        if not any(r.startswith("C") for r in refs):
            bad.append("%s has no capacitor" % net)
    (_, low_max), (high_min, high_max) = window()
    if not low_max < 2.4:
        bad.append("lower light threshold too close to a working LED")
    if not high_max < 3.4 * 795 / 795.33:
        bad.append("open LED would not be seen at 3.4 V")
    if not high_min >= 3.09:
        bad.append("a working LED could be rejected")
    return bad


def main():
    if "--json" in sys.argv:
        print(json.dumps({"parts": PARTS, "lib": {k: v[:4] for k, v in LIB.items()}}, indent=1))
        return
    bad = problems()
    for line in bad:
        print("PROBLEM:", line)
    real = [p for p in PARTS.values() if p["lcsc"]]
    print("%d parts (%d not fitted), %d test and wire pads, %d nets, %d LCSC numbers" % (
        len(real), sum(not p["fit"] for p in real), len(PARTS) - len(real), len(nets()), len(LIB)))
    area = defaultdict(float)
    for ref, p in PARTS.items():
        if p["fit"]:
            area[p["side"]] += LIB[p["lcsc"]][5] if p["lcsc"] else 1.8
    total = BOARD[0] * BOARD[1]
    for side in "AB":
        print("side %s: %.0f mm2 of parts with margins, %.0f %% of %.0f mm2" % (
            side, area[side], 100 * area[side] / total, total))
    low, high = window()
    print("camera allowed for LED voltage above %.2f-%.2f V and below %.2f-%.2f V" % (low + high))
    print("check: %s" % ("FAILED" if bad else "no problems"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
