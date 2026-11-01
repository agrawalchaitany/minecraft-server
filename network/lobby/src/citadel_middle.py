"""The Middle Castle (ground G1): Great Hall with its services and kitchen (west), Royal Chapel and Knights'
Refectory behind an arcade (east), guardrooms by the gate (south), a parterre courtyard with a fountain."""
from __future__ import annotations

import math

from citadel import G1, G2
from citadel_lib import GLASS, STONE, LIGHT, face_of

g = G1 + 1


def build(R):
    great_hall(R)
    services_and_kitchen(R)
    privy_stair(R)
    chapel(R)
    refectory(R)
    arcade(R)
    guardrooms(R)
    courtyard(R)
    chapel_porch(R)


# ===================================================================== the Great Hall (Westminster Hall's plan)
HX1, HZ1, HX2, HZ2 = -60, -244, -38, -198


def great_hall(R):
    W, F, L = R.W, R.F, R.L
    R.building(HX1, HZ1, HX2, HZ2, G1, 20, STONE, "z", floor="polished_andesite", open_roof=True)
    for x in range(HX1 + 1, HX2):
        for z in range(HZ1 + 1, HZ2):
            W.set(x, G1, z, "polished_andesite" if (x // 2 + z // 2) % 2 else "andesite")
    # Hammerbeam trusses every 6 blocks: wall posts, braces, hammer beams ending in carved angels,
    # hammer posts, a collar beam.
    for z in range(HZ1 + 4, HZ2 - 2, 6):
        for side, x0, dirx in ((0, HX1 + 1, 1), (1, HX2 - 1, -1)):
            W.box(x0, G1 + 12, z, x0, G1 + 19, z, "dark_oak_log")
            for k in range(1, 4):
                W.set(x0 + dirx * k, G1 + 20, z, "dark_oak_log[axis=x]")
            W.set(x0 + dirx * 1, G1 + 19, z, f"dark_oak_stairs[facing={'west' if dirx > 0 else 'east'},half=top]")
            W.set(x0 + dirx * 2, G1 + 19, z, f"dark_oak_stairs[facing={'west' if dirx > 0 else 'east'},half=top]")
            W.set(x0 + dirx * 3, G1 + 19, z, "chiseled_quartz_block")                # the angel
            W.set(x0 + dirx * 3, G1 + 18, z, "gold_block")
            W.box(x0 + dirx * 3, G1 + 21, z, x0 + dirx * 3, G1 + 25, z, "dark_oak_log")
        W.box(HX1 + 7, G1 + 28, z, HX2 - 7, G1 + 28, z, "dark_oak_log[axis=x]")
        for x in (HX1 + 6, HX2 - 6):
            W.box(x, G1 + 26, z, x, G1 + 27, z, "dark_oak_log")
    # Tall two-light windows on the courtyard side between the trusses, a clerestory over the curtain on the
    # other side, buttresses between the windows.
    for z in range(HZ1 + 7, HZ2 - 4, 6):
        L.lancet(HX2, z, G1 + 5, 11, "z", width=2)
        W.set(HX1, G1 + 17, z, "glass_pane[north=true,south=true]")
        W.set(HX1, G1 + 18, z, "glass_pane[north=true,south=true]")
    for z in range(HZ1 + 4, HZ2 - 2, 6):
        for y in range(G1 + 1, G1 + 19):
            W.set(HX2 + 1, y, z, R.L.stone)
            if y < G1 + 11:
                W.set(HX2 + 2, y, z, R.L.stone)
        W.set(HX2 + 2, G1 + 11, z, "stone_brick_stairs[facing=west]")
        W.set(HX2 + 1, G1 + 19, z, "stone_brick_stairs[facing=west]")
    # The dais at the upper (north) end: one step up, the high table, the lord's chair under a canopy of
    # estate, tapestries; an oriel bay beside it.
    for x in range(HX1 + 1, HX2):
        for z in range(HZ1 + 1, HZ1 + 7):
            W.set(x, g, z, "polished_diorite" if z != HZ1 + 6 else "quartz_stairs[facing=north]")
    F.long_table(-55, -240, -43, -240, g + 1, wood="dark_oak", cloth="purple")
    W.set(-49, g + 1, -242, "quartz_stairs[facing=north]")
    W.set(-49, g + 2, -243, "gold_block")
    for x in range(-53, -44):
        for y in range(g + 3, g + 10):
            W.set(x, y, HZ1 + 1, "purple_wool" if abs(x + 49) < 4 else "gold_block")
        W.set(x, g + 10, HZ1 + 1, "gold_block")
    W.set(-49, g + 7, HZ1 + 1, "diamond_block")
    for x in (-58, -40):
        R.L.banner(x, g + 12, HZ1 + 1, ["red", "red", "yellow", "red", "red", "red"])
    for x in range(HX2 + 1, HX2 + 4):                              # oriel bay
        for z in range(HZ1 + 2, HZ1 + 7):
            edge = x == HX2 + 3 or z in (HZ1 + 2, HZ1 + 6)
            W.set(x, G1, z, "stone_bricks")
            W.set(x, g, z, "polished_diorite")
            for y in range(g + 1, g + 12):
                W.set(x, y, z, ("glass_pane[north=true,south=true]" if x == HX2 + 3 else "glass_pane[east=true,west=true]")
                      if edge and 1 < y - g < 11 else "stone_bricks" if edge else "air")
            W.set(x, g + 12, z, "deepslate_tile_slab[type=bottom]")
        for z in range(HZ1 + 3, HZ1 + 6):
            for y in range(g + 1, g + 11):
                W.set(HX2, y, z, "air")
    W.set(HX2 + 2, g + 1, HZ1 + 4, "potted_flowering_azalea_bush")
    # The open hearth in the middle, with a louvre on the ridge above.
    W.set(-49, G1, -221, "campfire[lit=true]")
    W.walls(-50, g, -222, -48, g, -220, "stone_brick_slab[type=bottom]")
    W.set(-49, g, -221, "air")
    for x in (-50, -49, -48):
        for z in (-222, -221, -220):
            W.set(x, G1 + 33, z, "deepslate_tile_wall")
    W.set(-49, G1 + 34, -221, "lightning_rod")
    # Long tables down both sides, benches.
    for x in (-55, -43):
        F.long_table(x, -234, x, -206, g, wood="spruce", cloth="red")
    for z in range(-236, -204, 6):
        for x in (-49,):
            if abs(z + 221) > 4:
                F.chandelier(x, G1 + 33, z, drop=10)
    for z in range(HZ1 + 8, HZ2 - 6, 4):                                # lamp standards down both sides
        for x in (HX1 + 2, HX2 - 2):
            W.box(x, g, z, x, g + 3, z, "andesite_wall")
            W.set(x, g + 4, z, "lantern")
        W.set(HX1 + 1, G1 + 10, z, "sea_lantern")
        W.set(HX2 - 1, G1 + 10, z, "sea_lantern") if W.get(HX2, G1 + 10, z) and "glass" not in (W.get(HX2, G1 + 10, z) or "") else None
    # Screens passage at the lower (south) end: a timber screen with two openings, then three doors to the
    # buttery, the kitchen passage and the pantry.
    for x in range(HX1 + 1, HX2):
        if not (-54 <= x <= -52 or -46 <= x <= -44):
            for y in range(g, g + 5):
                W.set(x, y, -204, "dark_oak_planks")
            W.set(x, g + 5, -204, "dark_oak_fence")
    for x in range(HX1 + 1, HX2):
        W.set(x, g + 5, -204, "dark_oak_slab[type=bottom]") if (-54 <= x <= -52 or -46 <= x <= -44) else None
    # The porch and the main door from the courtyard into the screens passage.
    R.opening(HX2, G1, -201, "z", 3, 4)
    for x in range(HX2 + 1, HX2 + 6):
        for z in range(-204, -197):
            edge = z in (-204, -198)
            W.set(x, G1, z, "polished_andesite")
            for y in range(g, g + 6):
                W.set(x, y, z, R.L.stone if edge else "air")
            W.set(x, g + 6, z, "stone_bricks")
    for z in range(-203, -198):
        for y in range(g, g + 5):
            W.set(HX2 + 5, y, z, "air" if abs(z + 201) <= 1 else R.L.stone)
    W.gable(HX2 + 1, -204, HX2 + 5, -198, g + 7, "x", "deepslate_tile_stairs", "deepslate_tiles", overhang=0)
    R.door(HX2, G1, -232, "east")                                    # a second door at the upper end
    L.label(-49, G1 + 23, -221, "The Great Hall", "gold")
    R.check("great hall", -49, g, -215)
    R.check("great hall dais", -46, g + 1, -238)
    R.check("screens passage", -49, g, -201)


def services_and_kitchen(R):
    W, F, L = R.W, R.F, R.L
    R.building(HX1, -197, HX2, -192, G1, 6, STONE, "x")
    for x in (-53, -45):
        for z in range(-196, -192):
            for y in range(g, G1 + 7):
                W.set(x, y, z, "stone_bricks")
    for x in (-56, -49, -42):                                        # three doors from the screens passage
        for z in (-198, -197):
            for y in (g, g + 1, g + 2):
                W.set(x, y, z, "air")
        W.set(x, g + 3, -198, "chiseled_stone_bricks")
    for z in range(-196, -192):                                       # buttery: casks of ale and wine
        for x in (-59, -58):
            W.set(x, g, z, "barrel[facing=east]")
            W.set(x, g + 1, z, "barrel[facing=east]")
    W.set(-55, g, -195, "brewing_stand")
    L.label(-56, g + 3, -194, "Buttery", "gold")
    for z in range(-196, -192):                                       # pantry: bread, cheese, stores
        W.set(-40, g, z, "chest[facing=west]" if z % 2 else "barrel[facing=west]")
        W.set(-39, g, z, "hay_block")
    W.set(-43, g, -195, "cake")
    L.label(-42, g + 3, -194, "Pantry", "gold")
    R.lights(HX1, -197, HX2, -192, G1 + 7, step=3)
    # The Great Kitchen: two great fireplaces, ovens, work tables, a louvred lantern in the roof.
    KZ1, KZ2 = -191, -176
    R.building(HX1, KZ1, HX2, KZ2, G1, 12, STONE, "x", floor="stone_bricks", open_roof=True)
    for x in (-50, -49, -48):
        for z in (-192, -191):
            for y in (g, g + 1, g + 2):
                W.set(x, y, z, "air")
    for z in range(-188, -180):                                       # west fireplace, 7 wide
        for y in range(g, g + 7):
            W.set(HX1 + 1, y, z, "bricks")
        if -187 <= z <= -181:
            W.set(HX1 + 1, g, z, "campfire[lit=true]")
            for y in (g + 1, g + 2, g + 3):
                W.set(HX1 + 1, y, z, "air")
        W.set(HX1 + 2, g + 4, z, "brick_slab[type=top]")
    for y in range(G1 + 13, G1 + 26):
        for z in (-185, -184, -183):
            W.set(HX1, y, z, "bricks")
    W.set(HX1, G1 + 26, -184, "campfire[lit=true]")
    for x in range(-52, -45):                                         # south fireplace
        for y in range(g, g + 7):
            W.set(x, y, KZ2 - 1, "bricks")
        if -51 <= x <= -47:
            W.set(x, g, KZ2 - 1, "campfire[lit=true]")
            for y in (g + 1, g + 2, g + 3):
                W.set(x, y, KZ2 - 1, "air")
    for y in range(G1 + 13, G1 + 26):
        W.set(-49, y, KZ2, "bricks")
    W.set(-49, G1 + 26, KZ2, "campfire[lit=true]")
    for x in range(-56, -42, 4):                                       # work tables
        W.box(x, g, -186, x + 2, g, -183, "spruce_slab[type=top]")
        W.set(x + 1, g + 1, -185, "cake" if x % 8 else "pumpkin")
    for z in range(-190, -186):
        W.set(HX2 - 1, g, z, "smoker[facing=west]")
        W.set(HX2 - 1, g + 1, z, "bricks")
    for x in (-57, -41):
        W.set(x, g, -178, "water_cauldron[level=3]")
        W.set(x, g, -189, "barrel[facing=up]")
    for x in range(-56, -42, 4):
        for z in (-188, -180):
            W.set(x, G1 + 9, z, "iron_chain")
            W.set(x, G1 + 8, z, "lantern[hanging=true]")
    for x in (-50, -49, -48):                                          # louvre on the ridge
        for z in (-185, -184, -183):
            W.set(x, G1 + 25, z, "spruce_fence")
    W.box(-50, G1 + 26, -185, -48, G1 + 26, -183, "dark_oak_slab[type=bottom]")
    R.door(HX2, G1, -184, "east", wide=3)
    L.label(-49, G1 + 16, -184, "Great Kitchen", "gold")
    R.check("great kitchen", -49, g, -186)
    R.check("buttery", -57, g, -194)
    R.check("pantry", -42, g, -194)


def privy_stair(R):
    """A private stair from the dais up to the high castle: a turret on the hall's north-east corner."""
    W, L = R.W, R.L
    cx, cz = -43, -247
    top = G2 + 23                                   # the turret rises clear of the Great Hall's roof (ridge ~108)
    for y in range(G1 - 2, top + 1):
        band = (y - G1) % 8 == 0
        W.disk(cx, y, cz, 2.6, "polished_andesite" if band else "stone_bricks", ring=1.0)
        W.disk(cx, y, cz, 1.6, "air" if G1 < y < G2 + 5 else "stone_bricks" if y <= G1 or y == G2 + 5 else "air")
    for y in range(top - 3, top):                  # a ring of slit windows under the eaves, and two lower down
        for dx, dz in ((2, 0), (-2, 0), (0, 2)):
            W.set(cx + dx, y, cz + dz, "glass_pane")
    for y in (G2 + 10, G2 + 16):
        W.set(cx + 2, y, cz, "glass_pane")
        W.set(cx - 2, y, cz, "glass_pane")
    W.disk(cx, top, cz, 3.2, "stone_brick_slab[type=top]", ring=0.7)   # eaves course the cone sits on
    L.spiral(cx, cz, g, G2)
    W.cone(cx, top + 1, cz, 3.2, "deepslate_tiles", "deepslate_tile_stairs", step=0.5, top="lightning_rod")
    for y in (g + 1, g + 2, g + 3):                                     # from the dais (one step up) into the turret
        W.set(cx, y, HZ1, "air")
    for y in (g, g + 1, g + 2):
        W.set(cx, y, HZ1 - 1, "air")
    # out at the top onto the high plateau
    for x in (cx - 1, cx):
        for z in (cz - 1, cz - 2, cz - 3):
            W.set(x, G2, z, "stone_bricks")
            for y in (G2 + 1, G2 + 2, G2 + 3):
                W.set(x, y, z, "air")
    for x in range(cx - 2, cx + 2):
        W.set(x, G2 + 1, -249, "air")                  # a gap in the balustrade where the stair comes out
    R.check("privy stair top", cx, G2 + 1, cz - 3)


# ===================================================================== the Royal Chapel (after Sainte-Chapelle)
CX1, CZ1, CX2, CZ2 = 40, -244, 58, -208


def chapel(R):
    W, F, L = R.W, R.F, R.L
    roof_ridge = R.building(CX1, CZ1, CX2, CZ2, G1, 24, LIGHT, "z", floor="polished_diorite", base_mat=STONE,
                            ceiling="lapis_block")
    for x in range(CX1 + 1, CX2):
        for z in range(CZ1 + 1, CZ2):
            W.set(x, G1, z, "polished_diorite" if (x + z) % 2 else "polished_andesite")
    # A pointed vault, deep blue with gold stars, ribs of quartz across every bay.
    mid = (CX1 + CX2) / 2
    for x in range(CX1 + 1, CX2):
        rise = int(round((mid - CX1 - abs(x - mid)) * 0.7))
        for z in range(CZ1 + 1, CZ2):
            for y in range(G1 + 19 + rise, G1 + 25):
                bay = (z - CZ1) % 4 == 0
                W.set(x, y, z, "quartz_block" if bay and y == G1 + 19 + rise else
                      ("gold_block" if (x * 7 + z * 13) % 23 == 0 and y == G1 + 19 + rise else "lapis_block"))
    # Walls of glass between slender piers: two-light lancets in every bay on both sides.
    for z in range(CZ1 + 2, CZ2 - 1, 4):
        for x in (CX1, CX2):
            for k in range(2):
                for y in range(G1 + 3, G1 + 19):
                    W.set(x, y, z + k, f"{GLASS[(z // 4 + y // 3 + k) % len(GLASS)]}_stained_glass")
            W.set(x, G1 + 19, z, "chiseled_quartz_block")
            W.set(x, G1 + 19, z + 1, "chiseled_quartz_block")
    for z in range(CZ1, CZ2 + 1, 4):                                     # buttresses with pinnacles (east side)
        for y in range(G1 + 1, G1 + 23):
            W.set(CX2 + 1, y, z, "smooth_quartz")
            if y < G1 + 14:
                W.set(CX2 + 2, y, z, "smooth_quartz")
        W.set(CX2 + 1, G1 + 23, z, "quartz_bricks")
        W.set(CX2 + 1, G1 + 24, z, "lightning_rod")
        W.set(CX2 + 2, G1 + 14, z, "quartz_stairs[facing=west]")
    # The west front (south end): a rose window over a pointed portal flanked by statues.
    L.rose(49, G1 + 16, CZ2, 5, "x")
    for x in range(47, 52):                                             # a tall lancet under the rose (the
        for y in range(g + 1, g + 10 - (1 if x in (47, 51) else 0)):    # chapel's door is in the porch, on the court)
            W.set(x, y, CZ2, "purple_stained_glass_pane[east=true,west=true]" if x == 49 else "white_stained_glass_pane[east=true,west=true]")
        W.set(x, g, CZ2, "polished_andesite")
    # The chapel close: a paved court in front of the facade, reached from the arcade.
    for x in range(CX1, CX2 + 1):
        for z in range(CZ2 + 1, FZ1):
            W.set(x, G1, z, "polished_andesite" if (x + z) % 2 else "smooth_stone")
            for y in range(g, G1 + 8):
                W.set(x, y, z, "air")
    for sx in (44, 54):
        L.statue(sx, g, CZ2 + 4, facing="south", metal="quartz_block", trim="gold_block")
    for x in (CX1 + 1, CX2 - 1):
        L.lamp(x, g, CZ2 + 6, h=4)
    for x in range(44, 55):                                              # the close becomes a garden
        for z in range(CZ2 + 2, CZ2 + 7):
            if x not in (48, 49, 50) and (x + z) % 2 == 0 and W.get(x, g, z) in (None, "minecraft:air"):
                W.set(x, G1, z, "grass_block")
                W.set(x, g, z, ["white_tulip", "lily_of_the_valley", "allium"][(x + z) % 3])
    for x in (46, 52):
        for y in range(g, g + 7):
            W.set(x, y, CZ2, "quartz_pillar")
    # Nave: pews either side of the aisle, all facing the altar (north).
    for z in range(CZ1 + 8, CZ2 - 3, 2):
        for x in list(range(CX1 + 2, 48)) + list(range(51, CX2 - 1)):
            W.set(x, g, z, "dark_oak_stairs[facing=south]")
    F.rug(48, CZ1 + 7, 50, CZ2 - 1, g, "yellow", "red")
    # Sanctuary: two steps up, the altar, a gold reredos, candles, the bishop's chair.
    for x in range(CX1 + 1, CX2):
        for z in range(CZ1 + 1, CZ1 + 7):
            W.set(x, g, z, "polished_diorite")
            if z < CZ1 + 4:
                W.set(x, g + 1, z, "polished_diorite")
        W.set(x, g, CZ1 + 7 - 1, "quartz_stairs[facing=north]")
        W.set(x, g + 1, CZ1 + 3, "quartz_stairs[facing=north]")
    W.box(46, g + 2, CZ1 + 2, 52, g + 2, CZ1 + 2, "gold_block")
    W.set(49, g + 3, CZ1 + 2, "diamond_block")
    for x in (46, 52):
        W.set(x, g + 3, CZ1 + 2, "candle[candles=4,lit=true]")
    for x in range(44, 55):
        for y in range(g + 3, g + 16):
            if abs(x - 49) * 2 + (y - g - 3) < 22:
                W.set(x, y, CZ1 + 1, "gold_block" if (x + y) % 3 else "quartz_block")
    W.set(49, g + 12, CZ1 + 1, "emerald_block")
    W.set(55, g + 2, CZ1 + 4, "lectern[facing=west]")
    for z in range(-236, -208, 7):
        F.chandelier(49, G1 + 21, z, drop=5)
    # The flèche: a slender spire on the ridge.
    # Seated on the roof's ridge: a boarded base, an open belfry on four oak posts with a bell, then the spire.
    ridge = roof_ridge
    fx, fz = 49, -225
    for y in range(ridge - 6, ridge + 3):                          # the base, rising out of the roof slopes
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                W.set(fx + dx, y, fz + dz, "dark_oak_planks" if max(abs(dx), abs(dz)) == 2 else "air")
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            W.set(fx + dx, ridge + 3, fz + dz, "dark_oak_slab[type=top]" if max(abs(dx), abs(dz)) == 2 else "dark_oak_planks")
    for y in range(ridge + 4, ridge + 9):                          # the belfry: corner posts, open between
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                post = abs(dx) == 2 and abs(dz) == 2
                W.set(fx + dx, y, fz + dz, "stripped_dark_oak_log" if post else "air")
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if max(abs(dx), abs(dz)) == 2 and not (abs(dx) == 2 and abs(dz) == 2):
                W.set(fx + dx, ridge + 4, fz + dz, "dark_oak_fence")
            W.set(fx + dx, ridge + 9, fz + dz, "dark_oak_planks")
    W.set(fx, ridge + 8, fz, "bell[attachment=ceiling,facing=north]")
    W.cone(fx, ridge + 10, fz, 2.6, "deepslate_tiles", "deepslate_tile_stairs", step=0.22, top="gold_block")
    L.label(49, ridge + 4, -205, "Royal Chapel", "light_purple")
    R.check("chapel nave", 49, g, -215)
    R.check("chapel sanctuary", 47, g + 2, -240)


# ===================================================================== the Knights' Refectory (Malbork)
FX1, FZ1, FX2, FZ2 = 40, -199, 58, -177


def refectory(R):
    W, F, L = R.W, R.F, R.L
    R.building(FX1, FZ1, FX2, FZ2, G1, 12, STONE, "z", floor="polished_andesite")
    for x in range(FX1 + 1, FX2):
        for z in range(FZ1 + 1, FZ2):
            W.set(x, G1, z, "polished_diorite" if (x + z) % 2 else "polished_andesite")
    pillars = [(49, -194), (49, -188), (49, -182)]
    for px, pz in pillars:
        W.box(px, g, pz, px, G1 + 7, pz, "quartz_pillar")
    L.palm_vault(FX1 + 1, FZ1 + 1, FX2 - 1, FZ2 - 1, G1 + 8, G1 + 12, pillars)
    for z in range(FZ1 + 3, FZ2 - 2, 4):                                 # big windows on the courtyard side
        if abs(z + 188) > 2:
            L.lancet(FX1, z, G1 + 3, 6, "z", width=2)
    for x in range(FX1 + 3, FX2 - 2, 4):
        L.lancet(x, FZ2, G1 + 3, 6, "x", width=2)
    for x in (44, 54):
        F.long_table(x, -194, x, -180, g, wood="dark_oak", cloth="white")
    F.long_table(43, -197, 55, -197, g, wood="dark_oak", cloth="purple")
    W.set(57, g, -188, "lectern[facing=west]")                            # the reader's pulpit
    W.set(57, g + 1, -187, "lantern")
    R.opening(FX1, G1, -188, "z", 3, 4)
    for z in range(FZ1 + 2, FZ2 - 1, 5):
        W.set(FX2 - 1, G1 + 5, z, "lantern")
        W.set(FX1 + 1, G1 + 5, z, "lantern")
    L.label(49, G1 + 16, -179, "Knights' Refectory", "gold")
    R.check("refectory", 46, g, -188)


def arcade(R):
    """An arcaded walk in front of the chapel and refectory (Pierrefonds' courtyard front)."""
    W = R.W
    for z in range(-244, -179):
        for x in range(36, 40):
            W.set(x, G1, z, "polished_andesite" if (x + z) % 2 else "stone_bricks")
            for y in range(g, G1 + 6):
                W.set(x, y, z, "air")
            W.set(x, G1 + 6, z, "stone_brick_slab[type=top]" if x > 36 else "stone_bricks")
        W.set(36, G1 + 7, z, "stone_brick_wall")
        if z % 4 == 0:
            for y in range(g, G1 + 6):
                W.set(36, y, z, "polished_andesite")
            W.set(36, G1 + 5, z + 1, "stone_brick_stairs[facing=north,half=top]")
            W.set(36, G1 + 5, z - 1, "stone_brick_stairs[facing=south,half=top]")
        if z % 8 == 2:
            W.set(38, G1 + 5, z, "lantern[hanging=true]")
    R.check("arcade", 38, g, -212)


def chapel_porch(R):
    """The chapel's main entrance from the court: a gabled porch through the arcade, a tall pointed arch
    with quartz shafts and a gold tympanum, and a 5-wide pointed portal with double doors into the nave."""
    W, L = R.W, R.L
    px1, px2, pz1, pz2, cz = 30, 39, -232, -218, -225
    h = 13
    for x in range(px1, px2 + 1):
        for z in range(pz1, pz2 + 1):
            edge = x == px1 or z in (pz1, pz2)
            W.set(x, G1, z, "polished_diorite" if (x + z) % 2 else "polished_andesite")
            for y in range(g, G1 + h + 1):
                W.set(x, y, z, W.P(LIGHT) if edge else "air")
            W.set(x, G1 + h + 1, z, "smooth_quartz")
    W.gable(px1, pz1, px2, pz2, G1 + h + 2, "x", "deepslate_tile_stairs", "deepslate_tiles", overhang=1, wall=LIGHT)
    for z in range(cz - 2, cz + 3):                                     # the outer arch, 5 wide, pointed
        top = G1 + 9 - abs(z - cz) // 2 - (1 if abs(z - cz) == 2 else 0)
        for y in range(g, top + 1):
            W.set(px1, y, z, "air")
    for z in (cz - 3, cz + 3):
        for y in range(g, G1 + 9):
            W.set(px1, y, z, "quartz_pillar")
        W.set(px1, G1 + 9, z, "chiseled_quartz_block")
    for z in range(cz - 2, cz + 3):                                     # tympanum
        W.set(px1, G1 + 10, z, "gold_block")
    W.set(px1, G1 + 11, cz, "gold_block")
    W.set(px1 - 1, G1 + 10, cz, "end_rod[facing=west]")
    for z in (pz1, pz2):                                               # the arcade passes through the porch
        for x in range(36, 40):
            for y in range(g, G1 + 6):
                W.set(x, y, z, "air")
    for x in range(px1 - 1, px1 + 1):                                   # pinnacles at the front corners
        pass
    for z in (pz1, pz2):                                               # corner buttresses with pinnacles
        for x in (px1 - 1, px1):
            for zz in (z, z + (-1 if z == pz1 else 1)):
                W.box(x, G1 + 1, zz, x, G1 + h + 2, zz, "smooth_quartz")
        W.box(px1 - 1, G1 + h + 3, z, px1 - 1, G1 + h + 6, z, "quartz_bricks")
        W.set(px1 - 1, G1 + h + 7, z, "lightning_rod")
    L.rose(px1, G1 + h + 4, cz, 2, "z")                                # a small rose in the front gable
    # The inner portal into the nave: 5 wide, 8 high, double doors under a gold arch.
    for z in range(cz - 2, cz + 3):
        top = G1 + 8 - (1 if abs(z - cz) == 2 else 0)
        for y in range(g, top + 1):
            W.set(CX1, y, z, "air")
        W.set(CX1, top + 1, z, "gold_block")
    for z in range(cz - 2, cz + 3):
        hinge = "left" if z <= cz else "right"
        W.set(CX1, g, z, f"dark_oak_door[half=lower,facing=west,hinge={hinge}]")
        W.set(CX1, g + 1, z, f"dark_oak_door[half=upper,facing=west,hinge={hinge}]")
    for z in (cz - 3, cz + 3):
        for y in range(g, G1 + 9):
            W.set(CX1 - 1, y, z, "quartz_pillar")
    for y in range(G1 + 3, G1 + 8):                                    # candles and banners in the porch
        W.set(px2 - 1, y, pz1 + 1, "purple_wool" if y < G1 + 7 else "gold_block")
        W.set(px2 - 1, y, pz2 - 1, "purple_wool" if y < G1 + 7 else "gold_block")
    W.set(34, G1 + h, cz, "iron_chain")
    W.set(34, G1 + h - 1, cz, "lantern[hanging=true]")
    L.label(px1 - 1, G1 + h + 3, cz, "Royal Chapel", "light_purple")
    R.check("chapel porch", 35, g, cz)


def guardrooms(R):
    W, F, L = R.W, R.F, R.L
    for sx in (-1, 1):
        x1, x2 = (21, 36) if sx > 0 else (-36, -21)
        R.building(x1, -183, x2, -176, G1, 6, STONE, "x")
        R.door((x1 + x2) // 2, G1, -183, "north")
        for x in range(x1 + 2, x2 - 1, 3):
            F.bunk(x, g, -178, "south", "red" if sx > 0 else "blue")
        W.set(x1 + 1, g, -181, "barrel[facing=up]")
        W.set(x2 - 1, g, -181, "chest[facing=west]" if sx > 0 else "chest[facing=east]")
        W.set(x1 + 2, g, -182, "crafting_table")
        R.lights(x1, -183, x2, -176, G1 + 7, step=3)
        L.label((x1 + x2) // 2, g + 8, -184, "Guardroom", "gray")
        R.check(f"guardroom {sx}", (x1 + x2) // 2, g, -180)


def courtyard(R):
    W, F, L = R.W, R.F, R.L
    grass = W.mix("grass_block*8,moss_block*1")
    for x in range(-35, 36):
        for z in range(-242, -185):
            if W.get(x, G1, z) == "minecraft:stone":
                W.set(x, G1, z, grass)
    pave = lambda x, z: W.set(x, G1, z, "polished_andesite" if (x + z) % 2 else "smooth_stone")
    for z in range(-242, -185):                                         # the axis, gate to grotto
        for x in range(-3, 4):
            pave(x, z)
    for x in range(-35, 36):                                            # cross walks
        for z in (-202, -201, -200, -226, -225, -224):
            pave(x, z)
    for x in range(-35, -32):
        for z in range(-234, -229):
            pave(x, z)
    # The fountain: a round basin, two tiers, a gold finial.
    fx, fz = 0, -213
    for dx in range(-10, 11):
        for dz in range(-10, 11):
            d = math.hypot(dx, dz)
            if d <= 10.3:
                W.set(fx + dx, G1, fz + dz, "polished_andesite" if d > 7.3 else "stone_bricks")
                for y in range(g, G1 + 6):
                    W.set(fx + dx, y, fz + dz, "air")
            # The basin's water sits on the ground, level with a one-block rim, so you can step out.
            if 6.3 < d <= 7.3:
                W.set(fx + dx, g, fz + dz, "chiseled_stone_bricks")
            elif d <= 6.3:
                W.set(fx + dx, G1, fz + dz, "stone_bricks")
                W.set(fx + dx, g, fz + dz, "water")
    W.box(fx, g, fz, fx, G1 + 3, fz, "quartz_pillar")
    W.disk(fx, G1 + 3, fz, 2.3, "smooth_quartz")
    W.disk(fx, G1 + 4, fz, 2.3, "water", ring=0.9)
    W.box(fx, G1 + 4, fz, fx, G1 + 6, fz, "quartz_pillar")
    W.set(fx, G1 + 7, fz, "gold_block")
    W.set(fx, G1 + 8, fz, "water")
    for dx, dz, f in ((-9, -9, "east"), (9, -9, "west"), (-9, 9, "east"), (9, 9, "west")):
        L.statue(fx + dx, g, fz + dz, facing=f, metal="quartz_block", trim="gold_block")
    # Four parterres with box hedges, flower knots and a clipped tree.
    flowers = ["poppy", "allium", "cornflower", "oxeye_daisy", "pink_tulip", "lily_of_the_valley", "blue_orchid"]
    for (x1, z1, x2, z2) in ((-33, -240, -9, -228), (9, -240, 33, -228), (-33, -222, -12, -204), (12, -222, 33, -204),
                             (-31, -198, -6, -187), (6, -198, 33, -187)):
        gaps = {((x1 + x2) // 2, z1), ((x1 + x2) // 2, z2), (x1, (z1 + z2) // 2), (x2, (z1 + z2) // 2)}
        R.hedge(x1, z1, x2, z2, g, gaps=gaps)
        for x in range(x1 + 2, x2 - 1):
            for z in range(z1 + 2, z2 - 1):
                if (x + z) % 3 == 0 or (x - z) % 5 == 0:
                    W.set(x, g, z, flowers[(x * 3 + z) % len(flowers)])
        cx, cz = (x1 + x2) // 2, (z1 + z2) // 2
        R.tree(cx, g, cz, "birch", h=4, r=2.0)
        for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
            L.lamp(x, g, z, h=4)
    for z in range(-228, -186, 6):                                      # lamps along the axis
        if abs(z - fz) > 11:
            L.lamp(-4, g, z, h=4)
            L.lamp(4, g, z, h=4)
    L.label(0, G1 + 12, fz, "Court of Honour", "green")
    R.check("courtyard", 5, g, -230)
    R.check("fountain", 0, g, -201)
