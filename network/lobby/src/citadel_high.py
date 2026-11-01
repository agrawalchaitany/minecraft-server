"""The High Castle (ground G2): the Great Keep, its front court and its gardens.

The keep is 61 x 55 with walls two thick and five levels (86, 110, 118, 126, 134):

  Ground (86, 24 high)  front range: Guard Hall | Entrance Hall | Stair Hall (enclosed, one door per floor)
                        behind it, through great doors on the axis: the Throne Room (37 x 37) with the Royal
                        Armoury (west) and the Treasury and its vault (east) either side
  First (110)           King's Bedchamber, King's Closet (a redstone iron door into the King's Stair, a hidden
                        turret that runs down to the dungeon), King's Study, the Long Gallery, the Queen's
                        Bedchamber and Solar; Royal Bath and Oratory along the front
  Second (118)          Royal Library | Council Chamber; Map Room and Scriptorium along the front
  Third (126)           the Grand Ballroom; its antechamber along the front
  Roof (134)            terrace, the spire's observatory, four corner turrets
"""
from __future__ import annotations

import math

from citadel import G1, G2
from citadel_lib import GLASS, STONE, LIGHT, face_of

KX1, KZ1, KX2, KZ2 = -30, -320, 30, -266           # outer faces; interior x -28..28, z -318..-268
FLOORS = [86, 110, 118, 126, 134]
IX1, IZ1, IX2, IZ2 = KX1 + 2, KZ1 + 2, KX2 - 2, KZ2 - 2
FRONT = -281                                        # wall between the front range (z -280..-268) and the rest
HALL = (16, -280, 28, -268)                         # the stair hall's interior
CORR = (-284, -282)                                 # the cross corridor on the upper floors
KS = (-35, -291)                                    # the King's Stair turret (secret)


def in_hall(x, z):
    return HALL[0] <= x <= HALL[2] and HALL[1] <= z <= HALL[3]


def kd(x, z):
    return min(x - KX1, KX2 - x, z - KZ1, KZ2 - z)


def wall(W, x1, z1, x2, z2, y1, y2, mat):
    for x in range(min(x1, x2), max(x1, x2) + 1):
        for z in range(min(z1, z2), max(z1, z2) + 1):
            for y in range(y1, y2 + 1):
                W.set(x, y, z, mat)


def gap(W, x1, z1, x2, z2, y1, y2):
    wall(W, x1, z1, x2, z2, y1, y2, "air")


def lightgrid(W, x1, z1, x2, z2, y, step=4, block="sea_lantern"):
    for x in range(x1 + 1, x2, step):
        for z in range(z1 + 1, z2, step):
            W.set(x, y, z, block)


def build(R):
    keep_shell(R)
    stair_hall(R)
    ground_floor(R)
    throne_room(R)
    first_floor(R)
    second_floor(R)
    third_floor(R)
    roof_and_spire(R)
    turrets(R)
    grounds(R)


# ===================================================================== shell
def keep_shell(R):
    W, L = R.W, R.L
    top = FLOORS[-1]
    cx, cz = (KX1 + KX2) / 2, (KZ1 + KZ2) / 2
    for x in range(KX1 - 1, KX2 + 2):
        for z in range(KZ1 - 1, KZ2 + 2):
            d = kd(x, z)
            if d < 0:
                for fl in FLOORS[1:-1]:
                    W.set(x, fl, z, f"stone_brick_stairs[facing={face_of(-(x - cx), -(z - cz))},half=top]")
                W.set(x, top - 1, z, f"stone_brick_stairs[facing={face_of(-(x - cx), -(z - cz))},half=top]")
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
                    if not (in_hall(x, z) and fl > G2):
                        W.set(x, fl, z, "polished_andesite" if fl in (G2, top) else "dark_oak_planks")
    for k in range(KX1 + 3, KX2 - 2, 6):                         # pilasters
        for z in (KZ1 - 1, KZ2 + 1):
            for y in range(G2 + 1, top - 1):
                if y not in FLOORS:
                    W.set(k, y, z, "polished_andesite")
    for k in range(KZ1 + 3, KZ2 - 2, 6):
        for x in (KX1 - 1, KX2 + 1):
            for y in range(G2 + 1, top - 1):
                if y not in FLOORS:
                    W.set(x, y, k, "polished_andesite")
    # Windows through both wall layers on every floor (the throne room's are tall).
    for fl, nxt in zip(FLOORS[:-1], FLOORS[1:]):
        h = nxt - fl
        y0, hh = (fl + 4, h - 8) if h > 10 else (fl + 2, 3)
        for u in range(KX1 + 5, KX2 - 4, 5):
            for z, z2 in ((KZ1, KZ1 + 1), (KZ2, KZ2 - 1)):
                if fl == G2 and z == KZ2 and abs(u) < 6:
                    continue                                          # the portal
                if fl == G2 and z == KZ1 and abs(u) < 12:
                    continue                                          # behind the throne
                if z == KZ2 and u + 1 >= HALL[0]:
                    continue                                          # the stair hall
                for k in (0, 1):
                    for y in range(y0, y0 + hh):
                        W.set(u + k, y, z, "glass_pane")
                        W.set(u + k, y, z2, "air")
                    W.set(u + k, y0 + hh, z, "chiseled_stone_bricks")
        for u in range(KZ1 + 5, KZ2 - 4, 5):
            for x, x2 in ((KX1, KX1 + 1), (KX2, KX2 - 1)):
                if x == KX1 and KS[1] - 3 <= u + 1 and u <= KS[1] + 3:
                    continue                                          # the King's Stair turret
                for k in (0, 1):
                    for y in range(y0, y0 + hh):
                        W.set(x, y, u + k, "glass_pane")
                        W.set(x2, y, u + k, "air")
                    W.set(x, y0 + hh, u + k, "chiseled_stone_bricks")
    # The great portal on the south front.
    for x in range(-3, 4):
        for z in (KZ2, KZ2 - 1):
            for y in range(G2 + 1, G2 + 8 - (1 if abs(x) == 3 else 0)):
                W.set(x, y, z, "air")
        W.set(x, G2 + 8, KZ2, "chiseled_stone_bricks")
    for x in (-4, 4):
        for y in range(G2 + 1, G2 + 9):
            W.set(x, y, KZ2 + 1, "quartz_pillar")
    for x in range(-4, 5):
        W.set(x, G2 + 9, KZ2 + 1, "chiseled_quartz_block")
        for y in range(G2 + 10, G2 + 16):
            W.set(x, y, KZ2 + 1, "red_wool" if abs(x) < 4 else "gold_block")
    W.set(0, G2 + 13, KZ2 + 1, "diamond_block")
    L.label(0, G2 + 18, KZ2 + 2, "The Great Keep", "gold")


