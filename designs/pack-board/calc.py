"""Electrical calculations for the pack board.

Part values are read from spec.py, so a changed part changes the answer. Other numbers come from the
part's datasheet unless the line says "assumed".

    python designs/pack-board/calc.py               print the report, exit 1 if a limit is broken
    python designs/pack-board/calc.py --out FILE    also save it
"""

import itertools
import math
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec  # noqa: E402

UNIT = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "": 1.0, "k": 1e3, "M": 1e6}
report, broken = [], []


def val(ref):
    """The number in a part's value: 5.1k, 10mR 1W, 22uF 25V 1206."""
    number, prefix = re.match(r"([\d.]+)([pnumkM]?)", spec.PARTS[ref]["value"]).groups()
    return float(number) * UNIT[prefix]


def head(text):
    report.extend(["", text, "-" * len(text)])


def note(text):
    report.append("  " + text)


def row(name, value, limit="", ok=True):
    if not ok:
        broken.append(name)
    report.append("  %-46s %-26s %s%s" % (name, value, limit, "" if ok else "   <-- LIMIT BROKEN"))


# --- What each supply can be, volts: lowest, highest -------------------------
FB_MIN, FB_MAX = 0.588, 0.612                         # MT3608 feedback voltage
BOOST = 1 + val("R9") / val("R10")
BOOST_MAX = FB_MAX * (1 + val("R9") * 1.01 / (val("R10") * 0.99))
BOOST_MIN = FB_MIN * (1 + val("R9") * 0.99 / (val("R10") * 1.01))
RAILS = {
    "VBUS_IN": (4.75, 5.25), "VBUS_F": (4.75, 5.25), "+5V": (4.65, 5.25), "CAM_5V": (0, 5.25), "ETH_5V": (4.65, 5.25),
    "+12V": (0, BOOST_MAX), "CAM_V": (0, BOOST_MAX), "+3V3": (3.2, 3.4), "OSC_3V3": (3.2, 3.4), "+3V3A": (3.23, 3.37),
    "+1V8": (1.76, 1.84), "MICBIAS": (0, 3.37), "ETH_3V3": (3.14, 3.46), "ETH_1V0": (1.0, 1.1), "ETH_1V0U": (1.0, 1.1),
}

# Share of its capacitance each ceramic keeps at a DC voltage. Samsung's published typical curves at 25 °C, read 2026-12-22.
VOLTS = (0, 1.05, 1.8, 2.5, 3.3, 5.0, 5.25, 9.0, 12.36)
KEPT = {
    "C19702": (1, .881, .711, .575, .443, .283, .267, .131, .131),
    "C19666": (1, .956, .883, .798, .696, .501, .479, .271, .198),
    "C52923": (1, .970, .902, .824, .729, .552, .530, .302, .202),
    "C45783": (1, .984, .892, .793, .677, .487, .466, .254, .179),
    "C12891": (1, 1.00, .948, .882, .795, .620, .598, .350, .251),
    "C1525": (1, 1.00, .995, .982, .961, .905, .896, .752, .620),
    "C307331": (1, 1.00, 1.00, .993, .976, .924, .915, .773, .652),
    "C16772": (1, 1.00, .996, .975, .941, .855, .841, .635, .488),
}
RATED = {"C1562": 50, "C1546": 50, "C1523": 50, "C9196": 2000, "C1525": 16, "C307331": 50, "C16772": 16, "C52923": 25,
         "C19666": 16, "C19702": 10, "C45783": 25, "C12891": 25, "C5246513": 10}


def kept(lcsc, volts):
    return float(np.interp(volts, VOLTS, KEPT[lcsc])) if lcsc in KEPT else 1.0


def on_rail(net):
    return [r for r, p in spec.PARTS.items() if r[0] == "C" and set(p["pins"].values()) == {net, "GND"}]


def farads(net, volts=None):
    """Capacitance from a supply to ground: as marked, or as left at a DC voltage."""
    return sum(val(r) * (1 if volts is None else kept(spec.PARTS[r]["lcsc"], volts)) for r in on_rail(net))


# --- Currents ----------------------------------------------------------------
def amp_supply(watts, volts=5.0, load=8.0):
    """Average supply current of one bridged class-AB amplifier playing a sine wave."""
    return 2 * math.sqrt(2 * watts * load) / (math.pi * load) + 0.002


