"""The city plan of Halqavar: dimensions, ground height, and where every piece goes.

Pure Python and deterministic for a given seed. Metres and degrees; +X is east (the gate), the storm wind blows from the west.
"""
import math
import random

SEED = 7207

# --- radial zones, measured from the centre of the well ----------------------------------------
R_WELL = 90.0
WELL_TIERS = 10
TIER_DEPTH = 7.2      # terrace width
TIER_DROP = 4.5
WELL_SECTORS = 16
R_RING_IN, R_RING_OUT = 108.0, 132.0
RING_BAYS = 72
R_CIVIC = 172.0
R_BOWL = 205.0        # the city floor climbs from here ...
R_RIM = 520.0         # ... to here, so every ward overlooks the well
RIM_HEIGHT = 42.0
SLOPE = RIM_HEIGHT / (R_RIM - R_BOWL)
LANES = [210.0, 272.0, 334.0, 396.0, 458.0, 520.0]
LANE_HALF = 4.0
STREET_ANGLES = [i * 30.0 for i in range(12)]
STREET_HALF = 5.0
AVENUE_HALF = 17.0
R_WALL = 572.0
WALL_BAYS = 150
WINDWARD_HALF_ANGLE = 112.0

SKYPORT = (1080.0, 0.0)
PAD_RADIUS = 34.0
PAD_SPACING = 78.0
PAD_LIFT = 6.0
DESERT = 6.0
QANAT_ANGLE = 205.0
GARDENS = [(1, 45.0), (1, 135.0), (1, 225.0), (1, 315.0), (3, 75.0), (3, 165.0), (3, 195.0), (3, 285.0)]
GARDEN_WIDTH, GARDEN_DEPTH = 44.0, 54.0
BLADE_ANGLES = [120.0, 150.0, 180.0, 210.0, 240.0]
HALL_ANGLES = [45.0, 75.0, 285.0, 315.0]

HOUSES = {  # variant -> (frontage, depth); must match kit_houses.HOUSES
    "House_A": (16.0, 22.0), "House_B": (20.0, 23.0), "House_C": (14.0, 20.0), "House_D": (24.0, 24.0),
    "House_E": (18.0, 21.0), "House_F": (15.0, 23.0), "House_G": (22.0, 22.0), "House_H": (17.0, 24.0),
}


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# --- noise -------------------------------------------------------------------------------------
def _hash(i, j, s):
    h = (i * 374761393 + j * 668265263 + s * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1103515245) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / 0xFFFFFF


def noise(x, y, s=0):
    """Value noise in 0..1."""
    i, j = math.floor(x), math.floor(y)
    fx, fy = x - i, y - j
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = _hash(i, j, s) * (1 - fx) + _hash(i + 1, j, s) * fx
    b = _hash(i, j + 1, s) * (1 - fx) + _hash(i + 1, j + 1, s) * fx
    return a * (1 - fy) + b * fy


def fbm(x, y, octaves=4, s=0):
    total, amp, norm = 0.0, 0.5, 0.0
    for o in range(octaves):
        total += amp * noise(x, y, s + o)
        norm += amp
        amp, x, y = amp * 0.5, x * 2.03, y * 2.03
    return total / norm


# --- ground ------------------------------------------------------------------------------------
def city_height(r):
    if r <= R_BOWL:
        return 0.0
    if r <= R_RIM:
        return (r - R_BOWL) * SLOPE
    return RIM_HEIGHT + (DESERT - RIM_HEIGHT) * smooth(640.0, 900.0, r)


def dune(x, y):
    """Asymmetric dune trains: long windward backs, short lee faces towards +X."""
    warp = 90.0 * (fbm(x / 420.0, y / 420.0, 3, 11) - 0.5)
    phase = (x + warp + 0.22 * y) / 170.0
    t = phase - math.floor(phase)
    crest = smooth(0.0, 0.76, t) * (1.0 - smooth(0.76, 1.0, t))
    return 17.0 * crest * (0.35 + 0.9 * fbm(x / 600.0, y / 300.0, 3, 23))


