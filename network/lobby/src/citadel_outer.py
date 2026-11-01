"""The Lower Castle (outer ward, ground G0): the working castle round the foot of the middle castle's rock."""
from __future__ import annotations

import math

from citadel import G0, G1, G2
from citadel_lib import STONE, BASE
from world import rnd

ROAD = "dirt_path*5,coarse_dirt*1,gravel*1"
g = G0 + 1                                    # feet height in the outer ward


def build(R):
    W, F, L = R.W, R.F, R.L
    road = W.mix(ROAD)

    # ---------------------------------------------------------------- roads
    R.pave(-3, -158, 3, -146, G0, "polished_andesite*2,stone_bricks*2,andesite*1")
    R.pave(-60, -166, 60, -163, G0, ROAD)                       # south road, under the glacis
    for sx in (-1, 1):
        R.pave(min(sx * 69, sx * 73), -250, max(sx * 69, sx * 73), -163, G0, ROAD)      # east / west roads
        R.pave(min(sx * 61, sx * 73), -253, max(sx * 61, sx * 73), -250, G0, ROAD)
        R.pave(min(sx * 61, sx * 64), -296, max(sx * 61, sx * 64), -253, G0, ROAD)      # north, by the high castle
    for z in range(-246, -170, 8):
        for sx in (-74, 74):
            L.lamp(sx, g, z, h=4)

    # ---------------------------------------------------------------- the tiltyard (lists), south-west
    lx1, lz1, lx2, lz2 = -56, -162, -22, -152          # clear of the Great Stair and its statues
    R.pave(lx1, lz1, lx2, lz2, G0, "sand*3,coarse_dirt*1")
    for x in range(lx1 - 1, lx2 + 2):
        for z in (lz1 - 1, lz2 + 1):
            W.set(x, g, z, "oak_fence")
    for z in range(lz1 - 1, lz2 + 2):
        for x in (lx1 - 1, lx2 + 1):
            W.set(x, g, z, "oak_fence" if z not in (-158, -157, -156) else
                  f"oak_fence_gate[facing={'west' if x == lx1 - 1 else 'east'},open=false]")
    for x in range(lx1 + 4, lx2 - 3):                              # the tilt barrier down the middle
        W.set(x, g, -157, "oak_fence")
        W.set(x, g + 1, -157, "red_wool" if (x // 3) % 2 else "white_wool")
    # Stands: three tiers on the south side, a royal box with a canopy in the middle.
    for t in range(3):
        z = -151 + t
        for x in range(lx1, lx2 + 1):
            for y in range(G0 + 1, g + t):
                W.set(x, y, z, "spruce_planks")
            W.set(x, g + t, z, "spruce_stairs[facing=south]")
    for x in range(lx1, lx2 + 1):
        W.set(x, g + 3, -148, "spruce_fence")
    for x in (lx1 - 1, lx2 + 1):                                # steps up at both ends
        for t in range(3):
            W.set(x, g + t, -151 + t, "spruce_stairs[facing=south]")
            for y in range(G0 + 1, g + t):
                W.set(x, y, -151 + t, "spruce_planks")
    for x in range(-42, -35):
        for z in range(-151, -147):
            W.set(x, g + 6, z, "purple_wool" if x % 2 else "yellow_wool")
        W.set(x, g + 5, -151, "gold_block" if x in (-42, -36) else "air")
    for x in (-42, -36):
        for z in (-151, -148):
            W.box(x, g + 3, z, x, g + 5, z, "dark_oak_fence")
    W.set(-39, g + 3, -149, "gold_block")
    W.set(-39, g + 4, -149, "quartz_stairs[facing=south]")
    # Pavilions (striped tents) at both ends of the lists.
    for cx in (-61, -17):
        for r in range(4):
            for dx in range(-3 + r, 4 - r):
                for dz in range(-3 + r, 4 - r):
                    if abs(dx) == 3 - r or abs(dz) == 3 - r:
                        W.set(cx + dx, g + r, -157 + dz, "red_wool" if (dx + dz) % 2 else "white_wool")
        W.box(cx, g + 4, -157, cx, g + 6, -157, "oak_fence")
        W.set(cx, g + 7, -157, "red_wool")
        for y in (g, g + 1):
            W.set(cx + (3 if cx < 0 else -3), y, -157, "air")
    L.label(-39, g + 9, -157, "The Tiltyard", "gold")
    R.check("tiltyard", -32, g, -155)
    R.check("royal box", -39, g + 3, -150)

    # ---------------------------------------------------------------- stables, south-east
    sx1, sz1, sx2, sz2 = 16, -164, 52, -151
    R.building(sx1, sz1, sx2, sz2, G0, 7, "spruce_planks*4,stripped_spruce_log*1", "x", roofb="spruce_planks",
               rst="spruce_stairs", floor="coarse_dirt", ceiling="spruce_planks")
    for z in (-158, -157):                                         # doors at both ends and the middle
        for y in (g, g + 1, g + 2):
            W.set(sx1, y, z, "air")
            W.set(sx2, y, z, "air")
    for x in (33, 34, 35):
        for y in (g, g + 1, g + 2):
            W.set(x, y, sz2, "air")
    for x in range(sx1 + 2, sx2 - 1, 4):                           # stalls along both long walls
        for z in range(sz1 + 1, sz1 + 5):
            W.set(x, g, z, "spruce_fence")
        for z in range(sz2 - 4, sz2):
            W.set(x, g, z, "spruce_fence")
        W.set(x + 1, g, sz1 + 1, "hay_block")
        W.set(x + 2, g, sz1 + 1, "water_cauldron[level=3]")
        W.set(x + 1, g, sz2 - 1, "hay_block")
        W.set(x + 2, g, sz2 - 1, "water_cauldron[level=3]")
    for x in range(sx1 + 2, sx2 - 4, 4):                           # stall fronts: rails and a gate
        for zf, face in ((sz1 + 5, "south"), (sz2 - 5, "north")):
            W.set(x + 1, g, zf, "spruce_fence")
            W.set(x + 2, g, zf, f"spruce_fence_gate[facing={face},open=false]")
            W.set(x + 3, g, zf, "spruce_fence")
            W.set(x, g, zf, "spruce_fence")
            W.set(x + 4, g, zf, "spruce_fence")
    for x in range(sx1 + 3, sx2 - 1, 6):
        W.set(x, G0 + 7, -158, "lantern[hanging=true]")
    W.set(sx2 - 2, g, -158, "barrel[facing=up]")                     # tack room corner
    W.set(sx2 - 2, g, -157, "chest[facing=west]")
    L.label(34, g + 12, -158, "Stables", "gray")
    R.check("stables", 30, g, -157)

    # ---------------------------------------------------------------- east strip: barracks, smithy, granary
    R.building(74, -202, 92, -182, G0, 8, STONE, "z")
    R.door(74, G0, -192, "west", wide=3)
    R.windows([("x", 74, -202, -182), ("z", -182, 74, 92), ("z", -202, 74, 92)], g + 2, g + 4, skip=(-192, -193, -191))
    for z in range(-200, -184, 3):
        F.bunk(90, g, z, "east", "red")
        F.bunk(77, g, z, "west", "blue") if z != -191 and z != -194 else None
    F.long_table(81, -198, 85, -186, g, wood="spruce")
    F.fireplace(83, g, -201, "south", height=7)
    for y in range(G0 + 9, G0 + 20):
        W.set(83, y, -202, "bricks")
    W.set(83, G0 + 20, -202, "campfire[lit=true]")
    R.lights(74, -202, 92, -182, G0 + 9, step=4)
    L.label(83, g + 11, -181, "Barracks", "gray")
    R.check("barracks", 80, g, -192)

    R.pave(74, -226, 92, -208, G0, "cobblestone*3,gravel*1")         # smithy: an open forge hall
    for x in (74, 80, 86, 92):
        for z in (-226, -208):
            W.box(x, g, z, x, g + 5, z, "stripped_spruce_log")
    W.box(74, g + 6, -226, 92, g + 6, -208, "spruce_planks")
    W.gable(74, -226, 92, -208, g + 7, "z", "spruce_stairs", "spruce_planks", overhang=1)
    for x in range(75, 92):
        W.set(x, g, -225, "stone_bricks")
        W.set(x, g + 1, -225, "stone_bricks")
    for x, block in ((77, "blast_furnace[facing=north]"), (79, "lava_cauldron"), (81, "furnace[facing=north]"),
                     (84, "smithing_table"), (86, "barrel[facing=up]"), (88, "barrel[facing=up]")):
        W.set(x, g, -224, block)
    for x in (78, 83, 88):
        W.set(x, g, -217, "anvil[facing=east]")
    W.set(80, g, -213, "grindstone[face=floor,facing=east]")
    W.set(86, g, -213, "water_cauldron[level=3]")
    W.box(79, g + 2, -225, 79, g + 14, -225, "bricks")
    W.set(79, g + 15, -225, "campfire[lit=true]")
    for x in (77, 83, 89):
        W.set(x, g + 5, -217, "lantern[hanging=true]")
    L.label(83, g + 10, -217, "Smithy", "gold")
    R.check("smithy", 83, g, -214)

    great_barn(R)

    # ---------------------------------------------------------------- west strip: bakehouse and brewhouse, dovecote, orchard
    R.building(-92, -202, -74, -182, G0, 7, "white_terracotta*3,stripped_oak_log*1", "z", roofb="dark_oak_planks",
               rst="dark_oak_stairs", ceiling="oak_planks")
    R.door(-74, G0, -192, "east", wide=3)
    R.windows([("x", -74, -202, -182)], g + 2, g + 3, skip=(-192, -193, -191))
    for z in range(-200, -194):                                     # bake ovens along the west wall
        W.set(-91, g, z, "smoker[facing=east]" if z % 2 else "furnace[facing=east]")
        W.set(-91, g + 1, z, "bricks")
    W.box(-91, g + 2, -200, -91, G0 + 16, -200, "bricks")
    W.set(-91, G0 + 17, -200, "campfire[lit=true]")
    F.long_table(-86, -200, -78, -199, g, wood="oak", chairs=False)
    for x in range(-86, -77, 2):
        W.set(x, g + 1, -200, "cake" if x % 4 else "air")
    for z in range(-189, -183):                                     # brewing vats and casks
        W.set(-91, g, z, "barrel[facing=east]")
        W.set(-91, g + 1, z, "barrel[facing=east]")
    for x in (-87, -83):
        W.set(x, g, -185, "brewing_stand")
        W.set(x, g, -187, "water_cauldron[level=3]")
    R.lights(-92, -202, -74, -182, G0 + 8, step=4)
    L.label(-83, g + 10, -181, "Bakehouse & Brewhouse", "gold")
    R.check("bakehouse", -80, g, -192)

    dcx, dcz = -83, -214                                          # dovecote: a round tower of nest holes
    for y in range(g, g + 10):
        W.disk(dcx, y, dcz, 4, "white_terracotta" if (y % 3) else "stripped_birch_log", ring=1.0)
        if y % 2 == 0:
            for a in range(0, 360, 45):
                xx = dcx + round(3.6 * math.cos(math.radians(a + (y % 4) * 22)))
                zz = dcz + round(3.6 * math.sin(math.radians(a + (y % 4) * 22)))
                W.set(xx, y, zz, "spruce_trapdoor[facing=north,half=top,open=false]")
    W.cone(dcx, g + 10, dcz, 4.8, "dark_oak_planks", "dark_oak_stairs", step=0.6, top="lightning_rod")
    for y in (g, g + 1):
        W.set(dcx + 4, y, dcz, "air")
    W.set(dcx, g, dcz, "hay_block")
    L.label(dcx, g + 15, dcz, "Dovecote", "white")
    R.check("dovecote", dcx + 1, g, dcz)

    for i, (tx, tz) in enumerate([(x, z) for x in range(-92, -73, 6) for z in range(-256, -228, 6)]):   # orchard
        if math.hypot(tx + 83, tz + 242) > 6:
            R.tree(tx, g, tz, "oak", h=4, r=2.2)
            W.set(tx + 1, g, tz, "flowering_azalea" if i % 3 == 0 else "short_grass")
    for x in range(-88, -78):                                      # fishpond with a jetty
        for z in range(-247, -237):
            if math.hypot((x + 83) / 5.5, (z + 242) / 5.5) <= 1:
                W.set(x, G0, z, "water")
                W.set(x, G0 - 1, z, "water")
                W.set(x, G0 - 2, z, "clay")
                if rnd(x, z, 9) < 0.1:
                    W.set(x, g, z, "lily_pad")
    L.label(-83, g + 6, -228, "Orchard & Fishpond", "green")
    R.check("orchard", -78, g, -232)

    # ---------------------------------------------------------------- north corners: mews (east), herb garden (west)
    R.building(64, -282, 80, -268, G0, 6, "spruce_planks*3,stripped_spruce_log*1", "x", roofb="spruce_planks",
               rst="spruce_stairs", ceiling="spruce_planks")
    R.door(64, G0, -275, "west")
    for x in range(67, 79, 3):
        W.box(x, g + 2, -281, x, g + 2, -270, "spruce_fence")                 # perches
        W.set(x, g, -281, "hay_block")
    W.set(77, g, -274, "barrel[facing=up]")
    L.label(72, g + 9, -267, "Falconry Mews", "gray")
    R.check("mews", 68, g, -275)
    # (the herb garden is the Physic Garden in citadel_farm)


def great_barn(R):
    """The Great Tithe Barn (after Great Coxwell: about 46 x 13 m, aisled, stone walls, timber posts and roof
    frame, wagon porches): bays of grain and hay either side of a threshing floor between two wagon doors,
    a hay cart, a hoist, a hayloft reached by a stair."""
    W, F, L = R.W, R.F, R.L
    x1, z1, x2, z2 = 114, -262, 134, -228                   # 21 x 35 outside, at the end of the Farm Road
    h = 9
    stone = W.mix("stone_bricks*5,andesite*2,cobblestone*1,mossy_stone_bricks*1")
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            edge = x in (x1, x2) or z in (z1, z2)
            W.set(x, G0, z, "stone_bricks" if edge else "coarse_dirt" if (x + z) % 3 else "dirt")
            for y in range(G0 + 1, G0 + h + 1):
                W.set(x, y, z, stone if edge else "air")
            W.set(x, G0 + h + 1, z, stone if edge else "air")
    # Ventilation slits in the long walls, stepped buttresses outside.
    for z in range(z1 + 2, z2 - 1, 4):
        for x in (x1, x2):
            for y in (G0 + 4, G0 + 5, G0 + 6):
                W.set(x, y, z, "air")
        for x, o in ((x1 - 1, -1), (x2 + 1, 1)):
            for y in range(G0 + 1, G0 + h):
                W.set(x, y, z + 2, stone)
                if y < G0 + 5:
                    W.set(x + o, y, z + 2, stone)
            W.set(x + o, G0 + 5, z + 2, f"stone_brick_stairs[facing={'east' if o < 0 else 'west'}]")
            W.set(x, G0 + h, z + 2, f"stone_brick_stairs[facing={'east' if o < 0 else 'west'}]")
    # Open timber roof: aisle posts with braces, tie beams across, a steep stone-slate roof.
    ridge = W.gable(x1, z1, x2, z2, G0 + h + 1, "z", "deepslate_tile_stairs", "deepslate_tiles", overhang=1, wall="stone_bricks")
    for z in range(z1 + 4, z2 - 2, 4):
        for x in (x1 + 5, x2 - 5):
            W.box(x, G0 + 1, z, x, G0 + h + 3, z, "stripped_spruce_log")
            W.set(x - 1, G0 + h - 1, z, "spruce_stairs[facing=east,half=top]")
            W.set(x + 1, G0 + h - 1, z, "spruce_stairs[facing=west,half=top]")
        W.box(x1 + 1, G0 + h, z, x2 - 1, G0 + h, z, "stripped_spruce_log[axis=x]")
        W.box(x1 + 5, G0 + h + 4, z, x2 - 5, G0 + h + 4, z, "stripped_spruce_log[axis=x]")
        W.box((x1 + x2) // 2, G0 + h + 5, z, (x1 + x2) // 2, ridge - 1, z, "stripped_spruce_log")
    # Two wagon porches facing each other across the threshing floor (middle bay).
    tz1, tz2 = -248, -242
    for x in range(x1 + 1, x2):
        for z in range(tz1, tz2 + 1):
            W.set(x, G0, z, "oak_planks")
    for xp, o in ((x1, -1), (x2, 1)):
        for k in range(1, 5):                                   # porch walls and roof
            for z in (tz1 - 1, tz2 + 1):
                for y in range(G0 + 1, G0 + h):
                    W.set(xp + o * k, y, z, stone)
            for z in range(tz1 - 1, tz2 + 2):
                W.set(xp + o * k, G0, z, "oak_planks" if tz1 <= z <= tz2 else "stone_bricks")
                W.set(xp + o * k, G0 + h, z, "deepslate_tile_slab[type=bottom]")
        for z in range(tz1, tz2 + 1):                           # the great doorway, 7 wide, 7 high
            for y in range(G0 + 1, G0 + 8):
                W.set(xp, y, z, "air")
            W.set(xp, G0 + 8, z, "stripped_spruce_log[axis=z]")
        for z in (tz1, tz2):                                    # the doors, folded back
            for y in range(G0 + 1, G0 + 7):
                W.set(xp + o * 4, y, z, "spruce_trapdoor[facing=" + ("south" if z == tz1 else "north") + ",open=true]")
    # The bays: hay stacked high, grain bins and sacks, along both aisles.
    for z in range(z1 + 1, z2):
        if tz1 - 1 <= z <= tz2 + 1:
            continue
        for x in list(range(x1 + 1, x1 + 5)) + list(range(x2 - 4, x2)):
            hgt = 3 + (x * 7 + z * 3) % 3
            for y in range(G0 + 1, G0 + 1 + hgt):
                W.set(x, y, z, "hay_block" if (z // 4) % 2 else "composter" if y == G0 + 1 else "hay_block")
    for z in range(z1 + 2, tz1 - 2, 3):                         # grain bins (barrels) and sacks along the nave
        W.set(x1 + 6, G0 + 1, z, "barrel[facing=up]")
        W.set(x2 - 6, G0 + 1, z, "barrel[facing=up]")
        W.set(x1 + 6, G0 + 2, z, "brown_wool" if z % 2 else "barrel[facing=up]")
    # A hay cart on the threshing floor, a hoist hanging from the tie beam, a scale.
    cx, cz = (x1 + x2) // 2, -245
    W.box(cx - 2, G0 + 2, cz - 1, cx + 2, G0 + 2, cz + 1, "spruce_slab[type=bottom]")
    for dx in (-2, 2):
        for dz in (-1, 1):
            W.set(cx + dx, G0 + 1, cz + dz * 2, "dark_oak_trapdoor[facing=" + ("north" if dz < 0 else "south") + ",open=true]")
    W.box(cx - 1, G0 + 3, cz, cx + 1, G0 + 3, cz, "hay_block")
    W.set(cx + 3, G0 + 2, cz, "oak_fence")
    W.set(cx + 4, G0 + 2, cz, "oak_fence")
    W.box(cx, G0 + 6, cz - 3, cx, G0 + h - 1, cz - 3, "iron_chain")
    W.set(cx, G0 + 5, cz - 3, "hay_block")
    W.set(x1 + 2, G0 + 1, -243, "lectern[facing=east]")
    W.set(x1 + 2, G0 + 1, -247, "grindstone[face=floor,facing=east]")
    # The hayloft over the north end, up a stair along the east wall.
    lz1, lz2 = z1 + 1, z1 + 7
    for x in range(x1 + 1, x2):
        for z in range(lz1, lz2 + 1):
            W.set(x, G0 + 5, z, "spruce_planks")
            for y in range(G0 + 6, G0 + 9):
                W.set(x, y, z, "air")
            if (x + z) % 3 == 0:
                W.set(x, G0 + 6, z, "hay_block")
    for x in range(x1 + 1, x2):
        W.set(x, G0 + 6, lz2, "spruce_fence")
    L.flight(x2 - 3, lz2 + 5, x2 - 1, lz2 + 5, G0, "north", 5, mat="spruce", fill="spruce_planks", rail="spruce_fence")
    for x in range(x2 - 3, x2):
        W.set(x, G0 + 6, lz2, "air")
        for z in range(lz2 + 1, lz2 + 7):
            for y in range(G0 + 1, G0 + 5):
                if W.get(x, y, z) == "minecraft:hay_block" or (W.get(x, y, z) or "").startswith("minecraft:composter"):
                    W.set(x, y, z, "air")
    for z in range(z1 + 4, z2 - 2, 4):                          # lights along the wall tops and on the posts
        for x in (x1, x2):
            W.set(x, G0 + h - 1, z + 2, "sea_lantern")
    for z in range(z1 + 8, z2 - 2, 8):                          # lanterns hung from the tie beams
        for x in (x1 + 8, x2 - 8):
            W.set(x, G0 + h - 1, z, "iron_chain")
            W.set(x, G0 + h - 2, z, "lantern[hanging=true]")
    L.label((x1 + x2) // 2, ridge + 3, (z1 + z2) // 2, "Great Tithe Barn", "yellow")
    R.check("tithe barn threshing floor", cx, G0 + 1, -243)
    R.check("hayloft", (x1 + x2) // 2, G0 + 6, lz1 + 2)
    W.set(x2 - 8, G0 + 1, -258, "copper_chest[facing=west]")     # a copper golem sorts the grain store
    for z in (-257, -256, -255):
        W.set(x2 - 8, G0 + 1, z, "chest[facing=west]")
    for z in range(-258, -254):
        for y in range(G0 + 2, G0 + 5):
            W.set(x2 - 8, y, z, "air")
    R.mob("copper_golem", x2 - 10, G0 + 1, -256)
    R.mob("villager", cx, G0 + 1, -244, yaw=90, name="Granger Piers", job="farmer", still=True,
          say="Every tenth sheaf comes here. The tithe barn never sleeps at harvest.")
    R.mob("cat", cx - 3, G0 + 1, -238, name="Barn Cat")
