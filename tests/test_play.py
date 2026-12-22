"""Checks on the playable props: flyer, door leaf, rest house, clothes. Run: python -m unittest discover -s tests"""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Content", "Python"))

from halqavar import geo, kit_play  # noqa: E402

KIT = kit_play.build()
MATERIALS = set("stone plinth lime verdigris wood window cloth shadow pave lamp leaf soil water net".split())
NAMES = {"Flyer_Body", "Flyer_Wing_R", "Flyer_Wing_L", "Flyer_Tail", "Door_Leaf", "Rest_House",
         "Outfit_Hood", "Outfit_Mantle", "Outfit_Belt", "Outfit_Satchel"}


def triangles(mesh, mats=None):
    for mat, (v, _, _, t) in mesh.parts.items():
        if mats is None or mat in mats:
            for a, b, c in t:
                yield mat, (v[a], v[b], v[c])


def volume(mesh, mats=None):
    return sum(sum(p * q for p, q in zip(geo.cross(a, b), c)) for _, (a, b, c) in triangles(mesh, mats)) / 6


def touches(tri, lo, hi):
    """Does a triangle enter an axis-aligned box? Clips it against all six planes."""
    poly = list(tri)
    for ax in range(3):
        for bound, sign in ((lo[ax], 1), (hi[ax], -1)):
            out = []
            for p, q in zip(poly, poly[1:] + poly[:1]):
                dp, dq = sign * (p[ax] - bound), sign * (q[ax] - bound)
                if dp > 0:
                    out.append(p)
                if (dp > 0) != (dq > 0):
                    k = dp / (dp - dq)
                    out.append(tuple(a + k * (b - a) for a, b in zip(p, q)))
            poly = out
            if not poly:
                return False
    return True


def hits(mesh, lo, hi):
    return [(mat, tri) for mat, tri in triangles(mesh) if touches(tri, lo, hi)]


def ray(mesh, start, direction):
    """Nearest hit as (distance, True when the front of the face was struck)."""
    best = None
    for _, (a, b, c) in triangles(mesh):
        e1, e2 = geo.sub(b, a), geo.sub(c, a)
        n = geo.cross(e1, e2)
        det = -sum(p * q for p, q in zip(n, direction))
        if abs(det) < 1e-12:
            continue
        ao = geo.sub(start, a)
        dao = geo.cross(ao, direction)
        u, v = sum(p * q for p, q in zip(e2, dao)) / det, -sum(p * q for p, q in zip(e1, dao)) / det
        t = sum(p * q for p, q in zip(ao, n)) / det
        if u >= -1e-9 and v >= -1e-9 and u + v <= 1 + 1e-9 and t > 1e-6 and (best is None or t < best[0]):
            best = (t, det > 0)
    return best


class Kit(unittest.TestCase):
    def test_exact_mesh_set_and_materials(self):
        self.assertEqual(set(KIT), NAMES)
        for name, mesh in KIT.items():
            self.assertLessEqual(set(mesh.parts), MATERIALS, name)

    def test_finite_with_unit_normals_and_valid_indices(self):
        for name, mesh in KIT.items():
            for mat, (v, n, c, t) in mesh.parts.items():
                self.assertTrue(len(v) == len(n) == len(c), f"{name}/{mat}")
                self.assertGreaterEqual(min(map(min, t)), 0)
                self.assertLess(max(map(max, t)), len(v), f"{name}/{mat}")
                self.assertTrue(all(math.isfinite(q) for p in v for q in p), f"{name}/{mat}")
                for q in n:
                    self.assertAlmostEqual(math.hypot(*q), 1.0, places=5, msg=f"{name}/{mat}")

    def test_winding_agrees_with_normals(self):
        for name, mesh in KIT.items():
            for mat, (v, n, _, t) in mesh.parts.items():
                for a, b, c in t:
                    f = geo.cross(geo.sub(v[b], v[a]), geo.sub(v[c], v[a]))
                    if math.hypot(*f) < 1e-7:
                        continue
                    mean = [n[a][k] + n[b][k] + n[c][k] for k in range(3)]
                    self.assertGreater(sum(p * q for p, q in zip(f, mean)), 0, f"{name}/{mat} {v[a]}")


