"""Draw the board in EasyEDA, check it there and export the factory files.

    python designs/pack-board/easyeda/board.py check            save, open again, compare with the design, run the rule check
    python designs/pack-board/easyeda/board.py export FOLDER    the same, then write the factory files to FOLDER
    python designs/pack-board/easyeda/board.py pull             bring tracks, vias and part numbers changed in EasyEDA into routes.json
    python designs/pack-board/easyeda/board.py load             change the board in EasyEDA to what layout.py and routes.json say
    python designs/pack-board/easyeda/board.py model FILE.step  write the board with its parts as a 3D model, about 50 MB, for designing a case

The project has to be open in the EasyEDA Pro desktop program. The design is layout.py for the parts,
holes, pours and labels, and routes.json for the copper. `load` replaces what was changed by hand in
EasyEDA. It first saves the old copper as routes.before-load.json. Run `pull` first to keep it.
Needs shapely.
"""

import base64
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from shapely.geometry import LineString, Polygon  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

import layout  # noqa: E402

PROGRAM = os.environ.get("EASYEDA_PRO", r"C:\Program Files\EasyEDA-Pro\easyeda-pro.exe")
ABOUT = dict(line.split(": ", 1) for line in (HERE.parent / "project.txt").read_text(encoding="utf-8").splitlines() if ": " in line)
PROJECT, BOARD = ABOUT["Project id"], ABOUT["Board"]
ROUTES, KEPT = HERE.parent / "routes.json", HERE.parent / "routes.before-load.json"
LAYERS = {1: 1, 2: 15, 3: 16, 4: 2}         # copper layer from the top: EasyEDA's number for it
NEAR = 0.012                                # EasyEDA rounds to 0.1 mil, so this many mm count as equal
FILES = {"gerber": "gerber.zip", "netlist": "netlist.356a", "bom": "bom.csv", "positions": "positions.csv"}


# -- talking to EasyEDA --------------------------------------------------------

def command(*arguments, wait=60):
    done = subprocess.run([PROGRAM, *map(str, arguments)], capture_output=True, timeout=wait)
    text = done.stdout.decode("utf-8", "replace").strip()
    try:
        answer = json.loads(text)
    except ValueError:
        sys.exit(f"EasyEDA gave no answer: {text[:300]} {done.stderr.decode('utf-8', 'replace')[:300]}")
    if not answer.get("ok"):
        error = answer.get("error", answer)
        sys.exit("EasyEDA: " + str(error.get("message", error) if isinstance(error, dict) else error)[:1000])
    return answer["value"]


def run(session, code, seconds=120, **arguments):
    """Run JavaScript in the editor. The arguments become ARGS, and MM is one millimetre in EasyEDA's unit."""
    handle, name = tempfile.mkstemp(suffix=".js")
    os.close(handle)
    try:
        Path(name).write_text(f"const ARGS = {json.dumps(arguments)}, MM = 39.37007874;\n{code}", encoding="utf-8")
        return command("invoke", "--session", session, "--code-file", name, "--timeout", seconds * 1000, wait=seconds + 30)
    finally:
        os.remove(name)


class Editor:
    """The EasyEDA window that has this project open."""

    def __init__(self):
        ask = "return (await eda.dmt_Project.getCurrentProjectInfo())?.uuid ?? null;"
        for s in command("session", "list"):
            other = s["path"] and HERE.parents[2] not in Path(s["path"]).resolve().parents
            if s["status"] == "alive" and not other and run(s["sessionId"], ask) == PROJECT:
                self.session = s["sessionId"]
                return
        sys.exit("Open the project in the EasyEDA Pro desktop program first.")

    def __call__(self, script, seconds=120, **arguments):
        return run(self.session, (HERE / (script + ".js")).read_text(encoding="utf-8"), seconds, **arguments)

    def read(self, fresh=False):
        self("open", board=BOARD, fresh=fresh)
        return self("read")

    def save(self):
        self("save", project=PROJECT)


# -- the design, and how the board differs from it -----------------------------

def design():
    routes = json.loads(ROUTES.read_text(encoding="utf-8"))
    return {"tracks": [(net, LAYERS[layer], width, *a, *b) for net, layer, width, points in routes["tracks"]
                       for a, b in zip(points, points[1:]) if math.dist(a, b) > 1e-4],
            "vias": [tuple(v) for v in routes["vias"]], "numbers": routes["part numbers"],
            "pours": [(name.upper(), net, LAYERS[layer], points) for name, net, layer, points in layout.AREAS],
            "marks": [("H%d" % i, "", *at) for i, at in enumerate(layout.HOLES, 1)] + [("FID%d" % i, "", *at) for i, at in enumerate(layout.FIDUCIALS, 1)]
            + [(name, net, x, y) for name, (net, x, y, _) in layout.TEST.items()]}