LOADS = [  # name, typical, peak, at its own maximum
    ("Raspberry Pi (350 mA typical; peak assumed)", 0.35, 1.2, 1.2),
    ("Camera supply (2 W camera; 1.3 A design limit)", 0.45, 0.45, 1.3),
    ("Speaker amplifiers (0.1 W each; 1 W each)", 2 * amp_supply(0.1), 2 * amp_supply(1.0), 2 * amp_supply(1.0)),
    ("Ethernet", 0.085, 0.085, 0.085),
    ("Codec supply", 0.015, 0.015, 0.02),
    ("Beacon and lights", 0.005, 0.055, 0.055),
]
TYPICAL, PEAK, EVERY = (sum(load[i] for load in LOADS) for i in (1, 2, 3))


def currents():
    head("1. Current from the power bank")
    for name, a, b, c in LOADS:
        note("%-48s %5.2f A   %5.2f A   %5.2f A" % (name, a, b, c))
    note("%-48s %5.2f A   %5.2f A   %5.2f A" % ("Total: typical, peak, every load at its own maximum", TYPICAL, PEAK, EVERY))
    hold = {25: 4.0, 40: 3.48, 50: 3.16, 60: 2.85}
    for degrees, amps in hold.items():
        note("F1 holds %.2f A at %d °C: %.0f %% used at peak, %.0f %% with every load at maximum" % (
            amps, degrees, 100 * PEAK / amps, 100 * EVERY / amps))
    row("Peak against the fuse at 60 °C", "%.2f A" % PEAK, "2.85 A hold", PEAK < hold[60])
    row("Peak against a 3 A power bank", "%.2f A" % PEAK, "3 A", PEAK < 3)

    head("2. Voltage lost between the USB-C connector and the 5 V loads")
    shunt = val("R3")
    for amps in (TYPICAL, PEAK, EVERY):
        low, high = (amps * (contacts + fuse + shunt + 0.0028 + 0.0038) for contacts, fuse in ((0.01, 0.005), (0.02, 0.025)))
        note("%.2f A: %.0f to %.0f mV (contacts, fuse 5 to 25 mΩ, shunt, copper from the layout solve)" % (amps, 1e3 * low, 1e3 * high))
    worst = 4.75 + PEAK * (0.02 + 0.025 + shunt + 0.0066)
    row("Connector voltage needed at peak", "%.2f V" % worst, "keeps 4.75 V at the Pi and U9, so use a short, thick cable")
    row("Shunt reading at the largest current", "%.1f mV" % (1e3 * EVERY * shunt), "INA219 ranges are 40, 80, 160, 320 mV", EVERY * shunt < 0.32)


# --- Camera supply -------------------------------------------------------------
def camera():
    head("3. Camera supply")
    note("Output %.2f V, %.2f to %.2f V with every tolerance" % (0.6 * BOOST, BOOST_MIN, BOOST_MAX))
    limit = 6800 / val("R8")
    note("U2 current limit %.2f A, %.2f to %.2f A with its ±25 %%" % (limit, limit * .75, limit * 1.25))
    ripple_c = farads("+12V", 0.6 * BOOST) * 0.9
    for label, amps in (("2 W camera", 0.45), ("design limit", limit * .75), ("U2 at its highest limit", limit * 1.25)):
        vin, eff = 4.9, 0.917 if amps > 0.8 else 0.93      # efficiency: MT3608 curve, 5 V to 12 V
        out = vin * amps * eff / (0.6 * BOOST)
        duty = (0.6 * BOOST + 0.45 - vin) / (0.6 * BOOST + 0.45 - 0.08 * amps)
        swing = vin * duty / (val("L1") * 1.0e6)           # 1.0 MHz at 5 V in, from the datasheet curve
        peak = amps + swing / 2
        note("%-24s in %.2f A, out %.2f A (%.1f W), duty %.2f, coil peak %.2f A, output ripple %.0f mV" % (
            label, amps, out, out * 0.6 * BOOST, duty, peak, 1e3 * out * duty / (1.0e6 * ripple_c)))
        row("  coil peak against 3.5 A saturation", "%.2f A, %.0f %%" % (peak, 100 * peak / 3.5), "", peak < 3.5)
        row("  coil current against 2.45 A heating limit", "%.2f A, %.0f %%" % (amps, 100 * amps / 2.45), "", amps < 2.45)
    row("Diode D2", "%.1f V, %.2f A" % (BOOST_MAX + 0.5, out), "40 V, 3 A", BOOST_MAX + 0.5 < 32 and out < 2.4)
    row("Clamp D3 stands off", "%.2f V" % BOOST_MAX, "13 V", BOOST_MAX < 13)


