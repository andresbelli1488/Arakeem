"""Checks on the city plan and mesh kit. Needs only a standard Python: python -m unittest discover -s tests"""
import collections
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Content", "Python"))

from halqavar import geo, kit_civic, kit_houses, kit_props, places, plan, terrain  # noqa: E402

KIT = {**kit_houses.build(), **kit_civic.build(), **kit_props.build()}
CITY = plan.build()


def footprint(p):
    w, d = plan.HOUSES[p.mesh]
    ca, sa = math.cos(math.radians(p.yaw)), math.sin(math.radians(p.yaw))
    return [(p.x + x * ca - y * sa, p.y + x * sa + y * ca) for x, y in ((0, -w / 2), (0, w / 2), (-d, w / 2), (-d, -w / 2))]


def overlap(a, b, slack=0.05):
    """Separating-axis test for convex quads."""
    for poly in (a, b):
        for i in range(4):
            ex, ey = poly[(i + 1) % 4][0] - poly[i][0], poly[(i + 1) % 4][1] - poly[i][1]
            n = math.hypot(ex, ey)
            pa, pb = [(x * ey - y * ex) / n for x, y in a], [(x * ey - y * ex) / n for x, y in b]
            if max(pa) <= min(pb) + slack or max(pb) <= min(pa) + slack:
                return False
    return True


def volume(mesh):
    total = 0.0
    for v, _, _, t in mesh.parts.values():
        for a, b, c in t:
            total += geo.cross(v[a], v[b])[0] * v[c][0] + geo.cross(v[a], v[b])[1] * v[c][1] + geo.cross(v[a], v[b])[2] * v[c][2]
    return total / 6


class Geometry(unittest.TestCase):
    def test_solids_face_outward(self):
        cases = {}
        m = geo.Mesh(); m.box(1, 2, 3, 2, 3, 4, "a", yaw=30, bottom=True); cases["box"] = (m, 24.0)
        m = geo.Mesh(); m.prism(geo.rounded_rect(4, 4, 0.01), 0, 2, "a", bottom=True); cases["prism"] = (m, 32.0)
        m = geo.Mesh(); m.lathe([(0.001, -1), (1, -1), (1, 1), (0.001, 1)], "a", segs=64); cases["lathe"] = (m, 2 * math.pi)
        m = geo.Mesh(); m.beam((0, 0, 0), (3, 2, 1), 0.5, "a", segs=64); cases["beam"] = (m, math.pi * 0.25 * math.sqrt(14))
        for name, (mesh, expected) in cases.items():
            self.assertAlmostEqual(volume(mesh), expected, delta=expected * 0.02, msg=name)

    def test_arch_wall_is_closed_except_its_base(self):
        m = geo.Mesh()
        m.arch_wall(-3, 3, 0, 6, -0.5, 0.5, 3, 2.5, "a")
        m.poly([(-3, 0.5, 0), (-1.5, 0.5, 0), (-1.5, -0.5, 0), (-3, -0.5, 0)], "a")
        m.poly([(1.5, 0.5, 0), (3, 0.5, 0), (3, -0.5, 0), (1.5, -0.5, 0)], "a")
        self.assertGreater(volume(m), 6 * 6 - 3 * 5)
        self.assertLess(volume(m), 6 * 6 - 3 * 2.5)

    def test_kit_is_finite_and_normals_are_unit(self):
        for name, mesh in KIT.items():
            self.assertGreater(mesh.triangle_count(), 10, name)
            for mat, (v, n, c, t) in mesh.parts.items():
                self.assertTrue(len(v) == len(n) == len(c), f"{name}/{mat}")
                self.assertLess(max(max(x) for x in t), len(v), f"{name}/{mat}")
                for p in v:
                    self.assertTrue(all(math.isfinite(q) for q in p), f"{name}/{mat}")
                for q in n:
                    self.assertAlmostEqual(geo.math.hypot(*q), 1.0, places=5, msg=f"{name}/{mat}")

    def test_houses_match_their_planned_footprint(self):
        for name, (w, d) in plan.HOUSES.items():
            lo, hi = KIT[name].bounds()
            self.assertLess(max(hi[1], -lo[1]), w / 2 + 1.7, name)
            self.assertLess(-lo[0], d + 1.7, name)
            self.assertLess(hi[0], 2.6, name)


