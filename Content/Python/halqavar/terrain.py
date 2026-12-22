"""Polar ground mesh: fine rings through the city, coarse ones out in the desert. Vertex colour R = paved, G = rock."""
import math

from . import plan
from .geo import Mesh

SEGMENTS = 720


def ring_radii():
    radii, r = [plan.R_WELL], plan.R_WELL
    while r < 9000.0:
        if r < 660.0:
            step = 7.0
        elif r < 1500.0:
            step = 7.0 + (r - 660.0) * 0.004
        elif r < 3200.0:
            step = 11.0
        else:
            step = r * 0.02
        r += step
        radii.append(r)
    return radii + [14000.0, 24000.0, 40000.0]


def masks(x, y, r):
    """(paved, rock) in 0..1."""
    paved = 1.0 - plan.smooth(600.0, 660.0, r)
    if x > 0 and r > 560.0:
        paved = max(paved, (1.0 - plan.smooth(11.0, 17.0, abs(y))) * (1.0 - plan.smooth(985.0, 1010.0, x)))
    return paved, plan.smooth(4.0, 30.0, plan.escarpment(x, y, r)) if r > 700.0 else 0.0


def build(sectors=8):
    """Split into sectors so culling, ray tracing and collision work on parts instead of one huge mesh."""
    radii = ring_radii()
    span = SEGMENTS // sectors
    out = {}
    for s in range(sectors):
        m = Mesh()
        rows, colors = [], []
        for j in range(span + 1):
            a = math.tau * (s * span + j) / SEGMENTS
            ca, sa = math.cos(a), math.sin(a)
            row, tint = [], []
            for r in radii:
                x, y = r * ca, r * sa
                paved, rocky = masks(x, y, r)
                row.append((x, y, plan.ground(x, y) if r < 9000.0 else plan.DESERT - 4.0))
                tint.append((paved, rocky, 0.0))
            rows.append(row)
            colors.append(tint)
        m.grid(rows, "ground", colors=colors)
        out[f"Ground_{s}"] = m
    return out
