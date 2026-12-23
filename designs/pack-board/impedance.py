"""Impedance of the board's differential pairs, by solving the electric field across a pair.

    python designs/pack-board/impedance.py

The cross-section is one half of a pair on layer 1 over the ground on layer 2, with solder mask on
top. Its capacitance with and without the dielectrics gives the impedance. Two cases with known
answers are solved first. Needs numpy and scipy.
"""

import math
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from scipy.special import ellipk

ETA = 376.730313668                                         # impedance of free space, ohm

# Published by JLCPCB: height of the dielectric under layer 1 in mm, and its dielectric constant.
STACKUPS = {"JLC04161H-3313": (0.0994, 4.1), "JLC04161H-7628": (0.2104, 4.4)}
COPPER = 0.0406                                             # finished outer copper, 1.6 mil
MASK_BESIDE, MASK_ABOVE, MASK_ER = 0.0305, 0.0152, 3.8      # solder mask: 1.2 mil on the board, 0.6 mil on copper
ETCH = 0.0178                                               # a trace is 0.7 mil narrower at its top
PAIRS = {"USB": (0.15, 0.18, 90), "Ethernet": (0.13, 0.20, 100)}


def grid(points, fine, coarse=0.05, grow=1.1):
    """Grid lines from the first to the last point, close together near every point."""
    points = sorted({round(p, 6) for p in points})
    lines = [points[0]]
    for a, b in zip(points, points[1:]):
        steps, step = [], fine
        while 2 * sum(steps) + 2 * step < b - a:
            steps.append(step)
            step = min(step * grow, coarse)
        edge = np.cumsum([0.0] + steps)
        rest = b - a - 2 * edge[-1]
        parts = max(1, round(rest / (steps[-1] if steps else fine)))
        lines += [*(a + edge[1:]), *np.linspace(a + edge[-1], b - edge[-1], parts + 1)[1:-1], *(b - edge[::-1])]
    return np.unique(np.round(lines, 7))


def odd_impedance(width, gap, height, er, copper=COPPER, beside=MASK_BESIDE, above=MASK_ABOVE, mask_er=MASK_ER, lid=None, fine=0.001):
    """Impedance of one trace of the pair while the other carries the opposite voltage."""
    left, right = gap / 2, gap / 2 + width
    side, top = right + max(12 * height, 2.0), lid or height + max(12 * height, 2.0)
    x = grid([0, left, right, right + beside, side] + ([left - beside] if left > beside else []), fine)
    y = grid([0, height, height + beside, height + copper, height + copper + above, top], fine)
    nx, ny = len(x), len(y)
    cx, cy = np.meshgrid((x[:-1] + x[1:]) / 2, (y[:-1] + y[1:]) / 2, indexing="ij")

    dielectric = np.ones((nx - 1, ny - 1))
    dielectric[cy < height] = er
    dielectric[(cy > height) & (cy < height + beside)] = mask_er
    dielectric[(cx > left - beside) & (cx < right + beside) & (cy > height) & (cy < height + copper + above)] = mask_er

    # Ground below, at the far side and the top, and at the mirror line between the two traces.
    px, py = np.meshgrid(x, y, indexing="ij")
    volts = np.full((nx, ny), np.nan)
    volts[:, 0] = volts[:, -1] = volts[-1, :] = volts[0, :] = 0
    slack = 1e-9
    volts[(px > left - slack) & (px < right + slack) & (py > height - slack) & (py < height + copper + slack)] = 1
    volts = volts.ravel()
    known = ~np.isnan(volts)

    def capacitance(e):
        """Capacitance per length over that of free space."""
        dx, dy = np.diff(x)[:, None], np.diff(y)[None, :]
        across, up = np.zeros((nx - 1, ny)), np.zeros((nx, ny - 1))
        across[:, :-1] += e * dy / 2 / dx
        across[:, 1:] += e * dy / 2 / dx
        up[:-1, :] += e * dx / 2 / dy
        up[1:, :] += e * dx / 2 / dy
        number = np.arange(nx * ny).reshape(nx, ny)
        a = np.concatenate([number[:-1, :].ravel(), number[:, :-1].ravel()])
        b = np.concatenate([number[1:, :].ravel(), number[:, 1:].ravel()])
        g = np.concatenate([across.ravel(), up.ravel()])
        matrix = coo_matrix((np.concatenate([g, g, -g, -g]), (np.concatenate([a, b, a, b]), np.concatenate([a, b, b, a])))).tocsr()
        v = volts.copy()
        v[~known] = spsolve(matrix[~known][:, ~known].tocsc(), -matrix[~known][:, known] @ volts[known])
        return float(v @ (matrix @ v))

    return ETA / math.sqrt(capacitance(dielectric) * capacitance(np.ones_like(dielectric)))


def single_line(u, er):
    """Hammerstad and Jensen's formula for one bare, thin trace. u is its width over the height."""
    a = 1 + math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    effective = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)
    f = 6 + (2 * math.pi - 6) * math.exp(-((30.666 / u) ** 0.7528))
    return ETA / (2 * math.pi * math.sqrt(effective)) * math.log(f / u + math.sqrt(1 + (2 / u) ** 2))


def coupled_strips(width, gap, spacing):
    """Cohn's exact result for a thin pair in air, midway between two ground planes."""
    k = math.tanh(math.pi * width / (2 * spacing)) / math.tanh(math.pi * (width + gap) / (2 * spacing))
    return ETA / 4 * ellipk(1 - k * k) / ellipk(k * k)


THIN = dict(copper=0.0002, beside=0.0001, above=0.0001, mask_er=1.0, fine=0.0002)
CASES = {"line": dict(width=0.4, gap=6.0, height=0.2, er=4.4, **THIN),
         "strips": dict(width=0.2, gap=0.1, height=0.2, er=1.0, lid=0.4, **THIN)}
CASES |= {(pair, stack): dict(width=w - ETCH / 2, gap=g + ETCH / 2, height=h, er=er)
          for pair, (w, g, _) in PAIRS.items() for stack, (h, er) in STACKUPS.items()}


def solve(name):
    return odd_impedance(**CASES[name])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(min(6, len(CASES))) as pool:
        result = dict(zip(CASES, pool.map(solve, CASES)))
    wrong = 0
    print("Checks against known answers")
    for name, text, exact in (("line", "one thin trace, 0.4 mm wide, 0.2 mm above ground, er 4.4", single_line(2, 4.4)),
                              ("strips", "thin pair in air between two planes, one side", coupled_strips(0.2, 0.1, 0.4))):
        off = 100 * (result[name] / exact - 1)
        wrong += abs(off) > 1
        print(f"  {text}: {result[name]:.1f} Ω, formula {exact:.1f} Ω, {off:+.1f} %")
    print("Pairs on layer 1, with solder mask")
    for pair, (w, g, target) in PAIRS.items():
        for stack in STACKUPS:
            z = 2 * result[pair, stack]
            print(f"  {pair:8}  trace {w:.2f}  gap {g:.2f} mm  {stack}  {z:4.0f} Ω, target {target} Ω, {100 * (z / target - 1):+.0f} %")
    print(f"{wrong} checks off by more than 1 %")
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main())