class Flyer(unittest.TestCase):
    def test_sizes(self):
        lo, hi = KIT["Flyer_Body"].bounds()
        self.assertAlmostEqual(hi[0] - lo[0], 9.0, delta=0.3)
        self.assertAlmostEqual(hi[1] - lo[1], 2.6, delta=0.1)
        self.assertAlmostEqual(hi[2], 2.8, delta=0.1)
        self.assertAlmostEqual(lo[2], 0.0, delta=0.005)
        self.assertAlmostEqual(hi[1], -lo[1], places=6)
        lo, hi = KIT["Flyer_Wing_R"].bounds()
        self.assertAlmostEqual(hi[1], 7.0, delta=0.1)
        self.assertGreater(lo[1], -0.15)
        self.assertAlmostEqual(hi[0] - lo[0], 3.4, delta=0.2)
        lo, hi = KIT["Flyer_Tail"].bounds()
        self.assertAlmostEqual(-lo[0], 2.4, delta=0.1)
        self.assertLess(hi[0], 0.15)
        self.assertAlmostEqual(hi[1] - lo[1], 3.0, delta=0.15)

    def test_left_wing_is_a_true_mirror(self):
        right, left = KIT["Flyer_Wing_R"], KIT["Flyer_Wing_L"]
        self.assertEqual(set(right.parts), set(left.parts))
        for mat, (v, n, _, t) in right.parts.items():
            lv, ln, _, lt = left.parts[mat]
            self.assertEqual([(x, -y, z) for x, y, z in v], lv)
            self.assertEqual([(x, -y, z) for x, y, z in n], ln)
            self.assertEqual([(a, c, b) for a, b, c in t], lt)

    def test_spars_are_wound_outward(self):
        for mat in ("wood", "verdigris"):
            r, l = volume(KIT["Flyer_Wing_R"], {mat}), volume(KIT["Flyer_Wing_L"], {mat})
            self.assertGreater(r, 0.01, mat)
            self.assertAlmostEqual(r, l, places=6)

    def test_membranes_have_both_sides(self):
        for name in ("Flyer_Wing_R", "Flyer_Wing_L", "Flyer_Tail"):
            normals = [n[2] for n in KIT[name].parts["cloth"][1]]
            self.assertEqual(sum(z > 0 for z in normals), sum(z < 0 for z in normals), name)

    def test_roots_sit_on_the_housings(self):
        body = KIT["Flyer_Body"]
        for x, y, z in (kit_play.FLYER_WING_ROOT, kit_play.FLYER_TAIL_ROOT):
            for s in (-1, 1):
                near = min(math.dist(p, (x, s * y, z)) for p in body.parts["verdigris"][0])
                self.assertLess(near, 0.35)

    def test_pilot_has_room_and_can_be_reached(self):
        x, y, z = kit_play.FLYER_SEAT
        self.assertEqual(hits(KIT["Flyer_Body"], (x - 0.12, y - 0.2, z - 0.05), (x + 0.15, y + 0.2, z + 0.95)), [])
        for s in (-1, 1):  # boarding gap above the hull rim
            lo, hi = sorted((s * 0.3, s * 1.3))
            self.assertEqual(hits(KIT["Flyer_Body"], (x - 0.4, lo, 2.0), (x + 0.4, hi, 2.3)), [])


