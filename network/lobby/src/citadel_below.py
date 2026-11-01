"""Below the Citadel (docs/citadel-design.md, "Underground"): a network of vaulted chambers and passages.

    Undercroft     a rib-vaulted cellar under the Great Hall (Windsor, Durham): casks; spiral stair to the buttery
    Cistern        a pillared water hall under the Court of Honour, walkways with balustrades
    Royal Crypt    under the Royal Chapel: the royal tombs between two rows of piers; spiral stair to the nave
    Crossing Hall  a great vaulted hall under the outer ward where the passages meet
    Dungeon        under the keep: guard room, cells, an oubliette; stair turret from the keep's Guard Hall;
                   the King's Stair (a secret turret from the King's Closet) comes down beside it
    Passages       Crossing <-> Cistern <-> Undercroft and Crypt; Cistern <-> Dungeon (the North Spine)
    Escape tunnel  dungeon -> under the walls -> a hermit's cell outside the north wall (a sally port)
    The Underway   Crossing -> south under the Bridge Gate -> an enclosed stone gallery slung under the viaduct
                   -> into the main island's rock -> the Crystal Cave, whose ladder climbs the old well to the
                   town square: the escape to the main island
"""
from __future__ import annotations

import math

from citadel import G0, G1, G2
from citadel_lib import face_of

LIT = "sea_lantern"
U = G0 - 12                                       # floor of the deep level: the Crossing and the Underway


def carve(W, x1, z1, x2, z2, y1, y2, floor=None, floor_y=None):
    for x in range(min(x1, x2), max(x1, x2) + 1):
        for z in range(min(z1, z2), max(z1, z2) + 1):
            for y in range(y1, y2 + 1):
                W.set(x, y, z, "air")
            if floor:
                W.set(x, floor_y if floor_y is not None else y1 - 1, z, floor)


def passage(W, cells, floor_y, height=3, half=1, lights=6, mat="stone_bricks", slits=True):
    """A passage along a list of (x, z) centre cells: interior 2*half+1 wide and `height` high on a floor at
    floor_y. Where it runs through rock it is simply cut; where it crosses open air it becomes an enclosed
    stone gallery (walls, floor and roof built round it), with slit windows."""
    lit = 0
    prev = None
    for (cx, cz) in cells:
        along_x = prev is not None and prev[1] == cz
        prev = (cx, cz)
        for a in range(-half - 1, half + 2):
            x, z = (cx, cz + a) if along_x else (cx + a, cz)
            for y in range(floor_y - 1, floor_y + height + 2):
                inside = abs(a) <= half and floor_y < y <= floor_y + height
                if inside:
                    W.set(x, y, z, "air")
                elif y == floor_y and abs(a) <= half:
                    W.set(x, y, z, "polished_andesite" if (x + z) % 2 else mat)
                else:
                    cur = W.get(x, y, z)
                    if cur is None or cur == "minecraft:air":
                        glass = slits and abs(a) == half + 1 and y == floor_y + 2 and (cx + cz) % 4 == 0
                        W.set(x, y, z, "glass_pane" if glass else mat)
        lit += 1


def line(a, b):
    (ax, az), (bx, bz) = a, b
    out = []
    if ax == bx:
        step = 1 if bz > az else -1
        out = [(ax, z) for z in range(az, bz + step, step)]
    else:
        step = 1 if bx > ax else -1
        out = [(x, az) for x in range(ax, bx + step, step)]
    return out


def build(R):
    undercroft(R)
    cistern(R)
    crypt(R)
    crossing(R)
    dungeon(R)
    north_spine(R)
    escape_tunnel(R)
    underway(R)


