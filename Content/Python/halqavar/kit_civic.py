"""The civic heart: stepwell, ring promenade, wind blades, halls, bazaar, rampart and gate. Metres."""
import math

from . import plan
from .geo import Mesh, polar, rounded_rect

STONE, DARK, LIME, COPPER, PAVE, CLOTH, LAMP = "stone", "plinth", "lime", "verdigris", "pave", "cloth", "lamp"


def annulus(m, r0, r1, a0, a1, z, mat, segs=4, down=False):
    """Flat ring segment facing up (or down)."""
    for i in range(segs):
        a, b = a0 + (a1 - a0) * i / segs, a0 + (a1 - a0) * (i + 1) / segs
        pts = [polar(r0, a, z), polar(r1, a, z), polar(r1, b, z), polar(r0, b, z)]
        m.poly(pts[::-1] if down else pts, mat)


def curved_wall(m, r, a0, a1, z0, z1, mat, segs=4, inward=True):
    for i in range(segs):
        a, b = a0 + (a1 - a0) * i / segs, a0 + (a1 - a0) * (i + 1) / segs
        pts = [polar(r, a, z0), polar(r, a, z1), polar(r, b, z1), polar(r, b, z0)]
        m.poly(pts if inward else pts[::-1], mat)


def curved_block(m, r0, r1, a0, a1, z0, z1, mat, segs=4, ends=False, top=None):
    annulus(m, r0, r1, a0, a1, z1, top or mat, segs)
    curved_wall(m, r0, a0, a1, z0, z1, mat, segs, True)
    curved_wall(m, r1, a0, a1, z0, z1, mat, segs, False)
    if ends:
        m.poly([polar(r0, a0, z0), polar(r1, a0, z0), polar(r1, a0, z1), polar(r0, a0, z1)], mat)
        m.poly([polar(r1, a1, z0), polar(r0, a1, z0), polar(r0, a1, z1), polar(r1, a1, z1)], mat)


STAIR_WIDTH = 1.9
LANDING = 1.6


def tier_stairs(tier):
    """(flights, risers, tread) for the wall below a tier. Upper walls have room for a double flight, the lowest do not."""
    arc = math.radians(360.0 / plan.WELL_SECTORS) * (plan.R_WELL - (tier + 1) * plan.TIER_DEPTH)
    if arc > 14.0:
        return 2, 18, 0.30
    return (1, 18, 0.30) if arc > 8.5 else (1, 15, 0.26)


def well_sector():
    """One sixteenth of the inverted monument: ten terraces going down, crossed by mirrored stairs."""
    m = Mesh()
    half = 180.0 / plan.WELL_SECTORS
    curved_block(m, plan.R_WELL - 0.2, plan.R_WELL + 1.0, -half, half, -0.5, 0.22, LIME, 6)
    for k in range(plan.WELL_TIERS):
        outer, inner = plan.R_WELL - k * plan.TIER_DEPTH, plan.R_WELL - (k + 1) * plan.TIER_DEPTH
        z, drop = -k * plan.TIER_DROP, plan.TIER_DROP
        annulus(m, inner, outer, -half, half, z, PAVE, 6)
        curved_block(m, inner - 0.12, inner + 0.9, -half, half, z - 0.55, z + 0.06, LIME, 6)
        curved_wall(m, inner, -half, half, z - drop, z - 0.5, STONE, 6)
        for f in (0.36, 0.66):
            curved_block(m, inner - 0.14, inner, -half, half, z - drop * f - 0.12, z - drop * f + 0.12, STONE, 6)
        flights, risers, tread = tier_stairs(k)
        run = risers * tread
        x = inner - STAIR_WIDTH / 2 + 0.05
        shift = 0.0 if flights == 2 else -run / 2
        m.box(x, shift, z - drop, STAIR_WIDTH, LANDING, drop, STONE, top=PAVE)
        for side in (1, -1)[:flights]:
            for s in range(risers):
                top = drop * (1 - (s + 1) / (risers + 1))
                y = shift + side * (LANDING / 2 + (s + 0.5) * tread)
                m.box(x, y, z - drop, STAIR_WIDTH, tread + 0.004, top, STONE, top=PAVE)
        # Lamp niches either side of each stair.
        for side in (-1, 1):
            a = side * half * 0.86
            nx, ny, _ = polar(inner - 0.08, a)
            m.box(nx, ny, z - drop + 1.5, 0.35, 0.8, 1.3, LIME, yaw=a)
            m.box(nx - 0.2 * math.cos(math.radians(a)), ny - 0.2 * math.sin(math.radians(a)), z - drop + 1.7, 0.1, 0.4, 0.7, LAMP, yaw=a)
    floor = -plan.WELL_TIERS * plan.TIER_DROP
    rim = plan.R_WELL - plan.WELL_TIERS * plan.TIER_DEPTH
    annulus(m, 10.5, rim, -half, half, floor, PAVE, 4)
    curved_block(m, 10.0, 10.8, -half, half, floor - 3.0, floor + 0.3, LIME, 4)
    curved_wall(m, 10.0, -half, half, floor - 6.0, floor, STONE, 4)
    return m


