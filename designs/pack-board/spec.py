"""Pack board: every part, every pin, every net.

This is the single source for the design. The parts table in
research/pack-board/parts.md is generated from it, the EasyEDA schematic is
drawn from it, and the netlist read back from EasyEDA is compared with it.

    python designs/pack-board/spec.py            check it and print a summary
    python designs/pack-board/spec.py --json     dump it for the drawing scripts
    python designs/pack-board/spec.py --write    refresh the tables in research/pack-board/parts.md
"""

import json
import sys
from collections import OrderedDict, defaultdict
from pathlib import Path

NC = "NC"

# LCSC number -> (EasyEDA library name, manufacturer, manufacturer part, package)
LIB = {
    # ICs
    "C87469": ("INA219AIDCNR", "Texas Instruments", "INA219AIDCNR", "SOT-23-8"),
    "C55136": ("SY6280AAC_C55136", "Silergy", "SY6280AAC", "SOT-23-5"),
    "C84817": ("MT3608", "Xi'an Aerosemi", "MT3608", "SOT-23-6"),
    "C2862740": ("TPS7A2033PDBVR", "Texas Instruments", "TPS7A2033PDBVR", "SOT-23-5"),
    "C92498": ("LP5907MFX-1.8/NOPB", "Texas Instruments", "LP5907MFX-1.8/NOPB", "SOT-23-5"),
    "C181753": ("TLV320AIC3104IRHBR", "Texas Instruments", "TLV320AIC3104IRHBR", "QFN-32 5x5"),
    "C202146": ("TPA6203A1DGNR", "Texas Instruments", "TPA6203A1DGNR", "MSOP-8-EP"),
    "C50656": ("RTL8152B-VB-CG", "Realtek", "RTL8152B-VB-CG", "QFN-24 4x4"),
    # Timing
    "C5203546": ("OT2EL4C4JI-111OLP-12.288M", "YXC", "OT2EL4C4JI-111OLP-12.288M", "SMD3225-4P"),
    "C13740": ("X322525MSB4SI", "YXC", "X322525MSB4SI", "SMD3225-4P"),
    # Magnetics, power path
    "C18584": ("H1102NLT", "Pulse Electronics", "H1102NLT", "SOP-16 12.7x9.5"),
    "C18164540": ("BSMD1812-400-12V", "BHFUSE", "BSMD1812-400-12V", "1812"),
    "C79272": ("SWPA6045S100MT", "Sunlord", "SWPA6045S100MT", "6x6x4.5"),
    "C304319": ("HCB1608KF-601T20", "TAI-TECH", "HCB1608KF-601T20", "0603"),
    "C5246513": ("HV1A227M0605PZ", "Honor Elec", "HV1A227M0605PZ", "SMD 6.3x5.8"),
    "C601097": ("HoLR1206-1W-10mR-1%-75ppm", "Milliohm", "HoLR1206-1W-10mR-1%-75ppm", "1206"),
    # Diodes, LEDs, transistor
    "C83329": ("SMAJ5.0A_C83329", "Littelfuse", "SMAJ5.0A", "SMA"),
    "C8678": ("SS34_C8678", "MDD", "SS34", "SMA"),
    "C353315": ("SMF13A_C353315", "Jingdao", "SMF13A", "SOD-123FL"),
    "C81598": ("1N4148W_C81598", "ST (Xianke)", "1N4148W", "SOD-123"),
    "C7519": ("USBLC6-2SC6_C7519", "STMicroelectronics", "USBLC6-2SC6", "SOT-23-6"),
    "C2286": ("KT-0603R", "KENTO", "KT-0603R", "0603"),
    "C2290": ("KT-0603W", "KENTO", "KT-0603W", "0603"),
    "C20917": ("AO3400A_C20917", "Alpha & Omega", "AO3400A", "SOT-23"),
    # Connectors, sounder, button
    "C165948": ("TYPE-C-31-M-12", "Korean Hroparts", "TYPE-C-31-M-12", "USB-C 16P"),
    "C132563": ("10118194-0001LF", "Amphenol", "10118194-0001LF", "Micro-B"),
    "C5124634": ("2.54-2*20P", "BOOMELE", "2.54-2*20P female", "2x20 2.54 mm"),
    "C2937625": ("PZ254V-11-03P", "XFCN", "PZ254V-11-03P", "1x3 2.54 mm"),
    "C42376901": ("SH-SM08B-GHS-TB(LF)(SN)", "Shou Han", "SH-SM08B-GHS-TB(LF)(SN)", "GH 1.25 mm 8P"),
    "C2683602": ("SM10B-GHS-TB", "JST", "SM10B-GHS-TB", "GH 1.25 mm 10P"),
    "C96127": ("MLT-9650", "Jiangsu Huaneng", "MLT-9650", "9.6x9.6 mm"),
    "C318884": ("TS-1187A-B-A-B", "XKB", "TS-1187A-B-A-B", "5.1x5.1 mm"),
    # Resistors, UNI-ROYAL 1 %
    "C17477": ("0805W8F0000T5E_C17477", "UNI-ROYAL", "0805W8F0000T5E", "0805"),
    "C25077": ("0402WGF100JTCE", "UNI-ROYAL", "0402WGF100JTCE", "0402"),
    "C25105": ("0402WGF330JTCE", "UNI-ROYAL", "0402WGF330JTCE", "0402"),
    "C25133": ("0402WGF750JTCE", "UNI-ROYAL", "0402WGF750JTCE", "0402"),
    "C25076": ("0402WGF1000TCE", "UNI-ROYAL", "0402WGF1000TCE", "0402"),
    "C25091": ("0402WGF2200TCE", "UNI-ROYAL", "0402WGF2200TCE", "0402"),
    "C11702": ("0402WGF1001TCE", "UNI-ROYAL", "0402WGF1001TCE", "0402"),
    "C25879": ("0402WGF2201TCE", "UNI-ROYAL", "0402WGF2201TCE", "0402"),
    "C25884": ("0402WGF2491TCE", "UNI-ROYAL", "0402WGF2491TCE", "0402"),
    "C51721": ("0402WGF3901TCE", "UNI-ROYAL", "0402WGF3901TCE", "0402"),
    "C25900": ("0402WGF4701TCE", "UNI-ROYAL", "0402WGF4701TCE", "0402"),
    "C25905": ("0402WGF5101TCE", "UNI-ROYAL", "0402WGF5101TCE", "0402"),
    "C25744": ("0402WGF1002TCE", "UNI-ROYAL", "0402WGF1002TCE", "0402"),
    "C25765": ("0402WGF2002TCE", "UNI-ROYAL", "0402WGF2002TCE", "0402"),
    "C25741": ("0402WGF1003TCE", "UNI-ROYAL", "0402WGF1003TCE", "0402"),
    # Capacitors
    "C1562": ("0402CG330J500NT", "FH", "0402CG330J500NT", "0402"),
    "C1546": ("0402CG101J500NT", "FH", "0402CG101J500NT", "0402"),
    "C1523": ("0402B102K500NT", "FH", "0402B102K500NT", "0402"),
    "C9196": ("1206B102K202NT", "FH", "1206B102K202NT", "1206"),
    "C1525": ("CL05B104KO5NNNC", "Samsung", "CL05B104KO5NNNC", "0402"),
    "C307331": ("CL05B104KB54PNC", "Samsung", "CL05B104KB54PNC", "0402"),
    "C16772": ("CL05B224KO5NNNC", "Samsung", "CL05B224KO5NNNC", "0402"),
    "C52923": ("CL05A105KA5NQNC", "Samsung", "CL05A105KA5NQNC", "0402"),
    "C19666": ("CL10A475KO8NNNC", "Samsung", "CL10A475KO8NNNC", "0603"),
    "C19702": ("CL10A106KP8NNNC", "Samsung", "CL10A106KP8NNNC", "0603"),
    "C45783": ("CL21A226MAQNNNE", "Samsung", "CL21A226MAQNNNE", "0805"),
    "C12891": ("CL31A226KAHNNNE", "Samsung", "CL31A226KAHNNNE", "1206"),
}

