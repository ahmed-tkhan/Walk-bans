"""Check EasyEDA's parts list and placement file against the design, then write the two files JLCPCB's assembly form takes.

    python designs/pack-board/assembly.py BOM.csv PICK_AND_PLACE.csv            check only
    python designs/pack-board/assembly.py BOM.csv PICK_AND_PLACE.csv OUTDIR     also write OUTDIR/jlcpcb-bom.csv and jlcpcb-cpl.csv

Both inputs are the files EasyEDA exports from the board: tab separated, UTF-16.
"""

import csv
import io
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout  # noqa: E402
import spec  # noqa: E402

BY_HAND = {"J2": "body goes under the board, pins soldered on top", "J3": "through-hole pin header"}


def read(path):
    return list(csv.DictReader(io.StringIO(Path(path).read_bytes().decode("utf-16")), delimiter="\t"))


def check(bom, places):
    bad = []
    listed = Counter()
    for line in bom:
        refs = line["Designator"].split(",")
        if len(refs) != int(line["Quantity"]):
            bad.append("BOM line %s: %s parts, quantity %s" % (line["No."], len(refs), line["Quantity"]))
        for ref in refs:
            listed[ref] += 1
            want = spec.PARTS.get(ref)
            if not want:
                bad.append("BOM has unknown part " + ref)
            elif want["lcsc"] != line["Supplier Part"]:
                bad.append("%s is %s in the BOM, should be %s" % (ref, line["Supplier Part"], want["lcsc"]))
    fitted = {ref for ref, p in spec.PARTS.items() if p["fit"]}
    bad += ["%s is missing from the BOM" % r for r in sorted(fitted - set(listed))]
    bad += ["%s must not be in the BOM" % r for r in sorted(set(listed) - fitted)]
    bad += ["%s is in the BOM %d times" % (r, n) for r, n in listed.items() if n > 1]

    seen = {p["Designator"]: p for p in places}
    bad += ["%s has no placement" % r for r in sorted(set(spec.PARTS) - set(seen))]
    for ref, p in seen.items():
        x, y, angle = layout.PLACE[ref]
        got = [float(p[k].replace("mm", "")) for k in ("Mid X", "Mid Y")]
        if abs(got[0] - x) > 0.01 or abs(got[1] - y) > 0.01:
            bad.append("%s is at %s, should be at %s" % (ref, got, (x, y)))
        if abs((float(p["Rotation"]) - angle + 180) % 360 - 180) > 0.1:
            bad.append("%s is turned %s, should be %s" % (ref, p["Rotation"], angle))
        if p["Layer"] != "T":
            bad.append("%s is not on the top" % ref)
    return bad


def write(bom, places, out):
    """Machine-placed parts only: no unfitted links, no hand-soldered headers."""
    out.mkdir(parents=True, exist_ok=True)
    keep = [r for r, p in spec.PARTS.items() if p["fit"] and r not in BY_HAND]
    with open(out / "jlcpcb-bom.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for line in bom:
            refs = [r for r in line["Designator"].split(",") if r in keep]
            if refs:
                w.writerow([line["Manufacturer Part"], ",".join(refs), line["Footprint"], line["Supplier Part"]])
    with open(out / "jlcpcb-cpl.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for p in sorted(places, key=lambda p: spec.ref_key(p["Designator"])):
            if p["Designator"] in keep:
                w.writerow([p["Designator"], p["Mid X"], p["Mid Y"], "Top", "%g" % (float(p["Rotation"]) % 360)])
    return len(keep)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    bom, places = read(sys.argv[1]), read(sys.argv[2])
    bad = check(bom, places)
    print("BOM: %d lines, %d parts. Placement: %d parts. Differences from the design: %d" % (
        len(bom), sum(int(line["Quantity"]) for line in bom), len(places), len(bad)))
    for line in bad:
        print("  ", line)
    if len(sys.argv) > 3 and not bad:
        count = write(bom, places, Path(sys.argv[3]))
        print("wrote jlcpcb-bom.csv and jlcpcb-cpl.csv with %d machine-placed parts" % count)
        print("left out: %s; by hand: %s" % (", ".join(r for r, p in spec.PARTS.items() if not p["fit"]), ", ".join(BY_HAND)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