def well_water():
    m = Mesh()
    z = -plan.WELL_TIERS * plan.TIER_DROP - 0.5
    m.poly([polar(10.2, i * 7.5, z) for i in range(48)], "water")
    m.lathe([(0.9, z - 5), (0.7, z + 1.2), (1.5, z + 1.6), (1.6, z + 1.9), (0.4, z + 1.95)], COPPER, segs=24)
    m.dome(0, 0, z + 1.95, 0.55, 0.9, LAMP, segs=16, steps=6)
    return m


def ring_bay():
    """Five degrees of covered promenade: arcades on both edges, a slit of sky in the roof."""
    m = Mesh()
    half = 180.0 / plan.RING_BAYS
    ri, ro, top = plan.R_RING_IN, plan.R_RING_OUT, 9.4
    for r, face in ((ri, 1), (ro, -1)):
        chord = 2 * (r + 0.7) * math.sin(math.radians(half)) + 0.02
        a = Mesh()
        a.arch_wall(-chord / 2, chord / 2, -0.6, top, -0.7, 0.7, chord * 0.66, 4.6 if face > 0 else 3.9, STONE)
        m.add(a, r, 0, 0, 90)
        for side in (-1, 1):
            m.box(r, side * (chord / 2 - chord * 0.085), 4.3, 1.75, chord * 0.17, 0.4, LIME, bottom=True)
        m.box(r, 0, top, 2.1, chord, 0.5, LIME, bottom=True, bevel=0.08)
    curved_block(m, ri + 0.7, 118.3, -half, half, top - 0.5, top + 0.1, STONE, 2, top=LIME)
    annulus(m, ri + 0.7, 118.3, -half, half, top - 0.5, STONE, 2, down=True)
    curved_block(m, 121.7, ro - 0.7, -half, half, top - 0.5, top + 0.1, STONE, 2, top=LIME)
    annulus(m, 121.7, ro - 0.7, -half, half, top - 0.5, STONE, 2, down=True)
    m.box(120.0, 0, top - 1.1, ro - ri - 1.4, 0.8, 0.7, STONE, bottom=True)
    for r in (113.0, 127.0):
        m.box(r, 0, top - 2.9, 0.06, 0.06, 1.8, COPPER)
        m.lathe([(0.05, top - 3.5), (0.42, top - 3.2), (0.5, top - 2.95)], COPPER, r, 0, 14)
        m.dome(r, 0, top - 2.95, 0.4, 0.22, LAMP, segs=14, steps=4)
    return m


def _crescent(chord, thick, z, shift, n=22):
    """Dune-shaped section: convex to the wind (+X), hollow behind, horns trailing downwind."""
    outer, inner = [], []
    for i in range(n + 1):
        a = -100.0 + 200.0 * i / n
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        outer.append((shift + thick * ca, chord / 2 * sa, z))
    for i in range(1, n):
        a = 100.0 - 200.0 * i / n
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        inner.append((shift + thick * (0.36 * ca - 0.14), chord / 2 * 0.86 * sa, z))
    return outer + inner