def by_net(tracks):
    groups = defaultdict(list)
    for t in tracks:
        groups[t[0], t[1]].append(t)
    return groups


def copper(tracks):
    return unary_union([LineString([t[3:5], t[5:7]]).buffer(t[2] / 2) for t in tracks])


def turned(a, b):
    return abs((a - b + 180) % 360 - 180) > 0.01


def far(a, b):
    return any(abs(p - q) > NEAR for p, q in zip(a, b))


def unmatched(wanted, found, same):
    """Both lists without the pairs that are the same."""
    left, missing = list(found), []
    for w in wanted:
        twin = next((f for f in left if same(w, f)), None)
        if twin is None:
            missing.append(w)
        else:
            left.remove(twin)
    return missing, left


def differ(kind, new, old):
    return [f"{kind} {n} is missing or changed" for n in new] + [f"{kind} {o} is not in the design" for o in old if o not in new]


def differences(want, have):
    """What to change on the board, and the same in words."""
    todo, words = {"tracks": [], "drop_tracks": [], "vias": [], "drop_vias": [], "place": {}}, []
    drawn, wanted = by_net(t[1:] for t in have["tracks"]), by_net(want["tracks"])
    ids = {}
    for t in have["tracks"]:
        ids.setdefault(tuple(t[1:]), []).append(t[0])
    for key in sorted(set(drawn) | set(wanted)):
        a, b = copper(wanted.get(key, [])), copper(drawn.get(key, []))
        if max(a.difference(b.buffer(NEAR)).area, b.difference(a.buffer(NEAR)).area) < 1e-4:
            continue
        words.append(f"copper of {key[0]} on layer {list(LAYERS.values()).index(key[1]) + 1}")
        new, old = unmatched(wanted.get(key, []), [tuple(t) for t in drawn.get(key, [])],
                             lambda w, f: abs(w[2] - f[2]) < NEAR and (not far(w[3:], f[3:]) or not far(w[3:], (*f[5:7], *f[3:5]))))
        todo["tracks"] += new
        todo["drop_tracks"] += [ids[t].pop() for t in old]
    new, old = unmatched(want["vias"], have["vias"], lambda w, f: w[0] == f[1] and not far(w[1:], f[2:]))
    todo["vias"], todo["drop_vias"] = new, [v[0] for v in old]
    words += [f"via missing: {v[0]} at {v[1]}, {v[2]}" for v in new] + [f"via not in the design: {v[1]} at {v[2]}, {v[3]}" for v in old]
    if have["arcs"]:
        words.append(f"{have['arcs']} curved tracks, which routes.json cannot hold")
    for ref, to in layout.PLACE.items():
        at = have["parts"].get(ref)
        if not at:
            words.append(f"{ref} is not on the board. Update the board from the schematic in EasyEDA")
        elif far(at, to[:2]) or turned(at[2], to[2]):
            todo["place"][ref] = to
            words.append(f"{ref} is at {at[0]}, {at[1]}, {at[2] % 360:.0f}°. The design says {to[0]}, {to[1]}, {to[2]}°")
    words += [f"{ref} is on the board and not in the design" for ref in have["parts"] if ref not in layout.PLACE]
    outline = lambda points: Polygon(list(zip(points[::2], points[1::2])))
    new, old = unmatched(want["pours"], have["pours"], lambda w, f: (*w[:3],) == (f[1].upper(), *f[2:4])
                         and Polygon(w[3]).symmetric_difference(outline(f[4])).area < 0.05)
    words += differ("pour", [p[0] for p in new], [p[1].upper() for p in old])
    new, old = unmatched(want["marks"], have["marks"], lambda w, f: w[:2] == (f[0], f[1]) and not far(w[2:], f[2:]))
    words += differ("pad", [m[0] for m in new], [m[0] for m in old])
    moved = [r for r in {*want["numbers"], *have["numbers"]} if r not in want["numbers"] or r not in have["numbers"]
             or far(want["numbers"][r], have["numbers"][r]) or turned(want["numbers"][r][2], have["numbers"][r][2])]
    if moved:
        words.append("part numbers moved, shown or hidden: " + ", ".join(sorted(moved)))
    printed = [(3, *label) for label in layout.LABELS] + [(4, *label) for label in layout.LABELS_BELOW]
    new, old = unmatched(printed, have["labels"], lambda w, f: (w[1], w[0]) == (f[0], f[1]) and not far(w[2:4], f[2:4]))
    words += differ("label", [t[1] for t in new], [t[0] for t in old])
    return todo, words