class House(unittest.TestCase):
    house = KIT["Rest_House"]
    half, top = kit_play.DOOR_WIDTH / 2, kit_play.DOOR_HEIGHT

    def test_doorway_corridor_is_clear(self):
        self.assertEqual((kit_play.DOOR_WIDTH, kit_play.DOOR_HEIGHT), (1.9, 2.7))
        e = 0.002
        self.assertEqual(hits(self.house, (-2.5, -self.half + e, e), (2.0, self.half - e, self.top - e)), [])

    def test_doorway_is_no_larger_than_specified(self):
        for x in (-0.45, -0.25, -0.05):
            for d, dist in (((0, 1, 0), self.half), ((0, -1, 0), self.half), ((0, 0, 1), self.top - 1), ((0, 0, -1), 1.0)):
                t, front = ray(self.house, (x, 0.0, 1.0), d)
                self.assertAlmostEqual(t, dist, places=6)
                self.assertTrue(front, (x, d))

    def test_room_is_closed_and_faces_inward(self):
        for x in (-2.0, -5.5, -9.1):
            for y in (-1.3, 0.4, 1.3):
                t, front = ray(self.house, (x, y, 1.6), (0, 0, -1))
                self.assertAlmostEqual(t, 1.6, places=6)
                self.assertTrue(front)
                t, front = ray(self.house, (x, y, 1.6), (0, 0, 1))
                self.assertAlmostEqual(t, 2.6, places=6)
                self.assertTrue(front)
        for k in range(72):  # above the furniture, below the lamps; skip the open doorway
            a = math.radians(5 * k + 1.3)
            hit = ray(self.house, (-6.0, 0.0, 2.2), (math.cos(a), math.sin(a), 0.0))
            if abs(6.0 * math.tan(a)) > 1.1 or math.cos(a) < 0:
                self.assertIsNotNone(hit, k)
                self.assertTrue(hit[1], k)

    def test_walls_are_solid_from_outside(self):
        for y in (-5.7, -3.8, -1.7, 1.7, 3.8, 5.7):
            t, front = ray(self.house, (5.0, y, 3.9), (-1, 0, 0))
            self.assertTrue(front, y)
            self.assertLess(t, 5.01, y)

    def test_walkways_are_at_least_1m4_wide(self):
        # Aisle from the door, then a cross aisle and a way behind table and basin on each side.
        for x0, y0, x1, y1 in ((-10.6, -0.7, 0, 0.7), (-3.45, -5.0, -2.05, 5.0), (-9.6, -5.7, -8.2, 5.7)):
            self.assertEqual(hits(self.house, (x0, y0, 0.02), (x1, y1, 2.1)), [])

    def test_size(self):
        lo, hi = self.house.bounds()
        self.assertAlmostEqual(lo[2], -5.0)
        self.assertLess(hi[0], 2.0)
        self.assertGreater(lo[0], -12.6)
        self.assertLess(max(hi[1], -lo[1]), 7.6)
        self.assertEqual(kit_play.CEILING, 4.2)

    def test_door_leaves_fit_the_opening(self):
        lo, hi = KIT["Door_Leaf"].bounds()
        self.assertGreaterEqual(lo[1], -1e-9)
        self.assertLessEqual(hi[1], 0.95 + 1e-9)
        self.assertAlmostEqual(hi[1], 0.95, places=2)
        self.assertAlmostEqual(lo[2], 0.0)
        self.assertAlmostEqual(hi[2], 2.7, places=6)
        self.assertAlmostEqual(2 * hi[1], kit_play.DOOR_WIDTH, places=6)
        self.assertLess(max(hi[0], -lo[0]), 0.12)  # ring handles and straps stand proud of the 0.09 m leaf
        wood = [p[0] for p in KIT["Door_Leaf"].parts["wood"][0]]
        self.assertAlmostEqual(max(wood), 0.045)
        self.assertAlmostEqual(min(wood), -0.045)
        for s in (-1, 1):
            self.assertTrue(any(s * p[0] > 0.08 for p in KIT["Door_Leaf"].parts["verdigris"][0]))


class Outfit(unittest.TestCase):
    def test_hood_clears_the_head_and_leaves_the_face_open(self):
        hood = KIT["Outfit_Hood"]
        for v, *_ in hood.parts.values():
            for x, y, z in v:
                self.assertGreater((x / 0.105) ** 2 + (y / 0.08) ** 2 + ((z - 1.67) / 0.14) ** 2, 1.1)
        self.assertEqual(hits(hood, (0.02, -0.075, 1.56), (0.4, 0.075, 1.71)), [])
        lo, hi = hood.bounds()
        self.assertGreater(hi[2], 1.82)
        self.assertLess(hi[2], 1.92)
        self.assertGreater(lo[2], 1.35)

    def test_mantle_is_short_and_frees_the_arms(self):
        lo, hi = KIT["Outfit_Mantle"].bounds()
        self.assertGreaterEqual(lo[2], 1.12)
        self.assertLess(hi[2], 1.56)
        sides = [z for v, *_ in KIT["Outfit_Mantle"].parts.values() for _, y, z in v if abs(y) > 0.21]
        self.assertGreater(min(sides), 1.25)

    def test_belt_and_satchel_placement(self):
        v = KIT["Outfit_Belt"].parts["cloth"][0]
        for x, y, z in v:
            self.assertGreater((x / 0.12) ** 2 + (y / 0.16) ** 2 if z >= 1.0 else 9, 1.05)
        self.assertLess(min(z for x, _, z in v if x > 0), 0.8)
        self.assertLess(min(z for x, _, z in v if x < 0), 0.8)
        self.assertGreater(KIT["Outfit_Belt"].bounds()[0][2], 0.6)
        lo, hi = KIT["Outfit_Satchel"].bounds()
        self.assertGreater(hi[1], 0.25)
        self.assertGreater(lo[1], -0.2)
        bag = [p[1] for p in KIT["Outfit_Satchel"].parts["cloth"][0]]
        self.assertGreater(min(bag), 0.17)  # on the +Y hip, outside the body


if __name__ == "__main__":
    unittest.main()
