"""The castle: a palace-castle planned on one axis, from the Spire plaza northwards:

    grand stair - gatehouse - LOWER WARD road - inner gatehouse - UPPER WARD courtyard - throne room - clock tower

    Lower ward  (z -69..-49)  a working yard: stables on the west wall, barracks and forge on the east wall,
                              training yard, well and market stalls either side of the processional road.
    Cross wall  (z -72..-70)  inner gatehouse between two purple towers.
    Upper ward  (z -95..-73)  a garden court with a fountain, ringed by buildings set against the walls:
                north range:  clock tower in the middle (throne room, treasury, war room, study, clock room,
                              belfry; a spiral stair in its corner) with the banquet hall (west wing) and
                              the library (east wing) either side
                west range:   kitchen below, royal bedchamber above
                east range:   chapel, altar at the east end, rose window over the west door
Moat, outer curtain wall (walkable, reached by stairs from the lower ward) and eight towers surround it all.
"""
import math

from castle_details import details
from furniture import Furnisher

STONE = "stone_bricks*8,cracked_stone_bricks*2,mossy_stone_bricks*2,andesite*1,tuff_bricks*1"
BASE = "cobblestone*3,mossy_cobblestone*2,stone*2,andesite*2,tuff*1"
TOP = "stone_bricks*8,mossy_stone_bricks*3,cracked_stone_bricks*1"
FINE = "polished_andesite*3,stone_bricks*2,chiseled_stone_bricks*1"
QUARTZ = "smooth_quartz*3,calcite*2,quartz_bricks*1"
ROOF, RSTAIRS = "deepslate_tiles", "deepslate_tile_stairs"
GLASS = ["red", "orange", "yellow", "lime", "light_blue", "blue", "purple", "magenta"]

OX1, OZ1, OX2, OZ2 = -36, -98, 36, -46          # outer curtain wall, outer faces
CZ = -71                                         # cross wall centre line
TX1, TZ1, TX2, TZ2 = -7, -97, 7, -84            # clock tower walls