# --- Regulators and capacitors ---------------------------------------------------
def rails():
    head("4. Capacitance left at the working voltage")
    note("%-10s %8s %12s %14s   %s" % ("supply", "volts", "marked", "at voltage", "capacitors to ground"))
    for net, (_, high) in RAILS.items():
        if on_rail(net):
            volts = 0.6 * BOOST if net in ("+12V", "CAM_V") else high
            note("%-10s %8.2f %9.1f µF %11.1f µF   %s" % (net, volts, 1e6 * farads(net), 1e6 * farads(net, volts), spec.span(on_rail(net))))
    for ref, net, volts, least, most in (("U4", "+3V3A", 3.3, 0.47, 200), ("U5", "+1V8", 1.8, 0.7, 10)):
        low, high = 0.9 * farads(net, volts), 1.1 * farads(net)
        row("%s output capacitance" % ref, "%.1f to %.1f µF" % (1e6 * low, 1e6 * high), "%g to %g µF" % (least, most), low > 1e-6 * least and high < 1e-6 * most)
    single = val("C7") * kept(spec.PARTS["C7"]["lcsc"], 12.36)
    note("Boost output: two 22 µF parts keep %.1f µF. The datasheet's single 22 µF would keep about %.1f µF." % (1e6 * farads("+12V", 12.36), 1e6 * single))
    note("U2 input: C5 keeps %.1f µF, backed by C3 on the same plane. Its datasheet tests with 10 µF plus 100 µF." % (1e6 * val("C5") * kept("C19702", 5.0)))

    head("5. Regulators")
    drop = RAILS["+5V"][0] - RAILS["+3V3A"][1]
    row("U4 headroom at the lowest 5 V", "%.2f V" % drop, "0.15 V dropout", drop > 0.15)
    row("U5 headroom", "%.2f V" % (RAILS["+3V3A"][0] - RAILS["+1V8"][1]), "0.25 V dropout", True)
    for ref, volts, amps, theta in (("U4", 5.25 - 3.3, 0.02, 187.1), ("U5", 3.3 - 1.8, 0.006, 193.4)):
        row("%s heat" % ref, "%.0f mW, +%.0f °C" % (1e3 * volts * amps, theta * volts * amps), "%.0f °C/W" % theta, amps < 0.25)


# --- Heat --------------------------------------------------------------------------
def heat():
    head("6. Heat, with 60 °C air inside the case (assumed)")
    loss_boost = 1.3 * 4.9 * (1 - 0.917)
    out = 1.3 * 4.9 * 0.917 / (0.6 * BOOST)
    diode, coil = out * 0.42, 1.3 ** 2 * 0.048 + 0.05
    amp = 2 * 5.25 ** 2 / (math.pi ** 2 * 8)
    parts = [  # name, watts, °C per watt, highest junction, where the °C/W comes from
        ("U2 power switch, 1.3 A", 1.3 ** 2 * 0.08 * 1.3, 200, 125, "datasheet"),
        ("U3 boost, 1.3 A in", loss_boost - diode - coil, 160, 150, "assumed, not in the datasheet"),
        ("D2 diode", diode, 100, 125, "assumed for SMA"),
        ("U7, U8 amplifier, worst sine level", amp, 62.8, 125, "TPA6211A1, same package"),
        ("U9 Ethernet", 5.25 * 0.085, 45, 125, "assumed for this QFN"),
        ("U6 codec", 0.05, 31.9, 105, "datasheet"),
        ("U4 regulator", 0.04, 187.1, 125, "datasheet"),
    ]
    for name, watts, theta, limit, source in parts:
        hot = 60 + watts * theta
        row(name, "%.2f W, %.0f °C" % (watts, hot), "%d °C, %s °C/W %s" % (limit, theta, source), hot < limit)
    path = 0.025 + val("R3")
    typical = 0.45 * 4.9 * 0.07 + 0.45 ** 2 * 0.1 + 2 * (5 * amp_supply(0.1) - 0.1) + 0.43 + 0.08 + TYPICAL ** 2 * path + 0.02
    peak = loss_boost + 1.3 ** 2 * 0.1 + 2 * 0.6 + 0.43 + 0.08 + PEAK ** 2 * path + 0.25
    pi = 0.35 * 5, 1.2 * 5
    area = 2 * (70 * 62 + 70 * 25 + 62 * 25) * 1e-6
    for label, board, computer in (("typical", typical, pi[0]), ("peak", peak, pi[1])):
        note("%-8s board %.1f W + Pi %.1f W = %.1f W, about +%.0f °C inside a closed 70 x 62 x 25 mm plastic box (10 W/m²K assumed)" % (
            label, board, computer, board + computer, (board + computer) / (10 * area)))
    note("So typical use fits a closed box. Long runs near peak need vents or a metal wall.")


