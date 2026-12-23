"""Helpers for the glasses CAD: pictures, clash checks, wall thickness, export and a test slice for the Bambu H2S.

Run your CAD script with   "../cad/Scripts/python.exe" your_script.py   and start it with
    import sys; sys.path.insert(0, r"<swarm>/tools"); from cadkit import *
"""
import json, os, re, subprocess, sys, zipfile
from pathlib import Path
import numpy as np

COLOURS = ["#3b3f46", "#4c8bd6", "#e08a3c", "#5aa469", "#c65353", "#8d6cc4", "#c9b03a", "#5bb8c4", "#b06d9d", "#8a8f98"]


def _poly(shape, tol=0.05, ang=0.2):
    import pyvista as pv
    pts, tri = shape.tessellate(tol, ang)
    p = np.array([[v.X, v.Y, v.Z] for v in pts], float)
    f = np.hstack([np.full((len(tri), 1), 3), np.array(tri, int)]).ravel()
    return pv.PolyData(p, f)


def picture(parts, path, views=("iso",), size=(1600, 1000), see_through=(), cut=None, labels=True, title=None, zoom=1.0):
    """parts: dict name -> build123d shape. views: iso, front, back, left, right, top, bottom or (dx, dy, dz) camera direction.
    see_through: names drawn transparent. cut: (origin, normal) removes the half the normal points to, to look inside."""
    import pyvista as pv
    pv.OFF_SCREEN = True
    n = len(views); cols = 1 if n == 1 else 2; rows = (n + cols - 1) // cols
    pl = pv.Plotter(off_screen=True, shape=(rows, cols), window_size=(size[0], size[1] * (rows if n > 1 else 1)), border=False)
    dirs = {"iso": (1, -1.4, 0.9), "iso2": (-1, -1.4, 0.9), "isoback": (1, 1.4, 0.9), "front": (0, -1, 0), "back": (0, 1, 0),
            "left": (-1, 0, 0), "right": (1, 0, 0), "top": (0, 0, 1), "bottom": (0, 0, -1)}
    meshes = {k: _poly(s) for k, s in parts.items()}
    for i, v in enumerate(views):
        pl.subplot(i // cols, i % cols); pl.set_background("white")
        for j, (name, m) in enumerate(meshes.items()):
            if cut is not None:
                m = m.clip(normal=cut[1], origin=cut[0], invert=True)
                if m.n_points == 0: continue
            pl.add_mesh(m, color=COLOURS[j % len(COLOURS)], opacity=0.25 if name in see_through else 1.0, smooth_shading=False,
                        specular=0.2, label=name)
        d = np.array(dirs[v] if isinstance(v, str) else v, float); d /= np.linalg.norm(d)
        up = (0, 0, 1) if abs(d[2]) < 0.95 else (0, 1, 0)
        c = np.array(pl.bounds).reshape(3, 2).mean(1); r = np.linalg.norm(np.ptp(np.array(pl.bounds).reshape(3, 2), axis=1))
        pl.camera.focal_point = c; pl.camera.position = c + d * r * 2; pl.camera.up = up; pl.enable_parallel_projection()
        pl.reset_camera(); pl.camera.zoom(0.95 * zoom)
        pl.add_text((title + "  " if title else "") + (v if isinstance(v, str) else str(v)), font_size=9, color="black")
        if labels and i == 0: pl.add_legend(bcolor="white", border=False, size=(0.22, min(0.03 * len(meshes) + 0.02, 0.4)), face="rectangle", loc="lower left")
    Path(path).parent.mkdir(parents=True, exist_ok=True); pl.screenshot(str(path)); pl.close(); return str(path)


def clashes(parts, limit=0.01, skip=()):
    """Every pair of parts that share volume. Returns [(a, b, mm3, bounding box)]. skip: pairs (as sets or tuples) meant to overlap."""
    names = list(parts); out = []; skip = {frozenset(s) for s in skip}
    boxes = {k: parts[k].bounding_box() for k in names}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if frozenset((a, b)) in skip: continue
            A, B = boxes[a], boxes[b]
            if any(getattr(A.max, k) <= getattr(B.min, k) or getattr(B.max, k) <= getattr(A.min, k) for k in "XYZ"): continue
            c = parts[a] & parts[b]
            vol = sum(s.volume for s in (c if isinstance(c, (list, tuple)) else [c]) if s is not None and hasattr(s, "volume"))
            if vol > limit:
                bb = c.bounding_box() if hasattr(c, "bounding_box") else None
                out.append((a, b, round(vol, 3), str(bb)))
    return out


def gap(a, b):
    """Smallest distance between two shapes in mm (0 when they touch or overlap)."""
    return a.distance_to(b)


def thin_walls(shape, limit=1.0, samples=4000, seed=1):
    """Shoots rays inwards from the surface. Returns (thinnest, share below limit, some points of thin places)."""
    import trimesh
    pts, tri = shape.tessellate(0.03, 0.15)
    m = trimesh.Trimesh([[v.X, v.Y, v.Z] for v in pts], tri, process=True)
    p, f = trimesh.sample.sample_surface(m, samples, seed=seed); n = -m.face_normals[f]
    loc, ray, _ = m.ray.intersects_location(p + n * 1e-3, n, multiple_hits=False)
    d = np.full(len(p), np.inf); d[ray] = np.linalg.norm(loc - p[ray], axis=1)
    ok = d > 0.02; d, p = d[ok], p[ok]; bad = d < limit
    return float(d.min()), float(bad.mean()), [tuple(np.round(x, 1)) + (round(float(t), 2),) for x, t in sorted(zip(p[bad].tolist(), d[bad]), key=lambda q: q[1])[:12]]


def save(shape, base):
    """Writes base.step and base.stl."""
    from build123d import export_step, export_stl
    Path(base).parent.mkdir(parents=True, exist_ok=True)
    export_step(shape, str(base) + ".step"); export_stl(shape, str(base) + ".stl", tolerance=0.01, angular_tolerance=0.1)


BBL = Path(r"C:\Program Files\Bambu Studio")


def _profile(kind, name):
    p = BBL / "resources/profiles/BBL" / kind / (name + ".json"); d = json.loads(p.read_text(encoding="utf-8")); out = {}
    if d.get("inherits"): out.update(_profile(kind, d["inherits"]))
    out.update(d); return out


def slice_h2s(stl, outdir, nozzle="0.2", process="0.10mm Standard @BBL H2S 0.2 nozzle", filament="Bambu ASA @BBL H2S 0.2 nozzle", support=False, extra=None, orient=False):
    """Slices one STL with Bambu Studio's command line for the H2S. Returns time, weight and warnings. Prints nothing on a printer."""
    out = Path(outdir).resolve(); out.mkdir(parents=True, exist_ok=True); names = {}
    for kind, name in (("machine", f"Bambu Lab H2S {nozzle} nozzle"), ("process", process), ("filament", filament)):
        d = _profile(kind, name); d.pop("inherits", None); d["from"] = "system"; d.setdefault("type", kind)
        if kind == "process":
            d["enable_support"] = "1" if support else "0"; d.update(extra or {})
        f = out / f"{kind}.json"; f.write_text(json.dumps(d, indent=1), encoding="utf-8"); names[kind] = str(f)
    three = out / (Path(stl).stem + ".gcode.3mf")
    if three.exists(): three.unlink()
    cmd = [str(BBL / "bambu-studio.exe"), "--load-settings", names["machine"] + ";" + names["process"], "--load-filaments", names["filament"],
           "--curr-bed-type", "Textured PEI Plate", "--arrange", "1", "--orient", "1" if orient else "0", "--slice", "0", "--debug", "2",
           "--outputdir", str(out), "--export-3mf", three.name, str(Path(stl).resolve())]
    r = subprocess.run(cmd, capture_output=True, timeout=600, creationflags=0x08000000)
    log = (r.stdout + r.stderr).decode("utf-8", "replace"); res = {"exit": r.returncode, "file": str(three)}
    if three.exists():
        z = zipfile.ZipFile(three); t = z.read("Metadata/slice_info.config").decode() if "Metadata/slice_info.config" in z.namelist() else ""
        for k in ("prediction", "weight"):
            m = re.search(rf'key="{k}" value="([^"]+)"', t); res[k] = float(m.group(1)) if m else None
        res["warnings"] = re.findall(r'<warning msg="([^"]+)"', t)
    else: res["log"] = log[-1500:]
    return res