def escarpment(x, y, r):
    """Terraced cliffs that shelter the city: a western arc, plus scattered buttes elsewhere."""
    deg = math.degrees(math.atan2(y, x)) % 360.0
    west = smooth(88.0, 128.0, deg) * (1.0 - smooth(232.0, 272.0, deg))
    edge = 1750.0 + 420.0 * (fbm(x / 520.0, y / 520.0, 4, 31) - 0.5)
    ridge = smooth(edge, edge + 330.0, r) * west * (250.0 + 190.0 * fbm(x / 700.0, y / 700.0, 4, 37))
    buttes = 230.0 * smooth(0.64, 0.72, fbm(x / 900.0, y / 900.0, 3, 41)) * smooth(2100.0, 2700.0, r) * (1.0 - west)
    h = max(ridge, buttes)
    if h <= 0.5:
        return 0.0
    step = 34.0  # rock beds
    k = h / step
    return step * (math.floor(k) + smooth(0.0, 0.42, k - math.floor(k))) + 5.0 * fbm(x / 45.0, y / 45.0, 3, 43)


def ground(x, y):
    r = math.hypot(x, y)
    h = city_height(r)
    if r < 700.0:
        return h
    rock = escarpment(x, y, r)
    calm = min(smooth(700.0, 1000.0, r), smooth(210.0, 420.0, math.hypot(x - SKYPORT[0], y - SKYPORT[1])))
    if x > 0:  # keep the causeway clear of dunes
        calm = min(calm, max(smooth(24.0, 90.0, abs(y)), smooth(1300.0, 1500.0, x)))
    return h + rock + dune(x, y) * calm * (1.0 - min(1.0, rock / 40.0))


# --- placements --------------------------------------------------------------------------------
class Placement:
    __slots__ = ("mesh", "x", "y", "z", "yaw", "scale")

    def __init__(self, mesh, x, y, z, yaw=0.0, scale=1.0):
        self.mesh, self.x, self.y, self.z, self.yaw, self.scale = mesh, x, y, z, yaw % 360.0, scale


def _at(mesh, r, deg, yaw, z=None, scale=1.0):
    x, y = r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))
    return Placement(mesh, x, y, ground(x, y) if z is None else z, yaw, scale)


def street_half(angle):
    return AVENUE_HALF if angle == 0.0 else STREET_HALF


def angle_gap(a, b):
    return abs((a - b + 180.0) % 360.0 - 180.0)


def in_street(r, deg, half_width):
    """True if something of this tangential half-width at (r, deg) would intrude on a radial street."""
    for s in STREET_ANGLES:
        gap = angle_gap(deg, s)
        if gap < 90.0 and r * math.sin(math.radians(gap)) < street_half(s) + half_width:
            return True
    return False


def in_garden(band, r, deg, half_width):
    return any(b == band and r * math.sin(math.radians(min(90.0, angle_gap(deg, g)))) < GARDEN_WIDTH / 2 + half_width
               for b, g in GARDENS)


def houses(rng):
    out = []
    names = sorted(HOUSES)
    for band, (lo, hi) in enumerate(zip(LANES, LANES[1:])):
        for r, facing in ((lo + LANE_HALF, 180.0), (hi - LANE_HALF, 0.0)):
            deg = 0.0
            while deg < 360.0:
                name = rng.choice(names)
                width, depth = HOUSES[name]
                # The inner row's fronts are on the shorter arc, so space by the tightest radius the house occupies.
                tight = r if facing == 180.0 else r - depth
                step = math.degrees((width + rng.uniform(0.6, 2.4)) / tight)
                mid = deg + step / 2
                if mid + step / 2 > 360.0:
                    break
                if in_street(tight, mid, width / 2 + 0.5):
                    deg += math.degrees(1.5 / tight)
                    continue
                if in_garden(band, tight, mid, width / 2 + 1.0):
                    deg += math.degrees(3.0 / tight)
                    continue
                out.append(_at(name, r, mid, mid + facing))
                deg += step
    return out


