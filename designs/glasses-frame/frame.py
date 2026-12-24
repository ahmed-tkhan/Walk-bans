"""Glasses frame: front, two arms, two lids. All sizes in mm, all parameters at the top.

    python frame.py              build, export parts/, draw pictures/, write checks.txt with test slices
    python frame.py --no-slice   the same without the test slices
    python frame.py --draft      build, draw and check without writing to parts/ and pictures/

Needs build123d, pyvista, trimesh, cadkit.py and lens-outline.json (both next to this file).

Two sets of axes are used:
  front axes  x outwards from the middle of the face, y up along the leaning front, z forwards; z = 0 is the face in the middle
  arm axes    u outwards from the inner face of the corner, s backwards along the arm, h down from the straight top line
Both arms are modelled on the wearer's left (x > 0). The right one is mirrored at the end.
"""
import json, math, sys, tempfile, time, warnings
from pathlib import Path

import numpy as np
from build123d import *

warnings.filterwarnings("ignore", category=DeprecationWarning)
HERE = Path(__file__).resolve().parent
WORK = Path(tempfile.gettempdir()) / "glasses-frame"           # drafts and test slices
sys.path[:0] = [str(p) for p in (HERE, HERE.parent.parent / "tools") if (p / "cadkit.py").exists()]
from cadkit import clashes, save, slice_h2s

# ---------------------------------------------------------------- parameters
# position of front and arms
LEAN = 15.0                 # the front leans this much against the arms (degrees)
FLARE = 2.5                 # each arm opens outwards (degrees), about 140 between the arms at the ears
SEAM_X = 64.0               # half width of the front part
SEAM_GAP = 0.15             # gap between front and arm; closing it is the stop of the hinge
TOP_Y = 22.5                # height of the arms' top line at the seam (front axes)

# front
FACE_R = 350.0              # the face is bent around an upright cylinder
FRONT_T = 5.0
ROUND_FACE, ROUND_LOW, ROUND_BACK, ROUND_BROW_BACK = 1.3, 1.0, 1.0, 0.6

# lenses
LENS_X = 36.0
LENS_R = 110.0              # sphere the lens edge lies on: measure the real lens, 88 to 130
LENS_T = 2.0
GROOVE_AT = 2.2             # middle of the groove behind the face
GROOVE_W = 2.2
GROOVE_TIP = 0.1            # bottom of the groove outside the lens outline
LIP_FRONT, LIP_BACK = 0.6, 0.9   # the front lip is lower, so that the lens snaps in from the front
LENS_BEVEL = 0.4            # bevel around the lens opening on the face

# harness groove on the back of the front
HARNESS_W, HARNESS_D = 3.2, 1.4
HARNESS_OFF = 1.2           # from the lens outline to the groove

# nose pads
PAD_AT = (11.5, -3.2, -5.2)
PAD_AXES = (2.9, 10.0, 3.9)
PAD_TURN, PAD_SPLAY = 25.0, 20.0

# hinge: from the top arm eye, wire window, front eye, gap, arm eye. Heights along the leaning front
PIN_D, PIN_X, PIN_BACK = 2.0, 61.5, 2.65
EYE_D = 4.8
WINDOW_Y = (13.5, 18.0)     # open space for the harness, 4.5 high
FRONT_EYE_Y = (6.1, 13.5)
ARM_EYE_Y = (3.3, 5.9)
HOLE_TIGHT, HOLE_FREE = 2.1, 2.3   # arm eyes hold the pin, front eyes turn on it

# arm
ARM_H, ARM_T, END_T = 17.4, 10.4, 12.4   # height; thickness; thickness of the front end
WALL = 1.2
END_TO, THIN_FROM = 30.0, 45.0           # the front end keeps its thickness to 30 and is back to ARM_T at 45
CORNER_Y = 8.0                           # lower edge of the visible corner (front axes)
PLATE = 1.9                              # depth of the visible corner before the arm gets its full height
ROUND_OUT, ROUND_IN = 3.0, 1.2           # long edges of the arm, outside and head side
ROUND_CORNER = 1.5                       # upper outer edge at the camera
TAPER_FROM, TAPER_TO = 86.0, 110.0       # starts under the end of the speaker, the slope looks better when it is long
TIP_H, TIP_T, TIP_PADDLE, TIP_END_T = 9.0, 7.0, 10.0, 5.0
BEND_AT, BEND_LEN, BEND_DEG, TIP_L = 106.0, 30.0, 40.0, 42.0    # middle of the bend, length over which it bends softly, end of the tip behind it

# lid on the head side
LID_FROM, LID_TO = 17.5, 100.2
LID_GAP = 0.12
LID_FLOOR = END_T - ARM_T + WALL         # u of the lid's flat inner side
TONGUE = (15.0, 7.3, 10.8)               # s start, h from, h to
STRIP_NOTCH = (14.9, 2.0, 6.6)           # way in for the harness
SCREWS = ((69.9, 14.0), (97.3, 6.8))     # s, h of the M1.6 screws

# camera (right arm)
CAM_Y, CAM_DOWN = 15.0, 3.5              # height on the face; degrees below the arm
CAM_BACK = 2.6                           # lens front behind the outer face of the window
WINDOW_DISC, WINDOW_T, WINDOW_OPEN = 10.0, 1.0, 8.6
CAM_BORE, CAM_POCKET = 9.2, 10.3
CAM_VIEW = 78.0
LIGHT_D, LIGHT_X, LIGHT_Y = 1.5, 74.75, 9.9

# electronics
BOARD_U = LID_FLOOR + 2.0                # head side of both boards
CAM_BOARD = (16.0, 50.0, 14.4, 1.0)      # start, length, height, thickness
MUSIC_BOARD = (5.2, 26.0, 14.4, 0.8)
MUSIC_CUT = (5.8, 9.7)                   # lower front corner cut off: along the board, up
BATTERY = (31.6, 35.0, 13.0, 6.7)
RECORD_S = 28.0
MUSIC_BUTTONS = (6.0, 13.0, 20.0)        # from the front edge of the music board
BUTTON_U = 7.2
USB_S, USB_U = 58.0, BOARD_U + CAM_BOARD[3] + 1.6
MIC_S, MIC_H = (20.0, 46.0), 5.0
STATUS_S, STATUS_H = 20.0, 9.0

# speaker chamber
CHAMBER = (68.0, 95.0)
SPK_S, SPK_L, SPK_H, SPK_T = 83.0, 18.0, 13.0, 2.5
SPK_U, SPK_TOP = LID_FLOOR + 1.8, 1.4
SLOT_LOW = (14.0, 1.5)
SLOT_TOP = (16.0, 2.2, 77.5, 9.3)        # length, width, s, u

DENSITY = 1.07                           # ASA, g/cm3

# ---------------------------------------------------------------- small helpers
LOG = []
rad, sin, cos = math.radians, math.sin, math.cos


def note(text):
    LOG.append(text); print("  " + text, flush=True)


def one(shape, what="part"):
    """The single solid of a result. Crumbs are dropped and reported."""
    s = sorted(shape.solids(), key=lambda q: -q.volume)
    if not s: raise ValueError(what + ": nothing left")
    if len(s) > 1 and s[1].volume > 0.01: note(f"{what}: dropped {len(s) - 1} loose pieces, largest {s[1].volume:.2f} mm3")
    return s[0]


def attempt(shape, change, what):
    """Applies change(shape). If the result is broken the shape stays as it was."""
    try:
        new = one(change(shape), what)
        if new.is_valid and 0.5 < new.volume / shape.volume < 2: return new
    except Exception as e:
        note(f"{what}: {type(e).__name__}")
    note(f"{what}: skipped"); return shape


def soften(shape, pick, sizes, what):
    """Rounds the picked edges. Falls back to smaller radii, then to a chamfer, then leaves them sharp."""
    edges = pick(shape)
    for how in ("fillet", "chamfer"):
        for r in sizes if edges else ():
            try:
                new = one(shape.fillet(r, edges) if how == "fillet" else shape.chamfer(0.6 * r, None, edges), what)
                if new.is_valid and abs(new.volume / shape.volume - 1) < 0.2:
                    if how == "chamfer" or r != sizes[0]: note(f"{what}: {how} {r:g} instead of a fillet of {sizes[0]:g}")
                    return new
            except Exception: pass
    note(f"{what}: left sharp ({len(edges)} edges)"); return shape


