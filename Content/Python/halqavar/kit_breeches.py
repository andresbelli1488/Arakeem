"""Loose desert breeches, one leg per thigh bone so they swing with the stride. Metres, standing figure facing +X."""
import math

from .geo import Mesh

#        z      centre x  centre |y|  radius: full through the thigh, gathered below the knee
_LEG = [(0.44, 0.005, 0.150, 0.066), (0.47, 0.005, 0.148, 0.074), (0.53, 0.004, 0.142, 0.106), (0.62, 0.003, 0.133, 0.122),
        (0.74, 0.002, 0.121, 0.127), (0.86, 0.000, 0.108, 0.122), (0.95, 0.000, 0.098, 0.112), (1.01, 0.000, 0.092, 0.098)]


def _leg(side):
    m, segs = Mesh(), 28
    rows = []
    for z, cx, cy, r in _LEG:
        fold = 0.045 * math.sin(math.pi * (z - 0.44) / 0.57)
        rows.append([(cx + r * (1 + fold * math.cos(7 * a)) * math.cos(a), side * cy + r * (1 + fold * math.cos(7 * a)) * math.sin(a), z)
                     for a in (math.tau * i / segs for i in range(segs))])
    m.grid(rows, "cloth", close=True, two_sided=True)
    z, cx, cy, r = _LEG[0]
    m.lathe([(r + 0.004, z - 0.012), (r + 0.011, z - 0.005), (r + 0.011, z + 0.022), (r + 0.004, z + 0.028)], "wood", cx, side * cy, segs)
    return m


def build():
    return {"Outfit_Breeches_L": _leg(-1), "Outfit_Breeches_R": _leg(1)}