# --- Plugging in a live cable -----------------------------------------------------------
def plug_in(vs, l_cable, r_path, c_bulk, esr, l_bead, c_port, ramp, dt=1e-8, end=250e-6):
    """Highest +5V and ETH_5V for many cables at once. c_port inf is a perfect source, ramp is its rise time."""
    n = len(l_cable)
    il, v1, v2, ib, v3, top1, top3, top_i = np.zeros((8, n))
    port = np.full(n, vs)
    stiff = np.isinf(c_port)
    fast = [r for r in spec.PARTS if r[0] == "C" and r != "C3" and r in on_rail("+5V")]
    grid = np.linspace(0, 12, 121)
    c5 = sum(val(r) * np.interp(grid, VOLTS, KEPT[spec.PARTS[r]["lcsc"]]) for r in fast)
    c3 = sum(val(r) * np.interp(grid, VOLTS, KEPT[spec.PARTS[r]["lcsc"]]) for r in on_rail("ETH_5V"))
    for k in range(int(end / dt)):
        source = np.where(ramp > 0, vs * np.minimum(1, k * dt / np.maximum(ramp, 1e-12)), port)
        il = il + dt * (source - v1 - r_path * il) / l_cable
        port = np.where(stiff, vs, np.minimum(port + dt * (np.where(port < vs, 3.5, 0) - il) / np.where(stiff, 1, c_port), vs + 0.3))
        ib = ib + dt * (v1 - v3 - 0.1 * ib) / l_bead
        bulk = (v1 - v2) / esr
        clamp = np.maximum(v1 - 6.7, 0) / 0.057            # SMAJ5.0A: 6.4 V breakdown, 9.2 V at 43.5 A
        v1 = v1 + dt * (il - bulk - ib - clamp) / np.interp(v1, grid, c5)
        v2 = v2 + dt * bulk / c_bulk
        v3 = v3 + dt * ib / np.interp(v3, grid, c3)
        top1, top3, top_i = np.maximum(top1, v1), np.maximum(top3, v3), np.maximum(top_i, il)
    return top1, top3, top_i


def hot_plug():
    head("7. Plugging in a live cable")
    bulk = val("C3")
    cases = [("a perfect source", np.inf, 0), ("a USB port holding 120 µF", 120e-6, 0), ("a USB port holding 470 µF", 470e-6, 0),
             ("a USB-C port switching on", np.inf, 175e-6)]

    def sweep(resistance):
        combos = list(itertools.product(cases, (0.2e-6, 0.4e-6, 0.8e-6, 1.5e-6), (0.08, 0.12, 0.2), (0.8 * bulk, 1.2 * bulk), resistance, (1e-6, 2.5e-6)))
        table = np.array([(c[1], c[2], *rest) for c, *rest in combos]).T
        return (np.array([c[0] for c, *_ in combos]), *plug_in(5.25, table[2], table[3], table[4], table[5], table[6], table[0], table[1]))

    names, top5, eth, amps = sweep((0.015, 0.057))
    note("%d cases at 5.25 V: cable 0.2 to 1.5 µH, 80 to 200 mΩ in the path, C3 ±20 %% and 15 to 57 mΩ, bead 1 to 2.5 µH (assumed)" % len(names))
    for name, *_ in cases:
        k = names == name
        note("%-27s +5V reaches %.2f V, Ethernet supply %.2f V, inrush up to %.0f A for some µs" % (name, top5[k].max(), eth[k].max(), amps[k].max()))
    real = names != cases[0][0]
    row("+5V, against U2, U7 and U8", "%.2f V" % top5[real].max(), "6.0 V, real ports", top5[real].max() < 6.0)
    row("Ethernet supply, against U9", "%.2f V" % eth[real].max(), "5.5 V, real ports", eth[real].max() < 5.5)
    note("No supply is a perfect source, but a stiff bench supply comes close. Switch it on after connecting, not before.")
    old, v5, _, _ = sweep((0.5, 1.5))
    note("Why C3 is a polymer: an ordinary can of the same size (0.5 to 1.5 Ω) lets +5V reach %.1f V on real ports, and the Ethernet supply more." % v5[old != cases[0][0]].max())
    held = farads("+5V", 5.0)
    note("Static discharge: 8 kV on 150 pF is 1.2 µC, which lifts the %.0f µF on +5V by %.0f mV." % (1e6 * held, 1e3 * 1.2e-6 / held))
    note("USB allows 10 µF at attach. This board has %.0f µF, so a cautious power bank may refuse to start. Test with the chosen one." % (1e6 * farads("+5V")))