def wind_blade():
    """The city's signature: a crescent tower that catches the high wind and drives it down towards the well."""
    m = Mesh()
    height, levels = 118.0, 46

    def section(t, grow=0.0):
        chord = 27.0 * (1 - t) ** 0.62 * 0.72 + 27.0 * 0.28 * (1 - 0.35 * t)
        thick = 9.5 * (1 - 0.66 * t)
        lean = -15.0 * t ** 2.1
        return _crescent(chord + grow * 2, thick + grow, t * height, lean)

    m.tube([section(i / levels) for i in range(levels + 1)], STONE)
    crown = section(1.0)  # hollow shape, so cap it in strips from outer edge to inner edge
    n = 22
    for i in range(n):
        inner_a = crown[2 * n - i] if i > 0 else crown[0]
        inner_b = crown[2 * n - i - 1] if i < n - 1 else crown[n]
        m.poly([crown[i], crown[i + 1], inner_b, inner_a], COPPER)
    for i in range(1, 24):
        t = i / 24.0
        a, b = section(t, 0.32), section(t + 0.0055, 0.32)
        base, over = section(t, -0.05), section(t + 0.0055, -0.05)
        mat = COPPER if i > 20 else (LIME if i % 4 == 0 else STONE)
        k = len(a)
        for j in range(k):
            q = (j + 1) % k
            m.poly([a[j], a[q], b[q], b[j]], mat)
            m.poly([b[j], b[q], over[q], over[j]], mat)
            m.poly([base[j], base[q], a[q], a[j]], mat)
    for i in range(26):  # intake louvres on the windward face
        t = 0.60 + i * 0.0125
        ring = section(t, 0.0)
        mid = ring[11]
        span = 27.0 * (1 - t) ** 0.62 * 0.42 + 2.2
        m.box(mid[0] - 0.25, 0, mid[2], 1.5, span, 0.36, COPPER, bottom=True)
        m.box(mid[0] - 0.6, 0, mid[2] + 0.36, 1.35, span * 0.96, 1.1, "shadow")
    for i in range(9):  # lit stair slits up the hollow side
        t = 0.06 + i * 0.085
        ring = section(t)
        mid = ring[23 + 10]
        m.box(mid[0] - 0.05, 0, mid[2], 0.5, 0.9, 5.0, LIME)
        m.box(mid[0] - 0.28, 0, mid[2] + 0.4, 0.1, 0.45, 4.2, "window")
    m.box(2.0, 0, -1.0, 27.0, 34.0, 1.6, DARK, bevel=0.3, top=PAVE)
    m.box(1.0, 0, 0.6, 24.0, 31.0, 0.8, STONE, bevel=0.2, top=PAVE)
    a = Mesh()
    a.arch_wall(-5.5, 5.5, 0, 11.0, -1.2, 1.2, 5.6, 5.0, LIME)
    m.add(a, -4.6, 0, 1.2, 90)
    m.poly([(-3.6, 3.0, 1.4), (-3.6, -3.0, 1.4), (-3.6, -3.0, 10.0), (-3.6, 3.0, 10.0)], "shadow")
    return m


def _pointed(half, rise, spring, n=12):
    """Pointed arch profile from -half to +half as (y, z)."""
    out = []
    for i in range(-n, n + 1):
        u = i / n
        out.append((u * half, spring + rise * (1 - abs(u) ** 1.9) ** 0.62))
    return out


