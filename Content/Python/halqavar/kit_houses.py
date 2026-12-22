"""Courtyard houses of the wards. Front face on x = 0 looking along +X, body behind it, floor at z = 0.

Everything is rounded, ribbed and lime-capped: soft corners shed sand, pale roofs throw back heat, openings are narrow and hooded.
"""
import math
import random

from .geo import Mesh, rounded_rect
from .plan import HOUSES

WALL, DARK, LIME, COPPER, WOOD, GLOW, CLOTH = "stone", "plinth", "lime", "verdigris", "wood", "window", "cloth"


class Mass:
    """A battered, rounded block with a parapet roof. Knows where its faces are, so details can be hung on them."""

    def __init__(self, m, cx, cy, w, d, h, z=0.0, corner=1.6, batter=0.965, foot=0.0, roof=LIME, wall=WALL, parapet=0.9):
        self.m, self.cx, self.cy, self.w, self.d, self.h, self.z, self.batter = m, cx, cy, w, d, h, z, batter
        outline = rounded_rect(d, w, corner, cx=cx, cy=cy)
        piv = (cx, cy)
        if foot > 0:
            m.prism([(cx + (x - cx) * 1.03, cy + (y - cy) * 1.03) for x, y in outline], z - foot, z + 0.55, DARK)
        full = h + parapet
        self._shell(outline, z, z + full, 0.35, z + h, wall, roof, piv)
        for level in range(1, int(h // 3.6) + 1):  # storey ribs
            self._rib(outline, z + level * 3.6 - 0.35, 0.28, 0.13, wall)
        self._rib(outline, z + full - 0.3, 0.42, 0.16, LIME)

    def _scale(self, z):
        return 1.0 - (1.0 - self.batter) * (z - self.z) / self.h

    def _ring(self, outline, z, grow=0.0):
        s = self._scale(z)
        out = []
        for x, y in outline:
            dx, dy = (x - self.cx) * s, (y - self.cy) * s
            n = math.hypot(dx, dy) or 1.0
            out.append((self.cx + dx + dx / n * grow, self.cy + dy + dy / n * grow, z))
        return out

    def _shell(self, outline, z0, z1, thick, roof_z, wall, roof, piv):
        lo, hi, inner, deck = self._ring(outline, z0), self._ring(outline, z1), self._ring(outline, z1, -thick), self._ring(outline, roof_z, -thick)
        k = len(outline)
        for i in range(k):
            j = (i + 1) % k
            self.m.poly([lo[i], lo[j], hi[j], hi[i]], wall)
            self.m.poly([hi[i], hi[j], inner[j], inner[i]], LIME)
            self.m.poly([deck[j], deck[i], inner[i], inner[j]], wall)
        self.m.poly(deck, roof)

    def _rib(self, outline, z, height, grow, mat):
        a, b = self._ring(outline, z, grow), self._ring(outline, z + height, grow)
        ia, ib = self._ring(outline, z, -0.05), self._ring(outline, z + height, -0.05)
        k = len(outline)
        for i in range(k):
            j = (i + 1) % k
            self.m.poly([a[i], a[j], b[j], b[i]], mat)
            self.m.poly([b[i], b[j], ib[j], ib[i]], mat)
            self.m.poly([ia[i], ia[j], a[j], a[i]], mat)

    def face(self, side, along, z):
        """Point on a wall plus the outward yaw. side is one of 'front', 'back', 'left' (-Y), 'right' (+Y)."""
        s = self._scale(z)
        hx, hy = self.d / 2 * s, self.w / 2 * s
        return {"front": (self.cx + hx, self.cy + along, 0.0), "back": (self.cx - hx, self.cy + along, 180.0),
                "left": (self.cx + along, self.cy - hy, 270.0), "right": (self.cx + along, self.cy + hy, 90.0)}[side]

    def slot(self, side, along, z, w=0.7, h=1.9):
        """Hooded slit window with copper shutters."""
        x, y, yaw = self.face(side, along, self.z + z + h / 2)
        self.m.add(_slot(w, h), x, y, self.z + z, yaw)

    def slots(self, side, z, count, pitch, w=0.7, h=1.9):
        for i in range(count):
            self.slot(side, (i - (count - 1) / 2) * pitch, z, w, h)

    def oriel(self, side, along, z, w=2.6, h=2.6):
        x, y, yaw = self.face(side, along, self.z + z + h / 2)
        self.m.add(_oriel(w, h), x, y, self.z + z, yaw)

    def door(self, side="front", along=0.0, w=1.5, h=2.1):
        x, y, yaw = self.face(side, along, self.z + 1.2)
        self.m.add(_door(w, h), x, y, self.z, yaw)

    def beams(self, side, z, count, pitch):
        for i in range(count):
            x, y, yaw = self.face(side, (i - (count - 1) / 2) * pitch, self.z + z)
            self.m.box(x, y, self.z + z, 1.3, 0.2, 0.2, WOOD, yaw=yaw, bottom=True)


def _slot(w, h):
    m = Mesh()
    m.poly([(0.05, -w / 2, 0), (0.05, w / 2, 0), (0.05, w / 2, h), (0.05, -w / 2, h)], GLOW)
    for side in (-1, 1):
        m.box(0.05, side * (w / 2 + 0.11), -0.1, 0.5, 0.22, h + 0.2, LIME)
        m.box(0.42, side * (w / 2 + 0.28), 0.05, 0.07, 0.42, h - 0.1, COPPER, yaw=side * 28)
    m.box(0.12, 0, -0.28, 0.75, w + 0.6, 0.22, LIME, bottom=True)
    m.box(0.2, 0, h, 0.95, w + 0.7, 0.26, LIME, bottom=True, bevel=0.06)
    return m


def _oriel(w, h):
    """Projecting lattice box: shade and airflow without being overlooked."""
    m = Mesh()
    d = 1.1
    m.box(d / 2 - 0.1, 0, -0.3, d + 0.35, w + 0.3, 0.3, WOOD, bottom=True)
    m.box(d / 2 - 0.1, 0, h, d + 0.55, w + 0.5, 0.25, COPPER, bottom=True, bevel=0.08)
    m.poly([(0.1, -w / 2, 0), (0.1, w / 2, 0), (0.1, w / 2, h), (0.1, -w / 2, h)], GLOW)
    n = int(w / 0.24)
    for i in range(n + 1):
        m.box(d, -w / 2 + i * w / n, 0, 0.07, 0.07, h, WOOD)
    for i in range(int(h / 0.34) + 1):
        m.box(d + 0.01, 0, i * 0.34, 0.07, w, 0.06, WOOD, bottom=True)
        for side in (-1, 1):
            m.box(d / 2, side * w / 2, i * 0.34, d, 0.06, 0.06, WOOD, bottom=True)
    for k in (-1, 0, 1):
        m.box(0.25, k * w * 0.36, -0.75, 0.7, 0.2, 0.45, WOOD, bottom=True)
    return m


def _door(w, h):
    m = Mesh()
    a = Mesh()
    a.arch_wall(-w / 2 - 0.75, w / 2 + 0.75, -0.6, h + w * 0.95 + 0.5, 0.0, 0.95, w, h, LIME, base=0.0)
    # arch_wall lies in XZ with its thickness on Y; quarter-turn it so the thickness runs along X.
    m.add(a, 0.75, 0, 0, 90)
    m.poly([(0.06, -w / 2, -0.6), (0.06, w / 2, -0.6), (0.06, w / 2, h + w), (0.06, -w / 2, h + w)], WOOD)
    for i in range(4):
        m.box(0.09, 0, 0.2 + i * 0.62, 0.08, w, 0.09, COPPER, bottom=True)
    m.box(1.1, 0, -0.6, 1.4, w + 1.7, 0.66, DARK)
    return m


def windcatcher(m, x, y, z, w=2.6, h=7.5, yaw=0.0):
    """Tower with fins that split and turn the wind down into the house."""
    t = Mesh()
    t.box(0, 0, 0, w, w, h * 0.62, WALL, taper=0.9, bevel=0.15)
    n = w * 0.9
    t.box(0, 0, h * 0.62, n + 0.3, n + 0.3, 0.25, LIME, bottom=True)
    t.box(0, 0, h * 0.62, n * 0.55, n * 0.55, h * 0.33, "shadow")
    for side in range(4):
        a = side * 90.0
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        for k in range(5):
            v = (k - 2) * n / 4.4
            t.box(ca * n * 0.36 - sa * v, sa * n * 0.36 + ca * v, h * 0.64, n * 0.28, 0.13, h * 0.3, WALL if k in (0, 4) else COPPER, yaw=a)
    t.box(0, 0, h * 0.93, n + 0.5, n + 0.5, 0.35, LIME, bottom=True, bevel=0.1)
    t.dome(0, 0, h * 0.93 + 0.35, n * 0.42, n * 0.3, LIME, segs=16, steps=5)
    m.add(t, x, y, z, yaw)


def roof_dome(m, x, y, z, r, h=None, mat=LIME):
    h = h or r * 0.95
    m.lathe([(r + 0.25, z - 0.4), (r + 0.25, z + 0.5), (r, z + 0.62)], WALL, x, y, 28)
    m.dome(x, y, z + 0.6, r, h, mat, segs=28, steps=10)
    m.lathe([(0.28, z + h + 0.45), (0.1, z + h + 0.8), (0.22, z + h + 1.05), (0.01, z + h + 1.5)], COPPER, x, y, 10)


def awning(m, x, y, z, sx, sy, sag=0.5):
    """Roof-terrace sail on four posts."""
    n = 6
    rows = [[(x + (j / n - 0.5) * sx, y + (i / n - 0.5) * sy,
              z + 2.7 - sag * math.sin(math.pi * i / n) * math.sin(math.pi * j / n) + 0.25 * (j / n)) for j in range(n + 1)] for i in range(n + 1)]
    m.grid(rows, CLOTH, two_sided=True)
    for sxx in (-0.5, 0.5):
        for syy in (-0.5, 0.5):
            m.box(x + sxx * sx, y + syy * sy, z, 0.12, 0.12, 2.95, WOOD)


def yard(m, width, x0, x1, height=2.6, gate=True):
    """Forecourt wall from the house front line (x1) back to a mass at x0, with an arched gate on the street."""
    half = width / 2
    if gate:
        a = Mesh()
        a.arch_wall(-half, half, -4.0, height + 0.9, -0.3, 0.3, 1.9, 2.0, WALL, base=0.0)
        m.add(a, x1 - 0.3, 0, 0, 90)
        m.box(x1 - 0.3, 0, height + 0.9, 0.9, width + 0.2, 0.22, LIME, bottom=True)
    for side in (-1, 1):
        m.box((x0 + x1) / 2, side * (half - 0.3), -4.0, x1 - x0, 0.6, height + 4.0, WALL, top=LIME)
    m.box((x0 + x1) / 2, 0, -0.5, x1 - x0 - 0.4, width - 1.0, 0.55, "pave")


def _house_a(m, w, d, rng):
    body = Mass(m, -d / 2, 0, w, d, 7.4, foot=6)
    body.door(along=-w * 0.18)
    body.slots("front", 4.4, 4, 3.2)
    body.oriel("front", w * 0.24, 4.2)
    body.slots("back", 4.4, 4, 3.0)
    body.slots("left", 4.4, 3, 5.0)
    body.slots("right", 4.4, 3, 5.0)
    upper = Mass(m, -d * 0.68, -w * 0.12, w * 0.6, d * 0.45, 3.8, z=7.4)
    upper.slots("front", 1.0, 3, 2.4)
    roof_dome(m, -d * 0.68, -w * 0.12, 11.2, 2.9)
    windcatcher(m, -d * 0.24, w * 0.3, 7.4)
    awning(m, -d * 0.25, -w * 0.2, 7.4, 5.0, 5.5)


def _house_b(m, w, d, rng):
    back = Mass(m, -d * 0.72, 0, w, d * 0.56, 10.8, foot=6)
    wing = Mass(m, -d * 0.24, w * 0.32, w * 0.36, d * 0.46, 7.2, foot=6)
    yard(m, w * 0.98, -d * 0.5, 0.0)
    back.door("front", -w * 0.2)
    back.slots("front", 4.3, 3, 3.0)
    back.oriel("front", -w * 0.2, 7.6, 3.4, 2.4)
    back.slots("back", 4.3, 5, 3.4)
    back.slots("back", 7.9, 5, 3.4)
    wing.slots("front", 4.0, 2, 2.6)
    wing.slots("left", 4.0, 2, 3.4)
    windcatcher(m, -d * 0.78, -w * 0.32, 10.8, 3.0, 8.5)
    awning(m, -d * 0.24, w * 0.32, 7.2, 6.0, 5.0)
    roof_dome(m, -d * 0.74, w * 0.22, 10.8, 3.3)


def _house_c(m, w, d, rng):
    body = Mass(m, -d / 2, 0, w, d, 11.0, foot=6, corner=3.2)
    body.door()
    for lvl in (4.4, 8.0):
        body.slots("front", lvl, 3, 3.0)
        body.slots("back", lvl, 3, 3.0)
        body.slots("left", lvl, 4, 3.8)
        body.slots("right", lvl, 4, 3.8)
    body.beams("front", 7.0, 7, 1.4)
    top = Mass(m, -d * 0.7, 0, w * 0.55, d * 0.32, 3.2, z=11.0, corner=2.0)
    top.slots("front", 0.7, 2, 2.6)
    windcatcher(m, -d * 0.7, 0, 14.2, 3.2, 7.0, 45)
    awning(m, -d * 0.28, 0, 11.0, 6.0, 7.0)


def _house_d(m, w, d, rng):
    rear = Mass(m, -d * 0.76, 0, w, d * 0.48, 7.4, foot=6)
    left = Mass(m, -d * 0.28, -w * 0.34, w * 0.32, d * 0.56, 7.4, foot=6)
    right = Mass(m, -d * 0.28, w * 0.34, w * 0.32, d * 0.56, 11.0, foot=6)
    yard(m, w * 0.4, -d * 0.52, -0.2, 3.0)
    rear.door()
    rear.oriel("front", 0, 4.0, 3.8, 2.6)
    for side in (left, right):
        side.slots("front", 4.3, 2, 2.8)
        side.beams("front", 3.3, 5, 1.1)
    right.slots("front", 7.9, 2, 2.8)
    right.slots("right", 7.9, 3, 3.6)
    rear.slots("back", 4.3, 6, 3.4)
    roof_dome(m, -d * 0.76, -w * 0.28, 7.4, 3.6)
    roof_dome(m, -d * 0.76, w * 0.05, 7.4, 2.6)
    windcatcher(m, -d * 0.42, w * 0.34, 11.0, 3.0, 9.0)
    awning(m, -d * 0.26, -w * 0.34, 7.4, 6.5, 5.6)


def _house_e(m, w, d, rng):
    base = Mass(m, -d / 2, 0, w, d, 4.0, foot=6)
    mid = Mass(m, -d * 0.58, 0, w * 0.94, d * 0.76, 3.8, z=4.0)
    top = Mass(m, -d * 0.68, 0, w * 0.86, d * 0.5, 3.8, z=7.8)
    base.door(along=w * 0.22)
    base.slots("front", 1.2, 3, 3.4)
    for b in (mid, top):
        b.slots("front", 1.1, 5, 2.9)
        b.slots("left", 1.1, 2, 4.0)
        b.slots("right", 1.1, 2, 4.0)
        b.slots("back", 1.1, 4, 3.2)
    awning(m, -d * 0.1, -w * 0.18, 4.0, 3.6, 7.0)
    # Barrel vault on the top storey.
    n = 14
    r = w * 0.2
    rows = [[(-d * 0.68 + u * d * 0.2, -r * math.cos(math.pi * i / n), 11.4 + r * 0.8 * math.sin(math.pi * i / n)) for u in (1, -1)] for i in range(n + 1)]
    m.grid(rows, LIME)
    for u in (1, -1):
        pts = [row[0 if u > 0 else 1] for row in rows]
        m.poly(pts if u > 0 else pts[::-1], WALL)
    windcatcher(m, -d * 0.82, w * 0.32, 11.6, 2.4, 6.5)


def _house_f(m, w, d, rng):
    body = Mass(m, -d * 0.6, 0, w, d * 0.78, 7.4, foot=6)
    porch = Mass(m, -d * 0.12, 0, w * 0.86, d * 0.24, 4.2, foot=6, corner=1.2)
    porch.door()
    porch.slots("front", 1.3, 2, w * 0.56)
    body.slots("front", 4.9, 4, 3.0, h=1.6)
    body.slots("back", 4.4, 4, 3.0)
    body.slots("left", 4.4, 4, 3.8)
    body.slots("right", 4.4, 4, 3.8)
    for i in range(3):
        roof_dome(m, -d * 0.36 - i * 5.2, 0, 7.4, 2.2)
    windcatcher(m, -d * 0.88, w * 0.28, 7.4, 2.6, 8.0)


def _house_g(m, w, d, rng):
    drum = Mass(m, -d * 0.62, 0, w * 0.86, d * 0.74, 7.6, foot=6, corner=7.0)
    yard(m, w * 0.98, -d * 0.45, 0.0, 2.4)
    side = Mass(m, -d * 0.2, -w * 0.34, w * 0.28, d * 0.36, 4.2, foot=6)
    drum.door("front", 0)
    drum.slots("front", 4.4, 3, 3.0)
    drum.oriel("back", 0, 4.4, 3.4, 2.4)
    drum.slots("left", 4.4, 2, 3.0)
    drum.slots("right", 4.4, 2, 3.0)
    side.slots("front", 1.3, 2, 2.4)
    roof_dome(m, -d * 0.62, 0, 7.6, 5.6, 5.2)
    windcatcher(m, -d * 0.2, -w * 0.34, 4.2, 2.6, 9.5)


def _house_h(m, w, d, rng):
    tall = Mass(m, -d * 0.35, -w * 0.2, w * 0.6, d * 0.68, 14.4, foot=6, corner=2.4, batter=0.93)
    low = Mass(m, -d * 0.5, w * 0.24, w * 0.52, d, 7.2, foot=6)
    tall.door(along=0)
    for lvl in (4.4, 8.0, 11.6):
        tall.slots("front", lvl, 3, 2.7)
        tall.slots("left", lvl, 3, 4.2)
        tall.slots("back", lvl, 2, 3.0)
    low.oriel("front", 0, 3.9, 3.2, 2.5)
    low.slots("right", 4.3, 5, 3.8)
    low.slots("back", 4.3, 2, 3.4)
    tall.beams("front", 14.0, 6, 1.2)
    windcatcher(m, -d * 0.35, -w * 0.2, 14.4, 3.4, 8.0)
    awning(m, -d * 0.2, w * 0.24, 7.2, 5.5, 5.5)
    roof_dome(m, -d * 0.76, w * 0.24, 7.2, 2.8)


_BUILDERS = {"House_A": _house_a, "House_B": _house_b, "House_C": _house_c, "House_D": _house_d,
             "House_E": _house_e, "House_F": _house_f, "House_G": _house_g, "House_H": _house_h}


def build():
    out = {}
    for name, fn in _BUILDERS.items():
        m = Mesh()
        fn(m, *HOUSES[name], random.Random(name))
        out[name] = m
    return out