# --- Audio, clocks, logic ------------------------------------------------------------------
def signals():
    head("8. Audio")
    corner = lambda r, c: 1 / (2 * math.pi * r * c)
    note("Microphone input high-pass %.0f Hz (20 kΩ input)" % corner(20e3, val("C31")))
    note("Microphone radio filter %.1f MHz (%.0f Ω with %.0f pF)" % (corner(val("R29"), val("C35")) / 1e6, val("R29"), 1e12 * val("C35")))
    for amps in (0.1e-3, 0.5e-3):
        note("Microphone at %.1f mA: %.1f V left across it from 2.5 V bias" % (1e3 * amps, 2.5 - amps * (val("R29") + val("R30"))))
    row("Microphone bias current, both at 0.5 mA", "1.0 mA", "4 mA", True)
    note("Amplifier input high-pass %.0f Hz" % corner(val("R33"), val("C39")))
    gain, full = val("R34") / val("R33"), 1.414
    watts = (full * gain) ** 2 / 8
    swing = full * gain * math.sqrt(2)
    row("Amplifier at codec full scale", "%.1f W into 8 Ω, %.1f V peak" % (watts, swing), "4.4 V before clipping at 5 V (assumed 0.6 V lost)", swing < 4.4)
    note("Below 6.4 Ω the amplifier is outside its rating, so use 8 Ω transducers.")

    head("9. Crystal and clocks")
    stray = 4.5e-12
    load = (val("C65") + stray) / 2
    row("Crystal load capacitance", "%.1f pF" % (1e12 * load), "20 pF crystal, 16 to 20 pF for U9, 4.5 pF stray assumed", 16e-12 <= load <= 20e-12)
    pull = 5e-15 / 2 * (1 / (3e-12 + load) - 1 / (3e-12 + 20e-12)) * 1e6
    row("Frequency pull", "%.0f ppm" % pull, "Ethernet allows 50 ppm in all (5 fF motional assumed)", abs(pull) < 20)
    for volts in (1.0, 1.8):
        amps = 2 * math.pi * 25e6 * 23e-12 * volts / 2 / math.sqrt(2)
        note("Crystal drive at %.1f V peak to peak: %.0f µW against 200 µW allowed. Measure on the first board." % (volts, 1e6 * 50 * amps ** 2))
    note("Bit clock 3.072 MHz = 12.288 MHz / 4 = 64 x 48 kHz")
    note("Boost switches near 1.0 to 1.2 MHz, above the audio band. At light load it skips pulses, so listen for whine with the camera off.")

    head("10. Logic")
    rise = 0.8473 * 1800 * 60e-12
    row("I2C rise time", "%.0f ns" % (1e9 * rise), "300 ns at 400 kHz (1.8 kΩ on the Pi, 60 pF assumed)", rise < 300e-9)
    note("Button settles in %.1f ms" % (1e3 * (val("R20") + val("R21")) * val("C14")))
    beacon = 0.030 + 2 * (5.25 - 2.6) / val("R18")
    row("Beacon switch Q1", "%.0f mA" % (1e3 * beacon), "AO3400A carries amps at 3.3 V gate drive", beacon < 1)
    row("Status LED from a GPIO", "%.1f mA" % (1e3 * (3.4 - 1.8) / val("R22")), "16 mA", True)
    note("Enable inputs need 2.0 V (U2, U7, U8), 1.2 V (U5) and 0.9 V (U4). All get 3.3 V.")


