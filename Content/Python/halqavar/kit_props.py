"""Gardens, street furniture, skyport, water works and rocks. Metres."""
import math
import random

from . import plan
from .geo import Mesh, polar, rounded_rect
from .kit_houses import awning

STONE, DARK, LIME, COPPER, WOOD, PAVE, CLOTH, LAMP = "stone", "plinth", "lime", "verdigris", "wood", "pave", "cloth", "lamp"


def garden():
    """Three walled terraces stepping up with the city's slope, joined by a rill and stairs. X runs outward from the inner edge."""
    m = Mesh()
    w, step = plan.GARDEN_WIDTH, plan.GARDEN_DEPTH / 3
    for i in range(3):
        z, x0 = plan.garden_floor(i * step + 1.0), i * step
        cx = x0 + step / 2
        m.box(cx, 0, z - 9.0, step, w, 9.0, STONE, top="soil")
        for side in (-1, 1):
            m.box(cx, side * (w / 2 - 0.4), z, step, 0.8, 2.6, STONE, top=LIME)
            m.box(cx, side * (w / 2 - 0.4), z + 2.6, step, 1.1, 0.2, LIME, bottom=True)
            m.box(x0 + 0.35, side * (w / 4 + 1.6), z, 0.7, w / 2 - 4.8, 0.9, LIME, bevel=0.08)
            m.box(cx, side * 2.6, z, step, 1.6, 0.06, PAVE)
            m.box(cx, side * 1.35, z, step, 0.5, 0.3, LIME)
        m.box(cx, 0, z, step, 2.2, 0.12, "water")
        rise = z - (0.0 if i == 0 else plan.garden_floor((i - 1) * step + 1.0))
        n = max(2, int(math.ceil(rise / 0.22)))
        for side in (-1, 1):
            for k in range(n):
                m.box(x0 - (k + 0.5) * 0.36, side * 2.9, z - rise - 1.0, 0.37, 2.2, 1.0 + rise * (n - k - 0.5) / n, LIME)
        rng = random.Random(i)
        for _ in range(46):
            x, y = x0 + rng.uniform(1.4, step - 1.4), rng.choice([-1, 1]) * rng.uniform(4.4, w / 2 - 1.6)
            _shrub(m, x, y, z, rng.uniform(0.45, 1.1), rng)
    return m


def _shrub(m, x, y, z, r, rng):
    n = 9
    for i in range(n):
        a, tilt = 360.0 * i / n + rng.uniform(-15, 15), rng.uniform(0.35, 0.95)
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        rows = []
        for k in range(4):
            t = k / 3
            out, up, half = r * tilt * t, r * (1.25 * t - 0.45 * t * t * tilt), 0.13 * r * math.sin(math.pi * (0.12 + 0.86 * t))
            rows.append([(x + ca * out - sa * s * half, y + sa * out + ca * s * half, z + up) for s in (-1, 1)])
        m.grid(rows, "leaf", two_sided=True)


def palm(height, fronds, seed):
    m, rng = Mesh(), random.Random(seed)
    lean, levels = 0.09 * height, 16
    rings = []
    for i in range(levels * 2 + 1):
        t = i / (levels * 2)
        r = 0.26 * (1 - 0.45 * t) * (1.13 if i % 2 else 0.95) + 0.16 * (1 - t) ** 8
        rings.append([(lean * t * t + r * math.cos(math.tau * s / 10), r * math.sin(math.tau * s / 10), height * t) for s in range(10)])
    m.tube(rings, WOOD)
    top = (lean, 0.0, height)
    for f in range(fronds):
        a = 360.0 * f / fronds * 2.4 + rng.uniform(-9, 9)
        lift = 0.95 - 1.35 * (f / fronds)
        length = rng.uniform(3.0, 3.8)
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        spine = []
        for k in range(11):
            t = k / 10
            spine.append((length * t * (1 - 0.18 * t), lift * length * t * 0.62 - 2.1 * t * t))
        for k in range(1, 10):  # leaflets
            (d0, z0), (d1, z1) = spine[k], spine[k + 1]
            span = 0.95 * math.sin(math.pi * min(1.0, 0.16 + 0.8 * k / 10))
            for side in (-1, 1):
                for sub in (0.0, 0.5):
                    d, zz = d0 + (d1 - d0) * sub, z0 + (z1 - z0) * sub
                    tip = (d + 0.42, side * span, zz - 0.32 * span)
                    pts = [(d - 0.05, 0.0, zz), (d + 0.10, 0.0, zz), tip]
                    pts = [(top[0] + ca * u - sa * v, top[1] + sa * u + ca * v, top[2] + zzz) for u, v, zzz in pts]
                    m.poly(pts, "leaf")
                    m.poly(pts[::-1], "leaf")
    m.dome(top[0], top[1], top[2] - 0.15, 0.32, 0.5, WOOD, segs=10, steps=4)
    return m