def write_routes(path, have):
    """The board's copper and part numbers, one item per line."""
    back = {v: k for k, v in LAYERS.items()}
    tidy = lambda v: round(v, 3)
    tracks = sorted([t[1], back[t[2]], tidy(t[3]), sorted([[tidy(t[4]), tidy(t[5])], [tidy(t[6]), tidy(t[7])]])] for t in have["tracks"])
    vias = sorted([v[1], *map(tidy, v[2:])] for v in have["vias"])
    numbers = sorted(have["numbers"].items(), key=lambda n: (re.match(r"\D+", n[0])[0], int(re.search(r"\d+", n[0])[0])))
    block = lambda name, lines, a, b: f'"{name}": {a}\n' + ",\n".join(lines) + f"\n{b}"
    path.write_text("{\n" + ",\n".join([
        block("tracks", map(json.dumps, tracks), "[", "]"), block("vias", map(json.dumps, vias), "[", "]"),
        block("part numbers", [f"{json.dumps(r)}: {json.dumps([tidy(p[0]), tidy(p[1]), round(p[2]) % 360])}" for r, p in numbers], "{", "}"),
    ]) + "\n}\n", encoding="utf-8", newline="\n")


# -- the commands --------------------------------------------------------------

def check(editor):
    editor.save()
    _, words = differences(design(), editor.read(fresh=True))
    print("The board is the design." if not words else f"{len(words)} differences between the board and the design:")
    for w in words[:40]:
        print("  " + w)
    rules = editor("rules", seconds=180)
    print(f"Design rule check: {rules['state']}, {rules['count']} errors")
    for kind, rule, x, y in rules["found"][:40]:
        print(f"  {kind}, {rule}, near {x or 0:.2f}, {y or 0:.2f}")
    return not words and not rules["count"]


def fetch(editor, kind):
    data, size = b"", None
    while size is None or len(data) < size:
        size, part = editor("export", seconds=240, file=kind, at=len(data))
        data += base64.b64decode(part)
    return data


def model(editor, path):
    editor("open", board=BOARD, fresh=False)
    path.write_bytes(fetch(editor, "model"))
    print(f"{path}, {path.stat().st_size / 1e6:.0f} MB. Two things in it are not real: J2 stands on the top, but belongs underneath, "
          "and J4 is missing because EasyEDA's library has no body for it.")
    return True


def export(editor, folder):
    if not check(editor):
        return False
    folder.mkdir(parents=True, exist_ok=True)
    for kind, name in FILES.items():
        data = fetch(editor, kind)
        (folder / name).write_bytes(data)
        if kind == "gerber":
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for item in z.infolist():
                    if not item.is_dir():
                        (folder / Path(item.filename).name).write_bytes(z.read(item))
        print(f"  {name}, {len(data)} bytes")
    return True


def pull(editor):
    want, have = design(), editor.read()
    _, words = differences(want, have)
    copper_changed = [w for w in words if w.startswith(("copper", "via", "part numbers"))]
    if any("curved" in w for w in words):
        sys.exit("Replace the curved tracks by straight ones first.")
    if copper_changed:
        write_routes(ROUTES, have)
    print(f"routes.json updated: {len(copper_changed)} changes" if copper_changed else "routes.json is up to date")
    for w in copper_changed:
        print("  " + w)
    rest = [w for w in words if w not in copper_changed]
    if rest:
        print("Not in routes.json. Change these in layout.py:")
        for w in rest:
            print("  " + w)
    return not rest


def load(editor):
    want, have = design(), editor.read()
    write_routes(KEPT, have)
    todo, words = differences(want, have)
    print(f"{len(words)} differences. The old copper is in {KEPT.name}")
    editor("parts", seconds=300, place=todo["place"])
    editor("copper", seconds=300, **{k: todo[k] for k in ("tracks", "vias", "drop_tracks", "drop_vias")})
    editor("marks", hole=2.7, holes=layout.HOLES, antenna=layout.ANTENNA, no_tracks=[(n, LAYERS[l], a) for n, l, a in layout.NO_TRACKS],
           test=[(n, t[0], t[1], t[2]) for n, t in layout.TEST.items()], test_pad=layout.TEST_PAD, fiducials=layout.FIDUCIALS)
    editor("pours", seconds=300, areas=[(n, net, LAYERS[l], p) for n, net, l, p in layout.AREAS])
    editor("labels", seconds=300, numbers=want["numbers"], labels=layout.LABELS, below=layout.LABELS_BELOW, holes=layout.HOLES, ring=layout.HOLE_RING)
    print(f"Drawn: {len(todo['place'])} parts moved, {len(todo['tracks'])} tracks and {len(todo['vias'])} vias added, "
          f"{len(todo['drop_tracks'])} and {len(todo['drop_vias'])} removed. Now run check.")
    return True


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    commands = {"check": check, "pull": pull, "load": load, "export": export, "model": model}
    name, rest = (sys.argv[1:2] or [""])[0], sys.argv[2:]
    if name not in commands or len(rest) != (name in ("export", "model")):
        sys.exit(__doc__)
    return 0 if commands[name](Editor(), *map(Path, rest)) else 1


if __name__ == "__main__":
    sys.exit(main())
