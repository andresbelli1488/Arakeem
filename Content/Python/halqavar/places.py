"""Named viewpoints and the walking route. Metres; heights are ground level unless aerial."""
import math

from . import plan
from .geo import polar
from .kit_civic import LANDING, STAIR_WIDTH, tier_stairs


class Place:
    def __init__(self, title, blurb, eye, look, focus, radius, order, aerial=False):
        self.title, self.blurb, self.eye, self.look = title, blurb, eye, look
        self.focus, self.radius, self.order, self.aerial = focus, radius, order, aerial

    def angles(self):
        """(pitch, yaw) from the eye, 1.6 m above its ground point, to the look target."""
        up = 0.0 if self.aerial else 1.6
        dx, dy, dz = (self.look[i] - self.eye[i] for i in range(3))
        return math.degrees(math.atan2(dz - up, math.hypot(dx, dy))), math.degrees(math.atan2(dy, dx))


def on_ground(r, deg, lift=0.0):
    x, y, _ = polar(r, deg)
    return x, y, plan.ground(x, y) + lift


def places():
    floor = -plan.WELL_TIERS * plan.TIER_DROP
    pad = plan.DESERT + plan.PAD_LIFT
    garden_r = plan.LANES[1] + plan.LANE_HALF
    gx, gy, _ = polar(garden_r + 4.0, 45.0)
    side = 2.6
    garden_eye = (gx - side * math.sin(math.radians(45)), gy + side * math.cos(math.radians(45)), plan.city_height(garden_r) + plan.garden_floor(4.0))
    west = (-plan.R_CIVIC, 0.0, 62.0)
    return [
        Place("Dawn Gate", "Two horns of stone lean over the avenue without touching. The gap frames the well.",
              on_ground(640, 0), (560, 0, 62), (590, 0, 42), 75, 0),
        Place("Gate Terrace", "The city is a bowl: every street runs downhill to water.", on_ground(538, 0), (0, 0, 4), (538, 0, 40), 30, 1),
        Place("Lantern Bazaar", "A vaulted market, slit along the crown so light falls in blades.", on_ground(392, 0), (250, 0, 14), (360, 0, 20), 140, 2),
        Place("Ring Promenade", "Shade for the whole city, one full turn around the well.", on_ground(120, 22), (100.2, 80.0, 3.5), (0, 0, 0), 134, 3),
        Place("The Deep Well", "The monument goes down, not up. Ten terraces, cooler at every step.", on_ground(84.0, 348.75), (-18, 4, -40), (0, 0, 0), 92, 4),
        Place("Well Floor", "Forty-five metres below the street, the air is damp.", polar(14.5, 20, floor), (-70, -14, 6), (0, 0, floor), 18, 5),
        Place("Wind Blades", "Crescent towers catch the high wind and send it down to the well.", on_ground(94, 186), west, (-172, 0, 0), 60, 6),
        Place("Hall of Shares", "Where water allotments are read aloud and argued over.", on_ground(142, 60), (128, 128, 14), (122, 122, 0), 45, 7),
        Place("Sunken Garden", "Three terraces, one channel, no drop used only once.", garden_eye, (*polar(garden_r + 54, 45), 22), (gx, gy, 10), 34, 8),
        Place("Sail Lane", "Cloth slung between houses keeps the lanes walkable at noon.", on_ground(334, 38), on_ground(336, 48, 4.0), (*polar(334, 40)[:2], 17), 60, 9),
        Place("Storm Rampart", "Finned on the windward side, where the storms arrive.", on_ground(plan.R_WALL - 1.0, 148.8, 34.05), (0, 0, 0), (*polar(572, 148.8)[:2], 76), 90, 10),
        Place("Skyport", "Wind freighters tie up here, downwind of the wall.", (1074, 8, pad), (1122, 68, 21), (1080, 0, pad), 170, 11),
        Place("Dew Nets", "Fibres comb the night air. By dawn the gutters run.", (-206, 716, plan.ground(-206, 716)), (-60, 860, 9), (-20, 870, 6), 210, 12),
        Place("Qanat Line", "Each shaft marks the buried channel that brings mountain water in.", on_ground(712, 203.4), on_ground(1000, 205, 8), polar(1000, 205, 6), 330, 13),
        Place("City Overview", "Wall, wards, ring, well.", (610, -640, 380), (-30, 40, 0), (0, 0, 0), 0, 100, True),
        Place("Escarpment View", "The cliffs break the west wind before the wall does.", (-1050, 520, 260), (0, -40, 10), (0, 0, 0), 0, 101, True),
        Place("Above the Well", "Sixteen sectors, ten terraces.", (120, -70, 120), (-10, 6, -30), (0, 0, 0), 0, 102, True),
    ]


def route():
    """Outside the gate, down the avenue, across the ring, then every stair to the floor of the well."""
    pts = [on_ground(r, 0) for r in (640, 572, 520, 400, 300, 222, 140, 100)]
    pts.append((plan.R_WELL - 1.5, 0.0, 0.0))
    for tier in range(plan.WELL_TIERS):
        inner = plan.R_WELL - (tier + 1) * plan.TIER_DEPTH
        z = -tier * plan.TIER_DROP
        flights, risers, tread = tier_stairs(tier)
        run = risers * tread
        shift = 0.0 if flights == 2 else -run / 2
        x, foot = inner - STAIR_WIDTH / 2 + 0.05, shift + LANDING / 2 + run + 0.8
        pts += [(inner + 2.0, shift, z), (x, shift, z), (x, foot, z - plan.TIER_DROP), (x - 2.4, foot, z - plan.TIER_DROP)]
    return pts