def face_z(x, r=FACE_R):
    """Front axes: z of the bent sheet with radius r at x."""
    return math.sqrt(r * r - x * x) - FACE_R


def wire(points): return Wire([Edge.make_line(Vector(*a), Vector(*b)) for a, b in zip(points, points[1:] + points[:1])])
def extrude_poly(points, by): return Solid.extrude(Face(wire(points)), Vector(*by))
def side(points, u): return extrude_poly([(u[0], s, -h) for s, h in points], (u[1] - u[0], 0, 0))        # outline in s, h
def plan(points, h): return extrude_poly([(u, s, -h[0]) for s, u in points], (0, 0, h[0] - h[1]))          # outline in s, u
def cross(points, s): return extrude_poly([(u, s[0], -h) for u, h in points], (0, s[1] - s[0], 0))         # outline in u, h
def box(u, s, h): return side([(s[0], h[0]), (s[1], h[0]), (s[1], h[1]), (s[0], h[1])], u)


def rod(a, b, d):
    a, b = Vector(*a), Vector(*b)
    return one(Plane(origin=a, z_dir=b - a).location * Cylinder(d / 2, (b - a).length, align=(Align.CENTER, Align.CENTER, Align.MIN)))


def oblong(centre, normal, along, length, width, depth):
    face = (Plane(origin=centre, x_dir=along, z_dir=normal) * SlotOverall(length, width)).faces()[0]
    return Solid.extrude(face, Vector(*normal) * depth)


def bent_sheet(r_out, r_in=None, x=(-90, 90), y=(-60, 60), back=-260):
    """Front axes: the sheet between two radii, or everything behind r_out."""
    p = lambda r, a: Vector(a, y[0], face_z(a, r)); m = (x[0] + x[1]) / 2
    arc = lambda r, a, b: Edge.make_three_point_arc(p(r, a), p(r, m), p(r, b))
    if r_in: inner, c, d = [arc(r_in, x[1], x[0])], p(r_in, x[1]), p(r_in, x[0])
    else: c, d = Vector(x[1], y[0], back), Vector(x[0], y[0], back); inner = [Edge.make_line(c, d)]
    w = Wire([arc(r_out, *x), Edge.make_line(p(r_out, x[1]), c)] + inner + [Edge.make_line(d, p(r_out, x[0]))])
    return Solid.extrude(Face(w), Vector(0, y[1] - y[0], 0))


def smooth(points, sigma, step=0.25):
    """Evenly spaced points along a path, rounded with a Gaussian. sigma: length or function of x, y."""
    p = np.asarray(points, float); l = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    t = np.linspace(0, l[-1], int(l[-1] / step) + 1); q = np.c_[np.interp(t, l, p[:, 0]), np.interp(t, l, p[:, 1])]
    sg = np.array([sigma(*a) for a in q]) if callable(sigma) else np.full(len(q), sigma)
    m = int(4 * sg.max() / step) + 1; k = np.arange(1, m + 1)[:, None]
    w = np.vstack([(q[0] - (q[1] - q[0]) * k)[::-1], q, q[-1] + (q[-1] - q[-2]) * k]); i = np.arange(len(w))
    g = np.exp(-0.5 * ((i[None] - (np.arange(len(q)) + m)[:, None]) * step / sg[:, None]) ** 2)
    return g @ w / g.sum(1)[:, None]


def thin_out(path, step):
    """Fewer points for a spline. step: function of x, y."""
    keep, last = [path[0]], path[0]
    for p in path[1:-1]:
        if np.hypot(*(p - last)) >= step(*p): keep.append(p); last = p
    if np.hypot(*(path[-1] - last)) < 0.6 * step(*path[-1]) and len(keep) > 2: keep.pop()
    return np.array(keep + [path[-1]])


def spline(points, z=0.0): return Edge.make_spline([Vector(a, b, z) for a, b in points])
def both_sides(half): h = np.asarray(half, float); return np.vstack([h[:0:-1] * [-1, 1], h])   # half starts at x = 0
def mirrored(s): return s.mirror(Plane.YZ)


# ---------------------------------------------------------------- where things are
FRONT = Plane(origin=(0, 0, 0), x_dir=(1, 0, 0), z_dir=(0, -cos(rad(LEAN)), -sin(rad(LEAN)))).location   # front axes in the world
ARM = Location((FRONT * Pos(SEAM_X + SEAM_GAP, TOP_Y, face_z(SEAM_X + SEAM_GAP))).position, (0, 0, -FLARE))  # arm axes in the world
F2A, A2F = ARM.inverse() * FRONT, FRONT.inverse() * ARM
PIN_Z = face_z(SEAM_X, FACE_R - FRONT_T) - PIN_BACK
CORNER_X = SEAM_X + SEAM_GAP + END_T / 2
_a = math.asin(CORNER_X / FACE_R)
CORNER = Plane(origin=(CORNER_X, 0, face_z(CORNER_X)), x_dir=(cos(_a), 0, -sin(_a)), z_dir=(sin(_a), 0, cos(_a))).location  # flat on the corner's face
K2A = F2A * CORNER
HALF_T = FRONT_T / 2


def in_arm(x, y, z):
    p = (F2A * Pos(x, y, z)).position; return p.X, p.Y, -p.Z


def in_front(p):
    return (A2F * Pos(p.X, p.Y, p.Z)).position


# ---------------------------------------------------------------- lens
DATA = json.loads(next(p for p in (HERE / "lens-outline.json", HERE.parent.parent / "docs/frame/lens-outline.json") if p.exists()).read_text())


class Lens:
    """Outline, its normals and the depth of its edge, in axes flat on the face at the lens centre."""
    N = 72
    p = np.array(DATA["lens_outline"]); p = np.vstack([p, p[:1]]); l = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    t = np.linspace(0, l[-1], N, endpoint=False); q = np.c_[np.interp(t, l, p[:, 0]), np.interp(t, l, p[:, 1])]
    tan = np.roll(q, -1, 0) - np.roll(q, 1, 0); n = np.c_[tan[:, 1], -tan[:, 0]] / np.hypot(*tan.T)[:, None]
    n = n * np.sign((n * q).sum(1).mean())
    ball = LENS_R - np.sqrt(LENS_R ** 2 - (q ** 2).sum(1)); sheet = FACE_R - np.sqrt(FACE_R ** 2 - q[:, 0] ** 2)
    centre = GROOVE_AT - (ball - sheet).mean()      # depth of the lens centre behind the face
    edge = -(centre + ball)
    _b = math.asin(LENS_X / FACE_R)
    loc = Plane(origin=(LENS_X, 0, face_z(LENS_X)), x_dir=(cos(_b), 0, -sin(_b)), z_dir=(sin(_b), 0, cos(_b))).location

    @classmethod
    def ring(c, off, z):
        q = c.q + c.n * off; z = np.broadcast_to(z, (c.N,))
        return Wire([Edge.make_spline([Vector(a, b, d) for (a, b), d in zip(q, z)], periodic=True, parameters=list(np.linspace(0, 1, c.N + 1)))])

    @classmethod
    def opening(c):
        """Everything to remove from the front for one lens: opening, V groove along the sphere, bevel on the face."""
        g, f, b = GROOVE_W / 2, GROOVE_TIP - LIP_FRONT, GROOVE_TIP - LIP_BACK
        rings = [c.ring(f + LENS_BEVEL + 0.3, 15.0), c.ring(f + LENS_BEVEL + 0.3, 0.3 - c.sheet), c.ring(f, -LENS_BEVEL - c.sheet),
                 c.ring(f, c.edge + g), c.ring(GROOVE_TIP, c.edge), c.ring(b, c.edge - g), c.ring(b, -15.0)]
        return c.loc * Solid.make_loft(rings, ruled=True)

    @classmethod
    def body(c):
        g = LENS_T / 2; rings = [c.ring(-0.95, 15.0), c.ring(-0.95, c.edge + g), c.ring(0.0, c.edge), c.ring(-0.95, c.edge - g), c.ring(-0.95, -15.0)]
        ball = lambda r: Pos(0, 0, -c.centre - LENS_R) * Rot(90, 0, 0) * Sphere(r)
        return c.loc * one(Solid.make_loft(rings, ruled=True) & one(ball(LENS_R + g)) - one(ball(LENS_R - g)), "lens")