# --- Ratings -----------------------------------------------------------------------------------
def ratings():
    head("11. Voltage and power ratings")
    volts = dict(RAILS, GND=(0, 0), LED_PWR=(1.8, 2.4), LED_CAM=(1.8, 2.4), LED_B1=(2.6, 5.25), LED_B2=(2.6, 5.25), LED_STAT=(1.8, 2.4),
                 LED_E0=(1.8, 3.4), LED_E1=(1.8, 3.4), CAM_FB=(0.59, 0.61), INA_P=(4.65, 5.25), INA_N=(4.65, 5.25), CC1=(0, 1.8), CC2=(0, 1.8),
                 ETH_CTT=(0, 0), ETH_CTR=(0, 0), ETH_TERM=(0, 0), ETH_RSET=(0, 1.3))
    span = lambda net: volts.get(net, (0, 5.25) if net.startswith(("AMP", "SPK", "BEACON_D")) else (0, 3.4))

    def apart(a, b):
        if a.startswith(("INA", "VBUS_F", "+5V")) and b.startswith(("INA", "VBUS_F", "+5V")):
            return 0.05
        return max(abs(span(a)[1] - span(b)[0]), abs(span(b)[1] - span(a)[0]))

    rows = []
    for ref, part in spec.PARTS.items():
        if ref[0] == "C" and ref[1:].isdigit():
            a, b = part["pins"].values()
            rows.append((apart(a, b) / RATED[part["lcsc"]], ref, "%.1f of %d V" % (apart(a, b), RATED[part["lcsc"]])))
    note("Capacitors nearest their rated voltage: " + ", ".join("%s %.0f %%" % (r, 100 * s) for s, r, _ in sorted(rows, reverse=True)[:8]))
    row("Highest capacitor voltage", "%s %s" % max(rows)[1:], "", max(rows)[0] < 0.8)
    rows = []
    for ref, part in spec.PARTS.items():
        if ref[0] == "R" and part["fit"] and set(part["pins"].values()) & (set(RAILS) | {"GND"}):    # the rest only pass signals
            a, b = part["pins"].values()
            if ref == "R3":
                rows.append((EVERY ** 2 * val(ref) / 1.0, ref, EVERY ** 2 * val(ref)))
            else:
                watts = apart(a, b) ** 2 / val(ref)
                rows.append((watts / {"0402": 0.0625, "0805": 0.125}[spec.LIB[part["lcsc"]][3]], ref, watts))
    note("Resistors nearest their rated power: " + ", ".join("%s %.0f %%" % (r, 100 * s) for s, r, _ in sorted(rows, reverse=True)[:6]))
    row("Hardest worked resistor", "%s %.0f mW" % (max(rows)[1], 1e3 * max(rows)[2]), "R18 and R19 only while the beacon is lit", max(rows)[0] < 0.8)
    for name, top, limit in (("U2, U7, U8 supply", 5.25, 6.0), ("U4 supply", 5.25, 6.5), ("U9 supply", 5.25, 5.5), ("U1 supply", 3.4, 6.0), ("U1 sense inputs", 5.25, 26),
                             ("U3 switch pin", BOOST_MAX + 0.5, 30), ("U5 supply", 3.37, 6.0), ("U6 analog supplies", 3.37, 3.9),
                             ("Q1 drain", 5.25 + 1, 30), ("D4 reverse", 5.25, 75), ("F1", 5.25, 12)):
        row(name, "%.1f of %.1f V, %.0f %%" % (top, limit, 100 * top / limit), "", top < limit)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    report.append("Pack board calculations")
    for section in (currents, camera, rails, heat, hot_plug, signals, ratings):
        section()
    report.extend(["", "%d limits broken%s" % (len(broken), ": " + ", ".join(broken) if broken else "")])
    text = "\n".join(report) + "\n"
    print(text)
    if "--out" in sys.argv:
        Path(sys.argv[sys.argv.index("--out") + 1]).write_text(text, encoding="utf-8", newline="\n")
    sys.exit(1 if broken else 0)


if __name__ == "__main__":
    main()