# Short names for the passives, so the tables below read like a parts list.
R = {
    "0R": "C17477", "10R": "C25077", "33R": "C25105", "75R": "C25133", "100R": "C25076",
    "220R": "C25091", "1k": "C11702", "2.2k": "C25879", "2.49k": "C25884", "3.9k": "C51721",
    "4.7k": "C25900", "5.1k": "C25905", "10k": "C25744", "20k": "C25765", "100k": "C25741",
}
C = {
    "33pF": "C1562", "100pF": "C1546", "1nF": "C1523", "1nF 2kV": "C9196", "100nF": "C1525",
    "100nF 50V": "C307331", "220nF": "C16772", "1uF": "C52923", "4.7uF": "C19666",
    "10uF": "C19702", "22uF 25V 0805": "C45783", "22uF 25V 1206": "C12891",
}

BLOCKS = OrderedDict([
    ("PWR", "Power in and current monitor"),
    ("CAM", "Camera supply"),
    ("PI", "Raspberry Pi header, beacon, button"),
    ("COD", "Audio codec, clock, microphones"),
    ("AMP", "Speaker amplifiers and audio connector"),
    ("ETH", "USB Ethernet and camera connector"),
])

PARTS = OrderedDict()


def part(ref, lcsc, value, block, pins, why="", fit=True):
    if ref in PARTS:
        raise SystemExit("duplicate reference " + ref)
    PARTS[ref] = {
        "lcsc": lcsc, "name": LIB[lcsc][0], "value": value, "block": block,
        "pins": OrderedDict((str(k), v) for k, v in pins.items()), "why": why, "fit": fit,
    }


