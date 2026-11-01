"""The High Castle (ground G2): the Great Keep, its front court and its gardens.

The keep (39 x 39, walls two thick). On the ground floor the portal opens into the Entrance Hall and great
doors on the same axis open into the Throne Room (24 high, apse, blue and gold, after Neuschwanstein).
An enclosed stone stair hall in the south-east corner (a square stair round an open well, one doorway per
floor) climbs to the upper floors; four corner turrets have their own spiral stairs:
    86  entrance hall and throne room      110 royal apartments      118 library, treasury, study
    126 council chamber                    134 roof terrace; the spire's lantern room (observatory) above
"""
from __future__ import annotations

import math

from citadel import G2
from citadel_lib import GLASS, STONE, LIGHT, face_of

KX1, KZ1, KX2, KZ2 = -19, -308, 19, -270
FLOORS = [86, 110, 118, 126, 134]
SH = (6, -283, 12)                                   # stair hall: x1, z1, size (x 6..17, z -283..-272)


def in_stair_hall(x, z):
    return False                                     # the grand stair is in its own tower outside the keep


ST = (20, -290, 33, -277)                            # the stair tower against the keep's east wall (outer faces)
DOOR_Z = (-282, -280)                                # its doorways into the keep, one per floor


def build(R):
    keep_shell(R)
    stair_tower(R)
    entrance_hall(R)
    throne_room(R)
    apartments(R)
    library_floor(R)
    council_floor(R)
    roof_and_spire(R)
    turrets(R)
    grounds(R)


def kd(x, z):
    return min(x - KX1, KX2 - x, z - KZ1, KZ2 - z)


def keep_shell(R):
    W, L = R.W, R.L
    top = FLOORS[-1]
    for x in range(KX1 - 1, KX2 + 2):
        for z in range(KZ1 - 1, KZ2 + 2):
            d = kd(x, z)
            if d < 0:
                # string courses and machicolations just outside the walls
                for fl in FLOORS[1:-1]:
                    W.set(x, fl, z, f"stone_brick_stairs[facing={face_of(-(x - (KX1 + KX2) / 2), -(z - (KZ1 + KZ2) / 2))},half=top]")
                W.set(x, top - 1, z, f"stone_brick_stairs[facing={face_of(-(x - (KX1 + KX2) / 2), -(z - (KZ1 + KZ2) / 2))},half=top]")
                continue
            if d < 2:
                for y in range(G2 - 4, top + 1):
                    W.set(x, y, z, L.wall_block(y, G2, top, banded=True))
                if d == 0:
                    W.set(x, top + 1, z, "stone_brick_wall")
                    if (x + z) % 3 == 0:
                        W.set(x, top + 1, z, L.top)
                        W.set(x, top + 2, z, L.top)
                        W.set(x, top + 3, z, "stone_brick_slab[type=bottom]")
            else:
                for y in range(G2 + 1, top):
                    W.set(x, y, z, "air")
                for fl in FLOORS:
                    W.set(x, fl, z, "polished_andesite" if fl in (86, 134) else "dark_oak_planks")
    # Pilasters up the facades every 6 blocks.
    for k in range(KX1 + 3, KX2 - 2, 6):
        for z in (KZ1 - 1, KZ2 + 1):
            for y in range(G2 + 1, top - 1):
                if y not in FLOORS:
                    W.set(k, y, z, "polished_andesite")
    for k in range(KZ1 + 3, KZ2 - 2, 6):
        for x in (KX1 - 1, KX2 + 1):
            for y in range(G2 + 1, top - 1):
                if y not in FLOORS:
                    W.set(x, y, k, "polished_andesite")
    # Windows, recessed through both wall layers, on every floor.
    for fl, nxt in zip(FLOORS[:-1], FLOORS[1:]):
        h = nxt - fl
        y0, hh = (fl + 3, h - 6) if h > 10 else (fl + 2, 3)
        for u in range(KX1 + 6, KX2 - 4, 6):
            for z, z2 in ((KZ1, KZ1 + 1), (KZ2, KZ2 - 1)):
                if fl == 86 and z == KZ2 and abs(u) < 6:
                    continue
                if fl == 86 and z == KZ1:
                    continue                                  # the wall behind the throne stays solid
                for k in (0, 1):
                    for y in range(y0, y0 + hh):
                        W.set(u + k, y, z, "glass_pane[east=true,west=true]")
                        W.set(u + k, y, z2, "air")
                    W.set(u + k, y0 + hh, z, "chiseled_stone_bricks")
        for u in range(KZ1 + 6, KZ2 - 4, 6):
            for x, x2 in ((KX1, KX1 + 1), (KX2, KX2 - 1)):
                if x == KX2 and ST[1] - 1 <= u <= ST[3]:
                    continue
                for k in (0, 1):
                    for y in range(y0, y0 + hh):
                        W.set(x, y, u + k, "glass_pane[north=true,south=true]")
                        W.set(x2, y, u + k, "air")
                    W.set(x, y0 + hh, u + k, "chiseled_stone_bricks")
    # The great portal on the south front.
    for x in range(-3, 4):
        for z in (KZ2, KZ2 - 1):
            for y in range(G2 + 1, G2 + 7 - (1 if abs(x) == 3 else 0)):
                W.set(x, y, z, "air")
        W.set(x, G2 + 7, KZ2, "chiseled_stone_bricks")
    for x in (-4, 4):
        for y in range(G2 + 1, G2 + 8):
            W.set(x, y, KZ2 + 1, "quartz_pillar")
    for x in range(-4, 5):
        W.set(x, G2 + 8, KZ2 + 1, "chiseled_quartz_block")
        for y in range(G2 + 9, G2 + 15):
            W.set(x, y, KZ2 + 1, "red_wool" if abs(x) < 4 else "gold_block")
    W.set(0, G2 + 12, KZ2 + 1, "diamond_block")
    R.L.label(0, G2 + 17, KZ2 + 2, "The Great Keep", "gold")


