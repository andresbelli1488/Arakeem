"""Breeches: two mirrored legs that cover hip to knee. python -m unittest discover -s tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Content", "Python"))

from halqavar import kit_breeches  # noqa: E402


class Breeches(unittest.TestCase):
    def test_legs_mirror_and_cover_the_thigh(self):
        kit = kit_breeches.build()
        (llo, lhi), (rlo, rhi) = kit["Outfit_Breeches_L"].bounds(), kit["Outfit_Breeches_R"].bounds()
        self.assertAlmostEqual(llo[1], -rhi[1], places=2)
        self.assertAlmostEqual(lhi[1], -rlo[1], places=2)
        self.assertLess(rlo[2], 0.5)
        self.assertGreater(rhi[2], 1.0)


if __name__ == "__main__":
    unittest.main()