def two(ref, lcsc, value, block, a, b, why="", fit=True):
    part(ref, lcsc, value, block, {1: a, 2: b}, why, fit)


def res(ref, value, block, a, b, why="", fit=True):
    two(ref, R[value], value, block, a, b, why, fit)


def cap(ref, value, block, a, b="GND", why="", fit=True):
    two(ref, C[value], value, block, a, b, why, fit)


def esd(ref, block, n, p, rail, why=""):
    """USBLC6-2SC6. Pads 1/6 are the same line, and so are 3/4."""
    part(ref, "C7519", "USBLC6-2SC6", block, {1: n, 2: "GND", 3: p, 4: p, 5: rail, 6: n}, why)


def ferrite(ref, block, a, b, why=""):
    two(ref, "C304319", "600R@100MHz", block, a, b, why)


# --- Power in and current monitor -------------------------------------------
part("J1", "C165948", "USB-C 5V in", "PWR", {
    "A1B12": "GND", "B1A12": "GND", "A4B9": "VBUS_IN", "B4A9": "VBUS_IN",
    "A5": "CC1", "B5": "CC2", "A6": NC, "A7": NC, "B6": NC, "B7": NC, "A8": NC, "B8": NC,
    "1": "GND", "2": "GND", "3": "GND", "4": "GND",
}, "Power bank input, power only")
res("R1", "5.1k", "PWR", "CC1", "GND", "Tells a USB-C power bank that a device is attached")
res("R2", "5.1k", "PWR", "CC2", "GND", "Tells a USB-C power bank that a device is attached")
two("F1", "C18164540", "4A hold PTC", "PWR", "VBUS_IN", "VBUS_F", "Resettable fuse, ahead of the clamp")
two("D1", "C83329", "SMAJ5.0A", "PWR", "VBUS_F", "GND", "Input surge clamp")
two("R3", "C601097", "10mR 1W", "PWR", "VBUS_F", "+5V", "Current shunt, Kelvin sensed")
part("U1", "C87469", "INA219", "PWR", {
    1: "INA_P", 2: "INA_N", 3: "GND", 4: "+3V3", 5: "SCL", 6: "SDA", 7: "GND", 8: "GND",
}, "Battery current and voltage, I2C 0x40")
res("R4", "10R", "PWR", "VBUS_F", "INA_P", "Sense filter")
res("R5", "10R", "PWR", "+5V", "INA_N", "Sense filter")
cap("C1", "100nF", "PWR", "INA_P", "INA_N", "Sense filter")
cap("C2", "100nF", "PWR", "+3V3", why="U1 supply")
two("C3", "C5246513", "220uF 10V", "PWR", "+5V", "GND",
    "Polymer bulk capacitor. Its low resistance also keeps the 5 V rail from ringing when a live cable is plugged in")
cap("C4", "10uF", "PWR", "+5V", why="5 V rail")
res("R6", "2.2k", "PWR", "+5V", "LED_PWR", "Power LED")
part("LED1", "C2286", "red", "PWR", {1: "LED_PWR", 2: "GND"}, "5 V present")

