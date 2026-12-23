"""Compare a netlist read back from EasyEDA with spec.py, pin by pin.

    python designs/pack-board/check_netlist.py designs/pack-board/evidence/schematic-netlist.json

The input is {"parts": {ref: {"lcsc": ..., "bom": bool, "pins": {pin: net}}}}.
"""

import json
import sys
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


if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["parts"]
    found = compare(data)
    nets = {n for p in data.values() for n in p["pins"].values() if n}
    print("parts %d, pins %d, nets %d, differences %d" % (
        len(data), sum(len(p["pins"]) for p in data.values()), len(nets), len(found)))
    for line in found[:40]:
        print("  ", line)
    sys.exit(1 if found else 0)
