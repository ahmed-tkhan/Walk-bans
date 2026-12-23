"""Compare a netlist read back from EasyEDA with spec.py, pin by pin.

    python designs/pack-board/check_netlist.py designs/pack-board/evidence/schematic-netlist.json
    python designs/pack-board/check_netlist.py designs/pack-board/production/pack-board-rev-a.356a

The first input comes from the schematic: {"parts": {ref: {"lcsc": ..., "bom": bool, "pins": {pin: net}}}}.
The second is the IPC-D-356A file that the factory's bare-board tester uses. It comes from the finished board, so
its test points and vias are compared too.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec  # noqa: E402


def compare(parts):
    bad = ["%s is only in %s" % (ref, "spec.py" if ref in spec.PARTS else "EasyEDA")
           for ref in sorted(set(spec.PARTS) ^ set(parts))]
    for ref, want in spec.PARTS.items():
        got = parts.get(ref)
        if not got:
            continue
        if got["lcsc"] != want["lcsc"]:
            bad.append("%s is %s, should be %s" % (ref, got["lcsc"], want["lcsc"]))
        if got["bom"] != want["fit"]:
            bad.append("%s is %s in the BOM" % (ref, "" if got["bom"] else "not"))
        for pin in sorted(set(want["pins"]) | set(got["pins"])):
            net = want["pins"].get(pin, "(no such pin)")
            net = "" if net == spec.NC else net
            if got["pins"].get(pin) != net:
                bad.append("%s.%s is on '%s', should be on '%s'" % (ref, pin, got["pins"].get(pin), net))
    return bad


def read_tester_file(path):
    """Pins, test points and via counts of an IPC-D-356A file."""
    text = Path(path).read_text(encoding="utf-8")
    alias = dict(re.findall(r"^C +(\S+) replaces (\S+)", text, re.M))        # pin names too long for the format
    pins, tests, vias = {}, {}, Counter()
    for line in text.splitlines():
        if not re.match(r"3[1267]7", line):
            continue
        net, ref, pin = line[3:17].strip(), line[20:26].strip(), line[27:31].strip()
        net = "" if net == "N/C" else net
        if ref == "VIA":
            vias[net] += 1
        elif ref:
            pins.setdefault(ref, {})[alias.get(pin, pin)] = net
        elif re.match(r"TP\d+$", pin):
            tests[pin] = net
    return pins, tests, vias


def compare_tester_file(path):
    import layout
    pins, tests, vias = read_tester_file(path)
    bad = compare({ref: {"lcsc": spec.PARTS.get(ref, {}).get("lcsc"), "bom": spec.PARTS.get(ref, {}).get("fit"), "pins": p}
                   for ref, p in pins.items()})
    bad += ["%s is on '%s', should be on '%s'" % (n, tests.get(n), layout.TEST.get(n, [None])[0])
            for n in sorted(set(tests) | set(layout.TEST)) if tests.get(n) != layout.TEST.get(n, [None])[0]]
    want = Counter(v[0] for v in json.loads((Path(__file__).parent / "routes.json").read_text(encoding="utf-8"))["vias"])
    want["GND"] += 5                                                         # inside U6's footprint
    bad += ["%s has %d vias, should have %d" % (n, vias[n], want[n]) for n in sorted(set(vias) | set(want)) if vias[n] != want[n]]
    print("parts %d, pins %d, test points %d, vias %d, differences %d" % (
        len(pins), sum(map(len, pins.values())), len(tests), sum(vias.values()), len(bad)))
    return bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1].lower().endswith(".356a"):
        found = compare_tester_file(sys.argv[1])
        for line in found[:40]:
            print("  ", line)
        sys.exit(1 if found else 0)
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["parts"]
    found = compare(data)
    nets = {n for p in data.values() for n in p["pins"].values() if n}
    print("parts %d, pins %d, nets %d, differences %d" % (
        len(data), sum(len(p["pins"]) for p in data.values()), len(nets), len(found)))
    for line in found[:40]:
        print("  ", line)
    sys.exit(1 if found else 0)