def planter():
    m = Mesh()
    m.lathe([(1.9, -0.3), (2.0, 0.5), (2.2, 0.75), (2.2, 0.9), (1.8, 0.9), (1.75, 0.7)], LIME, segs=28)
    m.poly([polar(1.78, i * 15, 0.72) for i in range(24)], "soil")
    rng = random.Random(5)
    for _ in range(7):
        a, r = rng.uniform(0, 360), rng.uniform(0.6, 1.3)
        _shrub(m, *polar(r, a)[:2], 0.7, rng.uniform(0.4, 0.7), rng)
    return m


def lamp_post():
    m = Mesh()
    m.lathe([(0.34, -0.4), (0.34, 0.25), (0.16, 0.5), (0.1, 1.2), (0.08, 3.6), (0.13, 3.7), (0.05, 3.85)], COPPER, segs=14)
    m.box(0.0, 0.45, 3.6, 0.07, 1.0, 0.07, COPPER, bottom=True)
    m.lathe([(0.02, 2.75), (0.3, 2.95), (0.36, 3.2)], COPPER, 0, 0.9, 14)
    m.dome(0, 0.9, 3.2, 0.3, 0.26, LAMP, segs=14, steps=5)
    m.box(0, 0.9, 3.45, 0.03, 0.03, 0.18, COPPER)
    return m


def sail(length, width, posts):
    """Shade cloth slung across a lane. X spans the lane, so anchor poles stand against the houses."""
    m, n = Mesh(), 10
    rows = []
    for i in range(n + 1):
        v = i / n - 0.5
        row = []
        for j in range(n + 1):
            u = j / n - 0.5
            pull = 1.0 - 0.28 * (1 - (2 * u) ** 2) * abs(2 * v) - 0.0
            corner = 0.9 * (1 if (u > 0) == (v > 0) else -1) * abs(4 * u * v)
            row.append((u * length, v * width * pull, 5.6 + u * length * plan.SLOPE + corner - 1.0 * (1 - (2 * u) ** 2) * (1 - (2 * v) ** 2)))
        rows.append(row)
    m.grid(rows, CLOTH, two_sided=True)
    for su in (-0.5, 0.5):
        for sv in (-0.5, 0.5):
            if posts:
                m.box(su * length * 1.02, sv * width, su * length * plan.SLOPE - 0.6, 0.14, 0.14, 7.3, WOOD, bevel=0.03)
    return m


def stall(kind):
    """Market stall, counter facing +X."""
    m, rng = Mesh(), random.Random(kind)
    m.box(0, 0, -0.6, 1.1, 3.6, 1.55, WOOD, bevel=0.04)
    m.box(0.06, 0, 0.95, 1.35, 3.8, 0.08, LIME, bottom=True)
    awning(m, -0.2, 0, -0.1, 2.6, 4.0, 0.3)
    if kind == 0:
        for i in range(7):
            y = -1.5 + i * 0.5
            m.lathe([(0.16, 1.03), (0.21, 1.1), (0.21, 1.2), (0.19, 1.2)], COPPER, 0.1, y, 12)
            m.dome(0.1, y, 1.18, 0.18, 0.2, rng.choice([CLOTH, "soil", LIME]), segs=12, steps=4)
    else:
        for i in range(6):
            m.box(rng.uniform(-0.2, 0.3), -1.5 + i * 0.6, 1.03, 0.6, 0.42, rng.uniform(0.15, 0.5), CLOTH, yaw=rng.uniform(-12, 12), bevel=0.04)
    for i in range(3):
        _jar(m, -0.95, -1.3 + i * 0.8, -0.1, rng.uniform(0.7, 1.0))
    return m