def _rib(m, x, depth, half, rise, spring, thick, mat, foot=0.0, slope=0.0):
    inner = [(-half, -foot)] + _pointed(half, rise, spring) + [(half, -foot)]
    outer = [(-half - thick, -foot)] + _pointed(half + thick, rise + thick, spring) + [(half + thick, -foot)]
    x0, x1 = x - depth / 2, x + depth / 2
    z0, z1 = slope * x0, slope * x1
    for i in range(len(inner) - 1):
        a, b, c, d = inner[i], inner[i + 1], outer[i + 1], outer[i]
        m.poly([(x1, a[0], a[1] + z1), (x1, b[0], b[1] + z1), (x1, c[0], c[1] + z1), (x1, d[0], d[1] + z1)], mat)
        m.poly([(x0, b[0], b[1] + z0), (x0, a[0], a[1] + z0), (x0, d[0], d[1] + z0), (x0, c[0], c[1] + z0)], mat)
        m.poly([(x0, a[0], a[1] + z0), (x0, b[0], b[1] + z0), (x1, b[0], b[1] + z1), (x1, a[0], a[1] + z1)], mat)
        m.poly([(x1, d[0], d[1] + z1), (x1, c[0], c[1] + z1), (x0, c[0], c[1] + z0), (x0, d[0], d[1] + z0)], mat)


def _shell(m, x0, x1, half, rise, spring, lo, hi, mat, slope=0.0, offset=0.25, thick=0.3):
    """Curved roof panel over part of the arch; lo and hi are fractions along the profile."""
    prof = _pointed(half + offset, rise + offset, spring, 16)
    part = prof[int(lo * 32):int(hi * 32) + 1]
    up = [(y * (1 + thick / half), z + thick) for y, z in part]
    m.grid([[(x1, y, z + slope * x1) for y, z in up], [(x0, y, z + slope * x0) for y, z in up]], mat)
    m.grid([[(x1, y, z + slope * x1) for y, z in part], [(x0, y, z + slope * x0) for y, z in part]][::-1], STONE)
    for (y, z), (yu, zu), flip in ((part[0], up[0], False), (part[-1], up[-1], True)):
        pts = [(x0, y, z + slope * x0), (x1, y, z + slope * x1), (x1, yu, zu + slope * x1), (x0, yu, zu + slope * x0)]
        m.poly(pts[::-1] if flip else pts, mat)


def hall():
    """Open hall for assemblies. Long axis is radial (X); both ends stand open and light falls from a slit in the crown."""
    m = Mesh()
    length, half, rise, spring = 46.0, 10.0, 9.0, 7.0
    m.box(0, 0, -1.0, length + 8, 30, 1.25, DARK, bevel=0.15, top=PAVE)
    bays = 8
    for i in range(bays + 1):
        x = -length / 2 + i * length / bays
        _rib(m, x, 1.3, half, rise, spring, 1.1, LIME if i in (0, bays) else STONE)
        for side in (-1, 1):
            m.box(x, side * (half + 1.9), 0, 1.5, 2.6, spring + 1.5, STONE, taper=0.8, bevel=0.15, top=LIME)
    for i in range(bays):
        x0 = -length / 2 + i * length / bays + 0.65
        x1 = x0 + length / bays - 1.3
        _shell(m, x0, x1, half, rise, spring, 0.0, 0.44, LIME)
        _shell(m, x0, x1, half, rise, spring, 0.56, 1.0, LIME)
        for side in (-1, 1):
            a = Mesh()
            w = x1 - x0 + 0.02
            a.arch_wall(-w / 2, w / 2, 0.2, spring + 0.4, -0.35, 0.35, 1.7, 3.9, STONE, base=1.6)
            m.add(a, (x0 + x1) / 2, side * (half + 0.5), 0)
            m.box((x0 + x1) / 2, side * (half - 0.9), 0.25, w * 0.7, 0.7, 0.5, LIME, bevel=0.08)
    m.box(0, 0, 0.25, length * 0.72, 2.6, 0.45, LIME, bevel=0.1)
    m.box(0, 0, 0.6, length * 0.70, 1.9, 0.12, "water")
    for i in range(7):
        x = -length / 2 + (i + 1) * length / 8
        for side in (-1, 1):
            m.box(x, side * 5.5, 5.2, 0.05, 0.05, 6.5, COPPER)
            m.lathe([(0.05, 4.5), (0.6, 4.9), (0.7, 5.2)], COPPER, x, side * 5.5, 16)
            m.dome(x, side * 5.5, 5.2, 0.55, 0.3, LAMP, segs=14, steps=4)
    return m


