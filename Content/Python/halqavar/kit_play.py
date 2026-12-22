"""Things the player uses: the Saltwing flyer, a door leaf, the public rest house and a set of clothes. Metres.

The Saltwing is a small cousin of the kite barge: a seed hull that rows the air with two cloth sails. Its wings and tail are
separate meshes hinged at their own origins; FLYER_* constants say where they sit on Flyer_Body.
"""
import math

from .geo import Mesh, cross, rounded_rect, sub, unit
from .kit_houses import roof_dome, windcatcher
from .kit_props import _jar

STONE, DARK, LIME, COPPER, WOOD, GLASS, CLOTH, PAVE, LAMP = (
    "stone", "plinth", "lime", "verdigris", "wood", "window", "cloth", "pave", "lamp")

FLYER_WING_ROOT = (-1.0, 1.05, 1.8)  # right wing; the left one mirrors y
FLYER_TAIL_ROOT = (-4.5, 0.0, 1.75)
FLYER_SEAT = (1.2, 0.0, 1.2)  # pilot hip point
DOOR_WIDTH, DOOR_HEIGHT, DOOR_LEAF = 1.9, 2.7, 0.95


# --- helpers --------------------------------------------------------------------------------------
def sweep(m, pts, w, h, mat, side=None, closed=False):
    """Rectangular bar along a polyline. w runs along `side`, h across it; either may be a list with one value per point."""
    n = len(pts)
    ws, hs = (v if isinstance(v, (list, tuple)) else [v] * n for v in (w, h))
    rings = []
    for i, p in enumerate(pts):
        a, b = (pts[i - 1], pts[(i + 1) % n]) if closed else (pts[max(i - 1, 0)], pts[min(i + 1, n - 1)])
        t = unit(sub(b, a))
        s = side or (cross((0, 0, 1), t) if abs(t[2]) < 0.95 else (0.0, 1.0, 0.0))
        d = sum(s[k] * t[k] for k in range(3))
        s = unit(tuple(s[k] - d * t[k] for k in range(3)))
        u = cross(t, s)
        rings.append([tuple(p[k] + s[k] * e * ws[i] / 2 + u[k] * f * hs[i] / 2 for k in range(3)) for e, f in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
    for lo, hi in zip(rings, rings[1:] + rings[:1] if closed else rings[1:]):
        for i in range(4):
            j = (i + 1) % 4
            m.poly([lo[i], lo[j], hi[j], hi[i]], mat)
    if not closed:
        m.poly(rings[-1], mat)
        m.poly(rings[0][::-1], mat)


def mirror_y(src):
    """True mirror image in the XZ plane; triangles are re-wound so faces still point outward."""
    out = Mesh()
    for mat, (v, n, c, t) in src.parts.items():
        out.parts[mat] = ([(x, -y, z) for x, y, z in v], [(x, -y, z) for x, y, z in n], list(c), [(a, d, b) for a, b, d in t])
    return out


def span(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


# --- the Saltwing ---------------------------------------------------------------------------------
PIT = (-0.6, 2.2)  # cockpit opening along x
RIM = 45.0  # the opening spans this angle either side of the zenith


def _hull(x, deg, grow=1.0):
    """Point on the hull skin. deg is measured in YZ from +Y towards +Z."""
    t = min(max((x + 4.5) / 9.0, 0.0), 1.0)
    r = max(0.07, math.sin(math.pi * t ** 1.357) ** 0.58 if 0 < t < 1 else 0.0) * grow
    zc = 1.3 + 0.45 * max(0.0, (-x - 1.0) / 3.5) ** 2 + 0.12 * max(0.0, (x - 2.0) / 2.5)
    a = math.radians(deg)
    return (x, 1.02 * r * math.cos(a), zc + (0.7 if math.sin(a) > 0 else 0.75) * r * math.sin(a))


def _hoop(m, x, width, grow, a0=0.0, a1=360.0, n=32):
    """Raised rib following the hull skin."""
    xa, xb = x - width / 2, x + width / 2
    angles = span(a0, a1, n)
    for (p, q), (g, h) in (((xa, xb), (grow, grow)), ((xb, xb), (grow, 0.98)), ((xa, xa), (0.98, grow))):
        m.grid([[_hull(p, a, g) for a in angles], [_hull(q, a, h) for a in angles]], COPPER)


def _canopy(m):
    """Bubble of framed panes, open at the pilot's shoulders on both sides so the cockpit can be seen and boarded."""
    xa, xb = PIT
    arches = 12

    def at(x, deg):
        u = (x - (xa + xb) / 2) / ((xb - xa) / 2)
        y, z = _hull(x, RIM)[1:]
        lift = (2.76 - _hull(0.9, RIM)[2]) * max(0.0, 1 - abs(u) ** 2.6) ** 0.5
        a = math.radians(deg)
        return (x, y * math.cos(a), z + lift * math.sin(a))

    door = (0.6, 1.72)
    xs = span(xa, door[0], 5) + span(*door, 5)[1:] + span(door[1], xb, 5)[1:]
    for x0, x1, a0, a1 in ((xa, door[0], 0, 180), (door[0], door[1], 60, 120), (door[1], xb, 0, 180)):
        m.grid([[at(x, a) for a in span(a0, a1, arches)] for x in span(x0, x1, 5)], GLASS, two_sided=True)
    for x in door:
        sweep(m, [at(x, a) for a in span(0, 180, arches)], 0.07, 0.05, COPPER, side=(1, 0, 0))
    for a in (60, 120):
        sweep(m, [at(x, a) for x in xs], 0.05, 0.05, COPPER, side=(0, 1, 0))


def flyer_body():
    m = Mesh()
    xa, xb = PIT
    aft, mid, fore = span(-4.5, xa, 14), span(xa, xb, 10), [xb + (4.5 - xb) * math.sin(math.pi / 2 * i / 10) for i in range(11)]
    ring = [i * 11.25 for i in range(32)]
    skirt = span(RIM - 270, RIM, 24)  # everything but the opening
    m.grid([[_hull(x, a) for a in ring] for x in aft], LIME, close=True)
    m.grid([[_hull(x, a) for a in ring] for x in fore], LIME, close=True)
    m.grid([[_hull(x, a) for a in skirt] for x in mid], LIME)
    m.poly([_hull(-4.5, a) for a in ring][::-1], COPPER)
    m.poly([_hull(4.5, a) for a in ring], COPPER)
    # Cockpit tub: lining, bulkheads, floor.
    m.grid([[_hull(x, a, 0.94) for a in skirt[::-1]] for x in mid], WOOD)
    m.poly([_hull(xb - 0.01, a) for a in ring][::-1], LIME)
    m.poly([_hull(xa + 0.01, a) for a in ring], LIME)
    m.box((xa + xb) / 2, 0, 0.72, xb - xa - 0.04, 0.94, 0.06, WOOD)  # narrow enough to stay inside the skin
    for side, rim in ((1, RIM), (-1, 180 - RIM)):
        sweep(m, [_hull(x, rim, 0.98) for x in mid], 0.13, 0.08, COPPER, side=(0, 1, 0))
    for x in (0.05, FLYER_SEAT[0]):  # passenger, then pilot
        m.box(x - 0.02, 0, 0.78, 0.44, 0.46, 0.22, WOOD)
        m.box(x, 0, 1.0, 0.5, 0.52, 0.12, CLOTH, bevel=0.03)
        sweep(m, [(x - 0.27, 0, 1.0), (x - 0.33, 0, 1.45), (x - 0.42, 0, 1.82)], [0.52, 0.5, 0.3], 0.09, WOOD, side=(0, 1, 0))
        sweep(m, [(x - 0.2, 0, 1.12), (x - 0.265, 0, 1.45), (x - 0.34, 0, 1.76)], [0.44, 0.42, 0.24], 0.06, CLOTH, side=(0, 1, 0))
    m.box(2.0, 0, 0.78, 0.3, 0.9, 0.85, WOOD, bevel=0.04)
    for y in (-0.26, 0.0, 0.26):
        m.box(1.84, y, 1.36, 0.03, 0.14, 0.14, LAMP, bottom=True)
    sweep(m, [(1.72, 0, 0.78), (1.66, 0, 1.28)], 0.05, 0.05, COPPER, side=(0, 1, 0))
    sweep(m, [(1.66, y, 1.28 + 1.6 * y * y) for y in span(-0.24, 0.24, 6)], 0.045, 0.045, COPPER, side=(1, 0, 0))
    # Ribs: whole hoops fore and aft, open ones round the cockpit.
    for x in (-3.9, -3.2, -2.4, -1.5, xa, xb, 3.0, 3.7, 4.2):
        _hoop(m, x, 0.11, 1.035)
    for x in (0.35, 1.3):
        _hoop(m, x, 0.09, 1.03, RIM - 270, RIM, 24)
    _canopy(m)
    # Wing-root housings: spindles on pylons, axis on the wing hinge.
    rx, ry, rz = FLYER_WING_ROOT
    prof = [(-2.25, 0.03), (-2.05, 0.13), (-1.4, 0.19), (0.0, 0.21), (1.2, 0.18), (1.65, 0.12), (1.85, 0.03)]
    tz, tx = FLYER_TAIL_ROOT[2], FLYER_TAIL_ROOT[0]
    for s in (-1, 1):
        m.grid([[(rx + x, s * ry + r * math.cos(math.tau * k / 14), rz + r * math.sin(math.tau * k / 14)) for k in range(14)] for x, r in prof], COPPER, close=True)
        for x in (-1.2, 0.0, 1.15):
            _, y, z = _hull(rx + x, 30, 0.97)  # below the cockpit rim, between skin and lining
            sweep(m, [(rx + x, s * y, z), (rx + x, s * ry, rz)], 0.3, 0.13, LIME, side=(1, 0, 0))
        # Sled runners, their struts and the boarding step.
        curve = [(-2.7, 0.2), (-2.4, 0.07), (-2.0, 0.035), (0.0, 0.035), (1.9, 0.035), (2.4, 0.09), (2.8, 0.26), (3.05, 0.52), (3.08, 0.72)]
        sweep(m, [(x, s * 1.08, z) for x, z in curve], [0.12] + [0.2] * 6 + [0.16, 0.08], 0.07, WOOD, side=(0, 1, 0))
        sweep(m, [(x, s * 1.08, 0.105) for x in (-1.9, 1.8)], 0.08, 0.07, COPPER, side=(0, 1, 0))
        for x, lean in ((-1.6, 0.25), (1.75, -0.25)):
            foot, hip = (x, s * 1.08, 0.1), _hull(x + lean, -48, 0.98)
            sweep(m, [foot, (hip[0], s * hip[1], hip[2])], 0.16, 0.08, COPPER, side=(1, 0, 0))
        m.box(1.15, s * 1.12, 0.46, 0.62, 0.32, 0.05, WOOD, bottom=True)
        for x in (0.95, 1.35):
            sweep(m, [(x, s * 1.2, 0.45), (x, s * _hull(x, -35)[1] * 0.97, _hull(x, -35)[2])], 0.05, 0.05, COPPER, side=(1, 0, 0))
        sweep(m, [(tx + 0.25, s * 0.09, tz), (tx - 0.02, s * 0.3, tz)], 0.12, 0.1, COPPER, side=(1, 0, 0))
    return m


def _wing_at(s, u):
    """Membrane point: s from hinge to tip, u from leading to trailing edge."""
    chord = 3.4 * (1 - 0.64 * s ** 1.4)
    scallop = 1 - 0.10 * abs(math.sin(math.pi * 6 * s)) * u * u
    lead = 1.5 - 1.25 * s * s
    belly = 0.34 * (chord / 3.4) * (4 * u * (1 - u)) ** 0.8 * (0.35 + 0.65 * min(1.0, s * 3))
    return (lead - u * chord * scallop, 0.06 + 6.9 * s, belly + 0.45 * math.sin(math.pi / 2 * s) * s)


def flyer_wing():
    """One broad kite sail for the right side, resting flat; the game flaps it about the X axis."""
    m = Mesh()
    ns, nu = 36, 12
    m.grid([[_wing_at(i / ns, 1 - j / nu) for j in range(nu + 1)] for i in range(ns + 1)], CLOTH, two_sided=True)
    along = span(0, 1, 18)
    taper = [0.15 - 0.09 * s for s in along]
    sweep(m, [_wing_at(s, 0.0) for s in along], taper, taper, WOOD, side=(1, 0, 0))
    under = [_wing_at(s, 0.42) for s in along]
    sweep(m, [(x, y, z - 0.02 - t / 2) for (x, y, z), t in zip(under, taper)], taper, taper, COPPER, side=(1, 0, 0))
    for k in range(7):  # battens, one at each scallop point
        pts = [_wing_at(k / 6, u) for u in span(0, 1, 10)]
        sweep(m, [(x, y, z + 0.015) for x, y, z in pts], [0.085 - 0.004 * i for i in range(11)], 0.06, WOOD if k else COPPER, side=(0, 1, 0))
    sweep(m, [(1.55, 0, 0), (-1.95, 0, 0)], 0.16, 0.16, COPPER)
    a, b = (0.0, 0.05, -0.02), _wing_at(0.5, 0.42)
    sweep(m, [a, (b[0], b[1], b[2] - 0.08)], 0.06, 0.06, WOOD, side=(1, 0, 0))  # brace
    return m


def flyer_tail():
    m = Mesh()
    ribs, sub_ = 6, 6
    reach = math.degrees(math.asin(1.44 / 2.34))

    def at(f, r):
        """f from -1 to 1 across the fan, r from hinge to hem."""
        a = math.radians(reach * f)
        rr = 0.12 + (2.22 - 0.13 * abs(math.sin(math.pi * ribs / 2 * (f + 1)))) * r
        return (-rr * math.cos(a), rr * math.sin(a), 0.16 * (1 - f * f) * r + 0.12 * r * r)

    n = ribs * sub_
    m.grid([[at(2 * i / n - 1, 1 - j / 6) for j in range(7)] for i in range(n + 1)], CLOTH, two_sided=True)
    for k in range(ribs + 1):
        f = 2 * k / ribs - 1
        sweep(m, [at(f, r) for r in span(0, 1, 6)], [0.085 - 0.007 * i for i in range(7)], 0.055, COPPER if k % 3 == 0 else WOOD, side=(0, 1, 0))
    sweep(m, [(0, -0.3, 0), (0, 0.3, 0)], 0.14, 0.14, COPPER, side=(1, 0, 0))
    m.box(-0.12, 0, -0.05, 0.24, 0.3, 0.1, COPPER, bottom=True)
    return m


# --- doors and the rest house ---------------------------------------------------------------------
def door_leaf():
    m = Mesh()
    m.box(0, 0.475, 0, 0.06, DOOR_LEAF, DOOR_HEIGHT, WOOD, bottom=True)
    for i in range(5):
        m.box(0, (i + 0.5) * 0.19, 0, 0.09, 0.182, DOOR_HEIGHT, WOOD, bottom=True, bevel=0.012)
    for s in (-1, 1):
        for z in (0.35, 1.45, 2.3):
            m.box(s * 0.05, 0.42, z, 0.018, 0.84, 0.11, COPPER, bottom=True)
            for y in (0.095, 0.38, 0.665):
                m.box(s * 0.06, y, z + 0.035, 0.016, 0.04, 0.04, COPPER, bottom=True)
        m.box(s * 0.052, 0.83, 1.02, 0.02, 0.12, 0.2, COPPER, bottom=True)
        m.box(s * 0.075, 0.83, 1.15, 0.05, 0.035, 0.035, COPPER, bottom=True)
        sweep(m, [(s * 0.085, 0.83 + 0.075 * math.sin(math.tau * i / 16), 1.095 + 0.075 * math.cos(math.tau * i / 16)) for i in range(16)],
              0.02, 0.02, COPPER, side=(1, 0, 0), closed=True)
    return m


HOUSE_D, HOUSE_W, WALL_T, CEILING, ROOF, PARAPET = 12.0, 14.0, 0.5, 4.2, 4.7, 5.5


def _plan(grow):
    """House outline offset outward by grow. Vertices on the front wall line share x = grow."""
    return rounded_rect(HOUSE_D + 2 * grow, HOUSE_W + 2 * grow, 1.2 + grow, steps=6, cx=-HOUSE_D / 2)


def _band(m, z, height, grow, mat, inner=0.0):
    a, b = _plan(grow), _plan(inner)
    for i in range(len(a)):
        j = (i + 1) % len(a)
        p, q, r, s = a[i], a[j], b[j], b[i]
        m.poly([(*p, z), (*q, z), (*q, z + height), (*p, z + height)], mat)
        m.poly([(*p, z + height), (*q, z + height), (*r, z + height), (*s, z + height)], mat)
        m.poly([(*s, z), (*r, z), (*q, z), (*p, z)], mat)
        if inner:  # a coping: close the side facing the roof
            m.poly([(*r, z), (*s, z), (*s, z + height), (*r, z + height)], mat)


def _wall(m, outline, z1, inward, mat):
    """Wall faces round an outline from the floor to z1, leaving the doorway out of the front one."""
    front, half = max(p[0] for p in outline), DOOR_WIDTH / 2
    for i, p in enumerate(outline):
        q = outline[(i + 1) % len(outline)]
        pieces = [(p, q, 0.0)]
        if p[0] > front - 1e-6 and q[0] > front - 1e-6 and abs(q[1] - p[1]) > DOOR_WIDTH:
            lo, hi = (front, -half), (front, half)
            pieces = [(p, lo, 0.0), (lo, hi, DOOR_HEIGHT), (hi, q, 0.0)]
        for a, b, z0 in pieces:
            quad = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
            m.poly(quad[::-1] if inward else quad, mat)


def _arch_path(half, spring, x, n=10):
    return [(x, half * math.cos(math.pi * i / n), spring + half * math.sin(math.pi * i / n)) for i in range(n + 1)]


def _slit(w=0.62, h=1.7):
    """Round-headed slit facing +X, with a lime reveal and a deep copper hood."""
    m = Mesh()
    half, spring = w / 2, h - w / 2
    m.poly([(0.03, -half, 0), (0.03, half, 0)] + _arch_path(half, spring, 0.03), GLASS)
    frame = _arch_path(half + 0.09, spring, 0.09)
    sweep(m, [(0.09, half + 0.09, 0)] + frame + [(0.09, -half - 0.09, 0)], 0.18, 0.18, LIME, side=(1, 0, 0))
    sweep(m, _arch_path(half + 0.24, spring - 0.05, 0.22), 0.44, 0.09, COPPER, side=(1, 0, 0))
    m.box(0.16, 0, -0.16, 0.36, w + 0.5, 0.16, LIME, bottom=True, bevel=0.03)
    return m


def _inner_slit(w=0.62, h=1.7):
    m = Mesh()
    half, spring = w / 2, h - w / 2
    m.poly([(0.02, -half, 0), (0.02, half, 0)] + _arch_path(half, spring, 0.02), GLASS)
    sweep(m, [(0.04, half + 0.05, 0)] + _arch_path(half + 0.05, spring, 0.04) + [(0.04, -half - 0.05, 0)], 0.08, 0.1, LIME, side=(1, 0, 0))
    m.box(0.08, 0, -0.08, 0.2, w + 0.3, 0.08, WOOD, bottom=True)
    return m


def _hanging_lamp(m, x, y, z):
    m.box(x, y, z + 0.4, 0.025, 0.025, CEILING - z - 0.4, COPPER)
    m.lathe([(0.03, z - 0.06), (0.1, z), (0.2, z + 0.08), (0.22, z + 0.12)], COPPER, x, y, 14)
    m.dome(x, y, z + 0.12, 0.19, 0.22, LAMP, segs=14, steps=5)
    m.lathe([(0.15, z + 0.3), (0.05, z + 0.38), (0.02, z + 0.44)], COPPER, x, y, 14)


def _furnish(m):
    """Seats line the walls; the middle of the room stays open from the door to the back bench."""
    for s in (-1, 1):
        m.box(-6.0, s * 6.15, 0, 8.4, 0.7, 0.42, LIME, bevel=0.04)
        m.box(-6.0, s * 6.13, 0.42, 8.0, 0.56, 0.07, CLOTH, bevel=0.025)
        m.box(-10.7, s * 5.75, 0, 0.7, 0.7, 0.5, STONE, bevel=0.05)
        _jar(m, -10.7, s * 5.75, 0.5, 0.8)
        for x in (-3.4, -8.4):
            _hanging_lamp(m, x, s * 3.4, 2.55)
    m.box(-11.15, 0, 0, 0.7, 7.0, 0.42, LIME, bevel=0.04)
    m.box(-11.13, 0, 0.42, 0.56, 6.6, 0.07, CLOTH, bevel=0.025)
    _hanging_lamp(m, -6.0, 0, 2.75)
    for x in (-2.2, -4.6, -7.2, -9.8):
        m.box(x, 0, CEILING - 0.24, 0.2, 13.0, 0.24, WOOD, bottom=True)
    # Low table on a rug, floor cushions at its ends.
    m.box(-5.6, -3.4, 0.0, 3.6, 1.9, 0.015, CLOTH)
    m.lathe([(0.3, 0.0), (0.2, 0.12), (0.2, 0.3), (0.6, 0.36), (0.72, 0.38), (0.72, 0.43), (0.001, 0.43)], WOOD, -5.6, -3.4, 24)
    _jar(m, -5.75, -3.3, 0.43, 0.24)
    for dx, dy in ((0.12, -0.28), (0.3, 0.15), (-0.2, -0.3)):
        m.lathe([(0.03, 0.43), (0.05, 0.5), (0.045, 0.5), (0.001, 0.45)], COPPER, -5.6 + dx, -3.4 + dy, 10)
    for x in (-6.85, -4.35):
        m.box(x, -3.4, 0.0, 0.62, 0.62, 0.17, CLOTH, bevel=0.05)
    # Water basin on a pedestal, with a spout jar behind it.
    m.lathe([(0.85, 0.0), (0.85, 0.1), (0.45, 0.16), (0.4, 0.42), (0.8, 0.66), (0.88, 0.74), (0.88, 0.8), (0.76, 0.8), (0.68, 0.68)], LIME, -5.6, 3.4, 28)
    m.lathe([(0.89, 0.71), (0.91, 0.735), (0.89, 0.76)], COPPER, -5.6, 3.4, 28)
    m.poly([(-5.6 + 0.73 * math.cos(math.tau * i / 28), 3.4 + 0.73 * math.sin(math.tau * i / 28), 0.74) for i in range(28)], "water")
    for x, y, s in ((-1.15, 5.7, 1.05), (-1.1, 4.95, 0.8), (-1.15, -5.7, 0.95), (-1.05, -5.05, 0.6)):
        _jar(m, x, y, 0.0, s)


def rest_house():
    m = Mesh()
    m.prism(_plan(0.12), -5.0, 0.0, DARK, top=PAVE, bottom=True)
    m.box(0.85, 0, -5.0, 1.6, 3.6, 4.97, DARK, top=PAVE, bottom=True)  # stoop, just under the floor line
    outer, inner, rim, half = _plan(0.0), _plan(-WALL_T), _plan(-0.35), DOOR_WIDTH / 2
    _wall(m, outer, PARAPET, False, STONE)
    _wall(m, inner, CEILING, True, LIME)
    m.poly([(*p, CEILING) for p in inner][::-1], LIME)
    m.poly([(*p, ROOF) for p in rim], LIME)
    for i in range(len(rim)):
        j = (i + 1) % len(rim)
        m.poly([(*rim[j], ROOF), (*rim[i], ROOF), (*rim[i], PARAPET), (*rim[j], PARAPET)], STONE)
    # Doorway lining.
    x0, x1 = -WALL_T, 0.0
    m.poly([(x0, -half, 0), (x1, -half, 0), (x1, -half, DOOR_HEIGHT), (x0, -half, DOOR_HEIGHT)][::-1], LIME)
    m.poly([(x0, half, 0), (x1, half, 0), (x1, half, DOOR_HEIGHT), (x0, half, DOOR_HEIGHT)], LIME)
    m.poly([(x0, -half, DOOR_HEIGHT), (x0, half, DOOR_HEIGHT), (x1, half, DOOR_HEIGHT), (x1, -half, DOOR_HEIGHT)], LIME)
    _band(m, 0.0 - 0.5, 0.45, 0.2, DARK)
    _band(m, 4.3, 0.26, 0.13, STONE)
    _band(m, PARAPET - 0.3, 0.42, 0.16, LIME, inner=-0.4)
    # Portal: lime piers, a half-round hood, copper trim and two lamps, all outside the clear opening.
    for s in (-1, 1):
        m.box(0.14, s * (half + 0.24), -0.03, 0.34, 0.44, 2.83, LIME, bevel=0.05)
        m.box(0.36, s * (half + 0.24), 2.02, 0.16, 0.06, 0.06, COPPER, bottom=True)
        m.dome(0.46, s * (half + 0.24), 1.86, 0.1, 0.2, LAMP, segs=12, steps=5)
        m.lathe([(0.02, 1.76), (0.11, 1.82), (0.12, 1.87)], COPPER, 0.46, s * (half + 0.24), 12)
    tym = [(y, 2.8 + 0.88 * z) for _, y, z in _arch_path(1.2, 0.0, 0.0, 16)]
    m.poly([(0.07, y * 1.08, 2.8 + (z - 2.8) * 1.06) for y, z in tym], COPPER)  # edge buried in the hood
    sweep(m, [(0.3, y * 1.12, 2.8 + (z - 2.8) * 1.1) for y, z in tym], 0.62, 0.16, LIME, side=(1, 0, 0))
    m.box(0.14, 0, DOOR_HEIGHT + 0.005, 0.34, 2.8, 0.12, LIME, bottom=True)
    slit, inside = _slit(), _inner_slit()
    for y in (-4.7, -2.9, 2.9, 4.7):
        m.add(slit, 0.0, y, 1.35, 0)
        m.add(inside, -WALL_T, y, 1.35, 180)
    for y in (-3.6, 0.0, 3.6):
        m.add(slit, -HOUSE_D, y, 1.55, 180)
        m.add(inside, -HOUSE_D + WALL_T, y, 1.55, 0)
    for x in (-3.0, -6.0, -9.0):
        for s in (-1, 1):
            m.add(slit, x, s * HOUSE_W / 2, 1.55, 90 * s)
            m.add(inside, x, s * (HOUSE_W / 2 - WALL_T), 1.55, -90 * s)
    _furnish(m)
    roof_dome(m, -7.6, 1.6, ROOF, 2.8)
    windcatcher(m, -3.4, -4.2, ROOF, 2.3, 6.0)
    return m


# --- clothing -------------------------------------------------------------------------------------
def _ellipse(cx, rx, ry, z, a0, a1, n, fold=0.0, folds=9):
    out = []
    for deg in span(a0, a1, n):
        a = math.radians(deg)
        k = 1 + fold * math.cos(folds * a)
        out.append((cx + rx * k * math.cos(a), ry * k * math.sin(a), z))
    return out


def outfit_hood():
    """Draped hood, open at the face, held by a brow band."""
    m = Mesh()
    # z, centre x, half depth, half width, half angle left open at the front
    rows = [(1.43, 0.0, 0.195, 0.21, 40), (1.47, 0.0, 0.175, 0.185, 46), (1.52, -0.01, 0.16, 0.155, 54), (1.57, -0.014, 0.162, 0.142, 60),
            (1.63, -0.016, 0.161, 0.135, 62), (1.69, -0.017, 0.157, 0.128, 60), (1.73, -0.018, 0.150, 0.121, 48), (1.752, -0.019, 0.145, 0.116, 26),
            (1.765, -0.02, 0.141, 0.112, 0), (1.795, -0.026, 0.127, 0.099, 0), (1.822, -0.036, 0.106, 0.08, 0), (1.845, -0.05, 0.077, 0.055, 0),
            (1.86, -0.064, 0.042, 0.028, 0), (1.866, -0.072, 0.001, 0.001, 0)]
    m.grid([_ellipse(cx, rx, ry, z, a, 360 - a, 40, 0.035 * max(0.0, (1.56 - z) / 0.13)) for z, cx, rx, ry, a in rows], CLOTH, two_sided=True)
    band = [_ellipse(-0.019, 0.145 + g, 0.116 + g, z, 0, 360, 40)[:-1] for z, g in ((1.745, 0.0), (1.749, 0.006), (1.770, 0.0), (1.775, -0.010))]
    m.grid(band, COPPER, close=True)
    m.box(0.127, 0, 1.742, 0.02, 0.036, 0.036, COPPER, bottom=True, bevel=0.006)
    return m


def outfit_mantle():
    """Short shoulder cape: long at chest and back, cut high over the arms."""
    m = Mesh()

    def at(v, deg, grow=0.0):
        a = math.radians(deg)
        low = 1.15 + 0.24 * abs(math.sin(a)) ** 1.5
        f = math.sin(math.pi / 2 * min(1.0, v * 1.8))
        k = 1 + 0.025 * v * v * math.cos(11 * a)
        rx, ry = (0.108 + 0.077 * f) * k + grow, (0.10 + 0.20 * f) * k + grow
        return (rx * math.cos(a), ry * math.sin(a), 1.515 - (1.515 - low) * v * v)

    ring = [i * 7.5 for i in range(48)]
    m.grid([[at(v, a) for a in ring] for v in [1.0, 0.95] + span(11 / 12, 0, 11)], CLOTH, close=True, two_sided=True)
    m.grid([[at(v, a, 0.004) for a in ring] for v in (1.0, 0.95)], COPPER, close=True, two_sided=True)
    x, _, z = at(0.42, 0)
    m.box(x + 0.002, 0, z - 0.03, 0.022, 0.07, 0.06, COPPER, bottom=True, bevel=0.008)
    return m


def outfit_belt():
    m = Mesh()
    rows = [(1.0, 0.132, 0.172), (1.02, 0.139, 0.179), (1.05, 0.136, 0.176), (1.08, 0.139, 0.179), (1.10, 0.131, 0.171)]
    m.grid([_ellipse(0.0, rx, ry, z, 0, 360, 36)[:-1] for z, rx, ry in rows], CLOTH, close=True, two_sided=True)
    for s in (-1, 1):
        drop = 0.36 if s > 0 else 0.28
        strip = [[(s * (0.141 + 0.035 * t + 0.006 * math.sin(3 * math.pi * j / 6)), s * (j / 6 - 0.5) * (0.13 + 0.04 * t), 1.04 - drop * t) for j in range(7)] for t in span(1, 0, 8)]
        m.grid(strip, CLOTH, two_sided=True)
        m.grid([[(x + s * 0.004, y, z) for x, y, z in row] for row in strip[:2]], COPPER, two_sided=True)
    m.box(0.145, 0, 1.012, 0.022, 0.1, 0.076, COPPER, bottom=True, bevel=0.008)
    return m


def outfit_satchel():
    """Bag on the right hip (+Y), strap over the left shoulder."""
    m = Mesh()
    m.box(-0.11, 0.245, 0.78, 0.24, 0.09, 0.2, WOOD, bevel=0.018, bottom=True)
    m.box(-0.11, 0.247, 0.875, 0.252, 0.102, 0.115, CLOTH, bevel=0.02, bottom=True)
    m.box(-0.11, 0.302, 0.862, 0.036, 0.014, 0.05, COPPER, bottom=True)
    path = [(0.04, 0.225, 0.97), (0.115, 0.175, 1.07), (0.155, 0.09, 1.20), (0.155, 0.01, 1.33), (0.125, -0.07, 1.44), (0.06, -0.115, 1.50),
            (-0.03, -0.12, 1.50), (-0.105, -0.08, 1.445), (-0.155, 0.0, 1.34), (-0.155, 0.085, 1.20), (-0.145, 0.165, 1.07), (-0.13, 0.225, 0.97)]
    rows = []
    for i, p in enumerate(path):
        t = unit(sub(path[min(i + 1, len(path) - 1)], path[max(i - 1, 0)]))
        out = unit((p[0], p[1] * 0.6, 0.9 if p[2] > 1.43 else 0.0))
        w = unit(cross(out, t))
        rows.append([tuple(p[k] + w[k] * e * 0.022 for k in range(3)) for e in (-1, 0, 1)])
    m.grid(rows, WOOD, two_sided=True)
    return m


def build():
    wing = flyer_wing()
    return {"Flyer_Body": flyer_body(), "Flyer_Wing_R": wing, "Flyer_Wing_L": mirror_y(wing), "Flyer_Tail": flyer_tail(),
            "Door_Leaf": door_leaf(), "Rest_House": rest_house(), "Outfit_Hood": outfit_hood(), "Outfit_Mantle": outfit_mantle(),
            "Outfit_Belt": outfit_belt(), "Outfit_Satchel": outfit_satchel()}