# --- Camera supply -----------------------------------------------------------
part("U2", "C55136", "SY6280", "CAM", {
    1: "CAM_5V", 2: "GND", 3: "CAM_ILIM", 4: "CAM_EN", 5: "+5V",
}, "Camera power switch with current limit")
cap("C5", "10uF", "CAM", "+5V", why="U2 input")
res("R7", "100k", "CAM", "CAM_EN", "GND", "Camera stays off until the Pi asks")
res("R8", "3.9k", "CAM", "CAM_ILIM", "GND", "Limit 6800/3900 = 1.74 A")
part("U3", "C84817", "MT3608", "CAM", {
    1: "CAM_SW", 2: "GND", 3: "CAM_FB", 4: "CAM_5V", 5: "CAM_5V", 6: NC,
}, "5 V to 12 V boost")
two("L1", "C79272", "10uH", "CAM", "CAM_5V", "CAM_SW", "Boost inductor, 3.5 A saturation")
two("D2", "C8678", "SS34", "CAM", "+12V", "CAM_SW", "Boost diode")
cap("C6", "22uF 25V 0805", "CAM", "CAM_5V", why="Boost input")
cap("C7", "22uF 25V 1206", "CAM", "+12V", why="Boost output")
cap("C8", "22uF 25V 1206", "CAM", "+12V", why="Boost output")
cap("C9", "100nF 50V", "CAM", "+12V", why="Boost output, high frequency")
res("R9", "100k", "CAM", "+12V", "CAM_FB", "0.6 V x (1 + 100/5.1) = 12.36 V")
res("R10", "5.1k", "CAM", "CAM_FB", "GND", "Feedback divider")
res("R11", "0R", "CAM", "+12V", "CAM_V", "12 V camera link. Fit R11 or R12, never both", fit=False)
res("R12", "0R", "CAM", "CAM_5V", "CAM_V", "5 V camera link. Fit R11 or R12, never both", fit=False)
two("D3", "C353315", "SMF13A", "CAM", "CAM_V", "GND", "Surge clamp at the camera connector")
cap("C10", "100nF 50V", "CAM", "CAM_V", why="At the camera connector")
res("R13", "4.7k", "CAM", "CAM_V", "LED_CAM", "Camera power LED")
part("LED2", "C2286", "red", "CAM", {1: "LED_CAM", 2: "GND"}, "Camera supply on")

# --- Raspberry Pi header, beacon, button --------------------------------------
_gnd = (6, 9, 14, 20, 25, 30, 34, 39)
_hdr = {n: NC for n in range(1, 41)}
_hdr.update({n: "GND" for n in _gnd})
_hdr.update({
    1: "+3V3", 17: "+3V3", 2: "+5V", 4: "+5V",
    3: "SDA", 5: "SCL",                      # GPIO2, GPIO3 (1.8k pull-ups on the Pi)
    8: "PI_TXD", 10: "PI_RXD",               # GPIO14, GPIO15
    11: "BEACON", 13: "BTN",                 # GPIO17, GPIO27
    15: "CAM_EN", 18: "STATUS",              # GPIO22, GPIO24
    12: "I2S_BCLK", 35: "I2S_WCLK",          # GPIO18, GPIO19
    38: "I2S_DOUT", 40: "I2S_DIN",           # GPIO20 (codec to Pi), GPIO21 (Pi to codec)
    36: "AMP_EN", 37: "CODEC_RST_N",         # GPIO16, GPIO26
})
part("J2", "C5124634", "2x20 female", "PI", _hdr, "Plugs onto the Pi. Fit the body under the board, solder the pins on top, by hand")
cap("C11", "10uF", "PI", "+5V", why="At the Pi's 5 V pins")
cap("C12", "100nF", "PI", "+5V", why="At the Pi's 5 V pins")
cap("C13", "100nF", "PI", "+3V3", why="At the Pi's 3.3 V pin")
part("J3", "C2937625", "UART", "PI", {1: "GND", 2: "UART_TX", 3: "UART_RX"}, "Serial console, 3.3 V")
res("R14", "1k", "PI", "PI_TXD", "UART_TX", "Limits current when only one side of the console is powered")
res("R15", "1k", "PI", "PI_RXD", "UART_RX", "Limits current when only one side of the console is powered")
res("R16", "100R", "PI", "BEACON", "BEACON_G", "Gate resistor")
res("R17", "100k", "PI", "BEACON", "GND", "Beacon stays off while the Pi boots")
part("Q1", "C20917", "AO3400A", "PI", {1: "BEACON_G", 2: "GND", 3: "BEACON_D"}, "Beacon switch")
two("BZ1", "C96127", "5V active", "PI", "+5V", "BEACON_D", "Beacon sounder, pad 1 is plus")
two("D4", "C81598", "1N4148W", "PI", "+5V", "BEACON_D", "Clamp across the sounder")
res("R18", "220R", "PI", "+5V", "LED_B1", "9 mA")
part("LED3", "C2290", "white", "PI", {1: "LED_B1", 2: "BEACON_D"}, "Beacon light")
res("R19", "220R", "PI", "+5V", "LED_B2", "9 mA")
part("LED4", "C2290", "white", "PI", {1: "LED_B2", 2: "BEACON_D"}, "Beacon light")
res("R20", "10k", "PI", "+3V3", "BTN", "Button pull-up")
res("R21", "1k", "PI", "BTN", "BTN_SW", "Protects the GPIO")
cap("C14", "100nF", "PI", "BTN", why="Debounce")
part("SW1", "C318884", "button", "PI", {1: "BTN_SW", 2: "BTN_SW", 3: "GND", 4: "GND"}, "User button")
res("R22", "1k", "PI", "STATUS", "LED_STAT", "Status LED")
part("LED5", "C2286", "red", "PI", {1: "LED_STAT", 2: "GND"}, "Status, driven by the Pi")