# ---------------------------------------------------------------- front
def front_outline():
    """The ready half outline, smoothed, with the end pieces running on past the seam so that all roundings run into it."""
    half = np.array(DATA["front_half_outline"]); k = int(np.argmax((half[:, 0] == 64) & (half[:, 1] > 0)))
    slope = (half[k, 1] - half[k - 1, 1]) / (half[k, 0] - half[k - 1, 0]); end = SEAM_X + 8
    top = np.vstack([[[0, 17.0]], half[:k + 1], [[end, half[k, 1] + slope * (end - half[k, 0])]]])
    low = half[k + 2:]; low = low[: int(np.argmax(low[:, 0] == 0)) + 1]
    low = np.vstack([[[end, 7.9], [67.4, 7.9], [65.6, 7.2], [64.5, 5.6], [64.05, 3.4], [63.9, -1.0], [63.7, -7.0]], low])[::-1]
    fine = lambda x, y: abs(x) > 62 and y > 2
    top = smooth(both_sides(top), 3.0); low = smooth(both_sides(low), lambda x, y: 1.3 if fine(x, y) else 2.0)
    top, low = thin_out(top, lambda x, y: 4.0), thin_out(low, lambda x, y: 1.0 if fine(x, y) else 3.0)
    for path in (top, low): path[[0, -1], 0] = -end, end      # exactly upright ends, or the cut with the bent sheet fails
    return top, low


def harness_groove():
    """Centre line above the lenses and across the bridge, plus the open corner where the harness turns to the hinge."""
    q = Lens.q + Lens.n * (HARNESS_OFF + HARNESS_W / 2)
    p = [(Lens.loc * Pos(a, b, -4)).position for a, b in q]; p = np.array([(v.X, v.Y) for v in p])
    use = (Lens.q[:, 1] > 8) & (Lens.q[:, 0] > -21.5) & ~((Lens.q[:, 0] > 0) & (p[:, 1] < 15.5))
    arch = p[use]; arch = arch[np.argsort(arch[:, 0])]
    c = smooth(both_sides(np.vstack([[[0, 13.7], [4.5, 14.4], [9.0, 16.0]], arch])), 1.5)
    d = np.gradient(c, axis=0); n = np.c_[-d[:, 1], d[:, 0]] / np.hypot(*d.T)[:, None] * HARNESS_W / 2
    up, dn = (thin_out(c + s * n, lambda x, y: 2.5) for s in (1, -1))
    z = -40.0; v = lambda p: Vector(p[0], p[1], z)
    band = Face(Wire([spline(up, z), Edge.make_line(v(up[-1]), v(dn[-1])), spline(dn[::-1], z), Edge.make_line(v(dn[0]), v(up[0]))]))
    corner = [(60.9, WINDOW_Y[0]), (60.1, 15.0), (58.8, 16.9), (57.8, WINDOW_Y[1] + 0.3), (66, WINDOW_Y[1] + 0.3), (66, WINDOW_Y[0])]
    area = [Solid.extrude(band, Vector(0, 0, 50))]
    for m in (1, -1): area.append(extrude_poly([(m * a, b, z) for a, b in corner], (0, 0, 50)))
    deep = bent_sheet(FACE_R - FRONT_T + HARNESS_D, back=-39)
    return [one(a & deep, "harness groove") for a in area]


def front_eye():
    y0, y1 = FRONT_EYE_Y; zb = face_z(62, FACE_R - FRONT_T) + 0.8; r = EYE_D / 2
    web = extrude_poly([(60.2, y0, zb), (PIN_X + r - 0.05, y0, zb), (PIN_X + r - 0.05, y0, PIN_Z), (PIN_X - r + 0.02, y0, PIN_Z)], (0, y1 - y0, 0))
    return one(web + rod((PIN_X, y0, PIN_Z), (PIN_X, y1, PIN_Z), EYE_D), "front eye")


def brow_facet():
    """Wedge above a facet on the brow. It brings the brow down to the arms' flat top at the seam and runs out at the back edge near x = 52."""
    a = np.array([SEAM_X + SEAM_GAP, TOP_Y, face_z(SEAM_X + SEAM_GAP)]); back = np.array([0, -sin(rad(LEAN)), -cos(rad(LEAN))])
    n = np.cross(back, np.array([-1, 0.352, 0.168])); n *= np.sign(n[1]) / np.linalg.norm(n)
    return one(Plane(origin=tuple(a), z_dir=tuple(n)).location * Box(60, 60, 20, align=(Align.CENTER, Align.CENTER, Align.MIN)))


def make_front():
    top, low = front_outline(); v = lambda p: Vector(p[0], p[1], -30)
    w = Wire([spline(top, -30), Edge.make_line(v(top[-1]), v(low[-1])), spline(low[::-1], -30), Edge.make_line(v(low[0]), v(top[0]))])
    body = one(Solid.extrude(Face(w), Vector(0, 0, 50)) & bent_sheet(FACE_R, FACE_R - FRONT_T), "front")

    def edges(r, where):
        ok = lambda p: abs(math.hypot(p.X, p.Z + FACE_R) - r) < 1e-3
        return lambda s: [e for e in s.edges() if ok(e @ 0.31) and ok(e @ 0.5) and abs((e @ 0.5).X) < SEAM_X + 7.9 and where(e @ 0.5)]
    body = soften(body, edges(FACE_R, lambda p: p.Y > 14), (ROUND_FACE, 1.0, 0.7), "front, brow edge")
    body = soften(body, edges(FACE_R, lambda p: p.Y < 14), (ROUND_LOW, 0.7), "front, lower edge")
    body = soften(body, edges(FACE_R - FRONT_T, lambda p: p.Y > 14), (ROUND_BROW_BACK, 0.4), "front, brow edge at the back")
    body = soften(body, edges(FACE_R - FRONT_T, lambda p: p.Y < 14), (ROUND_BACK, 0.7, 0.4), "front, lower edge at the back")
    wedge = brow_facet(); body = attempt(body, lambda b: b - [wedge, mirrored(wedge)], "brow facet")
    pad = Pos(*PAD_AT) * Rot(0, 0, PAD_TURN) * Rot(0, -PAD_SPLAY, 0) * scale(Sphere(1), by=PAD_AXES)
    pad = one(pad)
    body = attempt(body, lambda b: b + [pad, mirrored(pad)], "nose pads")
    cut = Lens.opening(); body = one(body - [cut, mirrored(cut)], "lens openings")
    body = one(body - harness_groove(), "harness groove")
    eye = front_eye(); body = one(body + [eye, mirrored(eye)], "front eyes")
    hole = rod((PIN_X, -20, PIN_Z), (PIN_X, 40, PIN_Z), HOLE_FREE)
    seam = A2F * box((-SEAM_GAP, 40), (-60, 40), (-40, 60))
    return one(body - [hole, mirrored(hole), seam, mirrored(seam)], "front")


# ---------------------------------------------------------------- arm, outside
def ease(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)
def height(q): return ARM_H - (ARM_H - TIP_H) * ease((q - TAPER_FROM) / (TAPER_TO - TAPER_FROM))
def inner(q): return (END_T - ARM_T) * ease((q - END_TO) / (THIN_FROM - END_TO)) + 0.6 * ease((q - 98) / 14)
def outer(q): return END_T - (ARM_T - TIP_T - 0.6) * ease((q - 93) / 20)


Q_END = BEND_AT + TIP_L
_q = np.arange(0, Q_END + 5, 0.05)
_f = np.array([rad(BEND_DEG) * ease((q - BEND_AT) / BEND_LEN + 0.5) for q in _q])
_s, _h = (np.r_[0, np.cumsum(g(_f)[:-1] * 0.05)] for g in (np.cos, np.sin))        # the top line, by its length q
_H = np.array([height(q) for q in _q])


def top_at(s): return float(np.interp(s, _s, _h))
def bottom_at(s): return float(np.interp(s, _s - _H * np.sin(_f), _h + _H * np.cos(_f)))