def stair_tower(R):
    """The Grand Staircase in its own tower: per floor two broad flights (5 wide) rising east then west
    between solid walls, with stone landings at both ends and a doorway into the keep at every floor."""
    W, L = R.W, R.L
    x1, z1, x2, z2 = ST
    top = FLOORS[-1]
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            edge = x in (x1, x2) or z in (z1, z2)
            for y in range(G2 - 4, top + 6):
                if edge:
                    W.set(x, y, z, L.wall_block(y, G2, top + 5, banded=True))
                elif y > G2:
                    W.set(x, y, z, "air")
                else:
                    W.set(x, y, z, "polished_andesite")
    ix1, iz1, ix2, iz2 = x1 + 1, z1 + 1, x2 - 1, z2 - 1             # interior x 21..32, z -289..-278
    south = range(iz2 - 4, iz2 + 1)                                  # lane for the flight east (z -282..-278)
    north = range(iz1, iz1 + 5)                                      # lane for the flight west (z -289..-285)
    fx1, fx2 = ix1 + 3, ix1 + 6                                      # flights over x 24..27
    for fl in range(G2, top, 8):
        for x in range(ix1, fx1):                                    # west landing at fl
            for z in range(iz1, iz2 + 1):
                W.set(x, fl, z, "smooth_quartz" if fl > G2 else "polished_andesite")
        for i in range(4):                                           # flight east, then the east landing
            for z in south:
                W.set(fx1 + i, fl + 1 + i, z, "quartz_stairs[facing=east]")
                if i:
                    W.set(fx1 + i, fl + i, z, "polished_andesite")
        for x in range(fx2 + 1, ix2 + 1):
            for z in range(iz1, iz2 + 1):
                W.set(x, fl + 4, z, "smooth_quartz")
        for i in range(4):                                           # flight west, up to the next west landing
            for z in north:
                W.set(fx2 - i, fl + 5 + i, z, "quartz_stairs[facing=west]")
                W.set(fx2 - i, fl + 4 + i, z, "polished_andesite")
        for x in range(fx1, fx2 + 1):                                # the solid wall between the two flights
            for z in (iz2 - 6, iz2 - 5):
                for y in range(fl + 1, fl + 9):
                    W.set(x, y, z, L.stone)
        for z in (iz1 + 1, iz1 + 4, iz2 - 1):                        # lights set into the walls
            if not DOOR_Z[0] <= z <= DOOR_Z[1]:
                W.set(x1, fl + 3, z, "sea_lantern")
        for z in (iz1 + 1, (iz1 + iz2) // 2, iz2 - 1):
            W.set(x2, fl + 3, z, "sea_lantern")
            W.set(x2, fl + 7, z, "sea_lantern") if z != iz1 + 2 and z != iz2 - 2 else None
        for z in (iz1 + 2, iz2 - 2):                                 # windows on the east wall at each half-landing
            for y in range(fl + 6, fl + 9):
                W.set(x2, y, z, "glass_pane[north=true,south=true]")
    for x in range(ix1, fx1):                                        # the top landing, level with the roof terrace
        for z in range(iz1, iz2 + 1):
            W.set(x, top, z, "smooth_quartz")
    for fl in FLOORS:                                                # doorways into the keep, one per floor
        for z in range(DOOR_Z[0], DOOR_Z[1] + 1):
            for x in (KX2 - 1, KX2, x1):
                W.set(x, fl, z, "polished_andesite")
                for y in range(fl + 1, fl + 4):
                    W.set(x, y, z, "air")
            W.set(x1, fl + 4, z, "chiseled_stone_bricks")
    # The roof: a pyramid with a gold finial, over the top landing room.
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            W.set(x, top + 6, z, "stone_bricks")
    for i in range(8):
        for x in range(x1 - 1 + i, x2 + 2 - i):
            for z in range(z1 - 1 + i, z2 + 2 - i):
                if x in (x1 - 1 + i, x2 + 1 - i) or z in (z1 - 1 + i, z2 + 1 - i):
                    W.set(x, top + 7 + i, z, "deepslate_tiles")
    W.box((x1 + x2) // 2, top + 15, (z1 + z2) // 2, (x1 + x2) // 2, top + 17, (z1 + z2) // 2, "gold_block")
    L.label((x1 + x2) // 2, G2 + 5, (z1 + z2) // 2, "Grand Staircase", "yellow")
    R.check("grand staircase top", ix1 + 1, top + 1, (iz1 + iz2) // 2)
    R.check("grand staircase half-landing", ix2 - 1, G2 + 5, (iz1 + iz2) // 2)


TZ = -284                                         # the wall between the entrance hall and the throne room


def entrance_hall(R):
    """The Entrance Hall: a tall vestibule from the front portal to the throne room's great doors."""
    W, F, L = R.W, R.F, R.L
    y = FLOORS[0]
    g = y + 1
    top = FLOORS[1] - 1
    for x in range(KX1 + 2, KX2 - 1):
        for z in range(TZ + 1, KZ2 - 1):
            W.set(x, y, z, "polished_diorite" if (x // 3 + z // 3) % 2 else "polished_andesite")
    # The wall between the hall and the throne room, with great doors on the axis.
    for x in range(KX1 + 2, KX2 - 1):
        for yy in range(g, top + 1):
            W.set(x, yy, TZ, L.stone)
    for x in range(-3, 4):
        for yy in range(g, g + 10 - (1 if abs(x) == 3 else 0)):
            W.set(x, yy, TZ, "air")
        W.set(x, g + 10, TZ, "chiseled_stone_bricks")
    for x in (-4, 4):
        for yy in range(g, g + 11):
            W.set(x, yy, TZ + 1, "quartz_pillar")
            W.set(x, yy, TZ - 1, "quartz_pillar")
    for x in range(-4, 5):
        W.set(x, g + 11, TZ + 1, "chiseled_quartz_block")
        for yy in range(g + 12, g + 17):
            W.set(x, yy, TZ + 1, "red_wool" if abs(x) < 4 else "gold_block")
    W.set(0, g + 14, TZ + 1, "diamond_block")
    F.rug(-2, TZ + 1, 2, KZ2 - 2, g, "yellow", "red")
    F.fireplace(KX1 + 2, g, -278, "east", height=8, stone="stone_bricks")
    for z in (-282, -274):
        L.banner(KX1 + 2, g + 12, z, ["red", "red", "yellow", "red", "red"])
    for z in range(-282, -272, 3):                                     # guards' benches
        if abs(z + 278) > 1:
            W.set(KX1 + 3, g, z, "dark_oak_stairs[facing=west]")
    L.statue(-9, g, -281, facing="east", metal="iron_block", trim="gold_block")      # a knight beside the great doors
    for x, z in ((-12, -282), (-6, -282)):
        W.set(x, g, z, "barrel[facing=up]")
        W.set(x, g + 1, z, "lightning_rod")
    F.chandelier(-6, FLOORS[1], -278, drop=8)
    L.label(-6, g + 5, -276, "Entrance Hall", "gold")
    L.label(KX2 - 3, g + 4, -281, "Grand Staircase", "yellow")
    R.check("keep entrance hall", 0, g, -276)


def throne_room(R):
    """The Throne Room: 35 x 22 and 24 high, through the great doors from the entrance hall."""
    W, F, L = R.W, R.F, R.L
    y = FLOORS[0]
    g = y + 1
    top = FLOORS[1] - 1
    cz = KZ1 + 2
    c = -296
    for x in range(KX1 + 2, KX2 - 1):                                 # mosaic floor in rings
        for z in range(KZ1 + 2, TZ):
            d = math.hypot(x, z - c)
            ring = int(d) % 6
            W.set(x, y, z, ["polished_diorite", "lapis_block", "polished_diorite", "gold_block", "polished_diorite", "quartz_block"][ring]
                  if d < 11 else "polished_diorite" if (x + z) % 2 else "polished_andesite")
    # Lining: lapis with gold bands and quartz pilasters, keeping the windows.
    for x in range(KX1 + 1, KX2):
        for z in range(KZ1 + 1, TZ + 1):
            if not (kd(x, z) == 1 or (z == TZ and abs(x) > 4)):
                continue
            for yy in range(g, top + 1):
                cur = W.get(x, yy, z) or ""
                if "glass" in cur or cur == "minecraft:air" and z != TZ:
                    continue
                if z == TZ and cur in ("minecraft:air",):
                    continue
                pil = (x + z) % 5 == 0
                W.set(x, yy, z if z != TZ else z, "quartz_pillar" if pil else "gold_block" if (yy - g) % 6 == 5 else "lapis_block")
    # The apse: a dais of three rings of steps against the north wall, the throne, a gold sunburst behind.
    for step, r in enumerate((9, 6.5, 4)):
        for x in range(-10, 11):
            for z in range(cz - 1, cz + 11):
                d = math.hypot(x, z - cz)
                if d <= r and KZ1 + 2 <= z:
                    if d > r - 1:
                        W.set(x, g + step, z, f"quartz_stairs[facing={face_of(-x, cz - z) if (x, z) != (0, cz) else 'north'}]")
                    else:
                        W.set(x, g + step, z, "gold_block" if step == 2 else "polished_diorite")
    W.set(0, g + 3, cz + 1, "quartz_stairs[facing=north]")              # the throne
    for x in (-1, 1):
        W.set(x, g + 3, cz + 1, "gold_block")
        W.set(x, g + 4, cz + 1, "gold_block")
    for yy in range(g + 3, g + 10):
        W.set(0, yy, cz, "gold_block" if yy > g + 7 else "red_wool")
    W.set(0, g + 9, cz, "diamond_block")
    for dx in range(-8, 9):                                               # sunburst on the north wall
        for dy in range(-8, 9):
            d = math.hypot(dx, dy)
            if 4 <= d <= 8.3:
                a = math.degrees(math.atan2(dy, dx)) % 30
                W.set(dx, g + 11 + dy, KZ1 + 1, "gold_block" if a < 15 else "yellow_concrete" if d < 6.5 else "orange_concrete")
    for x in range(-4, 5):                                                # canopy of state, hung from the wall
        for z in (cz, cz + 1, cz + 2):
            W.set(x, g + 14, z, "blue_wool" if abs(x) < 4 and z < cz + 2 else "gold_block")
    for z in range(-302, -287, 2):                                        # the court's benches
        W.set(KX1 + 3, g, z, "dark_oak_stairs[facing=west]")
        W.set(KX2 - 3, g, z, "dark_oak_stairs[facing=east]")
    F.rug(-1, cz + 9, 1, TZ - 1, g, "yellow", "red")
    W.box(0, g + 14, c, 0, top, c, "chain")                              # a great crown chandelier
    for a in range(0, 360, 30):
        x, z = round(4 * math.cos(math.radians(a))), c + round(4 * math.sin(math.radians(a)))
        W.box(x, g + 15, z, x, top, z, "chain")
        W.set(x, g + 14, z, "lantern[hanging=true]")
    W.disk(0, g + 15, c, 4.3, "gold_block", ring=0.8)
    W.set(0, g + 13, c, "lantern[hanging=true]")
    for x in range(KX1 + 2, KX2 - 1):                                     # starry ceiling
        for z in range(KZ1 + 2, TZ):
            n = (x * 37 + z * 17) % 29
            W.set(x, FLOORS[1], z, "sea_lantern" if n in (0, 9, 18) else "gold_block" if n in (7, 22) else "lapis_block")
    for z in range(KZ1 + 4, TZ - 2, 4):                                    # wall lights, low and high
        for x in (KX1 + 1, KX2 - 1):
            for yy in (g + 5, g + 12, g + 18):
                if "glass" not in (W.get(x, yy, z) or ""):
                    W.set(x, yy, z, "sea_lantern")
    L.label(0, g + 19, -292, "Throne Room", "gold")
    R.check("throne room", -8, g, -292)
    R.check("throne dais", 2, g + 3, cz + 2)


def partition(W, x1, z1, x2, z2, y, h, mat="stone_bricks"):
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            for yy in range(y + 1, y + h + 1):
                W.set(x, yy, z, mat)


def apartments(R):
    W, F, L = R.W, R.F, R.L
    y = FLOORS[1]
    g = y + 1
    h = FLOORS[2] - y - 1
    for x in range(KX1 + 2, KX2 - 1):                                     # carpets over the starry ceiling
        for z in range(KZ1 + 2, KZ2 - 1):
            if not in_stair_hall(x, z):
                W.set(x, g, z, "red_carpet" if -2 <= x <= 2 or -286 <= z <= -284 else "white_carpet")
    wall = "stripped_dark_oak_log"
    partition(W, -3, KZ1 + 2, -3, -287, y, h, wall)                       # king's room, east wall
    partition(W, KX1 + 2, -287, -3, -287, y, h, wall)                     # king's room, south wall
    partition(W, 3, KZ1 + 2, 3, -287, y, h, wall)
    partition(W, 3, -287, KX2 - 2, -287, y, h, wall)
    partition(W, KX1 + 2, -283, 5, -283, y, h, wall)                      # bath, north wall
    partition(W, 5, -283, 5, KZ2 - 2, y, h, wall)                         # bath, east wall
    for (dx, dz) in ((-3, -296), (3, -296)):
        R.door(dx, y, dz, "east" if dx < 0 else "west", wood="dark_oak")
    R.door(-8, y, -283, "south", wood="dark_oak")
    # The King's Bedchamber.
    F.rug(-15, -304, -5, -290, g, "purple", "magenta")
    F.double_bed(-10, g, -301, "north", "purple")
    for px, pz in ((-12, -303), (-9, -303), (-12, -300), (-9, -300)):
        W.set(px, g, pz, "gold_block")
        W.box(px, g + 1, pz, px, g + 3, pz, "dark_oak_fence")
    W.box(-12, g + 4, -303, -9, g + 4, -300, "purple_wool")
    for z in (-302,):
        W.set(-13, g, z, "dark_oak_slab[type=top]")
        W.set(-13, g + 1, z, "candle[candles=3,lit=true]")
        W.set(-8, g, z, "dark_oak_slab[type=top]")
        W.set(-8, g + 1, z, "candle[candles=3,lit=true]")
    F.fireplace(KX1 + 2, g, -294, "east", height=5)
    F.sofa(-14, g, -291, "south", length=3, wood="dark_oak")
    F.wardrobe(-6, g, -305, "south", wood="dark_oak")
    F.wardrobe(-15, g, -305, "south", wood="dark_oak")
    F.desk(-6, g, -292, "west", wood="dark_oak")
    L.label(-10, g + 6, -296, "King's Bedchamber", "light_purple")
    R.check("king's bedchamber", -6, g, -297)
    # The Queen's Bedchamber.
    F.rug(5, -304, 15, -290, g, "pink", "magenta")
    F.double_bed(10, g, -301, "north", "pink")
    for px, pz in ((8, -303), (11, -303), (8, -300), (11, -300)):
        W.set(px, g, pz, "gold_block")
        W.box(px, g + 1, pz, px, g + 3, pz, "birch_fence")
    W.box(8, g + 4, -303, 11, g + 4, -300, "pink_wool")
    W.set(15, g, -296, "birch_slab[type=top]")                           # dressing table
    W.set(15, g + 1, -296, "flower_pot")
    W.set(15, g, -295, "birch_slab[type=top]")
    W.set(15, g + 1, -295, "candle[candles=2,lit=true]")
    W.set(14, g, -295, "birch_stairs[facing=west]")
    W.set(15, g, -292, "jukebox")
    W.set(15, g, -291, "note_block")
    F.wardrobe(5, g, -305, "south", wood="birch")
    F.wardrobe(14, g, -305, "south", wood="birch")
    for x, z in ((5, -289), (15, -289)):
        W.set(x, g, z, "potted_flowering_azalea_bush")
    L.label(10, g + 6, -296, "Queen's Bedchamber", "light_purple")
    R.check("queen's bedchamber", 6, g, -297)
    # The Royal Bath: a raised marble pool.
    for x in range(-15, -1):
        for z in range(-281, -273):
            edge = x in (-15, -2) or z in (-281, -274)
            W.set(x, g, z, "smooth_quartz" if edge else "water")
    for x in range(-15, -1, 3):
        W.set(x, g + 1, -281, "potted_fern")
    W.set(-16, g, -278, "white_wool")
    W.set(-16, g, -276, "white_wool")
    L.label(-8, g + 5, -277, "Royal Bath", "aqua")
    R.check("royal bath", 0, g, -278)
    R.lights(KX1 + 1, KZ1 + 1, KX2 - 1, KZ2 - 1, FLOORS[2], step=5)


def library_floor(R):
    W, F, L = R.W, R.F, R.L
    y = FLOORS[2]
    g = y + 1
    h = FLOORS[3] - y - 1
    # Library: the whole north half, shelves on every wall, stacks, reading desks, an enchanting nook.
    F.bookcase(KX1 + 2, g, KZ1 + 2, KX2 - 2, g + h - 2, KZ1 + 2)
    F.bookcase(KX1 + 2, g, KZ1 + 3, KX1 + 2, g + h - 2, -286)
    F.bookcase(KX2 - 2, g, KZ1 + 3, KX2 - 2, g + h - 2, -286)
    for z in (-302, -298, -294):
        F.bookcase(-13, g, z, -3, g + 3, z)
        F.bookcase(3, g, z, 13, g + 3, z)
    for x in (-10, -4, 4, 10):
        F.desk(x, g, -289, "south", wood="dark_oak")
    W.set(0, g, -300, "enchanting_table")
    W.set(0, g + 2, -291, "lantern")
    partition(W, KX1 + 2, -284, -2, -284, y, h)                            # library's south wall, west part
    L.label(0, g + 5, -296, "Royal Library", "aqua")
    R.check("royal library", 0, g, -288)
    # Treasury: a vault behind iron bars with an iron door that opens on pressure plates.
    for z in range(-283, -271):
        for yy in range(g, g + h):
            W.set(-6, yy, z, "iron_bars")
    W.set(-6, g, -278, "iron_door[half=lower,facing=east,hinge=left]")
    W.set(-6, g + 1, -278, "iron_door[half=upper,facing=east,hinge=left]")
    W.set(-6, g + 2, -278, "air")
    W.set(-5, g, -278, "stone_pressure_plate")
    W.set(-7, g, -278, "stone_pressure_plate")
    for x in range(KX1 + 2, -7):
        for z in range(-283, -271):
            if z == -278 and x > -10:
                continue
            n = (x * 7 + z * 3) % 10
            W.set(x, g, z, "gold_block" if n < 4 else "emerald_block" if n < 6 else "diamond_block" if n < 7 else "raw_gold_block")
            if n < 2:
                W.set(x, g + 1, z, "gold_block")
            elif n == 3:
                W.set(x, g + 1, z, "chest[facing=east]")
    L.label(-12, g + 5, -278, "Treasury", "gold")
    R.check("treasury vault", -9, g, -278)
    # Study in the antechamber by the stair.
    F.desk(0, g, -276, "south", wood="dark_oak")
    W.set(3, g, -281, "cartography_table")
    W.set(-3, g, -281, "chest[facing=south]")
    L.label(0, g + 4, -278, "Study", "gray")
    R.check("study", 2, g, -274)
    R.lights(KX1 + 1, KZ1 + 1, KX2 - 1, KZ2 - 1, FLOORS[3], step=5)


def council_floor(R):
    W, F, L = R.W, R.F, R.L
    y = FLOORS[3]
    g = y + 1
    cx, cz = 0, -296
    for x in range(-7, 8):                                                 # the round table
        for z in range(cz - 7, cz + 8):
            d = math.hypot(x, z - cz)
            if d <= 5.3:
                W.set(x, g, z, "dark_oak_slab[type=top]" if d > 1.5 else "gold_block")
            elif d <= 6.3:
                W.set(x, g, z, f"dark_oak_stairs[facing={face_of(x, z - cz)}]")
    W.set(cx, g + 1, cz, "lantern")
    colours = ["red", "blue", "yellow", "lime", "purple", "orange", "cyan", "magenta"]
    for i, x in enumerate(range(KX1 + 4, KX2 - 3, 4)):
        L.banner(x, g + 6, KZ1 + 2, [colours[i % 8], colours[i % 8], "yellow", colours[i % 8]])
    for z in range(-304, -286, 4):
        W.set(KX1 + 2, g, z, "cartography_table")
        W.set(KX2 - 2, g, z, "lectern[facing=west]")
    F.chandelier(cx, FLOORS[4], cz, drop=2)
    L.label(0, g + 5, -296, "Council Chamber", "blue")
    R.check("council chamber", 0, g, -287)
    for x in range(KX1 + 3, 5, 4):                                          # the map room, south-west
        W.set(x, g, -281, "cartography_table")
        W.set(x, g, -274, "barrel[facing=up]")
    L.label(-8, g + 4, -278, "Map Room", "gray")
    R.check("map room", -8, g, -277)
    R.lights(KX1 + 1, KZ1 + 1, KX2 - 1, KZ2 - 1, FLOORS[4], step=5)


def roof_and_spire(R):
    W, F, L = R.W, R.F, R.L
    y = FLOORS[4]
    g = y + 1
    for x in range(KX1 + 1, KX2):
        for z in range(KZ1 + 1, KZ2):
            if not in_stair_hall(x, z) and kd(x, z) >= 1:
                W.set(x, y, z, "polished_andesite" if (x + z) % 2 else "stone_bricks")
    # The spire: a lantern room (observatory) with windows on every side, then a tall pointed roof.
    sx1, sz1, sx2, sz2 = -7, -300, 7, -286
    for x in range(sx1, sx2 + 1):
        for z in range(sz1, sz2 + 1):
            edge = x in (sx1, sx2) or z in (sz1, sz2)
            for yy in range(g, g + 10):
                if edge:
                    win = (x not in (sx1, sx2) or z not in (sz1, sz2)) and (x + z) % 3 != 0 and 2 <= yy - g <= 7
                    W.set(x, yy, z, ("glass_pane[east=true,west=true]" if z in (sz1, sz2) else "glass_pane[north=true,south=true]")
                          if win else "polished_andesite" if x in (sx1, sx2) and z in (sz1, sz2) else "stone_bricks")
                else:
                    W.set(x, yy, z, "air")
            W.set(x, g + 10, z, "stone_bricks" if edge else "dark_oak_planks")
    for x in range(-1, 2):
        for yy in (g, g + 1, g + 2):
            W.set(x, yy, sz2, "air")
    for i in range(9):
        for x in range(sx1 - 1 + i, sx2 + 2 - i):
            for z in range(sz1 - 1 + i, sz2 + 2 - i):
                if x in (sx1 - 1 + i, sx2 + 1 - i) or z in (sz1 - 1 + i, sz2 + 1 - i):
                    for k in (0, 1):
                        W.set(x, g + 11 + 2 * i + k, z, "deepslate_tiles")
    tip = g + 11 + 18
    W.box(0, tip, -293, 0, tip + 5, -293, "gold_block")
    W.set(0, tip + 6, -293, "lightning_rod")
    R.L.flagpole(0, tip + 7, -293, "purple", h=6)
    for x, z in ((sx1, sz1), (sx2, sz1), (sx1, sz2), (sx2, sz2)):              # pinnacles
        W.box(x, g + 10, z, x, g + 13, z, "polished_andesite")
        W.set(x, g + 14, z, "lightning_rod")
    # Observatory: an armillary sphere and star charts.
    ox, oz = 0, -293
    W.set(ox, g, oz, "polished_deepslate")
    for a in range(0, 360, 30):
        W.set(ox + round(3 * math.cos(math.radians(a))), g + 3 + round(3 * math.sin(math.radians(a))), oz, "gold_block")
        W.set(ox, g + 3 + round(3 * math.sin(math.radians(a))), oz + round(3 * math.cos(math.radians(a))), "copper_block")
    W.box(ox, g + 1, oz, ox, g + 5, oz, "chain")
    for x in (sx1 + 1, sx2 - 1):
        W.set(x, g, sz1 + 1, "cartography_table")
        W.set(x, g, sz1 + 2, "lectern[facing=south]")
    W.set(0, g + 9, -293, "lantern[hanging=true]")
    L.label(0, g + 12, -285, "Observatory", "aqua")
    R.check("roof terrace", -12, g, -280)
    R.check("observatory", 3, g, -289)


def turrets(R):
    L = R.L
    for (cx, cz, door) in ((-22, -267, (0, 1)), (22, -267, (0, 1)), (-22, -309, (-1, 0)), (22, -309, (1, 0))):
        L.tower(cx, cz, 5, G2, 64, "purple", walks=(FLOORS[4],), door=door, floors_extra=tuple(FLOORS[1:4]),
                banded=True, foot=G2 - 6, name=f"keep turret ({cx}, {cz})")


def grounds(R):
    W, F, L = R.W, R.F, R.L
    g = G2 + 1
    grass = W.mix("grass_block*10,moss_block*1")
    for x in range(-52, 53):
        for z in range(-310, -252):
            if W.get(x, G2, z) == "minecraft:stone":
                W.set(x, G2, z, grass)
    R.pave(-52, -269, 52, -261, G2, "polished_andesite*2,stone_bricks*2,smooth_stone*1")      # front court
    R.pave(-3, -261, 3, -260, G2, "polished_andesite")
    for sx in (-8, 8):
        L.statue(sx, g, -265, facing="south", metal="gold_block", trim="diamond_block")
    for x in range(-48, 49, 8):
        if abs(x) > 10:
            L.lamp(x, g, -262, h=4)
    # The Queen's Garden (west): a hedged parterre round a domed pavilion, rose beds.
    px, pz = -36, -287
    R.hedge(-44, -305, -28, -270, g, gaps={(-36, -270), (-28, -287), (-36, -305)})
    R.pave(-37, -304, -35, -271, G2, "gravel")
    R.pave(-43, -288, -29, -286, G2, "gravel")
    flowers = ["rose_bush", "peony", "lilac"]
    for x in range(-42, -29):
        for z in range(-303, -271):
            if abs(x - px) > 5 or abs(z - pz) > 5:
                if (x + z) % 4 == 0 and W.get(x, G2, z) != "minecraft:gravel":
                    f = flowers[(x * 3 + z) % 3]
                    W.set(x, g, z, f"{f}[half=lower]")
                    W.set(x, g + 1, z, f"{f}[half=upper]")
    for dx in range(-4, 5):
        for dz in range(-4, 5):
            d = math.hypot(dx, dz)
            if d <= 4.3:
                W.set(px + dx, G2, pz + dz, "smooth_quartz")
                for y in range(g, g + 6):
                    W.set(px + dx, y, pz + dz, "air")
    for a in range(0, 360, 45):
        x, z = px + round(4 * math.cos(math.radians(a))), pz + round(4 * math.sin(math.radians(a)))
        W.box(x, g, z, x, g + 4, z, "quartz_pillar")
    W.disk(px, g + 5, pz, 4.6, "smooth_quartz")
    W.cone(px, g + 6, pz, 4.0, "white_concrete", "quartz_stairs", step=0.9, top="gold_block")
    F.chandelier(px, g + 5, pz, drop=1)
    W.set(px, g, pz, "water_cauldron[level=3]")
    for a in range(22, 360, 90):
        x, z = px + round(2.6 * math.cos(math.radians(a))), pz + round(2.6 * math.sin(math.radians(a)))
        W.set(x, g, z, f"quartz_stairs[facing={face_of(x - px, z - pz)}]")
    L.label(px, g + 11, pz, "Queen's Garden", "light_purple")
    R.check("queen's pavilion", px + 2, g, pz)
    # The Orangery (east): a glasshouse with orange trees in tubs; herb beds in front.
    ox1, oz1, ox2, oz2 = 36, -304, 52, -280
    for x in range(ox1, ox2 + 1):
        for z in range(oz1, oz2 + 1):
            edge = x in (ox1, ox2) or z in (oz1, oz2)
            W.set(x, G2, z, "polished_diorite" if (x + z) % 2 else "smooth_quartz")
            for y in range(g, g + 8):
                if edge:
                    pier = (x - ox1) % 4 == 0 and (z - oz1) % 4 == 0 or (x in (ox1, ox2) and z in (oz1, oz2))
                    W.set(x, y, z, "quartz_pillar" if pier else ("glass_pane[east=true,west=true]" if z in (oz1, oz2) else "glass_pane[north=true,south=true]")
                          if y > g else "smooth_quartz")
                else:
                    W.set(x, y, z, "air")
    for i in range(5):
        for x in range(ox1 + i, ox2 + 1 - i):
            for z in range(oz1, oz2 + 1):
                if x in (ox1 + i, ox2 - i):
                    W.set(x, g + 8 + i, z, "glass")
        if i == 4:
            for x in range(ox1 + 5, ox2 - 4):
                for z in range(oz1, oz2 + 1):
                    W.set(x, g + 12, z, "glass")
    for z in range(oz1, oz2 + 1):
        for x in range(ox1 + 1, ox2):
            pass
    for z in (oz1, oz2):
        for x in range(ox1 + 1, ox2):
            W.set(x, g + 8, z, "glass")
    for y in (g, g + 1, g + 2):
        for z in (-293, -292, -291):
            W.set(ox1, y, z, "air")
    for x in range(ox1 + 3, ox2 - 1, 4):
        for z in range(oz1 + 3, oz2 - 1, 5):
            W.set(x, g, z, "decorated_pot")
            W.set(x, g + 1, z, "flowering_azalea")
            W.disk(x, g + 3, z, 1.4, "flowering_azalea_leaves[persistent=true]")
            W.set(x, g + 2, z, "oak_log")
    L.label(44, g + 15, -292, "Orangery", "gold")
    R.check("orangery", 39, g, -292)
    for x in range(36, 53):                                                # herb beds
        for z in range(-277, -271):
            if (x + z) % 2 == 0 and 37 <= x <= 51:
                W.set(x, G2, z, "farmland[moisture=7]")
                W.set(x, g, z, ["wheat[age=7]", "carrots[age=7]", "beetroots[age=3]", "potatoes[age=7]"][(x // 3) % 4])
    L.label(44, g + 4, -274, "Herb Beds", "green")