def civic(rng):
    out = [_at("Well_Sector", 0.0, 0.0, i * 360.0 / WELL_SECTORS, 0.0) for i in range(WELL_SECTORS)]
    out.append(Placement("Well_Water", 0, 0, 0))
    out += [_at("Ring_Bay", 0.0, 0.0, i * 360.0 / RING_BAYS, 0.0) for i in range(RING_BAYS)]
    for a in BLADE_ANGLES:
        out.append(_at("Wind_Blade", R_CIVIC, a, a, scale=1.18 - 0.16 * angle_gap(a, 180.0) / 60.0))
    out += [_at("Hall", R_CIVIC, a, a) for a in HALL_ANGLES]
    for i in range(48):
        a = i * 7.5 + 3.75
        if all(angle_gap(a, b) > 6.0 for b in BLADE_ANGLES + HALL_ANGLES) and not in_street(144.0, a, 2.0):
            out.append(_at("Planter", 144.0, a, a))
            out.append(_at("Palm_A", 144.0, a, rng.uniform(0, 360), 0.7, rng.uniform(0.8, 1.05)))
    out += [_at("Garden", LANES[b] + LANE_HALF, a, a) for b, a in GARDENS]
    for b, a in GARDENS:
        for _ in range(11):
            u, v = rng.uniform(5, GARDEN_DEPTH - 5), rng.uniform(-GARDEN_WIDTH / 2 + 4, GARDEN_WIDTH / 2 - 4)
            if abs(v) < 5.5:
                continue
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            r = LANES[b] + LANE_HALF
            z = city_height(r) + garden_floor(u)
            out.append(Placement(rng.choice(["Palm_A", "Palm_B"]), (r + u) * ca - v * sa, (r + u) * sa + v * ca, z,
                                 rng.uniform(0, 360), rng.uniform(0.75, 1.2)))
    return out


def grove(rng):
    """Date palms in the open belt between the last houses and the rampart."""
    out = []
    for i in range(160):
        a, r = i * 2.25 + rng.uniform(-0.4, 0.4), 536.0 if i % 2 else 549.0
        if angle_gap(a, 0.0) > 9.0 and not in_street(r, a, 3.0):
            out.append(_at("Planter", r, a, a))
            out.append(_at(rng.choice(["Palm_A", "Palm_B"]), r, a, rng.uniform(0, 360), city_height(r) + 0.7, rng.uniform(0.8, 1.25)))
    return out


def garden_floor(u):
    """Height of a garden terrace above the garden's inner edge, u metres in from that edge."""
    return SLOPE * GARDEN_DEPTH / 3 * (min(2, int(u / (GARDEN_DEPTH / 3))) + 1) + 0.05


def avenue(rng):
    out = []
    bays = int((500.0 - 222.0) / 6.0)
    for i in range(bays):
        r = 222.0 + i * 6.0
        out.append(_at("Bazaar_Cloth" if i % 4 == 2 else "Bazaar_Bay", r, 0.0, 0.0))
        for side in (-1, 1):
            if i % 8 == 7:
                continue
            x, y = r + 3.0, side * 5.0
            out.append(Placement(rng.choice(["Stall_A", "Stall_B"]), x, y, city_height(x), 90.0 * -side))
    return out


def rampart():
    out = []
    step = 360.0 / WALL_BAYS
    for i in range(WALL_BAYS):
        a = i * step
        if angle_gap(a, 0.0) < step * 2.5:
            continue
        tall = angle_gap(a, 180.0) <= WINDWARD_HALF_ANGLE
        out.append(_at("Wall_High" if tall else "Wall_Low", R_WALL, a, a))
    out.append(_at("Gate", R_WALL, 0.0, 0.0))
    return out


def pad_centres():
    cx, cy = SKYPORT
    return [(cx, cy)] + [(cx + PAD_SPACING * math.cos(math.radians(60 * k)), cy + PAD_SPACING * math.sin(math.radians(60 * k)))
                         for k in range(6)]