# ===================================================================== the stair hall
def stair_hall(R):
    """An enclosed stair hall in the front range: per floor two broad flights rising east then west between
    a solid wall, stone landings at both ends, one door per floor. Nothing of it shows in the rooms."""
    W, L = R.W, R.L
    x1, z1, x2, z2 = HALL
    top = FLOORS[-1]
    wall(W, x1 - 1, z1 - 1, x2, z1 - 1, G2 + 1, top + 4, L.stone)      # north wall
    wall(W, x1 - 1, z1 - 1, x1 - 1, z2, G2 + 1, top + 4, L.stone)      # west wall
    gap(W, x1, z1, x2, z2, G2 + 1, top + 4)
    north = range(z1, z1 + 5)                                          # lane for the flight east
    south = range(z2 - 4, z2 + 1)                                      # lane for the flight west
    fx1, fx2 = x1 + 3, x1 + 6                                          # flights over x 19..22
    for fl in range(G2, top, 8):
        for x in range(x1, fx1):
            for z in range(z1, z2 + 1):
                W.set(x, fl, z, "smooth_quartz" if fl > G2 else "polished_andesite")
        for i in range(4):
            for z in north:
                W.set(fx1 + i, fl + 1 + i, z, "quartz_stairs[facing=east]")
                if i:
                    W.set(fx1 + i, fl + i, z, "polished_andesite")
        for x in range(fx2 + 1, x2 + 1):
            for z in range(z1, z2 + 1):
                W.set(x, fl + 4, z, "smooth_quartz")
        for i in range(4):
            for z in south:
                W.set(fx2 - i, fl + 5 + i, z, "quartz_stairs[facing=west]")
                W.set(fx2 - i, fl + 4 + i, z, "polished_andesite")
        for x in range(fx1, fx2 + 1):                                  # the wall between the flights
            for z in range(z1 + 5, z2 - 4):
                for y in range(fl + 1, fl + 9):
                    W.set(x, y, z, L.stone)
        for z in (z1 + 1, (z1 + z2) // 2, z2 - 1):                     # lights in the walls
            W.set(x2 + 1, fl + 3, z, "sea_lantern")
            W.set(x2 + 1, fl + 7, z, "sea_lantern")
        W.set(x1 - 1, fl + 6, z2 - 2, "sea_lantern")
    for x in range(x1, fx1):
        for z in range(z1, z2 + 1):
            W.set(x, top, z, "smooth_quartz")
    # Doors: from the entrance hall on the ground floor, onto the corridor above, onto the roof.
    gap(W, x1 - 1, -276, x1 - 1, -274, G2 + 1, G2 + 3)
    W.set(x1 - 1, G2 + 4, -275, "chiseled_stone_bricks")
    for fl in FLOORS[1:]:
        gap(W, x1, z1 - 1, x1 + 2, z1 - 1, fl + 1, fl + 3)
        W.set(x1 + 1, fl + 4, z1 - 1, "chiseled_stone_bricks")
    # A roof over the stair hall where it rises above the terrace.
    for x in range(x1 - 1, x2 + 3):
        for z in range(z1 - 1, z2 + 3):
            W.set(x, top + 5, z, "stone_bricks")
    for i in range(7):
        for x in range(x1 - 2 + i, x2 + 4 - i):
            for z in range(z1 - 2 + i, z2 + 4 - i):
                if x in (x1 - 2 + i, x2 + 3 - i) or z in (z1 - 2 + i, z2 + 3 - i):
                    W.set(x, top + 6 + i, z, "deepslate_tiles")
    L.label(x1 + 1, G2 + 5, -275, "Grand Staircase", "yellow")
    R.check("grand staircase top", x1 + 1, top + 1, (z1 + z2) // 2)
    R.check("grand staircase half-landing", x2 - 1, G2 + 5, (z1 + z2) // 2)


# ===================================================================== ground floor
def ground_floor(R):
    W, F, L = R.W, R.F, R.L
    g = G2 + 1
    top = FLOORS[1] - 1
    st = L.stone
    wall(W, IX1, FRONT, HALL[0] - 2, FRONT, g, top, st)              # front range | throne room and wings
    wall(W, -16, FRONT + 1, -16, IZ2, g, top, st)                     # guard hall | entrance hall
    wall(W, -19, IZ1, -19, FRONT - 1, g, top, st)                     # armoury | throne room
    wall(W, 19, IZ1, 19, FRONT - 1, g, top, st)                       # throne room | treasury
    wall(W, 20, FRONT, IX2, FRONT, g, top, st)
    # Great doors from the entrance hall into the throne room, on the axis.
    for x in range(-3, 4):
        gap(W, x, FRONT, x, FRONT, g, g + 10 - (1 if abs(x) == 3 else 0))
        W.set(x, g + 11, FRONT, "chiseled_quartz_block")
    for x in (-4, 4):
        for z in (FRONT - 1, FRONT + 1):
            W.box(x, g, z, x, g + 11, z, "quartz_pillar")
    for x in range(-4, 5):
        for y in range(g + 13, g + 19):
            W.set(x, y, FRONT + 1, "purple_wool" if abs(x) < 4 else "gold_block")
    W.set(0, g + 16, FRONT + 1, "diamond_block")
    # The Entrance Hall.
    for x in range(-15, HALL[0] - 1):
        for z in range(FRONT + 1, IZ2 + 1):
            W.set(x, G2, z, "polished_diorite" if (x // 3 + z // 3) % 2 else "polished_andesite")
    F.rug(-2, FRONT + 1, 2, IZ2, g, "yellow", "red")
    for sx in (-10, 10):
        L.statue(sx, g, -277, facing="south", metal="iron_block", trim="gold_block")
    for x in (-13, -7, 7, 12):
        L.banner(x, g + 14, FRONT + 1, ["red", "red", "yellow", "red", "red"])
    F.chandelier(0, FLOORS[1], -274, drop=12)
    lightgrid(W, -15, FRONT + 1, 14, IZ2, FLOORS[1], step=3)
    gap(W, -16, -276, -16, -274, g, g + 2)                            # into the guard hall
    L.label(0, g + 6, -272, "Entrance Hall", "gold")
    R.check("keep entrance hall", 0, g, -273)
    # The Guard Hall, with the stair turret down to the dungeon.
    F.long_table(-26, -278, -20, -278, g, wood="spruce")
    F.fireplace(IX1, g, -272, "east", height=8, stone="stone_bricks")
    for z in (-279, -269):
        W.set(-17, g, z, "chest[facing=west]")
    lightgrid(W, IX1, FRONT + 1, -17, IZ2, FLOORS[1], step=3)
    gap(W, -24, FRONT, -22, FRONT, g, g + 3)                          # into the armoury
    L.label(-22, g + 6, -272, "Guard Hall", "gray")
    R.check("guard hall", -26, g, -275)
    # The Royal Armoury (west wing): a line of armoured knights, weapon racks, a smithing corner.
    gap(W, -19, -300, -19, -298, g, g + 3)
    for z in range(-314, -284, 6):
        L.statue(-26, g, z, facing="east", metal="iron_block" if z % 12 else "gold_block", trim="diamond_block")
    for z in range(-316, -283, 2):
        W.set(-21, g, z, "barrel[facing=up]")
        W.set(-21, g + 1, z, "lightning_rod")
    for z in (-317, -283):
        W.set(-24, g, z, "anvil[facing=east]")
        W.set(-22, g, z, "grindstone[face=floor,facing=east]")
    for z in range(-316, -284, 5):
        L.banner(IX1, g + 15, z, ["gray", "red", "gray", "red", "gray"])
    lightgrid(W, IX1, IZ1, -20, FRONT - 1, FLOORS[1], step=3)
    for z in range(-316, -284, 4):
        W.set(-20, g + 8, z, "sea_lantern")
    L.label(-24, g + 12, -300, "Royal Armoury", "gray")
    R.check("royal armoury", -23, g, -300)
    # The Treasury (east wing): the Jewel House in front, the vault behind bars at the back.
    for z in (-300, -299, -298):
        W.set(19, g, z, "iron_door[half=lower,facing=east,hinge=left]")
        W.set(19, g + 1, z, "iron_door[half=upper,facing=east,hinge=left]")
        W.set(18, g, z, "stone_pressure_plate")
        W.set(20, g, z, "stone_pressure_plate")
    for z, block in ((-294, "diamond_block"), (-289, "emerald_block"), (-284, "gold_block")):   # the crown jewels
        for x in (23, 26):
            W.set(x, g, z, "polished_diorite")
            W.set(x, g + 1, z, block)
            W.set(x, g + 2, z, "end_rod[facing=up]")
    W.set(24, g, -287, "lectern[facing=west]")
    wall(W, 20, -303, IX2, -303, g, g + 5, "iron_bars")
    W.set(24, g, -303, "iron_door[half=lower,facing=south,hinge=left]")
    W.set(24, g + 1, -303, "iron_door[half=upper,facing=south,hinge=left]")
    W.set(24, g + 2, -303, "iron_bars")
    W.set(24, g, -302, "stone_pressure_plate")
    W.set(24, g, -304, "stone_pressure_plate")
    for x in range(20, IX2 + 1):
        for z in range(IZ1, -304):
            n = (x * 7 + z * 3) % 10
            W.set(x, g, z, "gold_block" if n < 4 else "emerald_block" if n < 6 else "diamond_block" if n < 7 else "raw_gold_block")
            if n < 2:
                W.set(x, g + 1, z, "gold_block")
            elif n == 3:
                W.set(x, g + 1, z, "chest[facing=south]")
    for x in range(22, 28, 2):
        W.set(x, g, -305, "air")
    lightgrid(W, 20, IZ1, IX2, FRONT - 1, FLOORS[1], step=3)
    for z in range(-316, -284, 4):
        W.set(19, g + 8, z, "sea_lantern")
    L.label(24, g + 10, -295, "Treasury", "gold")
    R.check("treasury jewel house", 22, g, -292)
    R.check("treasury vault", 24, g, -306)


def throne_room(R):
    """The Throne Room: 37 x 37 and 24 high, blue and gold, a stepped apse dais against the north wall."""
    W, F, L = R.W, R.F, R.L
    y = G2
    g = y + 1
    top = FLOORS[1] - 1
    x1, z1, x2, z2 = -18, IZ1, 18, FRONT - 1
    c = (z1 + z2) // 2
    for x in range(x1, x2 + 1):                                        # mosaic floor in rings
        for z in range(z1, z2 + 1):
            d = math.hypot(x, z - c)
            ring = int(d) % 6
            W.set(x, y, z, ["polished_diorite", "lapis_block", "polished_diorite", "gold_block", "polished_diorite", "quartz_block"][ring]
                  if d < 12 else "polished_diorite" if (x + z) % 2 else "polished_andesite")
    # Lining on every wall face: lapis with gold bands, quartz pilasters, keeping windows and doors.
    faces = [(x, z1 - 1) for x in range(x1, x2 + 1)] + [(x, z2 + 1) for x in range(x1, x2 + 1)] + \
            [(x1 - 1, z) for z in range(z1, z2 + 1)] + [(x2 + 1, z) for z in range(z1, z2 + 1)]
    for (x, z) in faces:
        for yy in range(g, top + 1):
            cur = W.get(x, yy, z) or ""
            if "glass" in cur or "door" in cur or cur in ("minecraft:air", ""):
                continue
            pil = (x + z) % 6 == 0
            W.set(x, yy, z, "quartz_pillar" if pil else "gold_block" if (yy - g) % 6 == 5 else "lapis_block")
    cz = z1                                                            # the apse dais and the throne
    for step, r in enumerate((10, 7.5, 5)):
        for x in range(-11, 12):
            for z in range(cz, cz + 12):
                d = math.hypot(x, z - cz)
                if d <= r:
                    if d > r - 1:
                        W.set(x, g + step, z, f"quartz_stairs[facing={face_of(-x, cz - z) if (x, z) != (0, cz) else 'north'}]")
                    else:
                        W.set(x, g + step, z, "gold_block" if step == 2 else "polished_diorite")
    W.set(0, g + 3, cz + 1, "quartz_stairs[facing=north]")
    for x in (-1, 1):
        W.set(x, g + 3, cz + 1, "gold_block")
        W.set(x, g + 4, cz + 1, "gold_block")
    for yy in range(g + 3, g + 10):
        W.set(0, yy, cz, "gold_block" if yy > g + 7 else "red_wool")
    W.set(0, g + 9, cz, "diamond_block")
    for dx in range(-9, 10):                                           # a gold sunburst on the north wall
        for dy in range(-9, 10):
            d = math.hypot(dx, dy)
            if 4.5 <= d <= 9.3:
                a = math.degrees(math.atan2(dy, dx)) % 30
                W.set(dx, g + 12 + dy, z1 - 1, "gold_block" if a < 15 else "yellow_concrete" if d < 7 else "orange_concrete")
    for x in range(-5, 6):                                             # canopy of state hung from the wall
        for z in (cz, cz + 1, cz + 2, cz + 3):
            W.set(x, g + 15, z, "blue_wool" if abs(x) < 5 and z < cz + 3 else "gold_block")
    for z in range(z1 + 14, z2 - 1, 2):                                # the court's benches
        W.set(x1 + 1, g, z, "dark_oak_stairs[facing=west]")
        W.set(x2 - 1, g, z, "dark_oak_stairs[facing=east]")
    F.rug(-1, cz + 11, 1, z2, g, "yellow", "red")
    # Light: a great crown chandelier, four lesser ones, a starry ceiling dense with lights, sconces low and
    # high on every wall, and glowing candelabra down the aisle.
    for (cxl, czl, r, drop) in ((0, c, 5, 10), (-10, c - 9, 3, 8), (10, c - 9, 3, 8), (-10, c + 9, 3, 8), (10, c + 9, 3, 8)):
        W.box(cxl, g + drop + 2, czl, cxl, top, czl, "iron_chain")
        for a in range(0, 360, 30 if r > 3 else 45):
            x, z = cxl + round(r * math.cos(math.radians(a))), czl + round(r * math.sin(math.radians(a)))
            W.box(x, g + drop + 2, z, x, top, z, "iron_chain")
            W.set(x, g + drop + 1, z, "lantern[hanging=true]")
        W.disk(cxl, g + drop + 2, czl, r + 0.3, "gold_block", ring=0.8)
        W.set(cxl, g + drop, czl, "sea_lantern")
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            n = (x * 37 + z * 17) % 13
            W.set(x, FLOORS[1], z, "sea_lantern" if n == 0 else "gold_block" if n == 7 else "lapis_block")
    for (x, z) in faces:
        if (x + z) % 4 == 0:
            for yy in (g + 5, g + 13, g + 20):
                cur = W.get(x, yy, z) or ""
                if "glass" not in cur and "door" not in cur and cur not in ("minecraft:air", ""):
                    W.set(x, yy, z, "sea_lantern")
    for z in range(cz + 13, z2, 4):
        for x in (-3, 3):
            W.set(x, g, z, "polished_diorite")
            W.set(x, g + 1, z, "end_rod[facing=up]")
    L.label(0, g + 20, c, "Throne Room", "gold")
    R.check("throne room", -8, g, c)
    R.check("throne dais", 2, g + 3, cz + 2)


# ===================================================================== upper floors
def floor_plan(R, fl):
    """Corridor across the floor (z -284..-282), the wall north of it, the front range's wall south of it."""
    W, L = R.W, R.L
    h = next(f for f in FLOORS if f > fl) - fl - 1
    wall(W, IX1, CORR[0] - 1, IX2, CORR[0] - 1, fl + 1, fl + h, L.stone)
    wall(W, IX1, CORR[1] + 1, HALL[0] - 2, CORR[1] + 1, fl + 1, fl + h, L.stone)
    for x in range(IX1, IX2 + 1):
        for z in range(CORR[0], CORR[1] + 1):
            W.set(x, fl + 1, z, "red_carpet" if CORR[0] < z < CORR[1] else "yellow_carpet")
    for x in range(IX1 + 2, IX2 - 1, 4):
        W.set(x, fl + h + 1, (CORR[0] + CORR[1]) // 2, "sea_lantern")
    return h


def door_in(W, x, z, y, along, width=1):
    for k in range(-(width // 2), width - width // 2):
        xx, zz = (x + k, z) if along == "x" else (x, z + k)
        gap(W, xx, zz, xx, zz, y + 1, y + 3)
        W.set(xx, y + 4, zz, "chiseled_stone_bricks")


def first_floor(R):
    W, F, L = R.W, R.F, R.L
    fl = FLOORS[1]
    g = fl + 1
    h = floor_plan(R, fl)
    st = L.stone
    # Partitions of the royal apartments.
    wall(W, -9, IZ1, -9, CORR[0] - 2, g, fl + h, st)            # king's rooms | long gallery
    wall(W, 9, IZ1, 9, CORR[0] - 2, g, fl + h, st)              # long gallery | queen's rooms
    wall(W, IX1, -297, -10, -297, g, fl + h, st)                 # king's bedchamber | closet and study
    wall(W, -20, -296, -20, CORR[0] - 2, g, fl + h, st)          # closet | study
    wall(W, 10, -297, IX2, -297, g, fl + h, st)                  # queen's bedchamber | solar
    wall(W, -11, CORR[1] + 2, -11, IZ2, g, fl + h, st)           # bath | oratory
    for (x, z, al) in ((-15, CORR[0] - 1, "x"), (0, CORR[0] - 1, "x"), (19, CORR[0] - 1, "x"),
                       (-14, -297, "x"), (-24, -297, "x"), (-20, -291, "z"), (-9, -306, "z"), (9, -306, "z"),
                       (19, -297, "x"), (-20, CORR[1] + 1, "x"), (1, CORR[1] + 1, "x")):
        door_in(W, x, z, fl, al, width=3 if (x, z) == (0, CORR[0] - 1) else 1)
    # King's Bedchamber: a four-poster bed under a canopy, a fireplace, wardrobes, a desk, armchairs.
    F.rug(-26, -316, -12, -299, g, "purple", "magenta")
    F.double_bed(-19, g, -313, "north", "purple")
    for px, pz in ((-21, -315), (-17, -315), (-21, -311), (-17, -311)):
        W.set(px, g, pz, "gold_block")
        W.box(px, g + 1, pz, px, g + 3, pz, "dark_oak_fence")
    W.box(-21, g + 4, -315, -17, g + 4, -311, "purple_wool")
    for nx in (-22, -16):
        W.set(nx, g, -314, "dark_oak_slab[type=top]")
        W.set(nx, g + 1, -314, "candle[candles=3,lit=true]")
    F.fireplace(IX1, g, -306, "east", height=6)
    F.sofa(-25, g, -301, "south", length=3, wood="dark_oak")
    F.wardrobe(-12, g, -317, "south", wood="dark_oak")
    F.desk(-12, g, -302, "west", wood="dark_oak")
    F.chandelier(-19, fl + h + 1, -306, drop=2)
    lightgrid(W, IX1, IZ1, -10, -298, fl + h + 1, step=3)
    L.label(-19, g + 5, -306, "King's Bedchamber", "light_purple")
    R.check("king's bedchamber", -14, g, -306)
    # The King's Closet: robes and chests; behind the panelling, a redstone iron door into the King's Stair.
    for z in range(-295, -286, 2):
        F.wardrobe(-21, g, z, "west", wood="dark_oak")
    W.set(-27, g, -295, "chest[facing=east]")
    W.set(-27, g, -287, "chest[facing=east]")
    ksx, ksz = KS
    gap(W, KX1, ksz, KX1 + 1, ksz, g, g + 1)                        # the doorway through the keep wall
    W.set(KX1 + 1, g, ksz, "iron_door[half=lower,facing=west,hinge=left]")
    W.set(KX1 + 1, g + 1, ksz, "iron_door[half=upper,facing=west,hinge=left]")
    W.set(KX1 + 1, g + 2, ksz, "polished_andesite")                # the block the lever powers
    W.set(KX1 + 2, g + 2, ksz, "lever[face=wall,facing=east,powered=false]")   # flip it to open the door
    W.set(KX1, g, ksz, "stone_pressure_plate")                       # on the stair side, a plate opens it
    for z in range(-295, -286):
        if z != ksz:
            for y in range(g, g + 4):
                W.set(IX1, y, z, "bookshelf" if (y + z) % 3 else "chiseled_bookshelf[facing=east]")
    lightgrid(W, IX1, -296, -21, CORR[0] - 2, fl + h + 1, step=3)
    L.label(-24, g + 4, -291, "King's Closet", "light_purple")
    R.check("king's closet", -24, g, -291)
    # The King's Study.
    F.desk(-15, g, -293, "south", wood="dark_oak")
    F.bookcase(-19, g, -296, -19, g + 3, -287)
    W.set(-11, g, -295, "cartography_table")
    W.set(-11, g, -288, "potted_fern")
    lightgrid(W, -19, -296, -10, CORR[0] - 2, fl + h + 1, step=3)
    L.label(-15, g + 4, -290, "King's Study", "gray")
    # The Long Gallery: portraits (banners) between the windows, statues, benches.
    for z in range(IZ1 + 2, CORR[0] - 2, 4):
        L.banner(-8, g + 4, z, [["red", "blue", "green", "purple"][(z // 4) % 4]] * 2 + ["yellow"])
        L.banner(8, g + 4, z, [["blue", "red", "purple", "green"][(z // 4) % 4]] * 2 + ["yellow"])
    for z in range(IZ1 + 3, CORR[0] - 2, 8):
        W.set(-2, g, z, "dark_oak_stairs[facing=west]")
        W.set(2, g, z, "dark_oak_stairs[facing=east]")
    F.rug(-3, IZ1, 3, CORR[0] - 2, g, "red", "red")
    lightgrid(W, -8, IZ1, 8, CORR[0] - 2, fl + h + 1, step=2)
    L.label(0, g + 5, -302, "Long Gallery", "gold")
    R.check("long gallery", 0, g, -300)
    # The Queen's Bedchamber and Solar.
    F.rug(12, -316, 26, -299, g, "pink", "magenta")
    F.double_bed(19, g, -313, "north", "pink")
    for px, pz in ((17, -315), (21, -315), (17, -311), (21, -311)):
        W.set(px, g, pz, "gold_block")
        W.box(px, g + 1, pz, px, g + 3, pz, "birch_fence")
    W.box(17, g + 4, -315, 21, g + 4, -311, "pink_wool")
    W.set(26, g, -306, "birch_slab[type=top]")
    W.set(26, g + 1, -306, "flower_pot")
    W.set(26, g, -305, "jukebox")
    F.wardrobe(12, g, -317, "south", wood="birch")
    F.chandelier(19, fl + h + 1, -306, drop=2)
    lightgrid(W, 10, IZ1, IX2, -298, fl + h + 1, step=3)
    L.label(19, g + 5, -306, "Queen's Bedchamber", "light_purple")
    R.check("queen's bedchamber", 14, g, -306)
    for x in range(12, 27, 4):                                        # the solar: sofas and plants in the sun
        F.sofa(x, g, -295, "north", length=2, wood="birch")
        W.set(x, g, -288, "potted_flowering_azalea_bush")
    lightgrid(W, 10, -296, IX2, CORR[0] - 2, fl + h + 1, step=3)
    L.label(19, g + 4, -291, "Queen's Solar", "light_purple")
    R.check("queen's solar", 19, g, -291)
    # Along the front: the Royal Bath and the Oratory.
    for x in range(-26, -13):
        for z in range(-278, -270):
            edge = x in (-26, -14) or z in (-278, -271)
            W.set(x, g, z, "smooth_quartz" if edge else "water")
    lightgrid(W, IX1, CORR[1] + 2, -12, IZ2, fl + h + 1, step=3)
    L.label(-20, g + 4, -274, "Royal Bath", "aqua")
    R.check("royal bath", -20, g, -269)
    for z in range(-277, -270, 2):
        for x in list(range(-8, -2)) + list(range(3, 9)):
            W.set(x, g, z, "dark_oak_stairs[facing=north]") if x % 2 == 0 else None
    W.box(-2, g, IZ2 - 1, 2, g, IZ2 - 1, "gold_block")
    W.set(0, g + 1, IZ2 - 1, "candle[candles=4,lit=true]")
    lightgrid(W, -10, CORR[1] + 2, HALL[0] - 2, IZ2, fl + h + 1, step=3)
    L.label(1, g + 4, -274, "Royal Oratory", "light_purple")
    R.check("royal oratory", 1, g, -278)


def second_floor(R):
    W, F, L = R.W, R.F, R.L
    fl = FLOORS[2]
    g = fl + 1
    h = floor_plan(R, fl)
    st = L.stone
    wall(W, 0, IZ1, 0, CORR[0] - 2, g, fl + h, st)               # library | council chamber
    wall(W, -11, CORR[1] + 2, -11, IZ2, g, fl + h, st)
    for (x, z, al, w) in ((-14, CORR[0] - 1, "x", 3), (14, CORR[0] - 1, "x", 3), (-20, CORR[1] + 1, "x", 1),
                          (1, CORR[1] + 1, "x", 1)):
        door_in(W, x, z, fl, al, width=w)
    # The Royal Library: shelves on every wall to the ceiling, stacks, reading desks, an enchanting nook.
    F.bookcase(IX1, g, IZ1, -1, g + h - 2, IZ1)
    F.bookcase(IX1, g, IZ1 + 1, IX1, g + h - 2, CORR[0] - 2)
    F.bookcase(-1, g, IZ1 + 1, -1, g + h - 2, -292)
    for z in range(IZ1 + 4, -290, 4):
        F.bookcase(-24, g, z, -6, g + 3, z)
    for x in (-24, -18, -12, -6):
        F.desk(x, g, -288, "south", wood="dark_oak")
    W.set(-4, g, -289, "enchanting_table")
    F.chandelier(-14, fl + h + 1, -302, drop=2)
    lightgrid(W, IX1, IZ1, -1, CORR[0] - 2, fl + h + 1, step=3)
    L.label(-14, g + 5, -300, "Royal Library", "aqua")
    R.check("royal library", -14, g, -288)
    # The Council Chamber: a round table under a chandelier, the arms of every house on the walls.
    ccx, ccz = 14, -302
    for x in range(ccx - 8, ccx + 9):
        for z in range(ccz - 8, ccz + 9):
            d = math.hypot(x - ccx, z - ccz)
            if d <= 6.3:
                W.set(x, g, z, "dark_oak_slab[type=top]" if d > 1.5 else "gold_block")
            elif d <= 7.3:
                W.set(x, g, z, f"dark_oak_stairs[facing={face_of(x - ccx, z - ccz)}]")
    colours = ["red", "blue", "yellow", "lime", "purple", "orange", "cyan", "magenta"]
    for i, x in enumerate(range(3, IX2, 4)):
        L.banner(x, g + 5, IZ1, [colours[i % 8], colours[i % 8], "yellow", colours[i % 8]])
    F.chandelier(ccx, fl + h + 1, ccz, drop=2)
    lightgrid(W, 1, IZ1, IX2, CORR[0] - 2, fl + h + 1, step=3)
    L.label(ccx, g + 5, -290, "Council Chamber", "blue")
    R.check("council chamber", 14, g, -290)
    # Along the front: the Map Room and the Scriptorium.
    for x in range(-26, -12, 3):
        W.set(x, g, -277, "cartography_table")
        W.set(x, g, -270, "lectern[facing=north]")
    lightgrid(W, IX1, CORR[1] + 2, -12, IZ2, fl + h + 1, step=3)
    L.label(-20, g + 4, -274, "Map Room", "gray")
    R.check("map room", -20, g, -273)
    for x in range(-8, 13, 4):
        F.desk(x, g, -276, "south", wood="spruce")
    lightgrid(W, -10, CORR[1] + 2, HALL[0] - 2, IZ2, fl + h + 1, step=3)
    L.label(1, g + 4, -273, "Scriptorium", "gray")
    R.check("scriptorium", 1, g, -272)


def third_floor(R):
    W, F, L = R.W, R.F, R.L
    fl = FLOORS[3]
    g = fl + 1
    h = floor_plan(R, fl)
    for x in (-14, 0, 14):
        door_in(W, x, CORR[0] - 1, fl, "x", width=3)
    door_in(W, -5, CORR[1] + 1, fl, "x", width=3)
    # The Grand Ballroom: a checkered floor, a musicians' stage, chandeliers, mirrors of glass.
    for x in range(IX1, IX2 + 1):
        for z in range(IZ1, CORR[0] - 1):
            W.set(x, fl, z, "polished_diorite" if (x + z) % 2 else "polished_blackstone")
    for x in range(-10, 11):
        for z in range(IZ1, IZ1 + 4):
            W.set(x, g, z, "dark_oak_planks")
    for x in range(-8, 9, 4):
        W.set(x, g + 1, IZ1 + 1, "note_block")
    W.set(0, g + 1, IZ1 + 2, "jukebox")
    for (x, z) in ((-18, -310), (0, -310), (18, -310), (-18, -294), (0, -294), (18, -294)):
        F.chandelier(x, fl + h + 1, z, drop=2)
    for z in range(IZ1 + 2, CORR[0] - 2, 4):
        for x in (IX1, IX2):
            W.set(x, g + 1, z, "tinted_glass")
            W.set(x, g + 2, z, "tinted_glass")
    lightgrid(W, IX1, IZ1, IX2, CORR[0] - 2, fl + h + 1, step=3)
    L.label(0, g + 5, -302, "Grand Ballroom", "gold")
    R.check("grand ballroom", 0, g, -300)
    for x in range(-24, 12, 6):                                       # the antechamber: refreshment tables
        F.long_table(x, -275, x + 3, -275, g, wood="dark_oak", cloth="white")
    lightgrid(W, IX1, CORR[1] + 2, HALL[0] - 2, IZ2, fl + h + 1, step=3)
    L.label(-5, g + 4, -273, "Ballroom Antechamber", "gray")
    R.check("ballroom antechamber", -5, g, -272)


def roof_and_spire(R):
    W, F, L = R.W, R.F, R.L
    y = FLOORS[4]
    g = y + 1
    for x in range(KX1 + 1, KX2):
        for z in range(KZ1 + 1, KZ2):
            if not in_hall(x, z) and kd(x, z) >= 1:
                W.set(x, y, z, "polished_andesite" if (x + z) % 2 else "stone_bricks")
    sx1, sz1, sx2, sz2 = -9, -304, 9, -286
    for x in range(sx1, sx2 + 1):
        for z in range(sz1, sz2 + 1):
            edge = x in (sx1, sx2) or z in (sz1, sz2)
            for yy in range(g, g + 11):
                if edge:
                    win = (x not in (sx1, sx2) or z not in (sz1, sz2)) and (x + z) % 3 != 0 and 2 <= yy - g <= 8
                    W.set(x, yy, z, "glass_pane" if win else "polished_andesite" if x in (sx1, sx2) and z in (sz1, sz2) else "stone_bricks")
                else:
                    W.set(x, yy, z, "air")
            W.set(x, g + 11, z, "stone_bricks" if edge else "dark_oak_planks")
    gap(W, -1, sz2, 1, sz2, g, g + 2)
    for i in range(11):
        for x in range(sx1 - 1 + i, sx2 + 2 - i):
            for z in range(sz1 - 1 + i, sz2 + 2 - i):
                if x in (sx1 - 1 + i, sx2 + 1 - i) or z in (sz1 - 1 + i, sz2 + 1 - i):
                    for k in (0, 1):
                        W.set(x, g + 12 + 2 * i + k, z, "deepslate_tiles")
    tip = g + 12 + 22
    W.box(0, tip, -295, 0, tip + 5, -295, "gold_block")
    W.set(0, tip + 6, -295, "lightning_rod")
    L.flagpole(0, tip + 7, -295, "purple", h=6)
    for x, z in ((sx1, sz1), (sx2, sz1), (sx1, sz2), (sx2, sz2)):
        W.box(x, g + 11, z, x, g + 14, z, "polished_andesite")
        W.set(x, g + 15, z, "lightning_rod")
    ox, oz = 0, -295                                                  # the observatory: an armillary sphere
    for a in range(0, 360, 30):
        W.set(ox + round(3 * math.cos(math.radians(a))), g + 4 + round(3 * math.sin(math.radians(a))), oz, "gold_block")
        W.set(ox, g + 4 + round(3 * math.sin(math.radians(a))), oz + round(3 * math.cos(math.radians(a))), "copper_block")
    W.box(ox, g, oz, ox, g + 6, oz, "iron_chain")
    W.set(ox, g, oz, "polished_deepslate")
    for x in (sx1 + 1, sx2 - 1):
        W.set(x, g, sz1 + 1, "cartography_table")
        W.set(x, g, sz1 + 2, "lectern[facing=south]")
    lightgrid(W, sx1, sz1, sx2, sz2, g + 11, step=3)
    for x in range(KX1 + 3, KX2 - 2, 5):                               # lamps round the terrace
        for z in (KZ1 + 3, KZ2 - 3):
            if not in_hall(x, z):
                L.lamp(x, g, z, h=4)
    L.label(0, g + 13, -286, "Observatory", "aqua")
    R.check("roof terrace", -20, g, -300)
    R.check("observatory", 3, g, -292)


def turrets(R):
    L = R.L
    for (cx, cz, door) in ((-33, -263, (0, 1)), (33, -263, (0, 1)), (-33, -321, (-1, 0)), (33, -321, (1, 0))):
        L.tower(cx, cz, 5, G2, 64, "purple", walks=(FLOORS[4],), door=door, floors_extra=tuple(FLOORS[1:4]),
                banded=True, foot=G2 - 6, name=f"keep turret ({cx}, {cz})")
    # The King's Stair: a secret turret on the west face, from the dungeon level to a lookout above the roof,
    # entered only through the King's Closet (redstone iron door) or from the dungeon.
    ksx, ksz = KS
    L.tower(ksx, ksz, 4, G1, 74, "purple", walks=(), door=(1, 0), floors_extra=(FLOORS[1],), banded=True,
            foot=G1 - 2, name="King's Stair")
    gap(R.W, ksx + 2, ksz, KX1 - 1, ksz, FLOORS[1] + 1, FLOORS[1] + 2)
    for x in range(ksx + 2, KX1):
        R.W.set(x, FLOORS[1], ksz, "polished_andesite")


def grounds(R):
    W, F, L = R.W, R.F, R.L
    g = G2 + 1
    grass = W.mix("grass_block*10,moss_block*1")
    for x in range(-52, 53):
        for z in range(-322, -252):
            if W.get(x, G2, z) == "minecraft:stone":
                W.set(x, G2, z, grass)
    R.pave(-52, -265, 52, -259, G2, "polished_andesite*2,stone_bricks*2,smooth_stone*1")      # front court
    for sx in (-12, 12):
        L.statue(sx, g, -262, facing="south", metal="gold_block", trim="diamond_block")
    for x in range(-48, 49, 8):
        if abs(x) > 16:
            L.lamp(x, g, -260, h=4)
    # The Queen's Garden (west): a hedged parterre round a domed pavilion, rose beds.
    px, pz = -46, -300
    R.hedge(-52, -318, -40, -268, g, gaps={(-46, -268), (-40, -300), (-46, -318)})
    R.pave(-47, -317, -45, -269, G2, "gravel")
    flowers = ["rose_bush", "peony", "lilac"]
    for x in range(-51, -40):
        for z in range(-317, -268):
            if (abs(x - px) > 5 or abs(z - pz) > 5) and (x + z) % 4 == 0 and W.get(x, G2, z) != "minecraft:gravel":
                f = flowers[(x * 3 + z) % 3]
                W.set(x, g, z, f"{f}[half=lower]")
                W.set(x, g + 1, z, f"{f}[half=upper]")
    for dx in range(-4, 5):
        for dz in range(-4, 5):
            if math.hypot(dx, dz) <= 4.3:
                W.set(px + dx, G2, pz + dz, "smooth_quartz")
                for y in range(g, g + 6):
                    W.set(px + dx, y, pz + dz, "air")
    for a in range(0, 360, 45):
        x, z = px + round(4 * math.cos(math.radians(a))), pz + round(4 * math.sin(math.radians(a)))
        W.box(x, g, z, x, g + 4, z, "quartz_pillar")
    W.disk(px, g + 5, pz, 4.6, "smooth_quartz")
    W.cone(px, g + 6, pz, 4.0, "white_concrete", "quartz_stairs", step=0.9, top="gold_block")
    W.set(px, g + 4, pz, "lantern[hanging=true]")
    W.set(px, g, pz, "water_cauldron[level=3]")
    L.label(px, g + 11, pz, "Queen's Garden", "light_purple")
    R.check("queen's pavilion", px + 2, g, pz)
    # The Orangery (east): a glasshouse with orange trees in tubs; herb beds in front.
    ox1, oz1, ox2, oz2 = 36, -314, 52, -284
    for x in range(ox1, ox2 + 1):
        for z in range(oz1, oz2 + 1):
            edge = x in (ox1, ox2) or z in (oz1, oz2)
            W.set(x, G2, z, "polished_diorite" if (x + z) % 2 else "smooth_quartz")
            for y in range(g, g + 8):
                if edge:
                    pier = (x - ox1) % 4 == 0 and (z - oz1) % 4 == 0 or (x in (ox1, ox2) and z in (oz1, oz2))
                    W.set(x, y, z, "quartz_pillar" if pier else "glass_pane" if y > g else "smooth_quartz")
                else:
                    W.set(x, y, z, "air")
    for i in range(5):
        for x in range(ox1 + i, ox2 + 1 - i):
            for z in range(oz1, oz2 + 1):
                if x in (ox1 + i, ox2 - i) or i == 4:
                    W.set(x, g + 8 + i, z, "glass")
    for z in (oz1, oz2):
        for x in range(ox1 + 1, ox2):
            W.set(x, g + 8, z, "glass")
    gap(W, ox1, -300, ox1, -298, g, g + 2)
    for x in range(ox1 + 3, ox2 - 1, 4):
        for z in range(oz1 + 3, oz2 - 1, 5):
            W.set(x, g, z, "decorated_pot")
            W.set(x, g + 1, z, "flowering_azalea")
            W.disk(x, g + 3, z, 1.4, "flowering_azalea_leaves[persistent=true]")
            W.set(x, g + 2, z, "oak_log")
    lightgrid(W, ox1, oz1, ox2, oz2, G2, step=4, block="ochre_froglight")
    L.label(44, g + 15, -299, "Orangery", "gold")
    R.check("orangery", 39, g, -299)
    for x in range(40, 53):
        for z in range(-280, -270):
            if (x + z) % 2 == 0 and 41 <= x <= 51:
                W.set(x, G2, z, "farmland[moisture=7]")
                W.set(x, g, z, ["wheat[age=7]", "carrots[age=7]", "beetroots[age=3]", "potatoes[age=7]"][(x // 3) % 4])
    L.label(46, g + 4, -275, "Herb Beds", "green")
