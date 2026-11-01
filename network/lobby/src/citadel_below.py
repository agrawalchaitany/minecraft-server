"""Below the Citadel (see docs/citadel-design.md, "Underground"):

    Undercroft   a rib-vaulted cellar under the Great Hall (as under Windsor's St George's Hall and Durham's
                 Great Hall): casks of ale and wine, stores; a spiral stair up to the buttery.
    Cistern      a pillared water cistern under the Court of Honour with stone walkways; a passage from the
                 undercroft.
    Dungeon      under the keep: a guard room, cells behind bars off a central passage, an oubliette under an
                 iron grille (Pembroke, Warwick); a stair turret down from the keep's entrance hall.
    Escape tunnel  from the dungeon down under the high castle and the outer curtain to a hidden exit in a
                 hermit's cell outside the walls on the north cliff (a sally port / postern, as at Pevensey).
"""
from __future__ import annotations

from citadel import G0, G1, G2
from citadel_lib import face_of

LIT = "sea_lantern"


def carve(W, x1, z1, x2, z2, y1, y2, floor=None, floor_y=None):
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            for y in range(y1, y2 + 1):
                W.set(x, y, z, "air")
            if floor:
                W.set(x, floor_y if floor_y is not None else y1 - 1, z, floor)


def build(R):
    undercroft(R)
    cistern(R)
    dungeon(R)
    escape_tunnel(R)


def undercroft(R):
    W, F, L = R.W, R.F, R.L
    x1, z1, x2, z2 = -58, -242, -40, -200                         # under the Great Hall
    carve(W, x1, z1, x2, z2, G0 + 1, G1 - 2, "polished_andesite", G0)
    pillars = [(x, z) for x in (-52, -46) for z in range(-236, -203, 6)]
    for px, pz in pillars:
        W.box(px, G0 + 1, pz, px, G0 + 4, pz, "polished_andesite")
    L.palm_vault(x1, z1, x2, z2, G0 + 5, G1 - 2, pillars, mat="stone_bricks", rib="polished_andesite")
    for z in range(z1 + 1, z2, 2):                                 # casks along both walls, two high
        for x in (x1, x2):
            W.set(x, G0 + 1, z, f"barrel[facing={'east' if x == x1 else 'west'}]")
            W.set(x, G0 + 2, z, f"barrel[facing={'east' if x == x1 else 'west'}]")
    for px, pz in pillars[::2]:                                    # racks round some of the pillars
        for dx, dz in ((1, 0), (-1, 0)):
            W.set(px + dx, G0 + 1, pz + dz, "barrel[facing=up]")
    for x in range(-56, -43, 4):
        W.set(x, G0 + 1, -240, "chest[facing=south]")
        W.set(x + 1, G0 + 1, -240, "hay_block")
    # The spiral stair up into the buttery, and the passage to it.
    sx, sz = -57, -194
    carve(W, -59, -196, -55, -192, G0 + 1, G1 - 1, "polished_andesite", G0)
    carve(W, -58, -199, -56, -197, G0 + 1, G0 + 3, "polished_andesite", G0)
    L.spiral(sx, sz, G0 + 1, G1)
    for x in (-59, -58):                                      # move the buttery's casks clear of the stair head
        for z in range(-196, -192):
            for y in (G1 + 1, G1 + 2):
                if "stairs" not in (W.get(x, y, z) or ""):
                    W.set(x, y, z, "air")
    for z in range(-196, -192):
        W.set(-54, G1 + 1, z, "barrel[facing=west]")
        W.set(-54, G1 + 2, z, "barrel[facing=west]")
    L.label(-49, G0 + 4, -221, "Undercroft", "gold")
    L.label(sx, G1 + 4, sz, "Stair to the Undercroft", "gray")
    R.check("undercroft", -49, G0 + 1, -221)