def section(q):
    """Rounded rectangle at length q along the straight, then bent, top line."""
    f, s, h = (float(np.interp(q, _q, a)) for a in (_f, _s, _h))
    H, u0, u1 = height(q), inner(q), outer(q)
    ro = ROUND_CORNER + (ROUND_OUT - ROUND_CORNER) * ease((q - 16) / 16); rb = 2.2 + (ROUND_OUT - 2.2) * ease((q - 16) / 16)
    ri = 0.25 + (ROUND_IN - 0.25) * ease((q - 16) / 5)
    ri += 1.5 * ease((q - 98) / 8)
    t = (q - TAPER_TO) / (Q_END - TAPER_TO); drop = 0.0
    if t > 0:
        H = TIP_H + (TIP_PADDLE - TIP_H) * ease((t - 0.25) / 0.5); T = TIP_T + (TIP_END_T - TIP_T) * ease(t); u1 = u0 + T
        ro = rb = ri = 0.4 * T
        e = (Q_END - q) / 6.0
        if e < 1:                                     # rounded end
            g = math.sqrt(max(1 - (1 - e) ** 2, 0.02)); m = (u0 + u1) / 2; drop = H * (1 - g) / 2
            H, u0, u1 = H * g, m - T * g / 2, m + T * g / 2; ro = rb = ri = ro * g
    up, base = Vector(0, sin(f), cos(f)), Vector(0, s, -h)
    P = lambda u, v: base + Vector(u, 0, 0) - up * (v + drop)
    out, c = [], 1 - math.sqrt(0.5)
    corners = [(u0, 0, ri, 1, 1), (u1, 0, ro, -1, 1), (u1, H, rb, -1, -1), (u0, H, ri, 1, -1)]
    pts = []
    for i, (u, v, r, a, b) in enumerate(corners):
        p, m, n = P(u, v + b * r), P(u + a * c * r, v + b * c * r), P(u + a * r, v)
        pts.append((p, m, n) if i % 2 == 0 else (n, m, p))
    for i in range(4):
        out += [Edge.make_three_point_arc(*pts[i]), Edge.make_line(pts[i][2], pts[(i + 1) % 4][0])]
    return Wire(out)


def arm_outside():
    """Front block with the visible corner, then a loft over many sections to the tip."""
    # rear part
    q = [16, 17, 18.5, 20, 22, 24.5, 27, END_TO] + list(np.linspace(END_TO, THIN_FROM, 11)[1:]) \
        + list(np.linspace(TAPER_FROM, BEND_AT + BEND_LEN / 2, 27)) + list(np.linspace(BEND_AT + BEND_LEN / 2, Q_END - 6, 8)[1:]) \
        + [Q_END - 6 * (1 - x) for x in (0.2, 0.4, 0.58, 0.74, 0.87, 0.95, 1.0)]
    rear = one(Solid.make_loft([section(a) for a in q], ruled=True), "arm loft")
    # front block
    b = box((0, END_T), (-8, 16), (0, ARM_H))
    b = one(b & (F2A * bent_sheet(FACE_R, x=(45, 100), y=(-40, 60))), "corner")
    dz = 12 * math.tan(rad(15))                       # the step behind the corner stands 15 degrees off the face
    low = [(-14, CORNER_Y, 5), (-14, CORNER_Y, -PLATE), (-14, CORNER_Y - 12, -PLATE - dz), (-14, CORNER_Y - 12, 5)]
    b = one(b - K2A * extrude_poly(low, (28, 0, 0)), "corner step")
    X = lambda e: [(e @ t).X for t in (0, 0.5, 1)]
    across = lambda e: min(X(e)) < 0.01 and max(X(e)) > END_T - 0.01
    b = soften(b, lambda s: [e for e in s.edges() if across(e) and (e @ 0.5).Z < -16 and 5 < (e @ 0.5).Y < 14], (2.5, 1.5, 0.8), "arm, jaw")
    b = soften(b, lambda s: [e for e in s.edges() if across(e) and -14.5 < (e @ 0.5).Z < -12 and (in_front(e @ 0.5)).Z < face_z(CORNER_X) - 0.5 * PLATE],
               (0.8, 0.4), "arm, step under the corner")
    side_edge = lambda e: min(X(e)) > END_T - 0.01 and (e @ 0.5).Y < 15.99 and not on_face(e)
    b = soften(b, lambda s: [e for e in s.edges() if side_edge(e) and (e @ 0.5).Z < -8], (2.2, 1.5, 0.8), "arm, lower outer edge")
    b = attempt(b, lambda s: s - facet(), "corner facet")
    b = soften(b, lambda s: [e for e in s.edges() if side_edge(e) and (e @ 0.5).Z > -5], (ROUND_CORNER, 1.0, 0.6), "arm, upper outer edge")
    b = soften(b, lambda s: [e for e in s.edges() if on_face(e) and max(X(e)) > 0.01], (ROUND_FACE, 1.0, 0.7, 0.4), "arm, edge of the face")
    return one(b + rear, "arm")


def on_face(e):
    return all(abs(math.hypot(p.X, p.Z + FACE_R) - FACE_R) < 2e-3 for p in (in_front(e @ t) for t in (0.2, 0.5, 0.8)))


def facet(lower=0.0):
    """Wedge above the slanted facet that carries the falling brow line across the corner."""
    a, b, c = np.array([0, -2.0, 0]), np.array([END_T, 9.0, 0]), np.array([END_T, 2.2, -1.5])
    n = np.cross(b - a, c - a); n /= np.linalg.norm(n); n *= np.sign(n[2])
    return one(Plane(origin=tuple(a - n * lower), z_dir=tuple(n)).location * Box(60, 60, 20, align=(Align.CENTER, Align.CENTER, Align.MIN)))


def arm_eyes():
    r = EYE_D / 2; out = []
    for y0, y1 in ((WINDOW_Y[1], 24.0), ARM_EYE_Y):
        web = extrude_poly([(PIN_X, y0, PIN_Z + 0.4), (65.1, y0, PIN_Z + 0.4), (65.1, y0, PIN_Z - r), (PIN_X, y0, PIN_Z - r)], (0, y1 - y0, 0))
        eye = one(web + rod((PIN_X, y0, PIN_Z), (PIN_X, y1, PIN_Z), EYE_D), "arm eye")
        out.append(one(F2A * eye - box((-30, 30), (-30, 40), (-20, 0)), "arm eye"))
    return out


# ---------------------------------------------------------------- arm, inside
def floor_at(s): return bottom_at(s) - WALL * math.hypot(1, bottom_at(s + 0.5) - bottom_at(s - 0.5)) - 0.25 * ease((s - 95) / 4)


def recess_outline(g=0.0):
    """Opening for the lid in s, h, inset by g."""
    s1 = LID_TO - g; tail = [s for s in np.arange(TAPER_FROM, s1, 1.2)] + [s1]
    return [(LID_FROM + g, WALL + g)] + [(s, WALL + top_at(s) + g) for s in tail] + [(s, floor_at(s) - g) for s in tail[::-1]] + [(LID_FROM + g, ARM_H - WALL - g)]


def camera_axis():
    """Point on the face and direction backwards, in arm axes (X, Y, Z)."""
    p = (F2A * Pos(CORNER_X + 0.1, CAM_Y, face_z(CORNER_X))).position            # 0.1 outwards: equal walls on both sides
    return p, Vector(0, cos(rad(CAM_DOWN)), sin(rad(CAM_DOWN)))


def camera_frame(t=0.0):
    p, d = camera_axis(); return Plane(origin=p + d * t, x_dir=(1, 0, 0), z_dir=d).location


def rounded_room(u0, u1, s0):
    b = box((u0, u1), (s0, LID_FROM + 0.01), (WALL, ARM_H - WALL))
    return soften(b, lambda s: [e for e in s.edges() if abs((e @ 0.5).X - u1) < 1e-4 and abs((e % 0.5).Y) > 0.9], (1.8, 1.0), "front room edges")