def undercroft(R):
    W, F, L = R.W, R.F, R.L
    x1, z1, x2, z2 = -58, -242, -40, -200
    carve(W, x1, z1, x2, z2, G0 + 1, G1 - 2, "polished_andesite", G0)
    pillars = [(x, z) for x in (-52, -46) for z in range(-236, -203, 6)]
    for px, pz in pillars:
        W.box(px, G0 + 1, pz, px, G0 + 4, pz, "polished_andesite")
    L.palm_vault(x1, z1, x2, z2, G0 + 5, G1 - 2, pillars, mat="stone_bricks", rib="polished_andesite")
    for z in range(z1 + 1, z2, 2):
        for x in (x1, x2):
            W.set(x, G0 + 1, z, f"barrel[facing={'east' if x == x1 else 'west'}]")
            W.set(x, G0 + 2, z, f"barrel[facing={'east' if x == x1 else 'west'}]")
    for px, pz in pillars[::2]:
        for dx in (1, -1):
            W.set(px + dx, G0 + 1, pz, "barrel[facing=up]")
    for x in range(-56, -43, 4):
        W.set(x, G0 + 1, -240, "chest[facing=south]")
        W.set(x + 1, G0 + 1, -240, "hay_block")
    sx, sz = -57, -194
    carve(W, -59, -196, -55, -192, G0 + 1, G1 - 1, "polished_andesite", G0)
    carve(W, -58, -199, -56, -197, G0 + 1, G0 + 3, "polished_andesite", G0)
    L.spiral(sx, sz, G0 + 1, G1)
    for x in (-59, -58):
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
    x1, z1, x2, z2 = -20, -230, 20, -196
    carve(W, x1, z1, x2, z2, G0 - 1, G1 - 2)
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            W.set(x, G0 - 2, z, "stone_bricks")
            walk = x <= x1 + 2 or x >= x2 - 2 or z <= z1 + 2 or z >= z2 - 2 or abs(x) <= 1 or -214 <= z <= -212
            if walk:
                W.set(x, G0 - 1, z, "stone_bricks")
                W.set(x, G0, z, "polished_andesite")
            else:
                W.set(x, G0 - 1, z, "water")
                W.set(x, G0, z, "water")
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if W.get(x, G0, z) == "minecraft:polished_andesite" and any(
                    W.get(x + ox, G0, z + oz) == "minecraft:water" for ox, oz in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                W.set(x, G0 + 1, z, "stone_brick_wall")
    for x in range(-15, 16, 5):
        for z in range(-227, -198, 5):
            if abs(x) > 1 and not -215 <= z <= -211:
                W.box(x, G0 - 1, z, x, G1 - 3, z, "stone_bricks")
                W.set(x, G1 - 4, z, "chiseled_stone_bricks")
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if (z - z1) % 5 == 0:
                W.set(x, G1 - 2, z, "stone_bricks")
    carve(W, -39, -221, -21, -219, G0 + 1, G0 + 3, "polished_andesite", G0)   # to the undercroft
    L.label(0, G0 + 4, -213, "Cistern", "aqua")
    R.check("cistern", 0, G0 + 1, -213)


def crypt(R):
    """The Royal Crypt under the chapel: royal tombs between two rows of piers, a founder's tomb in gold."""
    W, F, L = R.W, R.F, R.L
    x1, z1, x2, z2 = 41, -243, 57, -209
    carve(W, x1, z1, x2, z2, G0 + 1, G1 - 2, "polished_andesite", G0)
    pillars = [(x, z) for x in (46, 52) for z in range(-238, -212, 6)]
    for px, pz in pillars:
        W.box(px, G0 + 1, pz, px, G0 + 4, pz, "quartz_pillar")
    L.palm_vault(x1, z1, x2, z2, G0 + 5, G1 - 2, pillars, mat="smooth_quartz", rib="quartz_bricks")
    for i, z in enumerate(range(-237, -213, 6)):                     # the royal tombs, effigies on the lids
        for tx in (43, 55):
            W.box(tx - 1, G0 + 1, z, tx, G0 + 1, z + 2, "polished_andesite")
            W.set(tx - 1, G0 + 2, z, "quartz_slab[type=bottom]")
            W.set(tx, G0 + 2, z, "quartz_slab[type=bottom]")
            W.set(tx - 1, G0 + 2, z + 1, "white_carpet")
            W.set(tx, G0 + 2, z + 1, "white_carpet")
            W.set(tx - 1 if tx < 49 else tx, G0 + 2, z + 2, "candle[candles=3,lit=true]")
        L.banner(x1 if i % 2 else x2, G0 + 6, z + 1, ["purple", "yellow", "purple"])
    W.box(48, G0 + 1, -242, 50, G0 + 2, -239, "gold_block")          # the founder's tomb
    W.box(48, G0 + 3, -242, 50, G0 + 3, -239, "quartz_slab[type=bottom]")
    W.set(49, G0 + 4, -242, "end_rod[facing=up]")
    # Stair up into the chapel nave, with a balustrade round its well in the nave.
    sx, sz = 55, -212
    L.spiral(sx, sz, G0 + 1, G1)
    for x in range(sx - 2, sx + 3):
        for z in range(sz - 2, sz + 3):
            if (x in (sx - 2, sx + 2) or z in (sz - 2, sz + 2)) and (x, z) != (sx - 2, sz):
                W.set(x, G1 + 1, z, "quartz_bricks" if x in (sx - 2, sx + 2) and z in (sz - 2, sz + 2) else "andesite_wall")
    carve(W, 21, -221, 40, -219, G0 + 1, G0 + 3, "polished_andesite", G0)      # to the cistern
    L.label(49, G0 + 5, -226, "Royal Crypt", "light_purple")
    L.label(sx, G1 + 4, sz + 3, "Stair to the Crypt", "gray")
    R.check("royal crypt", 49, G0 + 1, -226)


def crossing(R):
    """The Crossing Hall: a great vaulted hall deep under the outer ward where the passages meet: north to
    the cistern, south to the Underway, east and west to storerooms."""
    W, L = R.W, R.L
    x1, z1, x2, z2 = -12, -164, 12, -144
    carve(W, x1, z1, x2, z2, U + 1, U + 9, "polished_andesite", U)
    pillars = [(-5, -158), (5, -158), (-5, -150), (5, -150)]
    for px, pz in pillars:
        W.box(px, U + 1, pz, px, U + 5, pz, "polished_andesite")
    L.palm_vault(x1, z1, x2, z2, U + 6, U + 9, pillars, mat="stone_bricks", rib="polished_andesite")
    for x in range(x1, x2 + 1):                                        # a compass rose in the floor
        for z in range(z1, z2 + 1):
            d = math.hypot(x, z + 154)
            if d < 4:
                W.set(x, U, z, "gold_block" if d < 1 else "polished_diorite" if (x == 0 or z == -154) else "polished_blackstone")
    for side in (-1, 1):                                              # storerooms east and west
        sx1, sx2 = (13, 24) if side > 0 else (-24, -13)
        carve(W, sx1, -158, sx2, -150, U + 1, U + 5, "polished_andesite", U)
        for z in range(-157, -150, 2):
            W.set(sx2 if side > 0 else sx1, U + 1, z, "barrel[facing=up]")
            W.set(sx2 if side > 0 else sx1, U + 2, z, "barrel[facing=up]")
        L.label((sx1 + sx2) // 2, U + 4, -154, "Storeroom", "gray")
    for x in (x1, x2):
        for z in range(z1 + 2, z2, 4):
            L.banner(x, U + 7, z, ["blue", "yellow", "blue"])
    L.label(0, U + 6, -154, "The Crossing", "gold")
    R.check("crossing hall", 0, U + 1, -154)
    # North: up a long stair to the cistern.
    carve(W, -1, -165, 1, -165, U + 1, U + 3, "polished_andesite", U)
    L.flight(-1, -166, 1, -166, U, "north", 12, mat="stone_brick", fill="stone_bricks", rails=False)
    for i in range(12):
        z, y = -166 - i, U + 1 + i
        for x in (-2, 2):
            for yy in range(y - 1, y + 4):
                W.set(x, yy, z, "stone_bricks")
        for x in (-1, 0, 1):
            W.set(x, y + 4, z, "stone_bricks")
    carve(W, -1, -195, 1, -178, G0 + 1, G0 + 3, "polished_andesite", G0)


def dungeon(R):
    W, F, L = R.W, R.F, R.L
    x1, z1, x2, z2 = -24, -314, 24, -276                           # under the keep
    walls = W.mix("cobblestone*3,mossy_cobblestone*2,stone_bricks*2,cracked_stone_bricks*1")
    for x in range(x1 - 1, x2 + 2):
        for z in range(z1 - 1, z2 + 2):
            for y in range(G1, G2 - 1):
                edge = x in (x1 - 1, x2 + 1) or z in (z1 - 1, z2 + 1) or y == G1
                W.set(x, y, z, walls if edge else "air")
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            W.set(x, G1, z, "cobblestone" if (x * 3 + z) % 4 else "mossy_cobblestone")
    guard = -285                                                   # cells north of it, the guard room south
    for side in (-1, 1):
        xb = 3 * side
        for z in range(z1, guard):
            for y in range(G1 + 1, G1 + 4):
                W.set(xb, y, z, "iron_bars")
        for zc in list(range(z1, guard, 5)) + [guard]:
            for x in range(min(xb, x2 * side), max(xb, x2 * side) + 1):
                for y in range(G1 + 1, G2 - 1):
                    W.set(x, y, zc, walls)
            dz = zc + 2
            if dz < guard:
                W.set(xb, G1 + 1, dz, f"spruce_door[half=lower,facing={'east' if side < 0 else 'west'},hinge=left]")
                W.set(xb, G1 + 2, dz, f"spruce_door[half=upper,facing={'east' if side < 0 else 'west'},hinge=left]")
                W.set(xb + 6 * side, G1 + 1, dz - 1, "hay_block")
                W.set(xb + 6 * side, G1 + 1, dz + 1, "cauldron")
                W.box(xb + 12 * side, G1 + 2, dz, xb + 12 * side, G1 + 4, dz, "iron_chain")
    for z in range(z1 + 2, guard, 4):
        W.set(0, G2 - 2, z, "soul_lantern[hanging=true]")
        W.set(0, G2 - 1, z, "stone_bricks")
    F.long_table(-6, -280, 6, -280, G1 + 1, wood="spruce")            # the guard room
    for x in (-14, 14):
        W.set(x, G1 + 1, -278, "chest[facing=south]")
        W.set(x, G1 + 1, -283, "barrel[facing=up]")
        W.set(x, G1 + 2, -283, "lightning_rod")
    lightgridrow = [(-18, -280), (-9, -280), (0, -283), (9, -280), (18, -280)]
    ox, oz = 18, -279                                              # the oubliette
    for y in range(G1 - 7, G1):
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                bottle = (dx, dz) == (0, 0) or y < G1 - 1
                W.set(ox + dx, y, oz + dz, "air" if y > G1 - 7 and bottle else walls)
    W.set(ox, G1, oz, "iron_trapdoor[facing=north,half=top,open=false]")
    L.label(ox, G1 + 3, oz, "Oubliette", "dark_red")
    # The stair turret down from the keep's Guard Hall.
    sx, sz = -22, -271
    carve(W, -24, -273, -20, -269, G1 + 1, G2 - 1)
    carve(W, -23, -275, -21, -274, G1 + 1, G1 + 3, "cobblestone", G1)
    for x in range(-24, -19):
        for z in range(-273, -268):
            W.set(x, G1, z, "cobblestone")
            edge = x in (-24, -20) or z in (-273, -269)
            for y in range(G2 + 1, G2 + 5):
                W.set(x, y, z, "stone_bricks" if edge else "air")
            W.set(x, G2 + 5, z, "stone_brick_slab[type=bottom]")
    W.set(-22, G2 + 1, -273, "dark_oak_door[half=lower,facing=north,hinge=left]")
    W.set(-22, G2 + 2, -273, "dark_oak_door[half=upper,facing=north,hinge=left]")
    L.spiral(sx, sz, G1 + 1, G2)
    W.set(-22, G2 + 4, -271, "lantern[hanging=true]")
    L.label(-22, G2 + 6, -273, "Down to the Dungeon", "dark_red")
    # The King's Stair comes down to here, by a passage along the dungeon's west wall.
    carve(W, -33, -292, -26, -290, G1 + 1, G1 + 3, "cobblestone", G1)
    carve(W, -28, -290, -26, -279, G1 + 1, G1 + 3, "cobblestone", G1)
    carve(W, -26, -282, x1, -280, G1 + 1, G1 + 3, "cobblestone", G1)
    L.label(-27, G1 + 4, -286, "To the King's Stair", "light_purple")
    L.label(0, G1 + 4, -300, "Dungeon", "dark_red")
    R.check("dungeon", 0, G1 + 1, -300)
    R.check("dungeon guard room", 0, G1 + 1, -278)


def north_spine(R):
    """From the cistern north under the Royal Stair and the High Gate, up a broad stair to the dungeon: 5 wide,
    5 high, with 5 blocks of head room over every step."""
    W, L = R.W, R.L
    carve(W, -2, -255, 2, -231, G0 + 1, G0 + 5, "polished_andesite", G0)
    for z in range(-255, -230):
        for x in (-3, 3):
            for y in range(G0 + 1, G0 + 6):
                if not W.solid(x, y, z):
                    W.set(x, y, z, "stone_bricks")
        for x in range(-3, 4):
            if not W.solid(x, G0 + 6, z):
                W.set(x, G0 + 6, z, "stone_bricks")
    for z in range(-253, -231, 6):                                  # pilasters and a rib every six blocks
        for x in (-2, 2):
            W.box(x, G0 + 1, z, x, G0 + 5, z, "polished_andesite")
        W.box(-1, G0 + 5, z, 1, G0 + 5, z, "polished_andesite")
    L.flight(-2, -256, 2, -256, G0, "north", 10, mat="stone_brick", fill="stone_bricks", rails=False)
    for i in range(10):
        z, y = -256 - i, G0 + 1 + i
        for x in range(-2, 3):
            for yy in range(y + 1, y + 6):
                W.set(x, yy, z, "air")
            W.set(x, y + 6, z, "stone_bricks")
        for x in (-3, 3):
            for yy in range(y - 1, y + 7):
                W.set(x, yy, z, "stone_bricks")
    carve(W, -2, -275, 2, -266, G1 + 1, G1 + 5, "cobblestone", G1)
    for z in range(-275, -265):
        for x in (-3, 3):
            for y in range(G1 + 1, G1 + 6):
                W.set(x, y, z, "stone_bricks")
        for x in range(-3, 4):
            W.set(x, G1 + 6, z, "stone_bricks")
    L.label(0, G0 + 4, -240, "North Passage", "gray")


def escape_tunnel(R):
    """From the dungeon's north end down a stair under the high castle and the north curtain, along a tunnel
    to a hermit's cell outside the walls, where it comes up under a trapdoor hatch in the floor."""
    W, L = R.W, R.L
    cob = W.mix("cobblestone*3,mossy_cobblestone*1")
    carve(W, -2, -318, 2, -316, G1 + 1, G1 + 4, "cobblestone", G1)
    for x in (-1, 0, 1):
        hinge = "left" if x <= 0 else "right"
        for y in (G1 + 1, G1 + 2):
            W.set(x, y, -315, f"spruce_door[half={'lower' if y == G1 + 1 else 'upper'},facing=north,hinge={hinge}]")
        W.set(x, G1 + 3, -315, "air")
    L.flight(-1, -333, 1, -333, G0 - 5, "south", 15, mat="cobblestone", fill="cobblestone", rails=False)
    for i in range(15):
        z, y = -333 + i, G0 - 4 + i
        for x in (-1, 0, 1):
            for yy in range(y + 1, y + 5):
                W.set(x, yy, z, "air")
            W.set(x, y + 5, z, cob)
        for x in (-2, 2):
            for yy in range(y - 1, y + 6):
                W.set(x, yy, z, cob)
    # The tunnel: 3 wide, 4 high, walled and vaulted in rubble, from the stair foot east to under the cell.
    T = G0 - 5
    for x in range(-2, 20):
        for z in range(-337, -332):
            inside = -1 <= x <= 18 and -336 <= z <= -334
            stair = -1 <= x <= 1 and z == -333
            for y in range(T - 1, G0 + 1):
                if stair and y > T:
                    continue
                if inside and T < y < G0:
                    W.set(x, y, z, "air")
                elif y == T and inside:
                    W.set(x, y, z, "cobblestone")
                elif not inside or y <= T or y >= G0:
                    if not (inside and y == G0) and not W.solid(x, y, z):
                        W.set(x, y, z, cob)
    L.flight(15, -336, 15, -334, T, "east", 4, mat="cobblestone", fill="cobblestone", rails=False)
    # The hermit's cell over it, its floor bedded on rock all the way down so nothing shows outside.
    hx1, hz1, hx2, hz2 = 13, -339, 23, -331
    for x in range(hx1 - 1, hx2 + 2):
        for z in range(hz1 - 1, hz2 + 2):
            for y in range(G0 - 14, G0):
                if not W.solid(x, y, z) and not (-1 <= x <= 18 and -336 <= z <= -334 and T <= y):
                    W.set(x, y, z, cob)
    for x in range(hx1, hx2 + 1):
        for z in range(hz1, hz2 + 1):
            edge = x in (hx1, hx2) or z in (hz1, hz2)
            W.set(x, G0, z, "mossy_cobblestone" if (x + z) % 3 else "cobblestone")
            for y in range(G0 + 1, G0 + 5):
                W.set(x, y, z, W.mix("mossy_cobblestone*2,cobblestone*2,stone_bricks*1") if edge else "air")
    W.gable(hx1, hz1, hx2, hz2, G0 + 5, "x", "spruce_stairs", "spruce_planks", overhang=1, wall="mossy_cobblestone")
    # The hatch: dark oak trapdoors flush with the floor over the stair head. From inside the cell it looks
    # like a boarded patch of floor by the hearth; from below, push it open and climb out.
    for x in range(15, 19):
        for z in range(-336, -333):
            W.set(x, G0, z, "dark_oak_trapdoor[facing=east,half=top,open=false]")
    W.set(hx2, G0 + 1, -335, "spruce_door[half=lower,facing=east,hinge=left]")
    W.set(hx2, G0 + 2, -335, "spruce_door[half=upper,facing=east,hinge=left]")
    W.set(14, G0 + 1, -338, "red_bed[part=head,facing=west]")       # a hermit's simple furniture
    W.set(15, G0 + 1, -338, "red_bed[part=foot,facing=west]")
    W.set(14, G0 + 1, -332, "campfire[lit=true]")
    W.set(14, G0 + 2, -332, "air")
    W.set(21, G0 + 1, -338, "lectern[facing=south]")
    W.set(22, G0 + 1, -338, "barrel[facing=up]")
    W.set(20, G0 + 1, -332, "crafting_table")
    W.set(21, G0 + 1, -332, "candle[candles=3,lit=true]")
    W.set(19, G0 + 4, -335, "lantern[hanging=true]")
    L.label(18, G0 + 7, -335, "Hermit's Cell", "gray")
    L.label(7, G0 - 2, -335, "Escape Tunnel", "dark_red")
    R.check("escape tunnel", 7, T + 1, -335)
    R.check("hermit's cell (secret exit)", 21, G0 + 1, -335)
    R.mob("villager", 18, G0 + 1, -338, yaw=0, name="Brother Anselm", job="cleric", still=True,
          say="Few come this way... and fewer should know of it. Mind the hatch.")


def underway(R):
    """South from the Crossing under the Bridge Gate and out of the island's rock into an enclosed gallery
    hung beneath the viaduct, on towards the main island (the rest is built by link_to_main, after the
    main island's Crystal Cave exists)."""
    W, L = R.W, R.L
    passage(W, line((0, -143), (0, -70)), U)
    L.label(0, U + 3, -100, "The Underway", "gold")
    R.check("the underway", 0, U + 1, -100)


def link_to_main(W, label, checks):
    """The Underway's last stretch, inside the main island: south under the avenue and the plaza, west, then
    down a stair into the Crystal Cave (whose ladder climbs the old well to the town square)."""
    passage(W, line((0, -70), (0, -12)), U)
    passage(W, line((0, -12), (-18, -12)), U)
    # Find the cave floor south of the corner and stair down to it.
    fy = None
    for y in range(U, U - 16, -1):
        if W.solid(-18, y, -3) and not W.solid(-18, y + 1, -3) and not W.solid(-18, y + 2, -3):
            fy = y
            break
    fy = fy if fy is not None else U - 6
    steps = U - fy
    zb = -12 + steps
    for i in range(steps):                                          # a stair down southwards, walled
        z = -11 + i
        y = U - i
        for x in (-19, -18, -17):
            W.set(x, y, z, f"stone_brick_stairs[facing=north]")
            for yy in range(y + 1, y + 4):
                W.set(x, yy, z, "air")
            for yy in range(y - 4, y):
                if not W.solid(x, yy, z):
                    W.set(x, yy, z, "stone_bricks")
        for x in (-20, -16):
            for yy in range(y, y + 4):
                if not W.solid(x, yy, z):
                    W.set(x, yy, z, "stone_bricks")
    for z in range(zb, zb + 6):                                     # and a short level way into the cave
        for x in (-19, -18, -17):
            W.set(x, fy, z, "polished_andesite")
            for yy in range(fy + 1, fy + 4):
                W.set(x, yy, z, "air")
    label(-9, U + 3, -12, "The Underway to the Citadel", "gold")
    checks.append(("underway (main island)", 0, U + 1, -40))