# --- Audio codec, clock, microphones ------------------------------------------
part("U4", "C2862740", "TPS7A20 3.3V", "COD", {1: "+5V", 2: "GND", 3: "+3V3", 4: NC, 5: "+3V3A"},
     "Quiet 3.3 V for the codec, on once the Pi's 3.3 V is up")
cap("C15", "1uF", "COD", "+5V", why="U4 input")
cap("C16", "1uF", "COD", "+3V3A", why="U4 output")
part("U5", "C92498", "LP5907 1.8V", "COD", {1: "+3V3A", 2: "GND", 3: "+3V3A", 4: NC, 5: "+1V8"},
     "Codec core supply, comes up after the analog supply")
cap("C17", "1uF", "COD", "+3V3A", why="U5 input")
cap("C18", "1uF", "COD", "+1V8", why="U5 output")
part("U6", "C181753", "TLV320AIC3104", "COD", {
    1: "MCLK", 2: "COD_BCLK", 3: "COD_WCLK", 4: "COD_DIN", 5: "COD_DOUT",
    6: "GND", 7: "+3V3", 8: "SCL", 9: "SDA",
    10: "MIC1LP", 11: "MIC1LM", 12: "MIC1RP", 13: "MIC1RM", 14: NC, 15: "MICBIAS", 16: NC,
    17: "GND", 18: "+3V3A", 19: NC, 20: NC, 21: "GND", 22: NC, 23: NC, 24: "+3V3A",
    25: "+3V3A", 26: "GND", 27: "LOUT_LP", 28: "LOUT_LM", 29: "LOUT_RP", 30: "LOUT_RM",
    31: "CODEC_RST_N", 32: "+1V8", 33: "GND",
}, "Stereo codec, I2C 0x18, drives the I2S clocks")
cap("C19", "100nF", "COD", "+3V3", why="U6 IOVDD, pin 7")
cap("C20", "1uF", "COD", "+3V3", why="U6 IOVDD, pin 7")
cap("C21", "100nF", "COD", "+3V3A", why="U6 AVDD, pin 25")
cap("C22", "1uF", "COD", "+3V3A", why="U6 AVDD, pin 25")
cap("C23", "100nF", "COD", "+3V3A", why="U6 DRVDD, pin 18")
cap("C24", "100nF", "COD", "+3V3A", why="U6 DRVDD, pin 24")
cap("C25", "4.7uF", "COD", "+3V3A", why="U6 DRVDD bulk")
cap("C26", "100nF", "COD", "+1V8", why="U6 DVDD, pin 32")
cap("C27", "1uF", "COD", "+1V8", why="U6 DVDD, pin 32")
part("X1", "C5203546", "12.288MHz", "COD", {1: "OSC_3V3", 2: "GND", 3: "OSC_OUT", 4: "OSC_3V3"},
     "Audio master clock")
ferrite("FB1", "COD", "+3V3", "OSC_3V3", "Keeps the clock off the Pi's 3.3 V")
cap("C28", "100nF", "COD", "OSC_3V3", why="X1 supply")
cap("C29", "1uF", "COD", "OSC_3V3", why="X1 supply")
res("R23", "33R", "COD", "OSC_OUT", "MCLK", "Series termination at X1")
res("R24", "33R", "COD", "COD_BCLK", "I2S_BCLK", "Series termination at U6")
res("R25", "33R", "COD", "COD_WCLK", "I2S_WCLK", "Series termination at U6")
res("R26", "33R", "COD", "COD_DOUT", "I2S_DOUT", "Series termination at U6")
res("R27", "33R", "COD", "I2S_DIN", "COD_DIN", "Series termination at the Pi header")
res("R28", "10k", "COD", "CODEC_RST_N", "GND", "Codec held in reset until the driver loads")
cap("C30", "1nF", "COD", "CODEC_RST_N", why="Required on RESET by the datasheet")
for _side, _c0, _r0, _f0 in (("L", 31, 29, 2), ("R", 33, 31, 4)):
    _p, _n = "MIC%s_PF" % _side, "MIC%s_NF" % _side
    res("R%d" % _r0, "1k", "COD", "MICBIAS", _p, "Electret bias")
    res("R%d" % (_r0 + 1), "1k", "COD", _n, "GND", "Electret return, keeps the pair balanced")
    cap("C%d" % _c0, "220nF", "COD", _p, "MIC1%sP" % _side, "Input coupling")
    cap("C%d" % (_c0 + 1), "220nF", "COD", _n, "MIC1%sM" % _side, "Input coupling")
    ferrite("FB%d" % _f0, "COD", "MIC%s_P" % _side, _p, "Radio noise filter")
    ferrite("FB%d" % (_f0 + 1), "COD", "MIC%s_N" % _side, _n, "Radio noise filter")