def bazaar(cloth):
    """Six metres of the market vault. The avenue's slope is built in, so bays line up without tilting the ribs."""
    m = Mesh()
    s, half, rise, spring = plan.SLOPE, 7.4, 4.6, 5.0
    _rib(m, 0.0, 0.9, half, rise, spring, 0.8, STONE, foot=2.0, slope=0.0)
    for side in (-1, 1):
        m.box(0, side * (half + 0.5), -2.0, 1.4, 1.7, 3.4, LIME, bevel=0.1)
    if cloth:
        rows = []
        for i in range(9):
            u = i / 8
            sag = 0.9 * math.sin(math.pi * u)
            rows.append([(0.45 + u * 5.1, y * 1.02, z + 0.45 + s * (0.45 + u * 5.1) - sag * (z - spring) / rise) for y, z in _pointed(half, rise, spring, 8)])
        m.grid(rows, CLOTH, two_sided=True)
    else:
        for lo, hi in ((0.0, 0.25), (0.31, 0.44), (0.56, 0.69), (0.75, 1.0)):
            _shell(m, 0.45, 5.55, half, rise, spring, lo, hi, LIME, slope=s)
        for y, z in (_pointed(half + 0.4, rise + 0.4, spring, 16)[i] for i in (9, 23)):
            m.box(3.0, y, z + s * 3.0, 5.4, 0.16, 0.16, COPPER, bottom=True)
    m.box(0, 0, spring + rise - 1.6, 0.05, 0.05, 1.6, COPPER)
    m.lathe([(0.05, spring + rise - 2.3), (0.45, spring + rise - 2.0), (0.52, spring + rise - 1.7)], COPPER, 0, 0, 14)
    m.dome(0, 0, spring + rise - 1.7, 0.42, 0.25, LAMP, segs=14, steps=4)
    return m


def wall_bay(tall):
    """One bay of rampart. The outer face (+X) is ribbed with fins that break up the storm wind."""
    m = Mesh()
    width = 2 * plan.R_WALL * math.tan(math.radians(180.0 / plan.WALL_BAYS)) + 0.5
    h = 34.0 if tall else 15.0
    base, crown = (20.0, 9.0) if tall else (12.0, 7.0)
    prof = [(base * 0.62, -9.0), (base * 0.55, h * 0.25), (crown * 0.62, h * 0.72), (crown * 0.5, h)]
    inner = [(-base * 0.38, -9.0), (-base * 0.36, h * 0.25), (-crown * 0.44, h * 0.72), (-crown * 0.5, h)]
    y0, y1 = -width / 2, width / 2
    for (xa, za), (xb, zb) in zip(prof, prof[1:]):
        m.poly([(xa, y0, za), (xa, y1, za), (xb, y1, zb), (xb, y0, zb)], STONE)
    for (xa, za), (xb, zb) in zip(inner, inner[1:]):
        m.poly([(xa, y1, za), (xa, y0, za), (xb, y0, zb), (xb, y1, zb)], STONE)
    m.poly([(-crown / 2, y0, h), (crown / 2, y0, h), (crown / 2, y1, h), (-crown / 2, y1, h)], PAVE)
    m.box(crown / 2 - 0.4, 0, h, 0.9, width, 1.5, LIME, bevel=0.12)
    m.box(-crown / 2 + 0.25, 0, h, 0.5, width, 1.0, LIME)
    for f in (0.3, 0.52, 0.74):
        x = base * 0.55 + (crown * 0.56 - base * 0.55) * f
        m.box(x, 0, h * f, 1.4, width, 0.5, LIME if f == 0.74 else STONE, bottom=True)
    for i in range(3 if tall else 2):  # curved fins
        y = y0 + width * (i + 0.5) / (3 if tall else 2)
        out, n = [], 12
        for k in range(n + 1):
            t = k / n
            reach = (9.5 if tall else 5.0) * (1 - t) ** 1.5 + 1.2
            z = -9.0 + (h * 0.94 + 9.0) * t
            x = base * 0.55 + (crown * 0.5 - base * 0.55) * max(0.0, (z / h))
            out.append((x - 1.0, x + reach, z))
        for a, b in zip(out, out[1:]):
            m.poly([(a[1], y - 0.7, a[2]), (a[1], y + 0.7, a[2]), (b[1], y + 0.7, b[2]), (b[1], y - 0.7, b[2])], LIME)
            m.poly([(a[0], y - 0.7, a[2]), (a[1], y - 0.7, a[2]), (b[1], y - 0.7, b[2]), (b[0], y - 0.7, b[2])], STONE)
            m.poly([(a[1], y + 0.7, a[2]), (a[0], y + 0.7, a[2]), (b[0], y + 0.7, b[2]), (b[1], y + 0.7, b[2])], STONE)
        t = out[-1]
        m.poly([(t[0], y - 0.7, t[2]), (t[1], y - 0.7, t[2]), (t[1], y + 0.7, t[2]), (t[0], y + 0.7, t[2])], LIME)
    for i in range(4):  # lit slits on the city side
        y = y0 + width * (i + 0.5) / 4
        z = h * 0.45
        x = -base * 0.36 + (-crown * 0.44 + base * 0.36) * ((0.45 - 0.25) / 0.47)
        m.box(x, y, z, 0.7, 1.2, 3.4, LIME)
        m.box(x - 0.34, y, z + 0.4, 0.1, 0.5, 2.6, "window")
    return m


