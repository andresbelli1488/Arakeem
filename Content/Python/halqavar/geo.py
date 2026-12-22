"""Small pure-Python mesh builder. Units are metres, Z up, faces wound counter-clockwise seen from outside.

No Unreal import, so meshes can be generated and checked with a normal Python interpreter.
"""
import math

TAU = math.tau


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(a):
    n = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-12 else (0.0, 0.0, 1.0)


def newell(points):
    nx = ny = nz = 0.0
    for i, p in enumerate(points):
        q = points[(i + 1) % len(points)]
        nx += (p[1] - q[1]) * (p[2] + q[2])
        ny += (p[2] - q[2]) * (p[0] + q[0])
        nz += (p[0] - q[0]) * (p[1] + q[1])
    return unit((nx, ny, nz))


class Mesh:
    """Triangle soup grouped by material name."""

    def __init__(self):
        self.parts = {}  # material -> (verts, normals, colors, tris)

    def part(self, mat):
        return self.parts.setdefault(mat, ([], [], [], []))

    # --- faces -------------------------------------------------------------------------------
    def poly(self, points, mat, color=(1, 1, 1)):
        """Convex planar polygon with a flat normal."""
        v, n, c, t = self.part(mat)
        base, normal = len(v), newell(points)
        v.extend(points)
        n.extend([normal] * len(points))
        c.extend([color] * len(points))
        t.extend((base, base + i, base + i + 1) for i in range(1, len(points) - 1))

    def grid(self, rows, mat, close=False, two_sided=False, colors=None):
        """Smooth surface through rows of points. Outward is (next column) x (next row)."""
        m, k = len(rows), len(rows[0])
        cols = k if close else k - 1
        acc = [[[0.0, 0.0, 0.0] for _ in range(k)] for _ in range(m)]
        quads = []
        for i in range(m - 1):
            for j in range(cols):
                jj = (j + 1) % k
                a, b, c, d = rows[i][j], rows[i][jj], rows[i + 1][jj], rows[i + 1][j]
                fn = cross(sub(c, a), sub(d, b))
                quads.append((i, j, jj))
                for r, s in ((i, j), (i, jj), (i + 1, jj), (i + 1, j)):
                    for ax in range(3):
                        acc[r][s][ax] += fn[ax]
        for sign in (1, -1) if two_sided else (1,):
            v, n, c, t = self.part(mat)
            base = len(v)
            for i in range(m):
                for j in range(k):
                    nn = unit(acc[i][j])
                    v.append(rows[i][j])
                    n.append((nn[0] * sign, nn[1] * sign, nn[2] * sign))
                    c.append(colors[i][j] if colors else (1, 1, 1))
            for i, j, jj in quads:
                a, b, cc, d = base + i * k + j, base + i * k + jj, base + (i + 1) * k + jj, base + (i + 1) * k + j
                t.extend(((a, b, cc), (a, cc, d)) if sign > 0 else ((a, cc, b), (a, d, cc)))

    def add(self, other, x=0.0, y=0.0, z=0.0, yaw=0.0, scale=1.0):
        """Append a transformed copy of another mesh. yaw is in degrees."""
        ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for mat, (ov, on, oc, ot) in other.parts.items():
            v, n, c, t = self.part(mat)
            base = len(v)
            for px, py, pz in ov:
                px, py, pz = px * scale, py * scale, pz * scale
                v.append((x + px * ca - py * sa, y + px * sa + py * ca, z + pz))
            n.extend((a * ca - b * sa, a * sa + b * ca, d) for a, b, d in on)
            c.extend(oc)
            t.extend((a + base, b + base, d + base) for a, b, d in ot)
        return self

    # --- solids ------------------------------------------------------------------------------
    def prism(self, outline, z0, z1, mat, top=None, top_scale=1.0, bottom=False, pivot=(0, 0), z_at=None):
        """Extrude a convex CCW outline. z_at(x, y) optionally shifts heights, for sloped tops and bases."""
        px, py = pivot
        hi = [(px + (x - px) * top_scale, py + (y - py) * top_scale) for x, y in outline]
        lift = z_at or (lambda x, y: 0.0)
        lo3 = [(x, y, z0 + lift(x, y)) for x, y in outline]
        hi3 = [(x, y, z1 + lift(x, y)) for x, y in hi]
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            self.poly([lo3[i], lo3[j], hi3[j], hi3[i]], mat)
        self.poly(hi3, top or mat)
        if bottom:
            self.poly(lo3[::-1], mat)

    def box(self, cx, cy, z0, sx, sy, sz, mat, yaw=0.0, top=None, taper=1.0, bevel=0.0, bottom=False):
        """Box standing on z0, optionally tapered and with chamfered top and vertical edges."""
        ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

        def ring(hx, hy, z, b):
            pts = [(hx, -hy + b), (hx, hy - b), (hx - b, hy), (-hx + b, hy), (-hx, hy - b), (-hx, -hy + b), (-hx + b, -hy), (hx - b, -hy)]
            if b <= 0:
                pts = [(hx, -hy), (hx, hy), (-hx, hy), (-hx, -hy)]
            return [(cx + x * ca - y * sa, cy + x * sa + y * ca, z) for x, y in pts]

        b = min(bevel, sx * 0.3, sy * 0.3, sz * 0.4)
        rings = [ring(sx / 2, sy / 2, z0, b), ring(sx / 2 * taper, sy / 2 * taper, z0 + sz - b, b)]
        if b > 0:
            rings.append(ring(sx / 2 * taper - b, sy / 2 * taper - b, z0 + sz, b * 0.6))
        for lo, hi in zip(rings, rings[1:]):
            for i in range(len(lo)):
                j = (i + 1) % len(lo)
                self.poly([lo[i], lo[j], hi[j], hi[i]], mat)
        self.poly(rings[-1], top or mat)
        if bottom:
            self.poly(rings[0][::-1], mat)

    def tube(self, rings, mat, cap=None):
        """Smooth closed loft through rings of equal length, each CCW seen from above."""
        self.grid(rings, mat, close=True)
        if cap:
            self.poly(rings[-1], cap)

    def beam(self, p, q, radius, mat, segs=8):
        """Round bar from p to q."""
        axis = unit(sub(q, p))
        u = unit(cross((0.0, 0.0, 1.0) if abs(axis[2]) < 0.9 else (1.0, 0.0, 0.0), axis))
        v = cross(axis, u)
        rings = []
        for end in (p, q):
            rings.append([tuple(end[i] + radius * (math.cos(TAU * s / segs) * u[i] + math.sin(TAU * s / segs) * v[i]) for i in range(3)) for s in range(segs)])
        self.grid(rings, mat, close=True)
        self.poly(rings[1], mat)
        self.poly(rings[0][::-1], mat)

    def lathe(self, profile, mat, cx=0.0, cy=0.0, segs=24, sy=1.0):
        """Revolve (radius, z) pairs listed from bottom to top."""
        self.grid([[(cx + r * math.cos(TAU * s / segs), cy + sy * r * math.sin(TAU * s / segs), z) for s in range(segs)]
                   for r, z in profile], mat, close=True)

    def dome(self, cx, cy, z, radius, height, mat, segs=24, steps=9, point=0.25, sy=1.0):
        """Slightly pointed dome."""
        profile = []
        for i in range(steps + 1):
            a = math.pi / 2 * i / steps
            profile.append((max(radius * math.cos(a), 0.001), z + height * ((1 - point) * math.sin(a) + point * i / steps)))
        self.lathe(profile, mat, cx, cy, segs, sy)

    def arch_wall(self, x0, x1, z0, z1, y0, y1, opening, spring, mat, point=0.35, steps=9, base=0.0):
        """Wall in the XZ plane, thickness y0..y1, with a pointed-arch opening centred between x0 and x1.

        The opening starts at z0 + base; base > 0 leaves a sill.
        """
        cx, half = (x0 + x1) / 2, opening / 2
        rise = half * (1 + point)
        curve = []
        for i in range(-steps, steps + 1):
            u = i / steps
            curve.append((cx + u * half, spring + rise * (1 - abs(u) ** (1.7 + point)) ** (1 / 1.7)))
        zb = z0 + base

        def both(pts):
            """Polygon in XZ (CCW seen from -Y) on both faces."""
            self.poly([(x, y0, z) for x, z in pts], mat)
            self.poly([(x, y1, z) for x, z in reversed(pts)], mat)

        both([(x0, z0), (cx - half, z0), (cx - half, z1), (x0, z1)])
        both([(cx + half, z0), (x1, z0), (x1, z1), (cx + half, z1)])
        for a, b in zip(curve, curve[1:]):
            both([a, b, (b[0], z1), (a[0], z1)])
            self.poly([(a[0], y0, a[1]), (a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1])], mat)
        self.poly([(cx - half, y0, zb), (cx - half, y1, zb), (cx - half, y1, spring), (cx - half, y0, spring)], mat)
        self.poly([(cx + half, y1, zb), (cx + half, y0, zb), (cx + half, y0, spring), (cx + half, y1, spring)], mat)
        if base > 0:
            both([(cx - half, z0), (cx + half, z0), (cx + half, zb), (cx - half, zb)])
            self.poly([(cx - half, y0, zb), (cx + half, y0, zb), (cx + half, y1, zb), (cx - half, y1, zb)], mat)
        self.poly([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], mat)
        self.poly([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], mat)
        self.poly([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], mat)

    # --- queries -----------------------------------------------------------------------------
    def bounds(self):
        pts = [p for v, _, _, _ in self.parts.values() for p in v]
        return tuple(min(p[i] for p in pts) for i in range(3)), tuple(max(p[i] for p in pts) for i in range(3))

    def triangle_count(self):
        return sum(len(t) for _, _, _, t in self.parts.values())


def rounded_rect(w, d, r, steps=5, cx=0.0, cy=0.0):
    """CCW outline of a w (x) by d (y) rectangle with rounded corners."""
    r = min(r, w / 2 - 0.01, d / 2 - 0.01)
    pts = []
    for sx, sy, start in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(steps + 1):
            a = math.radians(start + 90 * i / steps)
            pts.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (d / 2 - r) + r * math.sin(a)))
    return pts


def polar(r, deg, z=0.0):
    a = math.radians(deg)
    return (r * math.cos(a), r * math.sin(a), z)