cap("C35", "100pF", "COD", "MICL_PF", why="Radio noise filter")
cap("C36", "100pF", "COD", "MICL_NF", why="Radio noise filter")
cap("C37", "100pF", "COD", "MICR_PF", why="Radio noise filter")
cap("C38", "100pF", "COD", "MICR_NF", why="Radio noise filter")
esd("D10", "COD", "MICR_N", "MICR_P", "+3V3A", "Right microphone, static protection")
esd("D11", "COD", "MICL_N", "MICL_P", "+3V3A", "Left microphone, static protection")

# --- Speaker amplifiers and audio connector -----------------------------------
for _ch, _u, _c0, _r0, _f0 in (("L", "U7", 39, 33, 6), ("R", "U8", 44, 37, 8)):
    _n = lambda s, ch=_ch: "AMP%s_%s" % (ch, s)
    part(_u, "C202146", "TPA6203A1", "AMP", {
        1: "AMP_EN", 2: _n("BYP"), 3: _n("INP"), 4: _n("INN"), 5: _n("OP"), 6: "+5V",
        7: "GND", 8: _n("ON"), 9: "GND",
    }, ("Left" if _ch == "L" else "Right") + " speaker amplifier, gain 2")
    cap("C%d" % _c0, "220nF", "AMP", "LOUT_%sP" % _ch, _n("CP"), "Input coupling")
    cap("C%d" % (_c0 + 1), "220nF", "AMP", "LOUT_%sM" % _ch, _n("CN"), "Input coupling")
    res("R%d" % _r0, "10k", "AMP", _n("CP"), _n("INP"), "Gain, input")
    res("R%d" % (_r0 + 1), "20k", "AMP", _n("ON"), _n("INP"), "Gain, feedback")
    res("R%d" % (_r0 + 2), "10k", "AMP", _n("CN"), _n("INN"), "Gain, input")
    res("R%d" % (_r0 + 3), "20k", "AMP", _n("OP"), _n("INN"), "Gain, feedback")
    cap("C%d" % (_c0 + 2), "220nF", "AMP", _n("BYP"), why=_u + " mid-supply bypass")
    cap("C%d" % (_c0 + 3), "1uF", "AMP", "+5V", why=_u + " supply")
    cap("C%d" % (_c0 + 4), "10uF", "AMP", "+5V", why=_u + " supply")
    ferrite("FB%d" % _f0, "AMP", _n("OP"), "SPK%s_P" % _ch, "Output filter")
    ferrite("FB%d" % (_f0 + 1), "AMP", _n("ON"), "SPK%s_N" % _ch, "Output filter")
res("R41", "100k", "AMP", "AMP_EN", "GND", "Amplifiers stay off until the Pi asks")
cap("C49", "1nF", "AMP", "SPKL_P", why="Output filter")
cap("C50", "1nF", "AMP", "SPKL_N", why="Output filter")
cap("C51", "1nF", "AMP", "SPKR_P", why="Output filter")
cap("C52", "1nF", "AMP", "SPKR_N", why="Output filter")
esd("D8", "AMP", "SPKR_N", "SPKR_P", "+5V", "Right speaker, static protection")
esd("D9", "AMP", "SPKL_N", "SPKL_P", "+5V", "Left speaker, static protection")
part("J5", "C2683602", "AUDIO", "AMP", {
    1: "MICL_P", 2: "MICL_N", 3: "MICR_P", 4: "MICR_N", 5: "GND",
    6: "SPKL_P", 7: "SPKL_N", 8: "SPKR_P", 9: "SPKR_N", 10: "GND", 11: "GND", 12: "GND",
}, "Head unit audio cable, 10 pins")