def outskirts(rng):
    out = []
    for i, (x, y) in enumerate(pad_centres()):
        out.append(Placement("Sky_Pad", x, y, DESERT))
        if i in (1, 2, 5):
            out.append(Placement("Kite_Barge", x, y, DESERT + PAD_LIFT, 150.0 + 60.0 * i, 1.35))
    cx, cy = SKYPORT
    for k in range(6):
        out.append(Placement("Sky_Bridge", cx, cy, DESERT, 60.0 * k))
        a, b = pad_centres()[1 + k], pad_centres()[1 + (k + 1) % 6]
        out.append(Placement("Sky_Bridge", a[0], a[1], DESERT, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))))
    out.append(Placement("Sky_Ramp", cx - PAD_SPACING, cy, DESERT))
    for i in range(24):
        r = 680.0 + i * 58.0
        out.append(_at("Qanat_Vent", r, QANAT_ANGLE, QANAT_ANGLE))
    for row in range(6):
        for k in range(15):
            x, y = -190.0 + row * 62.0 + (k % 2) * 9.0, 730.0 + k * 19.0
            out.append(Placement("Dew_Net", x, y, ground(x, y) - 0.4, rng.uniform(-3, 3)))
    placed = 0
    while placed < 420:
        r, a = 700.0 + 2300.0 * math.sqrt(rng.random()), rng.uniform(0, 360)
        x, y = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
        rocky = escarpment(x, y, r)
        clear = (x > 0 and abs(y) < 60 and x < 1400) or math.hypot(x - cx, y - cy) < 200 or (y > 690 and -240 < x < 200 and y < 1040)
        # Look near and wide: a ledge can be level underfoot and still halfway up the cliff.
        steep = any(abs(ground(x + d, y) - ground(x - d, y)) + abs(ground(x, y + d) - ground(x, y - d)) > 0.35 * d for d in (6.0, 24.0))
        if clear or steep or (rocky < 1.0 and rng.random() < 0.7):
            continue
        out.append(Placement(rng.choice(["Rock_A", "Rock_B", "Rock_C"]), x, y, ground(x, y) - 0.6, rng.uniform(0, 360),
                             rng.uniform(0.5, 1.2) * (2.6 if rocky > 1.0 else 1.0)))
        placed += 1
    return out


def lamp_points():
    """Lamp posts along both sides of the avenue, the radial streets and the ring promenade: (x, y, z, yaw)."""
    pts = []
    for s in STREET_ANGLES:
        half = 12.5 if s == 0.0 else STREET_HALF - 0.7
        ca, sa = math.cos(math.radians(s)), math.sin(math.radians(s))
        for i in range(17):
            r = 220.0 + i * 18.0
            if any(abs(r - lane) < 5.0 for lane in LANES):
                r += 6.0
            v = half if i % 2 else -half
            pts.append((r * ca - v * sa, r * sa + v * ca, city_height(r), s + (180.0 if v > 0 else 0.0) + 90.0))
    for i in range(36):
        x, y, _ = 100.0 * math.cos(math.radians(i * 10 + 5)), 100.0 * math.sin(math.radians(i * 10 + 5)), 0
        pts.append((x, y, 0.0, i * 10 + 5 + 180.0))
    return pts


def street_life(rng, house_list):
    out = [Placement("Lamp_Post", x, y, z, yaw) for x, y, z, yaw in lamp_points()]
    for band, lane in enumerate(LANES[:-1]):
        a = 0.0
        while a < 360.0:
            a += math.degrees(rng.uniform(13.0, 30.0) / lane)
            if a < 360.0 and not in_street(lane, a, 5.0):
                out.append(_at(rng.choice(["Sail_A", "Sail_B"]), lane, a, a, scale=rng.uniform(0.92, 1.08)))
    for h in house_list:
        if rng.random() < 0.55:
            ca, sa = math.cos(math.radians(h.yaw)), math.sin(math.radians(h.yaw))
            side = rng.choice([-1, 1]) * (HOUSES[h.mesh][0] / 2 - 1.6)
            x, y = h.x + 0.7 * ca - side * sa, h.y + 0.7 * sa + side * ca
            out.append(Placement(rng.choice(["Jars", "Bench"]), x, y, ground(x, y), h.yaw))
    return out


def build(seed=SEED):
    rng = random.Random(seed)
    house_list = houses(rng)
    return house_list + civic(rng) + avenue(rng) + rampart() + grove(rng) + outskirts(rng) + street_life(rng, house_list)