def gate():
    """Two horns of stone that lean together over the avenue without touching. The gap frames the well."""
    m = Mesh()
    levels = 52
    for side in (-1, 1):
        rings = []
        for i in range(levels + 1):
            t = i / levels
            w, d = 19.0 * (1 - t) ** 0.7 + 2.2, 24.0 * (1 - 0.62 * t)
            y = side * (37.0 - 31.5 * t ** 1.7)
            rings.append([(x, y + yy, -9.0 + 71.0 * t) for x, yy in rounded_rect(d, w, min(w, d) * 0.42, 10)])
        m.tube(rings, STONE, cap=COPPER)
        for i in range(6, levels, 4):
            r0 = rings[i]
            cx, cy = sum(p[0] for p in r0) / len(r0), sum(p[1] for p in r0) / len(r0)
            grow = [(cx + (p[0] - cx) * 1.045, cy + (p[1] - cy) * 1.045, p[2]) for p in r0]
            up = [(p[0], p[1], p[2] + 0.55) for p in grow]
            k = len(r0)
            mat = COPPER if i > 40 else LIME
            for j in range(k):
                q = (j + 1) % k
                m.poly([grow[j], grow[q], up[q], up[j]], mat)
            m.poly(up, mat)
            m.poly(grow[::-1], mat)
        m.box(0, side * 23.0, -9.0, 15.0, 11.0, 17.5, STONE, taper=0.92, bevel=0.3, top=PAVE)
        m.box(0, side * 23.0, 8.5, 14.6, 10.6, 1.2, LIME, bevel=0.15)
        m.box(0, side * 50.5, -9.0, 14.0, 20.0, 24.0, STONE, taper=0.9, bevel=0.3, top=PAVE)
        for k in range(3):
            m.box(-6.9, side * (19.5 + k * 3.4), 2.0, 0.7, 1.0, 4.0, LIME)
            m.box(-7.25, side * (19.5 + k * 3.4), 2.4, 0.1, 0.5, 3.2, "window")
    m.box(0, 0, -1.5, 30.0, 36.0, 1.52, DARK, top=PAVE)
    return m


def build():
    return {"Well_Sector": well_sector(), "Well_Water": well_water(), "Ring_Bay": ring_bay(), "Wind_Blade": wind_blade(),
            "Hall": hall(), "Bazaar_Bay": bazaar(False), "Bazaar_Cloth": bazaar(True), "Wall_High": wall_bay(True),
            "Wall_Low": wall_bay(False), "Gate": gate()}