# --- USB Ethernet and camera connector ----------------------------------------
ferrite("FB10", "ETH", "+5V", "ETH_5V", "Keeps switching noise in the Ethernet block")
cap("C53", "4.7uF", "ETH", "ETH_5V", why="U9 VDD5, pin 11")
cap("C54", "100nF", "ETH", "ETH_5V", why="U9 VDD5, pin 11")
part("U9", "C50656", "RTL8152B", "ETH", {
    1: "ETH_3V3", 2: "MDI0_P", 3: "MDI0_N", 4: "MDI1_P", 5: "MDI1_N", 6: "GND",
    7: "USB_DN", 8: "USB_DP", 9: "ETH_1V0", 10: "ETH_3V3", 11: "ETH_5V", 12: "ETH_1V0U",
    13: "ETH_3V3", 14: "ETH_GPIO", 15: "ETH_LED0", 16: "ETH_1V0", 17: "ETH_LED1",
    18: "ETH_XTALDET", 19: "ETH_WAKE", 20: "ETH_SDO", 21: "ETH_X1", 22: "ETH_X2",
    23: "ETH_1V0", 24: "ETH_RSET", 25: "GND",
}, "USB to 100 Mb Ethernet")
cap("C55", "100nF", "ETH", "ETH_3V3", why="U9 pin 1")
cap("C56", "100nF", "ETH", "ETH_3V3", why="U9 pin 10")
cap("C57", "4.7uF", "ETH", "ETH_3V3", why="U9 pin 10, regulator output")
cap("C58", "100nF", "ETH", "ETH_3V3", why="U9 pin 13")
cap("C59", "100nF", "ETH", "ETH_1V0", why="U9 pin 23, regulator output")
cap("C60", "100nF", "ETH", "ETH_1V0", why="U9 pin 16")
cap("C61", "100nF", "ETH", "ETH_1V0", why="U9 pin 9")
cap("C62", "1uF", "ETH", "ETH_1V0", why="U9 pin 9")
cap("C63", "100nF", "ETH", "ETH_1V0U", why="U9 pin 12")
cap("C64", "1uF", "ETH", "ETH_1V0U", why="U9 pin 12")
part("Y1", "C13740", "25MHz 20pF", "ETH", {1: "ETH_X1", 2: "GND", 3: "ETH_X2", 4: "GND"}, "U9 clock")
cap("C65", "33pF", "ETH", "ETH_X1", why="Crystal load")
cap("C66", "33pF", "ETH", "ETH_X2", why="Crystal load")
res("R42", "2.49k", "ETH", "ETH_RSET", "GND", "U9 reference current, 1 %")
res("R43", "10k", "ETH", "ETH_3V3", "ETH_XTALDET", "Selects the 25 MHz crystal")
res("R44", "10k", "ETH", "ETH_3V3", "ETH_WAKE", "Unused output, idle high")
res("R45", "10k", "ETH", "ETH_3V3", "ETH_GPIO", "High keeps the port enabled")
res("R46", "10k", "ETH", "ETH_3V3", "ETH_SDO", "No flash fitted, reads as blank")
res("R47", "10k", "ETH", "ETH_SDO", "GND", "Spare position, only if R46 is removed", fit=False)
res("R48", "1k", "ETH", "+3V3", "LED_E0", "Ethernet LED 0")
part("LED6", "C2286", "red", "ETH", {1: "LED_E0", 2: "ETH_LED0"}, "Ethernet LED 0, active low")
res("R49", "1k", "ETH", "+3V3", "LED_E1", "Ethernet LED 1")
part("LED7", "C2286", "red", "ETH", {1: "LED_E1", 2: "ETH_LED1"}, "Ethernet LED 1, active low")
esd("D6", "ETH", "MDI1_N", "MDI1_P", "ETH_5V", "Ethernet pair 1, static protection")
esd("D7", "ETH", "MDI0_N", "MDI0_P", "ETH_5V", "Ethernet pair 0, static protection")
part("T1", "C18584", "H1102NL", "ETH", {
    1: "MDI1_N", 2: "ETH_CT1", 3: "MDI1_P", 4: NC, 5: NC, 6: "MDI0_N", 7: "ETH_CT0", 8: "MDI0_P",
    9: "CAM_TXP", 10: "ETH_CTT", 11: "CAM_TXN", 12: NC, 13: NC, 14: "CAM_RXP", 15: "ETH_CTR", 16: "CAM_RXN",
}, "Ethernet isolation magnetics")
cap("C67", "100nF", "ETH", "ETH_CT0", why="Centre tap, chip side")
cap("C68", "100nF", "ETH", "ETH_CT1", why="Centre tap, chip side")
res("R50", "75R", "ETH", "ETH_CTT", "ETH_TERM", "Cable-side common-mode termination")
res("R51", "75R", "ETH", "ETH_CTR", "ETH_TERM", "Cable-side common-mode termination")
cap("C69", "1nF 2kV", "ETH", "ETH_TERM", why="Cable-side common-mode termination")
part("J4", "C42376901", "CAMERA", "ETH", {
    1: "CAM_V", 2: "CAM_V", 3: "GND", 4: "GND", 5: "CAM_TXP", 6: "CAM_TXN", 7: "CAM_RXP", 8: "CAM_RXN",
    9: "GND", 10: "GND",
}, "Head unit camera cable, 8 pins")
part("J6", "C132563", "USB to Pi", "ETH", {
    1: NC, 2: "USB_DN", 3: "USB_DP", 4: NC, 5: "GND", 6: "GND",
}, "Short jumper to the Pi's USB data port")
esd("D5", "ETH", "USB_DN", "USB_DP", "ETH_5V", "USB static protection")