def build(W, Y, label):
    F = Furnisher(W)
    gy = Y + 6
    stone, base, top, fine = W.mix(STONE), W.mix(BASE), W.mix(TOP), W.mix(FINE)

    def wall_block(y):
        return base if y < gy + 3 else top if y > gy + 11 else stone

    # ================================================================ ground, moat, drawbridge
    for x in range(OX1 - 6, OX2 + 7):
        for z in range(OZ1 - 6, OZ2 + 7):
            out = max(OX1 - x, x - OX2, OZ1 - z, z - OZ2)
            if out <= 0:
                W.set(x, gy, z, W.mix("grass_block*8,moss_block*1,coarse_dirt*1"))
                for y in range(gy - 3, gy):
                    W.set(x, y, z, "dirt")
                for y in range(gy + 1, gy + 64):
                    W.set(x, y, z, "air")
            elif 2 <= out <= 4:
                for y in range(gy - 3, gy + 1):
                    W.set(x, y, z, "water" if y >= gy - 2 else "gravel")
                for y in range(gy + 1, gy + 6):
                    W.set(x, y, z, "air")
            elif out in (1, 5):
                W.set(x, gy, z, "mossy_stone_bricks" if out == 1 else "stone_bricks")
                W.set(x, gy - 1, z, "stone")
    for z in range(OZ2 + 1, OZ2 + 6):
        for x in range(-2, 3):
            W.set(x, gy, z, "spruce_planks" if x % 2 else "dark_oak_planks")
        W.set(-3, gy + 1, z, "dark_oak_fence")
        W.set(3, gy + 1, z, "dark_oak_fence")
    for x in (-3, 3):
        for y in range(gy + 2, gy + 9):
            W.set(x, y, OZ2 + 5 - (y - gy - 2) * 5 // 7, "chain")

    # ================================================================ walls and towers
    def curtain(x1, z1, x2, z2, h, thick=3):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                d = min(x - x1, x2 - x, z - z1, z2 - z)
                if d >= thick:
                    continue
                for y in range(gy - 6, gy + h + 1):
                    W.set(x, y, z, wall_block(y))
                if d == 0:
                    if (x + z) % 2 == 0:
                        W.set(x, gy + h + 1, z, top)
                        W.set(x, gy + h + 2, z, "stone_brick_slab[type=bottom]")
                    if (x + z) % 5 == 0:                       # arrow slits
                        W.set(x, gy + h - 4, z, "air")
                        W.set(x, gy + h - 5, z, "air")
        for x in range(x1 + 2, x2 - 1):
            W.set(x, gy + h - 1, z1 - 1, "stone_brick_stairs[facing=south,half=top]")
            W.set(x, gy + h - 1, z2 + 1, "stone_brick_stairs[facing=north,half=top]")
            W.set(x, gy + 1, z1 - 1, "mossy_stone_brick_stairs[facing=south]")
            W.set(x, gy + 1, z2 + 1, "mossy_stone_brick_stairs[facing=north]")
            if (x - x1) % 12 == 6:
                for i, c in enumerate(("red", "red", "yellow", "red", "red")):
                    W.set(x, gy + h - 3 - i, z1 - 1, f"{c}_wool")
                    W.set(x, gy + h - 3 - i, z2 + 1, f"{c}_wool")
            if (x - x1) % 6 == 0:
                W.set(x, gy + h + 1, z1 + thick - 1, "lantern")
                W.set(x, gy + h + 1, z2 - thick + 1, "lantern")
        for z in range(z1 + 2, z2 - 1):
            W.set(x1 - 1, gy + h - 1, z, "stone_brick_stairs[facing=east,half=top]")
            W.set(x2 + 1, gy + h - 1, z, "stone_brick_stairs[facing=west,half=top]")
            W.set(x1 - 1, gy + 1, z, "mossy_stone_brick_stairs[facing=east]")
            W.set(x2 + 1, gy + 1, z, "mossy_stone_brick_stairs[facing=west]")
            if (z - z1) % 12 == 6:
                for i, c in enumerate(("blue", "blue", "yellow", "blue", "blue")):
                    W.set(x1 - 1, gy + h - 3 - i, z, f"{c}_wool")
                    W.set(x2 + 1, gy + h - 3 - i, z, f"{c}_wool")
            if (z - z1) % 6 == 0:
                W.set(x1 + thick - 1, gy + h + 1, z, "lantern")
                W.set(x2 - thick + 1, gy + h + 1, z, "lantern")

    def tower(cx, cz, r, h, flag="red", walks=(), door=None):
        """A round tower with floors every 6, a ladder, a guard room, a doorway onto each wall walk
        that meets it (walks = heights above gy), a ground door (dx, dz) and a conical roof."""
        t = gy + h
        ri = int(round(r))
        for y in range(gy - 8, t + 1):
            W.disk(cx, y, cz, r, wall_block(y), ring=1.3)
            W.disk(cx, y, cz, r - 1.3, "air" if y > gy else "stone_bricks")
        for fy in sorted(set(list(range(gy + 6, t, 6)) + [gy + w for w in walks])):
            W.disk(cx, fy, cz, r - 1.3, "spruce_planks")
        for w in walks:
            for ox, oz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if W.solid(cx + ox * (ri + 1), gy + w, cz + oz * (ri + 1)):
                    for k in (ri - 1, ri, ri + 1):
                        for yy in (gy + w + 1, gy + w + 2):
                            W.set(cx + ox * k, yy, cz + oz * k, "air")
        lx = cx + ri - 2
        for y in range(gy + 1, t + 1):
            W.set(lx, y, cz, "ladder[facing=west]")
        if door:
            dx, dz = door
            for k in (ri - 1, ri):
                for yy in (gy + 1, gy + 2):
                    W.set(cx + dx * k, yy, cz + dz * k, "air")
        for y in range(gy + 4, t - 1, 6):
            for ox, oz, pane in ((ri, 0, "glass_pane[north=true,south=true]"), (-ri, 0, "glass_pane[north=true,south=true]"),
                                 (0, ri, "glass_pane[east=true,west=true]"), (0, -ri, "glass_pane[east=true,west=true]")):
                W.set(cx + ox, y, cz + oz, pane)
                W.set(cx + ox, y + 1, cz + oz, pane)
        g = gy + 6                                     # guard room on the first floor
        W.set(cx - 1, g + 1, cz + 1, "spruce_fence")
        W.set(cx - 1, g + 2, cz + 1, "lantern")
        W.set(cx - 2, g + 1, cz + 1, "spruce_stairs[facing=west]")
        W.set(cx - 1, g + 1, cz - 1, "white_bed[part=foot,facing=north]")
        W.set(cx - 1, g + 1, cz - 2, "white_bed[part=head,facing=north]")
        W.set(cx + 1, g + 1, cz - 1, "barrel[facing=up]")
        W.disk(cx, t, cz, r + 1, "stone_bricks", ring=1.2)
        W.disk(cx, t, cz, r - 0.2, "spruce_planks")
        W.set(lx, t, cz, "ladder[facing=west]")
        n = ri + 3
        for ddx in range(-n, n + 1):
            for ddz in range(-n, n + 1):
                d = math.hypot(ddx, ddz)
                if r + 0.2 < d <= r + 1.3:
                    f = ("east" if ddx < 0 else "west") if abs(ddx) >= abs(ddz) else ("south" if ddz < 0 else "north")
                    W.set(cx + ddx, t - 1, cz + ddz, f"stone_brick_stairs[facing={f},half=top]")
                    if (ddx + ddz) % 2 == 0:
                        W.set(cx + ddx, t + 1, cz + ddz, top)
        tip = W.cone(cx, t + 2, cz, r - 0.5, ROOF, RSTAIRS, step=0.45, top=None)
        W.box(cx, tip + 1, cz, cx, tip + 4, cz, "oak_fence")
        W.box(cx + 1, tip + 3, cz, cx + 3, tip + 4, cz, f"{flag}_wool")
        W.set(cx, tip + 5, cz, "gold_block")

    curtain(OX1, OZ1, OX2, OZ2, 14)

    # Cross wall between the two wards.
    for x in range(OX1 + 3, OX2 - 2):
        for z in range(CZ - 1, CZ + 2):
            for y in range(gy - 3, gy + 11):
                W.set(x, y, z, wall_block(y))
            if z != CZ and (x + z) % 2 == 0:
                W.set(x, gy + 11, z, top)
        if x % 6 == 0:
            W.set(x, gy + 11, CZ, "lantern")
        W.set(x, gy + 9, CZ + 2, "stone_brick_stairs[facing=north,half=top]")
        W.set(x, gy + 9, CZ - 2, "stone_brick_stairs[facing=south,half=top]")

    for cx, cz in ((OX1, OZ1), (OX2, OZ1), (OX1, OZ2), (OX2, OZ2)):
        tower(cx, cz, 6, 24, "red", walks=(14,))
    for cx in (OX1, OX2):
        tower(cx, CZ, 5, 22, "blue", walks=(14, 10))
    for sx in (-7, 7):
        tower(sx, CZ, 4, 18, "purple", walks=(10,), door=(0, 1))

    # Inner gatehouse through the cross wall, with a portcullis, a royal banner and gold trim.
    for x in range(-2, 3):
        for z in range(CZ - 1, CZ + 2):
            for y in range(gy + 1, gy + (7 if abs(x) <= 1 else 6)):
                W.set(x, y, z, "air")
            W.set(x, gy, z, "polished_andesite")
        W.set(x, gy + 7, CZ + 1, "chiseled_stone_bricks")
        W.set(x, gy + 6, CZ + 1, "iron_bars")
    for z in (CZ + 2, CZ - 2):
        for x in range(-4, 5):
            for y in range(gy + 8, gy + 11):
                W.set(x, y, z, "purple_wool" if abs(x) < 4 else "gold_block")
        W.set(0, gy + 9, z, "gold_block")
        for x in (-3, 3):
            W.set(x, gy + 3, z, "lantern")
            W.set(x, gy + 2, z, "polished_andesite_wall")
            W.set(x, gy + 1, z, "polished_andesite_wall")

    # Main gatehouse on the outer south wall.
    for sx in (-7, 7):
        tower(sx, OZ2, 5, 22, "yellow", walks=(14,))
    for x in range(-5, 6):
        for z in range(OZ2 - 3, OZ2 + 1):
            for y in range(gy - 6, gy + 15):
                W.set(x, y, z, wall_block(y))
    for z in range(OZ2 - 4, OZ2 + 2):
        for x in range(-2, 3):
            for y in range(gy + 1, gy + (8 if abs(x) <= 1 else 7)):
                W.set(x, y, z, "air")
            W.set(x, gy, z, "polished_andesite" if (x + z) % 2 else "stone_bricks")
        W.set(-2, gy + 7, z, "stone_brick_stairs[facing=east,half=top]")
        W.set(2, gy + 7, z, "stone_brick_stairs[facing=west,half=top]")
        if z % 2 == 0:
            W.set(-1, gy + 6, z, "lantern[hanging=true]")
            W.set(1, gy + 6, z, "lantern[hanging=true]")
    for x in range(-2, 3):
        W.set(x, gy + 7, OZ2 + 1, "iron_bars")
        W.set(x, gy + 8, OZ2 + 1, "chiseled_stone_bricks")
    for x in range(-3, 4):
        for y in range(gy + 9, gy + 14):
            W.set(x, y, OZ2 + 1, "blue_wool")
        W.set(x, gy + 12, OZ2 + 1, "gold_block")
    for y in range(gy + 9, gy + 14):
        W.set(0, y, OZ2 + 1, "gold_block")
    W.set(0, gy + 12, OZ2 + 1, "emerald_block")
    for x in range(-5, 6):
        if x % 2 == 0:
            W.set(x, gy + 15, OZ2 + 1, top)

    # ================================================================ building helpers
    def building(x1, z1, x2, z2, h, walls, axis, roofb=ROOF, rst=RSTAIRS, floor="spruce_planks",
                 base_mat=BASE, ceiling="dark_oak_planks"):
        """Walls x1..x2 / z1..z2 rising h above the ground, a flat ceiling at gy+h+1, a gable roof
        along axis on top. Interior emptied. Returns the ridge height."""
        wp, bp = W.P(walls), W.P(base_mat)
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                edge = x in (x1, x2) or z in (z1, z2)
                corner = x in (x1, x2) and z in (z1, z2)
                W.set(x, gy, z, "stone_bricks" if edge else floor)
                for y in range(gy + 1, gy + h + 1):
                    W.set(x, y, z, "air" if not edge else "polished_andesite" if corner else bp if y <= gy + 1 else wp)
                W.set(x, gy + h + 1, z, ceiling if not edge else wp)
        # A string course at the eaves.
        for x in range(x1 - 1, x2 + 2):
            for z in (z1 - 1, z2 + 1):
                W.set(x, gy + h, z, "stone_brick_stairs[facing=" + ("south" if z == z1 - 1 else "north") + ",half=top]")
        for z in range(z1, z2 + 1):
            for x in (x1 - 1, x2 + 1):
                W.set(x, gy + h, z, "stone_brick_stairs[facing=" + ("east" if x == x1 - 1 else "west") + ",half=top]")
        return W.gable(x1, z1, x2, z2, gy + h + 1, axis, rst, roofb, overhang=1, wall=walls)

    def door(x, z, facing, wood="dark_oak", wide=False):
        for k in ((-1, 0, 1) if wide else (0,)):
            ox, oz = (k, 0) if facing in ("north", "south") else (0, k)
            hinge = "left" if k <= 0 else "right"
            W.set(x + ox, gy + 1, z + oz, f"{wood}_door[half=lower,facing={facing},hinge={hinge}]")
            W.set(x + ox, gy + 2, z + oz, f"{wood}_door[half=upper,facing={facing},hinge={hinge}]")
            W.set(x + ox, gy + 3, z + oz, "chiseled_stone_bricks")

    def windows(walls, y0, y1, step=3, glass=None, skip=()):
        """Recessed windows in the listed walls: ('z', z, x1, x2) or ('x', x, z1, z2)."""
        for kind, at, a, b in walls:
            for u in range(a + 2, b - 1, step):
                if u in skip:
                    continue
                x, z = (u, at) if kind == "z" else (at, u)
                pane = glass or ("glass_pane[east=true,west=true]" if kind == "z" else "glass_pane[north=true,south=true]")
                for y in range(y0, y1 + 1):
                    W.set(x, y, z, pane)
                W.set(x, y1 + 1, z, "chiseled_stone_bricks")
                W.set(x, y0 - 1, z, "polished_andesite")

    def lights(x1, z1, x2, z2, y, step=4):
        """Sea lanterns set into a ceiling at y."""
        for x in range(x1 + 2, x2 - 1, step):
            for z in range(z1 + 2, z2 - 1, step):
                W.set(x, y, z, "sea_lantern")

    # ================================================================ lower ward
    for z in range(OZ2 - 3, CZ + 1, -1):
        for x in range(-3, 4):
            W.set(x, gy, z, "stone_bricks" if abs(x) == 3 else ("polished_andesite" if (x + z) % 2 else "andesite"))
    for z in range(OZ2 - 6, CZ + 2, -5):
        for x in (-5, 5):
            W.set(x, gy + 1, z, "polished_andesite_wall")
            W.set(x, gy + 2, z, "polished_andesite_wall")
            W.set(x, gy + 3, z, "lantern")
    # A cross path from the postern (west wall) to the forge yard.
    for x in range(-33, 34):
        if abs(x) > 3:
            W.set(x, gy, -60, "gravel" if (x * 7) % 5 else "cobblestone")
            W.set(x, gy, -61, "gravel" if (x * 3) % 4 else "cobblestone")

    # Stables against the west wall: stalls either side of an aisle that leads to the postern gate.
    building(-33, -65, -21, -52, 6, "spruce_planks*4,stripped_spruce_log*1", "z",
             roofb="spruce_planks", rst="spruce_stairs", floor="coarse_dirt", ceiling="spruce_planks")
    for z in range(-64, -52):
        for y in (gy + 1, gy + 2, gy + 3):
            W.set(-21, y, z, "air")
    for z in range(-64, -52, 4):
        W.box(-21, gy + 1, z, -21, gy + 4, z, "stripped_spruce_log")
    for z in (-62, -59, -56):
        for x in range(-32, -27):
            W.set(x, gy + 1, z, "spruce_fence")
    for z1 in (-64, -58, -55):
        W.set(-32, gy + 1, z1, "hay_block")
        W.set(-32, gy + 1, z1 + 1, "water_cauldron[level=3]")
    for z in (-62, -56):
        W.set(-25, gy + 6, z, "lantern[hanging=true]")
    label(-27, gy + 13, -58, "Stables", "gray")

    # Barracks against the east wall: bunks, a long table, a fireplace.
    building(21, -65, 33, -58, 6, STONE, "x")
    door(21, -61, "west")
    windows([("z", -58, 21, 33)], gy + 3, gy + 4)
    for x in range(23, 32, 3):
        F.bunk(x, gy + 1, -63, "north", "red")
    F.long_table(24, -60, 29, -60, gy + 1, wood="spruce")
    F.fireplace(32, gy + 1, -61, "west", height=6)
    for y in range(gy + 7, gy + 16):
        W.set(33, y, -61, "bricks")
    W.set(33, gy + 16, -61, "campfire[lit=true]")
    lights(21, -65, 33, -58, gy + 7, step=3)
    label(27, gy + 13, -61, "Barracks", "gray")

    # Forge yard: an open timber shed with anvils, a blast furnace and a chimney.
    for x in range(20, 33):
        for z in range(-56, -51):
            W.set(x, gy, z, "cobblestone" if (x + z) % 3 else "gravel")
    for x in (20, 26, 32):
        for z in (-56, -52):
            W.box(x, gy + 1, z, x, gy + 4, z, "spruce_log")
    W.box(20, gy + 5, -56, 32, gy + 5, -52, "dark_oak_slab[type=bottom]")
    W.set(23, gy + 1, -55, "blast_furnace[facing=south]")
    W.set(24, gy + 1, -55, "lava_cauldron")
    W.set(22, gy + 1, -53, "anvil[facing=east]")
    W.set(28, gy + 1, -53, "grindstone[face=floor,facing=east]")
    W.set(29, gy + 1, -55, "smithing_table")
    W.set(30, gy + 1, -55, "water_cauldron[level=3]")
    W.box(25, gy + 1, -56, 25, gy + 9, -56, "bricks")
    W.set(25, gy + 10, -56, "campfire[lit=true]")
    for x in (23, 29):
        W.set(x, gy + 4, -54, "lantern[hanging=true]")
    label(26, gy + 8, -54, "Forge", "gold")

    # Training yard (west of the road): fence, straw dummies, archery targets.
    for x in range(-17, -6):
        W.set(x, gy + 1, -66, "spruce_fence")
        W.set(x, gy + 1, -53, "spruce_fence")
    for z in range(-66, -52):
        W.set(-17, gy + 1, z, "spruce_fence")
        if z not in (-61, -60):
            W.set(-7, gy + 1, z, "spruce_fence")
    for z in (-61, -60):
        W.set(-17, gy + 1, z, "air")
    for x, z in ((-14, -64), (-10, -64), (-14, -56), (-10, -56)):
        W.set(x, gy + 1, z, "hay_block")
        W.set(x, gy + 2, z, "carved_pumpkin[facing=east]")
    for z in (-64, -56):
        W.set(-8, gy + 1, z, "target")
    label(-12, gy + 5, -60, "Training Yard", "gray")

    # Well and market stalls (east of the road).
    W.walls(9, gy + 1, -66, 11, gy + 1, -64, "mossy_cobblestone")
    W.set(10, gy, -65, "water")
    W.set(10, gy + 1, -65, "water")
    for x, z in ((9, -66), (11, -66), (9, -64), (11, -64)):
        W.box(x, gy + 2, z, x, gy + 3, z, "oak_fence")
    W.box(9, gy + 4, -66, 11, gy + 4, -64, "spruce_slab[type=bottom]")
    for sx, colours, ware in ((8, ("blue_wool", "yellow_wool"), "cake"), (14, ("red_wool", "white_wool"), "pumpkin")):
        for x in range(sx - 2, sx + 3):
            for z in (-56, -55, -54):
                W.set(x, gy + 4, z, colours[x % 2])
            W.set(x, gy + 1, -55, "barrel[facing=up]")
        for x in (sx - 2, sx + 2):
            for z in (-56, -54):
                W.box(x, gy + 1, z, x, gy + 3, z, "spruce_fence")
        W.set(sx, gy + 2, -55, ware)
    label(11, gy + 6, -55, "Market", "yellow")

    # ================================================================ upper ward: buildings first
    # North range wings either side of the clock tower (the tower is built after so it overwrites
    # their roof overhang).
    hall_h = 9
    building(-22, -95, TX1, -84, hall_h, STONE, "x")          # banquet hall
    building(TX2, -95, 22, -84, hall_h, STONE, "x")           # library

    # West range: kitchen (ground) and royal bedchamber (upper floor).
    WX1, WZ1, WX2, WZ2 = -31, -82, -22, -74
    building(WX1, WZ1, WX2, WZ2, 11, QUARTZ, "z", roofb="dark_oak_planks", rst="dark_oak_stairs", base_mat=STONE)
    # East range: chapel.
    EX1, EZ1, EX2, EZ2 = 22, -82, 31, -74
    building(EX1, EZ1, EX2, EZ2, 10, QUARTZ, "x", roofb="dark_oak_planks", rst="dark_oak_stairs",
             floor="polished_diorite", base_mat=STONE)

    # ================================================================ clock tower (north range, on the axis)
    TT = gy + 48
    tf = [gy, gy + 13, gy + 20, gy + 27, gy + 34, gy + 43]     # throne room is double height
    for x in range(TX1, TX2 + 1):
        for z in range(TZ1, TZ2 + 1):
            edge = x in (TX1, TX2) or z in (TZ1, TZ2)
            corner = x in (TX1, TX2) and z in (TZ1, TZ2)
            for y in range(gy - 3, TT + 1):
                if corner:
                    W.set(x, y, z, "polished_andesite" if y < TT - 6 else top)
                elif edge:
                    W.set(x, y, z, wall_block(y) if y < TT - 6 else top)
                elif y == gy:
                    W.set(x, y, z, "polished_diorite" if (x + z) % 2 else "polished_andesite")
                elif y in tf or y == TT:
                    W.set(x, y, z, "dark_oak_planks")
                else:
                    W.set(x, y, z, "air")
    # Pilasters and string courses.
    for x in (TX1 - 1, TX2 + 1):
        for z in range(TZ1, TZ2 + 1, 4):
            for y in range(gy + hall_h + 2, TT - 5):
                W.set(x, y, z, fine)
    for x in (TX1 - 1, TX1 + 1, TX2 - 1, TX2 + 1):
        for y in range(gy + hall_h + 2, TT - 5):
            W.set(x, y, TZ2 + 1, fine)
    for fy in tf[1:]:
        for x in range(TX1 - 1, TX2 + 2):
            W.set(x, fy, TZ2 + 1, "stone_brick_stairs[facing=north,half=top]")
    # Windows on the upper floors, south face (the clock covers the clock room).
    for fy in tf[1:4]:
        for x in (-4, -1, 1, 4):
            for y in range(fy + 2, fy + 5):
                W.set(x, y, TZ2, "glass_pane[east=true,west=true]")
        for z in (-93, -89):
            for y in range(fy + 2, fy + 5):
                for x in (TX1, TX2):
                    if fy >= gy + 20:
                        W.set(x, y, z, "glass_pane[north=true,south=true]")
    # Clock face on the south front.
    cy = gy + 39
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            d = math.hypot(dx, dy)
            if d <= 3.3:
                W.set(dx, cy + dy, TZ2 + 1, "gold_block" if d > 2.5 else "quartz_block")
    for dx, dy in ((0, 0), (0, 1), (0, 2), (1, 0), (2, 0)):
        W.set(dx, cy + dy, TZ2 + 1, "black_concrete")
    W.set(0, cy, TZ2 + 1, "emerald_block")
    # Belfry: open arches on all four sides above the belfry floor, a bell under the ceiling.
    for y in range(TT - 4, TT - 1):
        for x in range(-3, 4):
            W.set(x, y, TZ2, "air")
            W.set(x, y, TZ1, "air")
        for z in range(-94, -86):
            W.set(TX1, y, z, "air")
            W.set(TX2, y, z, "air")
    for x in range(TX1, TX2 + 1):
        for z in (TZ1, TZ2):
            W.set(x, TT - 4, z, "stone_brick_wall") if not W.solid(x, TT - 4, z) else None
    for z in range(TZ1, TZ2 + 1):
        for x in (TX1, TX2):
            W.set(x, TT - 4, z, "stone_brick_wall") if not W.solid(x, TT - 4, z) else None
    W.set(0, TT - 1, -91, "bell[attachment=ceiling,facing=south]")
    # Battlements and a pyramid spire with a gold finial.
    for x in range(TX1 - 1, TX2 + 2):
        for z in range(TZ1 - 1, TZ2 + 2):
            if x in (TX1 - 1, TX2 + 1) or z in (TZ1 - 1, TZ2 + 1):
                f = "east" if x == TX1 - 1 else "west" if x == TX2 + 1 else "south" if z == TZ1 - 1 else "north"
                W.set(x, TT, z, f"stone_brick_stairs[facing={f},half=top]")
                if (x + z) % 2 == 0:
                    W.set(x, TT + 1, z, top)
    for i in range(7):
        for x in range(TX1 + 1 + i, TX2 - i):
            for z in range(TZ1 + 1 + i, TZ2 - i):
                for k in (0, 1):
                    W.set(x, TT + 1 + 2 * i + k, z, ROOF)
    W.box(0, TT + 15, -91, 0, TT + 18, -91, "gold_block")
    W.set(0, TT + 19, -91, "lightning_rod")
    for cx, cz in ((TX1, TZ2), (TX2, TZ2), (TX1, TZ1), (TX2, TZ1)):     # corner pinnacles
        W.box(cx, TT + 1, cz, cx, TT + 3, cz, "polished_andesite")
        W.set(cx, TT + 4, cz, "lantern")

    # Spiral stair in the tower's south-east corner: a 5x5 shaft (x 2..6, z -89..-85) round a newel,
    # walled in the throne room, open onto every upper floor, up to the belfry floor.
    nx, nz = 4, -87
    ring = [(-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1)]   # clockwise from SW
    faces = ["north", "north", "east", "east", "south", "south", "west", "west"]
    for x in range(nx - 2, nx + 3):
        for z in range(nz - 2, nz + 3):
            if x in (nx - 2, nx + 2) or z in (nz - 2, nz + 2):
                for y in range(gy + 1, tf[1]):
                    W.set(x, y, z, fine)
    top_y = tf[-1]
    for i in range(top_y - gy):
        dx, dz = ring[i % 8]
        y = gy + 1 + i
        W.set(nx + dx, y, nz + dz, f"spruce_stairs[facing={faces[i % 8]}]")
        for h in (1, 2, 3):
            if y + h <= top_y and "stairs" not in (W.get(nx + dx, y + h, nz + dz) or ""):
                W.set(nx + dx, y + h, nz + dz, "air")
    for y in range(gy + 1, top_y + 2):
        W.set(nx, y, nz, "stripped_spruce_log")
    W.set(nx, top_y + 2, nz, "lantern")
    for y in (gy + 1, gy + 2):                                   # shaft door from the throne room
        W.set(nx - 2, y, nz + 1, "air")
    W.set(nx - 2, gy + 3, nz + 1, "chiseled_stone_bricks")

    # Ceiling lights on every tower floor (kept clear of the stair shaft), wall lanterns in the throne room.
    for cy_ in tf[1:] + [TT]:
        for x in (-5, -2, 1, 4):
            for z in (-95, -92, -89, -86):
                if not (x >= 1 and z >= -90):
                    W.set(x, cy_, z, "sea_lantern")
    for z in (-95, -91, -89):
        W.set(-6, gy + 6, z, "lantern")
        W.set(-6, gy + 5, z, "polished_andesite_wall")
    for z in (-95, -91):
        W.set(6, gy + 6, z, "lantern")
        W.set(6, gy + 5, z, "polished_andesite_wall")

    # ---- throne room (ground floor, 12 high)
    for x in range(-2, 3):
        for y in range(gy + 1, gy + 7):
            W.set(x, y, TZ2, "air")
    for x in (-3, 3):
        for y in range(gy + 1, gy + 8):
            W.set(x, y, TZ2 + 1, "quartz_pillar")
    for x in range(-3, 4):
        W.set(x, gy + 8, TZ2 + 1, "chiseled_quartz_block")
        W.set(x, gy + 7, TZ2, "chiseled_stone_bricks")
    W.set(0, gy + 9, TZ2 + 1, "gold_block")
    W.set(0, gy + 10, TZ2 + 1, "emerald_block")
    F.rug(-1, TZ1 + 4, 1, TZ2 - 1, gy + 1, "yellow", "red")
    for i, half in enumerate((5, 4, 3)):                         # stepped dais
        for x in range(-half, half + 1):
            for z in range(TZ1 + 1, TZ1 + 4 - i):
                W.set(x, gy + 1 + i, z, "gold_block" if (x + z + i) % 3 else "polished_diorite")
        for x in range(-half, half + 1):
            W.set(x, gy + 1 + i, TZ1 + 4 - i, "quartz_stairs[facing=north]")
    W.set(0, gy + 4, TZ1 + 1, "quartz_stairs[facing=north]")      # the throne
    for x in (-1, 1):
        W.set(x, gy + 4, TZ1 + 1, "gold_block")
        W.set(x, gy + 5, TZ1 + 1, "gold_block")
    for y in range(gy + 5, gy + 11):
        W.set(0, y, TZ1 + 1, "red_wool" if y < gy + 9 else "gold_block")
    W.set(0, gy + 9, TZ1 + 1, "diamond_block")
    for x in (-3, 3):
        for y in range(gy + 4, gy + 11):
            W.set(x, y, TZ1 + 1, "purple_wool" if y < gy + 10 else "gold_block")
        W.set(x, gy + 7, TZ1 + 1, "yellow_wool")
    for z in (-93, -90):
        for x in (-5, 5):
            for y in range(gy + 1, gy + 12):
                W.set(x, y, z, "quartz_pillar")
            W.set(x, gy + 12, z, "chiseled_quartz_block")
    for x in (-6, 6):
        F.banner_wall(x, gy + 11, -94, ["red", "red", "yellow", "red", "red", "red"])
    F.banner_wall(-6, gy + 11, -87, ["red", "red", "yellow", "red", "red", "red"])
    for z in (-92, -88):
        F.chandelier(0, tf[1], z, drop=3)
    W.set(-4, gy + 1, -86, "potted_flowering_azalea_bush")
    label(0, gy + 13, TZ2 + 2, "Throne Room", "gold")
    # Side doors through the tower walls into the two wings.
    for z in (-93, -92, -91):
        for y in (gy + 1, gy + 2, gy + 3):
            W.set(TX1, y, z, "air")
            W.set(TX2, y, z, "air")
        W.set(TX1, gy + 4, z, "chiseled_stone_bricks")
        W.set(TX2, gy + 4, z, "chiseled_stone_bricks")

    # ---- tower floors
    t1 = tf[1] + 1                               # treasury: a vault behind bars
    for x in range(TX1 + 1, TX2):
        for z in range(TZ1 + 1, -92):
            if x == 0 and z >= -94:
                W.set(x, t1, z, "gold_block")
                continue
            n = (x * 7 + z * 3) % 10
            W.set(x, t1, z, "gold_block" if n < 4 else "emerald_block" if n < 6 else "diamond_block" if n < 7 else "raw_gold_block")
            if n < 3:
                W.set(x, t1 + 1, z, "gold_block" if n < 2 else "chest[facing=south]")
        for y in range(t1, t1 + 4):
            W.set(x, y, -92, "iron_bars")
    W.set(0, t1, -92, "iron_door[half=lower,facing=south,hinge=left]")
    W.set(0, t1 + 1, -92, "iron_door[half=upper,facing=south,hinge=left]")
    W.set(0, t1, -91, "stone_pressure_plate")
    W.set(0, t1 + 1, -93, "stone_pressure_plate")
    for z in range(-90, -85):
        W.set(-6, t1, z, "chest[facing=east]" if z % 2 else "barrel[facing=east]")
    F.chandelier(0, tf[2], -89, drop=1)
    label(0, t1 + 4, -89, "Treasury", "gold")
    t2 = tf[2] + 1                               # war room
    F.long_table(-4, -91, 0, -89, t2, wood="spruce", cloth="green")
    W.set(-2, t2 + 1, -90, "lantern")
    for x in (-5, 5):
        F.banner_wall(x, t2 + 4, -96, ["blue", "yellow", "blue"])
    W.set(-6, t2, -86, "cartography_table")
    W.set(-6, t2, -87, "lectern[facing=east]")
    F.chandelier(-2, tf[3], -90, drop=1)
    label(-2, t2 + 4, -90, "War Room", "blue")
    t3 = tf[3] + 1                               # royal study
    F.bookcase(-6, t3, -96, 6, t3 + 4, -96)
    F.desk(-2, t3, -94, "south", wood="dark_oak")
    F.sofa(-3, t3, -86, "south", length=3, wood="dark_oak", colour="purple")
    F.rug(-5, -92, 1, -88, t3, "purple", "magenta")
    W.set(-6, t3, -86, "potted_fern")
    F.chandelier(-2, tf[4], -90, drop=1)
    t4 = tf[4] + 1                               # clock room: the mechanism behind the face
    for x in range(-3, 4):
        W.set(x, cy - 4, -85, "polished_andesite")
    for x, y in ((-2, cy), (2, cy), (0, cy + 2), (0, cy - 2)):
        W.set(x, y, -85, "chain")
    W.box(-1, t4, -86, 1, t4, -86, "observer[facing=up]")
    W.box(0, t4, -90, 0, t4 + 5, -90, "chain")
    F.chandelier(-3, tf[5], -91, drop=2)

    # ================================================================ north range wings
    windows([("z", -84, -22, TX1), ("x", -22, -95, -84)], gy + 3, gy + 7, skip=(-16, -15, -14, -90))
    windows([("z", -84, TX2, 22)], gy + 3, gy + 7, skip=(14, 15, 16))
    door(-15, -84, "south", wide=True)
    door(15, -84, "south", wide=True)
    for x in (-15, 15):
        for k in (-2, 2):
            W.set(x + k, gy + 1, -83, "polished_andesite_wall")
            W.set(x + k, gy + 2, -83, "lantern")
    lights(-22, -95, TX1, -84, gy + hall_h + 1)
    lights(TX2, -95, 22, -84, gy + hall_h + 1)
    # Banquet hall: two long tables, the high fireplace, chandeliers, tapestries.
    F.long_table(-20, -92, -10, -92, gy + 1, wood="dark_oak", cloth="red")
    F.long_table(-20, -87, -10, -87, gy + 1, wood="dark_oak", cloth="red")
    F.fireplace(-21, gy + 1, -90, "east", height=8, stone="stone_bricks")
    for y in range(gy + 1, gy + 19):
        W.set(-23, y, -90, W.mix("bricks*3,stone_bricks*1"))
    W.set(-23, gy + 19, -90, "campfire[lit=true]")
    for x in (-17, -12):
        F.chandelier(x, gy + hall_h + 1, -90, drop=2)
    for x in (-19, -13):
        F.banner_wall(x, gy + 8, -94, ["red", "yellow", "red", "red"])
    W.set(-9, gy + 1, -94, "barrel[facing=up]")
    W.set(-10, gy + 1, -94, "barrel[facing=up]")
    W.set(-9, gy + 2, -94, "brewing_stand")
    label(-15, gy + 12, -83, "Banquet Hall", "gold")
    # Library: shelves floor to ceiling, two free-standing stacks, desks, an enchanting nook.
    F.bookcase(TX2 + 1, gy + 1, -94, 21, gy + 7, -94)
    F.bookcase(21, gy + 1, -93, 21, gy + 7, -86)
    for z in (-91, -88):
        F.bookcase(9, gy + 1, z, 15, gy + 3, z)
    W.set(19, gy + 1, -89, "enchanting_table")
    for desk_x in (9, 19):
        F.desk(desk_x, gy + 1, -86, "south", wood="dark_oak")
    for x in (11, 17):
        F.chandelier(x, gy + hall_h + 1, -90, drop=2)
    label(15, gy + 12, -83, "Library", "aqua")

    # ================================================================ west range: kitchen + bedchamber
    W.box(WX1 + 1, gy + 6, WZ1 + 1, WX2 - 1, gy + 6, WZ2 - 1, "dark_oak_planks")
    windows([("x", WX2, WZ1, WZ2), ("z", WZ2, WX1, WX2), ("z", WZ1, WX1, WX2)], gy + 3, gy + 4, skip=(-78,))
    windows([("x", WX2, WZ1, WZ2), ("z", WZ2, WX1, WX2), ("z", WZ1, WX1, WX2)], gy + 8, gy + 10)
    door(WX2, -78, "east")
    F.kitchen(WX1 + 1, gy + 1, WZ2 - 1, "east", length=7)
    W.set(WX1 + 1, gy + 1, WZ2 - 1, "smoker[facing=east]")
    F.long_table(-28, -79, -25, -78, gy + 1, wood="oak", cloth="white")
    W.set(-26, gy + 2, -78, "cake")
    F.fireplace(-28, gy + 1, WZ2 - 1, "north", height=5)
    for y in range(gy + 6, gy + 20):
        W.set(-28, y, WZ2, "bricks")
    W.set(-28, gy + 20, WZ2, "campfire[lit=true]")
    for z in (-81, -76):
        W.set(-25, gy + 5, z, "lantern[hanging=true]")
    label(-26, gy + 5, WZ2 + 2, "Kitchen", "gold")
    # Stair along the north wall, x -23 -> -28, climbing west to the bedchamber; banister round the hole.
    F.stairs_up(WX2 - 1, gy + 1, WZ1 + 1, "west", 6, wood="dark_oak", clear=3)
    b = gy + 7
    for x in range(-28, -22):
        W.set(x, b, WZ1 + 2, "dark_oak_fence")
    # Bedchamber: a four-poster double bed, nightstands, wardrobes, a desk, a chest.
    F.rug(-29, -79, -23, -75, b, "purple", "magenta")
    F.double_bed(-26, b, -77, "north", "purple")
    for px, pz in ((-27, -79), (-24, -79), (-27, -76), (-24, -76)):
        W.set(px, b, pz, "gold_block")
        W.box(px, b + 1, pz, px, b + 2, pz, "dark_oak_fence")
    W.box(-27, b + 3, -79, -24, b + 3, -76, "purple_wool")
    for nx_ in (-27, -24):
        W.set(nx_, b, -78, "dark_oak_slab[type=top]")
        W.set(nx_, b + 1, -78, "candle[candles=2,lit=true]")
    for z in (-79, -77):
        F.wardrobe(-30, b, z, "east", wood="dark_oak")
    F.desk(-30, b, -75, "east", wood="dark_oak")
    W.set(-23, b, -75, "chest[facing=west]")
    W.set(-23, b, -76, "potted_flowering_azalea_bush")
    lights(WX1, WZ1, WX2, WZ2, gy + 12, step=3)
    label(-27, gy + 15, WZ2 + 2, "Royal Bedchamber", "light_purple")

    # ================================================================ east range: chapel
    for x in range(EX1 + 2, EX2 - 1, 2):
        for z in (EZ1, EZ2):
            for y in range(gy + 3, gy + 9):
                W.set(x, y, z, f"{GLASS[(x + y) % len(GLASS)]}_stained_glass")
            W.set(x, gy + 9, z, "chiseled_quartz_block")
    door(EX1, -78, "west")
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            d = math.hypot(dx, dy)
            if d <= 3.2:
                W.set(EX1, gy + 7 + dy, -78 + dx, "gold_block" if d > 2.6 else f"{GLASS[(int(d * 2) + dx) % len(GLASS)]}_stained_glass")
    for x in range(EX1 + 3, EX2 - 3, 2):
        for z in (-81, -80, -76, -75):
            W.set(x, gy + 1, z, "dark_oak_stairs[facing=west]")
    F.rug(EX1 + 1, -79, EX2 - 3, -77, gy + 1, "yellow", "red")
    W.box(EX2 - 2, gy + 1, -81, EX2 - 1, gy + 1, -75, "polished_diorite")
    W.box(EX2 - 1, gy + 2, -80, EX2 - 1, gy + 2, -76, "gold_block")
    W.set(EX2 - 1, gy + 3, -78, "emerald_block")
    W.set(EX2 - 1, gy + 4, -78, "end_rod")
    W.set(EX2 - 2, gy + 2, -80, "candle[candles=4,lit=true]")
    W.set(EX2 - 2, gy + 2, -76, "candle[candles=4,lit=true]")
    for x in (25, 28):
        F.chandelier(x, gy + 11, -78, drop=2)
    # Bell turret on the ridge over the altar end.
    bx = EX2 - 3
    for y in range(gy + 12, gy + 21):
        W.disk(bx, y, -78, 1.6, "quartz_bricks", ring=0.8)
        W.set(bx, y, -78, "air")
    for y in (gy + 18, gy + 19):
        for ox, oz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            W.set(bx + ox, y, -78 + oz, "air")
    W.disk(bx, gy + 21, -78, 2.0, "quartz_bricks")
    W.set(bx, gy + 20, -78, "bell[attachment=ceiling,facing=west]")
    W.cone(bx, gy + 22, -78, 2.2, "dark_oak_planks", "dark_oak_stairs", step=0.5, top="lightning_rod")
    label(27, gy + 13, EZ2 + 2, "Chapel", "light_purple")

    # ================================================================ upper ward courtyard garden
    for x in range(-21, 22):
        for z in range(-83, -72):
            W.set(x, gy, z, W.mix("grass_block*6,moss_block*1"))
    for z in range(-83, -72):
        for x in range(-2, 3):
            W.set(x, gy, z, "polished_andesite" if (x + z) % 2 else "smooth_stone")
    for x in range(-21, 22):
        for z in (-79, -78, -77):
            W.set(x, gy, z, "polished_andesite" if (x + z) % 2 else "smooth_stone")
    for x in (-15, 15):                                # paths to the wing doors
        for z in range(-83, -79):
            for k in (-1, 0, 1):
                W.set(x + k, gy, z, "smooth_stone")
    # Fountain, set north of the cross path's centre so a clear walk (z -76..-73) runs round it past the
    # purple towers' bases.
    fz = -79
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            d = math.hypot(dx, dz)
            if d <= 2.8:
                W.set(dx, gy, fz + dz, "stone_bricks")
                W.set(dx, gy + 1, fz + dz, "chiseled_stone_bricks" if d > 1.9 else "water")
    W.box(0, gy + 1, fz, 0, gy + 3, fz, "quartz_pillar")
    W.set(0, gy + 4, fz, "gold_block")
    W.set(0, gy + 5, fz, "water")
    flowers = ["poppy", "allium", "cornflower", "oxeye_daisy", "pink_tulip", "lily_of_the_valley"]
    for qx in (-1, 1):
        for qz in (-1, 1):
            xs = range(4, 21) if qx > 0 else range(-20, -3)
            zr = (-83, -80) if qz < 0 else (-76, -73)
            edge_z = zr[1] if qz < 0 else zr[0]               # the row along the cross path
            for x in xs:
                if abs(x) in (14, 15, 16) and qz < 0:
                    continue
                W.set(x, gy + 1, edge_z, flowers[(x * 5 + edge_z) % len(flowers)])
            tx = qx * (10 if qz < 0 else 12)
            tz = -82 if qz < 0 else -74
            for y in range(gy + 1, gy + 5):
                W.set(tx, y, tz, "birch_log")
            W.disk(tx, gy + 5, tz, 1.6, "flowering_azalea_leaves[persistent=true]")
            W.disk(tx, gy + 6, tz, 1.0, "azalea_leaves[persistent=true]")
            # Benches with their backs to the wing (north) or the cross wall (south).
            if qz < 0:
                starts = (7, 20) if qx > 0 else (-5, -18)
            else:
                starts = (13, 18) if qx > 0 else (-15, -20)
            for x0 in starts:
                F.sofa(x0, gy + 1, -83 if qz < 0 else -73, "north" if qz < 0 else "south", length=3, wood="spruce")
    for x, z in ((-8, -80), (8, -80), (-8, -76), (8, -76), (-20, -80), (20, -80), (-20, -76), (20, -76)):
        W.box(x, gy + 1, z, x, gy + 3, z, "polished_andesite_wall")
        W.set(x, gy + 4, z, "lantern")
    label(0, gy + 8, -78, "Courtyard", "green")

    details(W, F, gy, stone, wall_block, OX1, OZ1, OX2, OZ2, label)
    label(0, gy + 20, OZ2 + 2, "Survival Citadel", "green")