def _jar(m, x, y, z, s):
    prof = [(0.16, 0), (0.3, 0.25), (0.34, 0.5), (0.24, 0.78), (0.13, 0.9), (0.17, 1.0), (0.12, 1.0)]
    m.lathe([(r * s, z + h * s) for r, h in prof], STONE, x, y, 16)


def jars():
    m = Mesh()
    for x, y, s in ((0, 0, 1.15), (0.15, 0.72, 0.85), (-0.05, -0.62, 0.7), (0.5, 0.25, 0.55)):
        _jar(m, x, y, -0.05, s)
    return m


def bench():
    m = Mesh()
    m.box(0, 0, 0.35, 0.6, 2.4, 0.14, WOOD, bottom=True, bevel=0.03)
    for y in (-0.9, 0.9):
        m.box(0, y, -0.4, 0.5, 0.3, 0.76, LIME, bevel=0.03)
    return m


# --- skyport -----------------------------------------------------------------------------------
def _hexagon(r):
    return [(r * math.cos(math.radians(30 + 60 * i)), r * math.sin(math.radians(30 + 60 * i))) for i in range(6)]


def sky_pad():
    """Raised hexagonal landing deck on a flared trunk. Flat sides face the neighbouring pads."""
    m, r, z = Mesh(), plan.PAD_RADIUS, plan.PAD_LIFT
    m.lathe([(13.0, -3.0), (10.5, 0.0), (10.0, z - 4.0), (15.0, z - 2.2), (24.0, z - 1.5)], STONE, segs=36)
    m.prism(_hexagon(r), z - 1.6, z, STONE, top=PAVE, bottom=True)
    m.prism(_hexagon(r + 0.35), z - 0.55, z - 0.05, LIME)
    for ring in (12.0, 22.0):
        for i in range(48):
            if i % 4:
                a0, a1 = i * 7.5, i * 7.5 + 7.5
                m.poly([polar(ring, a0, z + 0.03), polar(ring + 0.7, a0, z + 0.03), polar(ring + 0.7, a1, z + 0.03), polar(ring, a1, z + 0.03)], COPPER)
    for i in range(6):
        x, y, _ = polar(r - 2.2, 30 + 60 * i)
        m.box(x, y, z, 1.6, 1.6, 1.2, LIME, yaw=30 + 60 * i, bevel=0.15)
        m.lathe([(0.35, z + 1.2), (0.22, z + 7.0), (0.5, z + 7.2), (0.55, z + 7.6)], COPPER, x, y, 12)
        m.dome(x, y, z + 7.6, 0.5, 0.55, LAMP, segs=14, steps=5)
    return m


def sky_bridge():
    """Deck along +X between two pads."""
    m = Mesh()
    flat = plan.PAD_RADIUS * math.cos(math.radians(30))
    span, mid, z = plan.PAD_SPACING - 2 * flat + 1.0, plan.PAD_SPACING / 2, plan.PAD_LIFT
    m.box(mid, 0, z - 0.9, span, 10.0, 0.92, STONE, top=PAVE, bottom=True)
    for side in (-1, 1):
        m.box(mid, side * 4.8, z, span, 0.45, 1.05, LIME, bevel=0.06)
    a = Mesh()
    a.arch_wall(-span / 2, span / 2, -3.0, z - 0.9, -3.4, 3.4, span * 0.7, -1.0, STONE, point=-0.42)
    m.add(a, mid, 0, 0)
    return m