def nets():
    out = defaultdict(list)
    for ref, p in PARTS.items():
        for pin, net in p["pins"].items():
            if net != NC:
                out[net].append("%s.%s" % (ref, pin))
    return dict(sorted(out.items()))


def problems():
    bad = []
    for net, pins in nets().items():
        if len(pins) < 2:
            bad.append("net %s has one pin: %s" % (net, pins[0]))
    groups = defaultdict(list)
    for ref in PARTS:
        groups[ref.rstrip("0123456789")].append(int(ref[len(ref.rstrip("0123456789")):]))
    for prefix, numbers in groups.items():
        missing = sorted(set(range(1, max(numbers) + 1)) - set(numbers))
        if missing:
            bad.append("%s numbering has gaps: %s" % (prefix, missing))
    for lcsc in LIB:
        if not any(p["lcsc"] == lcsc for p in PARTS.values()):
            bad.append("library entry %s is not used" % lcsc)
    for p in PARTS.values():
        if p["block"] not in BLOCKS:
            bad.append("unknown block " + p["block"])
    return bad


def ref_key(ref):
    head = ref.rstrip("0123456789")
    return head, int(ref[len(head):])


def span(refs):
    """R1, R2, R3, R7 -> R1-R3, R7"""
    out, run = [], []
    for ref in sorted(refs, key=ref_key):
        if run and ref_key(run[-1])[0] == ref_key(ref)[0] and ref_key(ref)[1] == ref_key(run[-1])[1] + 1:
            run.append(ref)
            continue
        if run:
            out.append(run)
        run = [ref]
    out.append(run)
    return ", ".join(r[0] if len(r) == 1 else ", ".join(r) if len(r) == 2 else r[0] + "–" + r[-1] for r in out)


def parts_markdown():
    lines = []
    for block, title in BLOCKS.items():
        lines += ["### " + title, "", "| Ref | Value | Manufacturer part | LCSC | Package | Purpose |",
                  "| --- | --- | --- | --- | --- | --- |"]
        rows = OrderedDict()
        for ref, p in PARTS.items():
            if p["block"] != block:
                continue
            passive = ref.rstrip("0123456789") in ("R", "C", "FB")
            key = (p["lcsc"], p["value"], p["fit"]) if passive else (ref,)
            rows.setdefault(key, []).append(ref)
        for refs in rows.values():
            p = PARTS[refs[0]]
            _, _, mpn, package = LIB[p["lcsc"]]
            why = list(OrderedDict.fromkeys(PARTS[r]["why"] for r in refs if PARTS[r]["why"]))
            text = "; ".join(why)
            if not p["fit"]:
                text = "**Not fitted.** " + text
            lines.append("| %s | %s | %s | %s | %s | %s |" % (span(refs), p["value"], mpn, p["lcsc"], package, text))
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--json" in sys.argv:
        print(json.dumps({"parts": PARTS, "nets": nets(), "lib": LIB, "blocks": BLOCKS}, ensure_ascii=False, indent=1))
    elif "--write" in sys.argv:
        doc = Path(__file__).resolve().parents[2] / "research" / "pack-board" / "parts.md"
        start, end = "<!-- tables: generated by designs/pack-board/spec.py --write -->", "<!-- tables end -->"
        text = doc.read_text(encoding="utf-8")
        head, rest = text.split(start)
        tail = rest.split(end)[1]
        doc.write_text(head + start + "\n\n" + parts_markdown() + end + tail, encoding="utf-8", newline="\n")
        print("updated", doc.name)
    else:
        found = problems()
        fitted = [p for p in PARTS.values() if p["fit"]]
        print("parts %d, fitted %d, different parts %d, nets %d, pins connected %d" % (
            len(PARTS), len(fitted), len({p["lcsc"] for p in fitted}), len(nets()), sum(len(v) for v in nets().values())))
        for line in found:
            print("PROBLEM", line)
        sys.exit(1 if found else 0)