def cistern(R):
    W, L = R.W, R.L
    x1, z1, x2, z2 = -20, -230, 20, -196                           # under the Court of Honour
    carve(W, x1, z1, x2, z2, G0 - 1, G1 - 2)
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            W.set(x, G0 - 2, z, "stone_bricks")
            walk = x in (x1, x2) or z in (z1, z2) or abs(x) <= 1 or -214 <= z <= -212
            if walk:
                W.set(x, G0 - 1, z, "stone_bricks")
                W.set(x, G0, z, "polished_andesite")
            else:
                W.set(x, G0 - 1, z, "water")
                W.set(x, G0, z, "water")
    for x in range(-15, 16, 5):                                     # a forest of columns with lit capitals
        for z in range(-227, -198, 5):
            if abs(x) > 1 and not -214 <= z <= -212:
                W.box(x, G0 - 1, z, x, G1 - 3, z, "stone_bricks")
                W.set(x, G1 - 4, z, "chiseled_stone_bricks")
                W.set(x, G1 - 2, z, LIT)
    for x in range(x1, x2 + 1):                                     # barrel vault strips between the rows
        for z in range(z1, z2 + 1):
            if (z - z1) % 5 == 0:
                W.set(x, G1 - 2, z, "stone_bricks")
    # The passage from the undercroft's east wall.
    carve(W, -39, -221, -21, -219, G0 + 1, G0 + 3, "polished_andesite", G0)
    for x in range(-38, -21, 4):
        W.set(x, G0 + 4, -220, LIT)
    L.label(0, G0 + 4, -213, "Cistern", "aqua")
    R.check("cistern", 0, G0 + 1, -213)


def dungeon(R):
    W, F, L = R.W, R.F, R.L
    x1, z1, x2, z2 = -16, -304, 16, -274                           # under the keep
    walls = W.mix("cobblestone*3,mossy_cobblestone*2,stone_bricks*2,cracked_stone_bricks*1")
    for x in range(x1 - 1, x2 + 2):
        for z in range(z1 - 1, z2 + 2):
            for y in range(G1, G2 - 1):
                edge = x in (x1 - 1, x2 + 1) or z in (z1 - 1, z2 + 1) or y == G1
                W.set(x, y, z, walls if edge else "air")
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            W.set(x, G1, z, "cobblestone" if (x * 3 + z) % 4 else "mossy_cobblestone")
    # Cells either side of the passage (x -2..2), behind bars, each with a door.
    for side in (-1, 1):
        xb = 3 * side
        for z in range(z1, -280):
            for y in range(G1 + 1, G1 + 4):
                W.set(xb, y, z, "iron_bars")
        for zc in range(z1, -280, 5):
            for x in range(min(xb, x2 * side), max(xb, x2 * side) + 1):
                for y in range(G1 + 1, G2 - 1):
                    W.set(x, y, zc, walls)
            dz = zc + 2
            if dz < -280:
                W.set(xb, G1 + 1, dz, f"spruce_door[half=lower,facing={'east' if side < 0 else 'west'},hinge=left]")
                W.set(xb, G1 + 2, dz, f"spruce_door[half=upper,facing={'east' if side < 0 else 'west'},hinge=left]")
                inner = xb + 5 * side
                W.set(inner, G1 + 1, dz - 1, "hay_block")
                W.set(inner, G1 + 1, dz + 1, "cauldron")
                W.set(inner + side * 4, G1 + 3, dz, "chain")
                W.set(inner + side * 4, G1 + 2, dz, "chain")
    for side in (-1, 1):                                      # the last cells' wall towards the guard room
        for x in range(3, x2 + 1):
            for y in range(G1 + 1, G2 - 1):
                W.set(x * side, y, -280, walls)
    for z in range(z1 + 2, -280, 6):
        W.set(0, G2 - 2, z, "soul_lantern[hanging=true]")
    # The guard room at the south end: a table, the keys (chests), arms.
    F.long_table(-6, -277, 6, -277, G1 + 1, wood="spruce")
    for x in (-10, 10):
        W.set(x, G1 + 1, -275, "chest[facing=south]")
        W.set(x, G1 + 1, -279, "barrel[facing=up]")
        W.set(x, G1 + 2, -279, "lightning_rod")
    for x in (-8, 8):
        W.set(x, G2 - 2, -277, "lantern[hanging=true]")
    # The oubliette: a narrow pit under an iron grille in the floor.
    ox, oz = 12, -283
    for y in range(G1 - 7, G1):
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                bottle = (dx, dz) == (0, 0) or y < G1 - 1           # a narrow neck, a wider chamber below
                W.set(ox + dx, y, oz + dz, "air" if y > G1 - 7 and bottle else walls)
    W.set(ox, G1, oz, "iron_trapdoor[facing=north,half=top,open=false]")
    L.label(ox, G1 + 3, oz, "Oubliette", "dark_red")
    # The stair turret down from the keep's entrance hall (south-west corner of the hall).
    sx, sz = -14, -274
    carve(W, -16, -276, -12, -272, G1 + 1, G2 - 1)
    for x in range(-16, -11):
        for z in range(-276, -271):
            W.set(x, G1, z, "cobblestone")
            edge = x in (-16, -12) or z in (-276, -272)
            for y in range(G2 + 1, G2 + 5):
                W.set(x, y, z, "stone_bricks" if edge else "air")
            W.set(x, G2 + 5, z, "stone_brick_slab[type=bottom]")
    W.set(-14, G2 + 1, -276, "dark_oak_door[half=lower,facing=north,hinge=left]")
    W.set(-14, G2 + 2, -276, "dark_oak_door[half=upper,facing=north,hinge=left]")
    L.spiral(sx, sz, G1 + 1, G2)
    L.label(-14, G2 + 6, -276, "Down to the Dungeon", "dark_red")
    L.label(0, G1 + 4, -290, "Dungeon", "dark_red")
    R.check("dungeon", 0, G1 + 1, -290)
    R.check("dungeon guard room", 0, G1 + 1, -275)