class Plan(unittest.TestCase):
    def setUp(self):
        self.houses = [p for p in CITY if p.mesh in plan.HOUSES]

    def test_every_placement_has_a_mesh(self):
        self.assertEqual({p.mesh for p in CITY} - set(KIT), set())
        self.assertEqual(set(KIT) - {p.mesh for p in CITY}, set())

    def test_same_seed_same_city(self):
        key = lambda ps: [(p.mesh, p.x, p.y, p.z, p.yaw, p.scale) for p in ps]
        self.assertEqual(key(plan.build()), key(CITY))
        self.assertNotEqual(key(plan.build(1)), key(CITY))

    def test_houses_do_not_overlap(self):
        cells = collections.defaultdict(list)
        prints = [footprint(p) for p in self.houses]
        for i, f in enumerate(prints):
            cells[int(f[0][0] // 40), int(f[0][1] // 40)].append(i)
        clashes = set()
        for (cx, cy), items in cells.items():
            near = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for j in cells.get((cx + dx, cy + dy), ())]
            clashes |= {(i, j) for i in items for j in near if i < j and overlap(prints[i], prints[j])}
        self.assertEqual(clashes, set())

    def test_streets_and_lanes_stay_clear(self):
        for p in self.houses:
            for x, y in footprint(p):
                r, deg = math.hypot(x, y), math.degrees(math.atan2(y, x)) % 360
                self.assertFalse(plan.in_street(r, deg, -0.5), (p.mesh, r, deg))
                self.assertGreater(min(abs(r - lane) for lane in plan.LANES), plan.LANE_HALF - 1.0)

    def test_ground_is_walkable_where_people_walk(self):
        for s in plan.STREET_ANGLES:
            for r in range(95, 640):
                a = plan.ground(*geo.polar(r, s)[:2])
                b = plan.ground(*geo.polar(r + 1, s)[:2])
                self.assertLess(abs(b - a), math.tan(math.radians(20)), (s, r))
        for x in range(640, 990):
            self.assertLess(abs(plan.ground(x + 1, 0) - plan.ground(x, 0)), math.tan(math.radians(20)), x)

    def test_well_stairs_reach_each_terrace(self):
        for tier in range(plan.WELL_TIERS):
            _, risers, _ = kit_civic.tier_stairs(tier)
            self.assertLess(plan.TIER_DROP / (risers + 1), 0.45)

    def test_route_steps_are_short_and_reach_the_floor(self):
        pts = places.route()
        self.assertAlmostEqual(pts[-1][2], -plan.WELL_TIERS * plan.TIER_DROP)
        for a, b in zip(pts, pts[1:]):
            run = math.hypot(b[0] - a[0], b[1] - a[1])
            self.assertLess(abs(b[2] - a[2]), max(0.05, run), (a, b))

    def test_viewpoints_do_not_start_inside_houses(self):
        prints = [footprint(p) for p in self.houses]
        for place in places.places():
            x, y, _ = place.eye
            spot = [(x - 0.4, y - 0.4), (x + 0.4, y - 0.4), (x + 0.4, y + 0.4), (x - 0.4, y + 0.4)]
            if not place.aerial:
                self.assertFalse(any(overlap(spot, f, 0.0) for f in prints if math.dist(f[0], (x, y)) < 60), place.title)

    def test_ground_sectors_share_their_edges(self):
        sectors = list(terrain.build(sectors=8).values())
        rings = len(terrain.ring_radii())
        for a, b in zip(sectors, sectors[1:] + sectors[:1]):
            last, first = a.parts["ground"][0][-rings:], b.parts["ground"][0][:rings]
            self.assertLess(max(math.dist(p, q) for p, q in zip(last, first)), 1e-6)
            self.assertGreater(min(n[2] for n in a.parts["ground"][1]), 0.0)


if __name__ == "__main__":
    unittest.main()