def sky_ramp():
    """Ramp up from the causeway to the pad at the origin, which it meets on its western side."""
    m = Mesh()
    end, length, z = -plan.PAD_RADIUS * math.cos(math.radians(30)) + 0.3, 48.0, plan.PAD_LIFT
    x0 = end - length
    for y0, y1, lift, mat, top in ((-6.0, 6.0, 0.0, STONE, PAVE), (-6.6, -6.0, 1.0, LIME, LIME), (6.0, 6.6, 1.0, LIME, LIME)):
        zs = (0.0 + lift, z + lift)
        m.poly([(x0, y0, zs[0]), (end, y0, zs[1]), (end, y1, zs[1]), (x0, y1, zs[0])], top)
        m.poly([(x0, y0, -3), (end, y0, -3), (end, y0, zs[1]), (x0, y0, zs[0])], mat)
        m.poly([(end, y1, -3), (x0, y1, -3), (x0, y1, zs[0]), (end, y1, zs[1])], mat)
        m.poly([(x0, y1, -3), (x0, y0, -3), (x0, y0, zs[0]), (x0, y1, zs[0])], mat)
        m.poly([(end, y0, -3), (end, y1, -3), (end, y1, zs[1]), (end, y0, zs[1])], mat)
    return m


def kite_barge():
    """Wind freighter: a seed-shaped hull slung under two canted sails."""
    m = Mesh()
    n, k = 22, 20
    rings = []
    for i in range(n + 1):
        t = i / n
        x = -15.0 + 30.0 * t
        r = max(0.02, math.sin(math.pi * t ** 0.8) ** 0.75)
        rings.append([(x, 4.2 * r * math.cos(math.tau * s / k), 4.6 + 0.9 * (2 * t - 1) ** 2 * 2 + 2.3 * r * math.sin(math.tau * s / k) * (0.75 if s < k / 2 else 1.0)) for s in range(k)])
    m.grid(rings, LIME, close=True)
    for i in (4, 8, 12, 16):
        x = -15.0 + 30.0 * i / n
        cx = [(p[0] - 0.25, p[1] * 1.03, 4.6 + (p[2] - 4.6) * 1.03) for p in rings[i]]
        m.grid([cx, [(p[0] + 0.5, p[1], p[2]) for p in cx]], COPPER, close=True)
    for i in range(7):
        for side in (-1, 1):
            m.box(-7.0 + i * 2.3, side * 3.85, 4.9, 0.9, 0.35, 0.5, "window")
    for side in (-1, 1):
        rows = []
        for i in range(9):
            t = i / 8
            chord = 15.0 * (1 - 0.62 * t)
            rows.append([(-3.0 - 5.5 * t + chord * (j / 8 - 0.5), side * (2.0 + 11.0 * t + 1.0 * math.sin(math.pi * j / 8)), 6.2 + 11.5 * t) for j in range(9)])
        m.grid(rows, CLOTH, two_sided=True)
        for j in (0, 8):
            for a, b in zip(rows, rows[1:]):
                m.beam(a[j], b[j], 0.22, COPPER)
        for row in rows[2::3]:
            for a, b in zip(row, row[1:]):
                m.beam(a, b, 0.09, COPPER, segs=6)
        m.beam((-3.0, side * 1.0, 6.6), (rows[5][4][0], rows[5][4][1], rows[5][4][2]), 0.14, COPPER)
        for x in (-6.5, 6.5):
            m.box(x, side * 2.6, 0.0, 0.45, 0.45, 3.2, COPPER, bevel=0.05)
            m.box(x, side * 2.6, 0.0, 2.6, 1.0, 0.22, COPPER, bevel=0.05)
    return m