def escape_tunnel(R):
    W, L = R.W, R.L
    # From the dungeon's north end through a door, a passage, then a long stair down under the walls.
    carve(W, -1, -308, 1, -305, G1 + 1, G1 + 3, "cobblestone", G1)
    for x in (-1, 0, 1):
        hinge = "left" if x <= 0 else "right"
        W.set(x, G1 + 1, -305, f"spruce_door[half=lower,facing=north,hinge={hinge}]")
        W.set(x, G1 + 2, -305, f"spruce_door[half=upper,facing=north,hinge={hinge}]")
    L.flight(-1, -322, 1, -322, G0 - 5, "south", 15, mat="cobblestone", fill="cobblestone", rail="cobblestone_wall", rails=False)
    for i in range(15):                                           # head room and walls along the stair
        z = -322 + i
        y = G0 - 4 + i
        for x in (-2, 2):
            for yy in range(y - 1, y + 4):
                W.set(x, yy, z, "cobblestone")
        for x in (-1, 0, 1):
            W.set(x, y + 4, z, "cobblestone")
    carve(W, -1, -325, 14, -323, G0 - 4, G0 - 2, "cobblestone", G0 - 5)      # the long tunnel east
    for x in range(-2, 16):
        for z in (-326, -322):
            for y in range(G0 - 5, G0 - 1):
                if not (z == -322 and -1 <= x <= 1):
                    W.set(x, y, z, "mossy_cobblestone" if (x + y) % 3 == 0 else "cobblestone")
        for z in range(-326, -321):
            if not (z == -322 and -1 <= x <= 1):                 # the foot of the stair keeps its head room
                W.set(x, G0 - 1, z, "cobblestone")
    for x in range(0, 15, 5):
        W.set(x, G0 - 1, -324, LIT)
    L.flight(15, -325, 15, -323, G0 - 5, "east", 5, mat="cobblestone", fill="cobblestone", rails=False)
    # The hermit's cell over the exit, outside the walls on the north cliff.
    hx1, hz1, hx2, hz2 = 13, -328, 23, -320
    for x in range(hx1, hx2 + 1):
        for z in range(hz1, hz2 + 1):
            edge = x in (hx1, hx2) or z in (hz1, hz2)
            if not (15 <= x <= 18 and -325 <= z <= -323):
                W.set(x, G0, z, "mossy_cobblestone" if (x + z) % 3 else "cobblestone")
            for y in range(G0 + 1, G0 + 5):
                W.set(x, y, z, W.mix("mossy_cobblestone*2,cobblestone*2,stone_bricks*1") if edge else "air")
    W.gable(hx1, hz1, hx2, hz2, G0 + 5, "x", "spruce_stairs", "spruce_planks", overhang=1, wall="mossy_cobblestone")
    for x in range(14, 19):                                      # rail round the stairwell
        W.set(x, G0 + 1, -326, "cobblestone_wall")
        W.set(x, G0 + 1, -322, "cobblestone_wall")
    for z in (-325, -324, -323):
        W.set(14, G0 + 1, z, "cobblestone_wall")
    W.set(hx2, G0 + 1, -324, "spruce_door[half=lower,facing=east,hinge=left]")
    W.set(hx2, G0 + 2, -324, "spruce_door[half=upper,facing=east,hinge=left]")
    W.set(21, G0 + 1, -327, "lectern[facing=south]")
    W.set(21, G0 + 1, -321, "candle[candles=3,lit=true]")
    W.set(22, G0 + 1, -327, "barrel[facing=up]")
    L.label(18, G0 + 7, -324, "Hermit's Cell", "gray")
    L.label(7, G0 - 2, -324, "Escape Tunnel", "dark_red")
    R.check("escape tunnel", 7, G0 - 4, -324)
    R.check("hermit's cell (secret exit)", 21, G0 + 1, -324)