def camera_cuts():
    p, d = camera_axis(); at = lambda t: tuple(p + d * t)
    seat = K2A * rod((0, CAM_Y, -WINDOW_T - 0.05), (0, CAM_Y, 4), WINDOW_DISC + 0.2)
    square = one(camera_frame(CAM_BACK + 5.1) * Box(CAM_POCKET, CAM_POCKET, 3.8, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    square = soften(square, lambda s: [e for e in s.edges() if abs((e % 0.5).dot(d)) > 0.99], (0.5,), "camera pocket corners")
    lx = (LIGHT_X - CORNER_X) / cos(_a)
    light = (K2A * Pos(lx, LIGHT_Y, 0)).position
    wire_way = box((light.X - 0.6, light.X + 0.6), (light.Y + 5.0, 15.0), (-light.Z - 0.75, -light.Z + 0.75))
    view = Plane(origin=p + d * (CAM_BACK + 2.04), x_dir=(1, 0, 0), z_dir=-d).location * Cone(0, 12 * math.tan(rad(CAM_VIEW / 2 + 0.5)), 12, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return [seat, rod(at(-1), at(CAM_BACK + 1.7), WINDOW_OPEN), rod(at(CAM_BACK + 1.6), at(CAM_BACK + 5.2), CAM_BORE), square, one(view),
            rod(tuple(light - d * 4), tuple(light + d * 6), LIGHT_D), wire_way,
            rounded_room(1.05, END_T - 1.05, 13.2)]


def front_room():
    """Left arm: space for the music board behind the corner."""
    b = rounded_room(WALL, END_T - WALL, -5); w = 1.3; dz = 12 * math.tan(rad(15))
    y = CORNER_Y + w
    behind = [(-20, 40, -w), (-20, y, -w), (-20, y, -PLATE - w), (-20, y - 12, -PLATE - w - dz), (-20, y - 12, -60), (-20, 40, -60)]
    b = one(b & (K2A * extrude_poly(behind, (40, 0, 0))), "front room")
    return attempt(b, lambda s: s - facet(1.15), "front room under the facet")


def screw_post():
    s, h = SCREWS[0]
    return one(rod((LID_FLOOR, s, -h), (END_T - 0.4, s, -h), 3.8) + box((LID_FLOOR, END_T - 0.4), (s - 1.9, s + 1.9), (h, ARM_H - 0.8)), "screw post")


def speaker_seat():
    """Seal wall around the speaker: shelf below, bars at both ends, ledges behind. The roof closes the top."""
    s0, s1, t = SPK_S - SPK_L / 2 - 0.15, SPK_S + SPK_L / 2 + 0.15, 1.2
    u0, u1, low = SPK_U - 0.3, SPK_U + SPK_T, SPK_TOP + SPK_H + 0.15; f = ARM_H - WALL + 0.25
    shelf = cross([(u0, low), (u1, low), (u1 + f - low, f), (u0, f)], (s0 - t, s1 + t))
    bars = [box((LID_FLOOR, u1 + 0.8), (s0 - t, s0), (WALL - 0.2, f)), box((LID_FLOOR, u1 + 0.8), (s1, s1 + t), (WALL - 0.2, f - 0.1)),
            box((u1, u1 + 0.8), (s0 - 0.1, s0 + 0.7), (WALL - 0.2, f)), box((u1, u1 + 0.8), (s1 - 0.7, s1 + 0.1), (WALL - 0.2, f - 0.1))]
    return [shelf] + bars


def make_arm(right, outside):
    """One arm body in arm axes."""
    u1 = END_T - WALL; out = lambda s: [e for e in s.edges() if abs((e @ 0.5).X - u1) < 1e-4 and abs((e % 0.5).Y) > 0.9]
    main = soften(box((LID_FLOOR - 0.01, u1), (LID_FROM - 0.01, CHAMBER[0] - 1.0), (WALL, ARM_H - WALL)), out, (1.8, 1.0), "main room")
    a, b = CHAMBER; tail = [b] + [s for s in np.arange(TAPER_FROM, b, 1.2)][::-1]
    room = side([(a, WALL), (TAPER_FROM, WALL), (b, WALL + top_at(b))] + [(s, floor_at(s)) for s in tail] + [(a, ARM_H - WALL)], (LID_FLOOR - 0.01, u1))
    room = soften(room, out, (1.6, 1.0, 0.5), "speaker room")
    make_arm.room = room                              # kept for the check of the air volume
    recess = side(recess_outline(), (-3, LID_FLOOR))
    cuts = [main, room, recess] + (camera_cuts() if right else [front_room()])
    body = one(outside - cuts, "arm body")
    tabs = [box((LID_FLOOR, LID_FLOOR + 1.0), (s, s + 3), h) for s in (31, 50) for h in ((WALL - 0.3, WALL + 0.4), (ARM_H - WALL - 0.4, ARM_H - WALL + 0.3))]
    seat = [one(outside & x) for x in speaker_seat()]
    body = one(body + seat + [one(outside & screw_post())] + tabs + arm_eyes(), "arm body")
    # openings
    s0, w = SPK_S - SLOT_LOW[0] / 2, SLOT_LOW[1]
    cut = [box((1.0, LID_FLOOR + w), (s0, s0 + SLOT_LOW[0]), (ARM_H - WALL - 0.9, ARM_H + 1)),
           oblong((SLOT_TOP[3], SLOT_TOP[2], 1), (0, 0, -1), (0, 1, 0), SLOT_TOP[0], SLOT_TOP[1], 3.0),
           box((-1, 1.3), (STRIP_NOTCH[0], LID_FROM + 0.1), STRIP_NOTCH[1:]),
           box((LID_FLOOR - 0.1, LID_FLOOR + 1.0), (CHAMBER[0] - 1.2, CHAMBER[0] + 0.2), (3.0, 4.5)),
           F2A * rod((PIN_X, -20, PIN_Z), (PIN_X, 40, PIN_Z), HOLE_TIGHT)]
    cut += [rod((0, s, -h), (LID_FLOOR + 4.5, s, -h), 1.35) for s, h in SCREWS]
    top = lambda s, l, w: oblong((BUTTON_U, s, 1), (0, 0, -1), (0, 1, 0), l, w, 3.4)
    if right:
        cut += [top(RECORD_S, 8.0, 3.4), oblong((USB_U, USB_S, -ARM_H - 1), (0, 0, 1), (0, 1, 0), 9.5, 3.7, 3.2)]
        cut += [rod((u1 - 0.5, s, -MIC_H), (END_T + 1, s, -MIC_H), 1.0) for s in MIC_S]
    else:
        cut += [top(MUSIC_BOARD[0] + s, 4.8, 3.2) for s in MUSIC_BUTTONS]
        ring = one(rod((0, CAM_Y, -0.5), (0, CAM_Y, 3), WINDOW_DISC) - rod((0, CAM_Y, -1), (0, CAM_Y, 4), WINDOW_OPEN))
        cut.append(K2A * ring)
    return one(body - cut, "arm body")


def make_lid(right, outside):
    """Lid in arm axes: flat inside, following the arm outside, tongue at the front, two screws."""
    lid = one(outside & side(recess_outline(LID_GAP), (-3, LID_FLOOR - 0.05)), "lid")
    x = [s for s in np.linspace(LID_FROM + 1.5, 43.5, 14)]
    hollow = plan([(x[0], LID_FLOOR + 1)] + [(s, inner(s) + WALL) for s in x] + [(x[-1], LID_FLOOR + 1)], (WALL + 1.4, ARM_H - WALL - 1.4))
    s, h0, h1 = TONGUE
    lid = one(lid - hollow + box((1.25, LID_FLOOR - 0.05), (s, LID_FROM + 1.6), (h0, h1)), "lid")
    cut = []
    for s, h in SCREWS:
        u = inner(s); cut += [rod((-2, s, -h), (5, s, -h), 1.9), one(Plane(origin=(u - 0.01, s, -h), z_dir=(1, 0, 0)).location * Cone(1.65, 0.95, 0.7, align=(Align.CENTER, Align.CENTER, Align.MIN)))]
    a = SPK_S - SLOT_LOW[0] / 2; u = END_T - ARM_T; low = ARM_H - WALL
    cut.append(cross([(u - 0.1, low - 1.1), (u - 0.1, low + 0.2), (u + 0.95, low + 0.2)], (a, a + SLOT_LOW[0])))
    if not right: cut.append(rod((-2, STATUS_S, -STATUS_H), (5, STATUS_S, -STATUS_H), 1.5))
    return one(lid - cut, "lid")


# ---------------------------------------------------------------- stand-ins for bought parts
def camera_body():
    f = camera_frame; low = (Align.CENTER, Align.CENTER, Align.MIN); t = CAM_BACK
    return one(f(t) * Cylinder(4.15, 1.9, align=low) + f(t + 1.8) * Cylinder(4.45, 3.5, align=low) + f(t + 5.2) * Box(10, 10, 3.3, align=low), "camera")


def boards_right():
    s, l, h, t = CAM_BOARD; u = BOARD_U + t; h0 = WALL + 0.3
    return one(box((BOARD_U, u), (s, s + l), (h0, h0 + h)) + oblong((USB_U, USB_S, -ARM_H + 0.3), (0, 0, 1), (0, 1, 0), 8.94, 3.2, 7.3)
               + box((u, u + 1.2), (s + 12, s + 24), (h0 + 1, h0 + 13)), "camera board")


def boards_left():
    s, l, h, t = MUSIC_BOARD; h0 = WALL + 0.3; a, b = MUSIC_CUT; u = BOARD_U + t
    return one(side([(s, h0), (s + l, h0), (s + l, h0 + h), (s + a, h0 + h), (s, h0 + h - b)], (BOARD_U, u))
               + side([(s + 1.2, h0 + 0.1), (s + 25.7, h0 + 0.1), (s + 25.7, h0 + 11.9), (s + 1.2 + a * (1 - (h - 11.9) / b), h0 + 11.9), (s + 1.2, h0 + h - b)], (u, u + 3.2)), "music board")


def battery():
    s, l, h, t = BATTERY; u = (LID_FLOOR + END_T - WALL) / 2; m = ARM_H / 2
    return soften(box((u - t / 2, u + t / 2), (s, s + l), (m - h / 2, m + h / 2)), lambda x: [e for e in x.edges() if abs((e % 0.5).Y) > 0.9], (1.0,), "battery")


def speaker(): return box((SPK_U, SPK_U + SPK_T), (SPK_S - SPK_L / 2, SPK_S + SPK_L / 2), (SPK_TOP, SPK_TOP + SPK_H))
def pin(): return F2A * rod((PIN_X, ARM_EYE_Y[0] + 0.2, PIN_Z), (PIN_X, ARM_EYE_Y[0] + 16.2, PIN_Z), PIN_D)


def usb_plug():
    b = one(oblong((USB_U, USB_S, -ARM_H - 0.05), (0, 0, -1), (0, 1, 0), 12.35, 6.5, 14.0) + oblong((USB_U, USB_S, -ARM_H - 0.05), (0, 0, 1), (0, 1, 0), 8.25, 2.4, 6.0), "USB plug")
    return b


# ---------------------------------------------------------------- build
def build():
    t = time.time(); P = {}
    P["front"] = make_front(); print(f"front {time.time() - t:.0f} s", flush=True)
    outside = arm_outside(); print(f"arm outside {time.time() - t:.0f} s", flush=True)
    for name, right in (("right", True), ("left", False)):
        P["arm-" + name], P["lid-" + name] = make_arm(right, outside), make_lid(right, outside)
        print(f"arm {name} {time.time() - t:.0f} s", flush=True)
    return P


def to_world(P):
    """Everything in wearing position, with the stand-ins."""
    place = lambda s, right: mirrored(ARM * s) if right else ARM * s
    frame = {"front": FRONT * P["front"]}
    for n in ("right", "left"):
        for k in ("arm-", "lid-"): frame[k + n] = place(P[k + n], n == "right")
    lens = FRONT * Lens.body()
    p, d = camera_axis(); disc = K2A * rod((0, CAM_Y, -WINDOW_T), (0, CAM_Y, 0), WINDOW_DISC)
    stand = {"lens-left": lens, "lens-right": mirrored(lens), "pin-left": place(pin(), False), "pin-right": place(pin(), True),
             "camera": place(camera_body(), True), "window": place(disc, True), "camera-board": place(boards_right(), True), "USB plug": place(usb_plug(), True),
             "music-board": place(boards_left(), False), "battery": place(battery(), False),
             "speaker-right": place(speaker(), True), "speaker-left": place(speaker(), False)}
    return frame, stand


def for_print(P):
    """Printing position: front on its face, arms on their outer side, lids on their inner side."""
    turn = {"front": Rot(180, 0, 0)}
    out = {}
    for k, s in P.items():
        if "right" in k: s = mirrored(s); r = Rot(0, -90, 0)
        else: r = turn.get(k, Rot(0, 90, 0))
        s = r * s; b = s.bounding_box(); out[k] = Pos(-(b.min.X + b.max.X) / 2, -(b.min.Y + b.max.Y) / 2, -b.min.Z) * s
    return out


def turned(shape, right, deg):
    """An arm part in the world, folded by deg around its pin."""
    a, b = ((FRONT * Pos(PIN_X, y, PIN_Z)).position for y in (0, 10))
    if right: a, b = Vector(-a.X, a.Y, a.Z), Vector(-b.X, b.Y, b.Z)
    return shape.rotate(Axis(a, b - a), -deg if right else deg)


# ---------------------------------------------------------------- pictures
COLOUR = {"front": "#2b2e34", "arm": "#2b2e34", "lid": "#454a53", "lens": "#35523f", "pin": "#c8ccd2", "camera": "#d9a441", "window": "#8fc3e8",
          "camera-board": "#2f8f5b", "music-board": "#2f8f5b", "battery": "#4c8bd6", "speaker": "#c65353", "USB plug": "#8a8f98"}


def colour(name): return COLOUR.get(name) or COLOUR[name.split("-")[0]]


def kept_side(s, point, normal):
    """The part of a shape on the side the normal points to, or None."""
    half = Plane(origin=point, z_dir=normal).location * Box(600, 600, 300, align=(Align.CENTER, Align.CENTER, Align.MIN))
    c = s & half; return c if c is not None and c.solids() else None


def shots(path, panels, cols=2, size=(900, 600)):
    """Panels: dict(title, parts, d = camera direction, at = point in the middle, wide = width in mm, cut = (point, normal), clear = names, flat = colours by part)."""
    import pyvista as pv
    pv.OFF_SCREEN = True; rows = -(-len(panels) // cols)
    pl = pv.Plotter(off_screen=True, shape=(rows, cols), window_size=(size[0] * cols, size[1] * rows), border=False)
    for i, p in enumerate(panels):
        pl.subplot(i // cols, i % cols); pl.set_background("white"); pl.enable_anti_aliasing("ssaa")
        for k, s in p["parts"].items():
            if "cut" in p: s = kept_side(s, *p["cut"])
            if s is None: continue
            v, t = s.tessellate(0.03, 0.12)
            m = pv.PolyData(np.array([(a.X, a.Y, a.Z) for a in v], float), np.hstack([np.full((len(t), 1), 3), np.array(t, int)]).ravel()).clean()
            m = m.compute_normals(split_vertices=True, feature_angle=30, consistent_normals=False)
            c = p.get("flat", {}).get(k) or colour(k)
            pl.add_mesh(m, color=c, smooth_shading=True, specular=0.5, specular_power=25, ambient=0.18, opacity=0.35 if any(q in k for q in p.get("clear", ())) else 1.0)
        d = np.array(p["d"], float); d /= np.linalg.norm(d); at = np.array(p["at"], float); cam = pl.camera
        cam.focal_point = at; cam.position = at + 400 * d; cam.up = (0, 0, 1) if abs(d[2]) < 0.95 else (0, -1, 0)
        cam.enable_parallel_projection(); cam.parallel_scale = p["wide"] / 2 * size[1] / size[0]; cam.clipping_range = (1, 1200)
        pl.add_text(p["title"], font_size=11, color="black")
    Path(path).parent.mkdir(parents=True, exist_ok=True); pl.screenshot(str(path)); pl.close()


def draw(P, where):
    frame, stand = to_world(P); pick = lambda *n: {k: v for k, v in {**frame, **stand}.items() if any(q in k for q in n)}
    look = {**frame, **pick("lens", "window")}
    shots(where / "1-look.png", [dict(title="front", parts=look, d=(0, -1, 0), at=(0, 60, 0), wide=170), dict(title="from the wearer's left", parts=look, d=(1, -1.25, 0.45), at=(0, 52, -2), wide=215),
                                 dict(title="side", parts=look, d=(1, 0, 0), at=(0, 68, 2), wide=165), dict(title="from above", parts=look, d=(0, 0, 1), at=(0, 68, 0), wide=235)])
    body = lambda n: {k: v for k, v in {**pick("arm-" + n, "speaker-" + n), **(pick("camera", "window", "USB") if n == "right" else pick("music", "battery"))}.items()}
    pale = {"arm-right": "#a9b0bb", "arm-left": "#a9b0bb", "lid-right": "#a9b0bb", "lid-left": "#a9b0bb"}; both = dict(at=(0, 58, 14), wide=122, flat=pale)
    shots(where / "2-inside.png", [dict(title="right arm, lid off, seen from the head", parts=body("right"), d=(1, 0, 0), **both), dict(title="left arm, lid off, seen from the head", parts=body("left"), d=(-1, 0, 0), **both),
                                   dict(title="right lid, inside", parts=pick("lid-right"), d=(-1, 0, 0.0), **both), dict(title="left lid, head side", parts=pick("lid-left"), d=(-1, 0, 0), **both)], size=(900, 330))
    near = {**frame, **pick("lens", "window", "pin")}; hinge = (FRONT * Pos(PIN_X, 12, PIN_Z)).position; hx, hy, hz = hinge.X, hinge.Y, hinge.Z
    fold = {k: (turned(v, "right" in k, 90) if "left" in k and k.split("-")[0] in ("arm", "lid") else v) for k, v in near.items()}
    shots(where / "3-corner-and-hinge.png", [dict(title="right corner: camera window and recording light", parts=near, d=(-0.55, -1, 0.25), at=(-68, 4, 12), wide=62),
                                             dict(title="left hinge from behind, open", parts=near, d=(-0.75, 1, 0.55), at=(hx, hy, hz), wide=50),
                                             dict(title="left hinge from behind, folded", parts=fold, d=(-0.35, 1, 0.9), at=(hx - 8, hy, hz), wide=70),
                                             dict(title="left arm folded", parts=fold, d=(0.15, 1, 0.45), at=(0, 20, 0), wide=190)])
    c = lambda u, s, h, right: ((mirrored(ARM * Pos(u, s, -h) * Sphere(0.1)) if right else ARM * Pos(u, s, -h) * Sphere(0.1)).center())
    cam, spk = c(6.2, 8, 8, True), c(7, SPK_S, 9, False); full = {**frame, **stand}
    sec = {"front": "#9aa0aa", "arm-right": "#8f97a3", "arm-left": "#8f97a3", "lid-right": "#c9ced6", "lid-left": "#c9ced6"}
    shots(where / "4-sections.png", [dict(title="cut through the camera, from the side", parts=full, d=(1, 0, 0), at=(cam.X, cam.Y + 4, cam.Z - 1), wide=48, cut=((cam.X, 0, 0), (-1, 0, 0)), flat=sec),
                                     dict(title="cut through the camera, from above", parts=full, d=(0, 0, 1), at=(cam.X + 4, cam.Y + 4, cam.Z), wide=48, cut=((0, 0, cam.Z), (0, 0, -1)), flat=sec),
                                     dict(title="cut through the left speaker, from behind", parts=full, d=(0, 1, 0), at=(spk.X, spk.Y, spk.Z), wide=36, cut=((0, spk.Y, 0), (0, -1, 0)), flat=sec),
                                     dict(title="cut through the left hinge, from above", parts=full, d=(0, 0, 1), at=(hx + 2, hy + 2, hz), wide=48, cut=((0, 0, hz), (0, 0, -1)), flat=sec)])


# ---------------------------------------------------------------- checks
def mesh(s, tol=0.02, ang=0.12):
    """Triangles of a solid. Where a seam stays open (at the pole of a nose pad), the points along the opening are joined."""
    import trimesh
    from scipy.spatial import cKDTree
    v, t = s.tessellate(tol, ang); m = trimesh.Trimesh([(a.X, a.Y, a.Z) for a in v], t, process=True)
    if not m.is_watertight:
        e, n = np.unique(np.sort(m.edges, 1), axis=0, return_counts=True); odd = np.unique(e[n != 2]); to = np.arange(len(m.vertices))
        for a, b in sorted(cKDTree(m.vertices[odd]).query_pairs(0.05)): to[odd[b]] = to[odd[a]]
        f = to[m.faces]; m = trimesh.Trimesh(m.vertices, f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])], process=False); m.remove_unreferenced_vertices()
    return m


class Skin:
    """Surface of a part: a watertight mesh, and its triangles and corners split down to 1.0."""
    def __init__(self, solid):
        import trimesh
        self.mesh = mesh(solid); v, f = trimesh.remesh.subdivide_to_size(self.mesh.vertices, self.mesh.faces, 1.0, max_iter=16)
        self.tri = v[f]; self.points = np.unique(v.round(6), axis=0)

    def turned(self, right, deg):
        """The arm turned inwards around its hinge pin."""
        import copy, trimesh
        k = np.array([-1, 1, 1]) if right else 1; a, b = (np.array(tuple((FRONT * Pos(PIN_X, y, PIN_Z)).position)) * k for y in (0, 10))
        T = trimesh.transformations.rotation_matrix(rad(-deg if right else deg), b - a, a); move = lambda v: trimesh.transform_points(v.reshape(-1, 3), T).reshape(v.shape)
        s = copy.copy(self); s.mesh = self.mesh.copy(); s.mesh.apply_transform(T); s.tri, s.points = move(self.tri), move(self.points); return s


def nearest(tri, points):
    """Distance from each point to the nearest triangle."""
    import trimesh
    from scipy.spatial import cKDTree
    i = cKDTree(tri.mean(1)).query(points, k=16)[1]; v = np.repeat(points, 16, 0)
    return np.linalg.norm(trimesh.triangles.closest_point(tri[i.ravel()], v) - v, axis=1).reshape(-1, 16).min(1)


def distance(a, b, reach=4.0):
    """Smallest distance between two parts, corners against triangles. The known gaps of 0.15 and 0.40 come out right to 0.01."""
    from scipy.spatial import cKDTree
    near = lambda v, w, m: ((v > w.min(0) - m) & (v < w.max(0) + m)).all(1); best = np.inf
    for p, q in ((a, b), (b, a)):
        v = p.points[near(p.points, q.points, reach)]
        if not len(v): continue
        c = q.tri.mean(1); t = q.tri[near(c, v, 2 * reach)]
        if len(t) > 16: best = min(best, nearest(t, v[np.argsort(cKDTree(t.mean(1)).query(v)[0])[:4000]]).min())
    return best


def depth(a, b):
    """How deep the surface of one part reaches into the other."""
    worst = 0.0
    for p, q in ((a, b), (b, a)):
        lo, hi = q.mesh.bounds; v = p.points[((p.points > lo) & (p.points < hi)).all(1)]
        if len(v): v = v[q.mesh.contains(v)]
        if len(v): worst = max(worst, nearest(q.tri, v).max())
    return worst


def thin_places(s, limit=1.0, n=60000, cell=6.0):
    """Wall thickness by rays from the surface inwards. Only opposite faces within 30 degrees count, so sharp edges do not.
    Returns the surface per ray, the share of the surface below the limit and the thin places as (thinnest, rays, middle)."""
    import trimesh
    m = mesh(s); p, f = trimesh.sample.sample_surface(m, n, seed=1); d = -m.face_normals[f]
    hit, ray, tri = m.ray.intersects_location(p + d * 1e-3, d, multiple_hits=False); t = np.full(n, np.inf)
    facing = (m.face_normals[tri] * d[ray]).sum(1) > 0.866; t[ray[facing]] = np.linalg.norm(hit - p[ray], axis=1)[facing]
    bad = (t < limit) & (t > 0.02); left = [(w, tuple(q)) for w, q in zip(t[bad], p[bad])]; out = []
    while left:                                        # group neighbours around the thinnest point
        w, q = min(left); near = [a for a in left if math.dist(a[1], q) < cell]; left = [a for a in left if math.dist(a[1], q) >= cell]
        out.append((w, len(near), np.mean([a[1] for a in near], axis=0)))
    return m.area / n, bad.mean(), out


def music_board_room():
    """How far forward a board of 0.8 with parts of 3.2 may reach in the left arm, by height above its lower edge."""
    room = front_room(); h1 = WALL + 0.3 + MUSIC_BOARD[2]; out = []
    for up in (0, 1, 2, 3, 4, 5, 6, 8, 10, 14.4):
        row = [up]
        for reach in (MUSIC_BOARD[3], MUSIC_BOARD[3] + 3.2):
            free = lambda s: all(room.is_inside(Vector(u, s, -(h1 - up))) for u in (BOARD_U, BOARD_U + reach / 2, BOARD_U + reach))
            row.append(next((s for s in np.arange(1, 16, 0.1) if free(s)), None))
        out.append(row)
    return out


def check(P, path, slices=True):
    out = []; bad = []
    def say(text=""): out.append(text); print(text, flush=True)
    def test(ok, text):
        say(("PASS  " if ok else "FAIL  ") + text)
        if not ok: bad.append(text)
    frame, stand = to_world(P); everything = {**frame, **stand}; M = {k: Skin(v) for k, v in everything.items()}
    say("Checks written by frame.py. Sizes in mm. s = along the arm, h = down from its top line, u = outwards. Calculated on the model, nothing printed or measured yet.")
    say("\n1. Solids")
    for k, s in P.items():
        b = s.bounding_box().size
        test(s.is_valid and len(s.solids()) == 1 and mesh(s).is_watertight, f"{k}: valid, one piece, watertight; {b.X:.1f} x {b.Y:.1f} x {b.Z:.1f}, {mesh(s).volume / 1000:.2f} cm3")
    say("\n2. Do the stand-ins for the bought parts fit without touching the frame or each other?")
    c = clashes(everything, skip=[("camera-board", "USB plug")])
    test(not c, "no clashes between " + ", ".join(everything) if not c else f"clashes: {c}")
    say("   Smallest gaps (0.00 = lies on its seat):")
    for a, b in (("camera", "arm-right"), ("camera", "window"), ("camera", "lid-right"), ("camera-board", "arm-right"), ("camera-board", "lid-right"), ("camera-board", "camera"), ("music-board", "arm-left"),
                 ("music-board", "battery"), ("battery", "arm-left"), ("battery", "lid-left"), ("speaker-left", "arm-left"), ("speaker-left", "lid-left"), ("lens-left", "front"), ("lid-right", "arm-right"), ("arm-left", "front")):
        say(f"   {a} to {b}: {distance(M[a], M[b]):.2f}")
    say("\n3. Folding, 0 to 90 degrees in steps of 5")
    for side_name in ("left", "right"):
        right = side_name == "right"; deep, near = [], []
        for deg in range(0, 91, 5):
            t = [M[k + side_name].turned(right, deg) for k in ("arm-", "lid-")]
            deep.append(max(depth(a, M["front"]) for a in t)); near.append(min(distance(a, M["front"]) for a in t))
        test(max(deep) == 0 and min(near) > 0.1, f"{side_name} arm with lid turns freely, deepest cut into the front {max(deep):.2f}. Gap at 0, 5, 10 ... 90 degrees: " + " ".join(f"{g:.2f}" for g in near))
    a = 0.0
    while a < 5 and depth(M["arm-left"].turned(False, -a), M["front"]) < 0.01: a += 0.25
    say(f"   Opened further than straight, the seam closes after {a:.2f} degrees. That is the stop.")
    first = M["arm-right"].turned(True, 90); a = 90
    while a > 40 and depth(M["arm-left"].turned(False, a), first) > 0: a -= 1
    say(f"   With the right arm folded first, the left arm comes to rest on it at about {a} degrees.")
    say("\n4. Camera view")
    p, d = camera_axis(); at = lambda q: np.array(tuple((ARM * Pos(*q)).position)) * [-1, 1, 1]; eye = at(p + d * CAM_BACK); look = at(p + d * (CAM_BACK - 1)) - eye; free = {}
    for n in frame:
        v = M[n].points - eye; t = v @ look; r = np.linalg.norm(v - t[:, None] * look, axis=1); t, r = t[t > 0], r[t > 0]
        if len(t): free[n] = 2 * math.degrees(np.arctan2(r - 1.65, t).min())
    n = min(free, key=free.get); test(free[n] > CAM_VIEW, f"nothing of the frame inside a cone of {CAM_VIEW:g} degrees from the lens opening (3.3 wide). First thing seen at {free[n]:.0f} degrees: {n}. Bending of light in the window ignored, which is the harder case")
    say("\n5. Walls below 1.0")
    unknown = 0
    for k, s in P.items():
        per, share, places = thin_places(s); say(f"   {k}: {share:.1%} of the surface" + ("" if places else ", nothing"))
        for w, n, q in places:
            why = thin_reason(k, q) or ("a spot, no wall" if n * per < 0.6 else ""); unknown += not why
            say(f"      {w:.2f} over {n * per:.1f} mm2 at " + ("x %.0f, y %.0f, z %.0f" % tuple(q) if k == "front" else "s %.0f, h %.0f, u %.0f" % (q[1], -q[2], q[0])) + ": " + (why or "NOT EXPECTED"))
    say(f"   By design and not counted above, because they are wedges: lips of the lens groove, {LIP_FRONT} in front and {LIP_BACK} behind at their edge; countersinks.")
    test(not unknown, "every wall below 1.0 is on the list of accepted places")
    say("\n6. Weight in ASA, printed solid")
    w = {k: mesh(s).volume / 1000 * DENSITY for k, s in P.items()}; say("   " + ", ".join(f"{k} {v:.1f} g" for k, v in w.items())); say(f"   Frame without lenses, pins and electronics: {sum(w.values()):.1f} g")
    say("\n7. Sizes that matter for wearing")
    x = lambda s, u: 2 * (ARM * Pos(u, s, -8)).position.X; b = Compound(list(frame.values())).bounding_box()
    say(f"   Width over the corners {x(3, END_T):.0f}. Between the arms: {x(20, 0):.0f} near the eyes, {x(95, END_T - ARM_T):.0f} above the ears. Length {b.size.Y:.0f}.")
    say("\n8. Speaker chamber")
    room = one(make_arm.room & box((SPK_U, END_T), CHAMBER, (0, ARM_H))); rear = room - speaker_seat() - screw_post() - speaker()
    say(f"   Air behind the speaker {sum(q.volume for q in rear.solids()) / 1000:.2f} cm3 (notes ask for 1.5). Lower slot {SLOT_LOW[0]:g} x {SLOT_LOW[1]:g}, upper slot {SLOT_TOP[0]:g} x {SLOT_TOP[1]:g}.")
    say("\n9. Room for the music board, front end of the left arm")
    say("   height above the board's lower edge: board alone may start at s, with parts 3.2 high at s"); say("   " + "; ".join(f"{a:g}: {b:.1f} / {c:.1f}" for a, b, c in music_board_room()))
    if LOG: say("\nBuild notes"); [say("   " + n) for n in LOG]
    if slices:
        say("\n10. Test slices for the Bambu Lab H2S, 0.2 nozzle, 0.10 layers, Bambu ASA")
        total = np.zeros(2)
        for k, sup in (("front", True), ("arm-right", True), ("arm-left", True), ("lid-right", False), ("lid-left", False)):
            q = slice_h2s(path.parent / "parts" / (k + ".stl"), WORK / "slice" / k, support=sup, extra=SLICE if sup else None)
            test(bool(q.get("prediction")), f"{k}: {(q.get('prediction') or 0) / 3600:.1f} h, {q.get('weight') or 0:.1f} g {'with' if sup else 'without'} supports, warnings: {q.get('warnings') or q.get('log', '')[-300:] or 'none'}")
            total += (q.get("prediction") or 0) / 3600, q.get("weight") or 0
        say("   Together, one after another: %.1f h, %.0f g." % tuple(total))
    say(f"\n{'All checks passed.' if not bad else str(len(bad)) + ' checks FAILED.'}")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


SLICE = {"support_type": "tree(auto)", "support_on_build_plate_only": "1", "support_threshold_angle": "30"}


def place_right(s): return mirrored(ARM * s)


def thin_reason(part, q):
    """Places where less than 1.0 is accepted, and why."""
    u, s, h = q[0], q[1], -q[2]
    if part == "front": return "beside the harness groove, over a few millimetres" if q[1] > 12 else ""
    if part.startswith("lid"): return ""
    if abs(abs(s - SPK_S) - SPK_L / 2) < 3 and SPK_U < u < 10: return "ledge that holds the speaker, carries no load"
    if part == "arm-left" and s < 9: return "bottom of the dummy ring groove, 0.5 deep"
    if part == "arm-right" and s < 9: return "beside the window seat or the light hole, small"
    if s < 18 and h > 14 and u > 10: return "lower outer edge where the slanted facet runs out, small"
    return ""


if __name__ == "__main__":
    WORK.mkdir(exist_ok=True)
    parts = build()
    if "--draft" not in sys.argv:
        for k, s in for_print(parts).items(): save(s, HERE / "parts" / k), mesh(s).export(HERE / "parts" / (k + ".stl"))
    draw(parts, HERE / "pictures" if "--draft" not in sys.argv else WORK)
    check(parts, (WORK if "--draft" in sys.argv else HERE) / "checks.txt", slices=not {"--draft", "--no-slice"} & set(sys.argv))