# --- water works and desert ----------------------------------------------------------------------
def qanat_vent():
    """Capped shaft over the buried aqueduct, ringed by its own spoil."""
    m = Mesh()
    m.lathe([(9.5, -1.6), (6.5, 0.5), (4.0, 1.25), (2.6, 1.3)], "soil", segs=28)
    m.lathe([(2.4, -1.0), (2.3, 3.0), (2.55, 3.1), (2.55, 3.5), (2.2, 3.55)], STONE, segs=24)
    for i in range(6):
        x, y, _ = polar(1.95, i * 60)
        m.box(x, y, 3.5, 0.5, 0.75, 1.9, LIME, yaw=i * 60)
    m.lathe([(0.01, 3.56), (1.75, 3.55)], "shadow", segs=20)
    m.lathe([(0.01, 5.4), (2.5, 5.4), (2.6, 5.7), (2.25, 5.8)], LIME, segs=24)
    m.dome(0, 0, 5.78, 2.25, 1.9, LIME, segs=24, steps=8, point=0.4)
    m.lathe([(0.12, 7.6), (0.3, 7.9), (0.05, 8.7)], COPPER, segs=10)
    return m


def dew_net():
    """Fog-collecting frame: vertical fibres comb moisture from the night air into a gutter."""
    m = Mesh()
    w, h = 15.0, 9.5
    for y in (-w / 2, 0, w / 2):
        m.box(0, y, -1.5, 0.35, 0.35, h + 2.6, COPPER, taper=0.7, bevel=0.04)
        m.box(-2.6, y, -1.0, 0.25, 0.25, 1.4, LIME)
    for z in (1.6, 1.6 + (h - 1.6) / 2, h):
        m.box(0, 0, z, 0.12, w, 0.12, COPPER, bottom=True)
    n = 74
    for i in range(n):
        y = -w / 2 + (i + 0.5) * w / n
        bow = 0.5 * math.sin(math.pi * (i + 0.5) / n)
        pts = [(bow * math.sin(math.pi * t), z) for t, z in ((0, 1.7), (0.33, 4.3), (0.66, 6.9), (1, h))]
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            q = [(xa, y - 0.045, za), (xa, y + 0.045, za), (xb, y + 0.045, zb), (xb, y - 0.045, zb)]
            m.poly(q, "net")
            m.poly(q[::-1], "net")
    m.box(0.1, 0, 1.15, 0.7, w, 0.3, LIME, bottom=True)
    m.box(0.1, w / 2 + 0.9, -1.0, 1.5, 1.5, 2.6, LIME, bevel=0.12)
    return m


def rock(seed, squash):
    """Weathered boulder: a sphere pushed about by noise and cut by bedding planes."""
    m = Mesh()
    rows, n, k = [], 22, 34
    for i in range(n + 1):
        v = -math.pi / 2 + math.pi * i / n
        row = []
        for s in range(k):
            a = math.tau * s / k
            cx, cy, cz = math.cos(v) * math.cos(a), math.cos(v) * math.sin(a), math.sin(v)
            r = 1.0 + 0.75 * (plan.fbm(cx * 1.6 + seed * 9.1 + cz, cy * 1.6 + cz * 1.3, 4, seed) - 0.5)
            r += 0.10 * plan.noise(cz * 7.0 + seed, 0.5, seed + 3)
            row.append((4.6 * r * cx, 3.5 * r * cy, 4.2 * squash * r * cz + 0.8))
        rows.append(row)
    m.grid(rows, "rock", close=True)
    return m


def build():
    return {"Garden": garden(), "Planter": planter(), "Palm_A": palm(9.0, 26, 1), "Palm_B": palm(6.5, 22, 2), "Lamp_Post": lamp_post(),
            "Sail_A": sail(8.2, 7.0, True), "Sail_B": sail(8.2, 5.0, True), "Stall_A": stall(0), "Stall_B": stall(1), "Jars": jars(), "Bench": bench(),
            "Sky_Pad": sky_pad(), "Sky_Bridge": sky_bridge(), "Sky_Ramp": sky_ramp(), "Kite_Barge": kite_barge(),
            "Qanat_Vent": qanat_vent(), "Dew_Net": dew_net(), "Rock_A": rock(1, 0.8), "Rock_B": rock(2, 0.55), "Rock_C": rock(3, 1.35)}
