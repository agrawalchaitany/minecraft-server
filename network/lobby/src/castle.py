"""The castle on the island's northern lobe: moat, outer and inner curtain walls with towers, a gatehouse,
outer-bailey buildings (chapel, barracks, forge, kitchen, stables) and a four-storey keep with furnished rooms."""
import math

from furniture import Furnisher, DIRS
from castle_details import details

STONE = "stone_bricks*8,cracked_stone_bricks*2,mossy_stone_bricks*2,andesite*1,tuff_bricks*1"
BASE = "cobblestone*3,mossy_cobblestone*2,stone*2,andesite*2,tuff*1"
TOP = "stone_bricks*8,mossy_stone_bricks*3,cracked_stone_bricks*1"
ROOF, RSTAIRS = "deepslate_tiles", "deepslate_tile_stairs"


def build(W, Y, label):
    F = Furnisher(W)
    gy = Y + 6                       # castle ground level (top of the plateau)
    stone, base, top = W.mix(STONE), W.mix(BASE), W.mix(TOP)

    def wall_block(y):
        return base if y < gy + 3 else top if y > gy + 11 else stone

    # ------------------------------------------------------------ ground and moat
    OX1, OZ1, OX2, OZ2 = -36, -98, 36, -46          # outer curtain wall (outer faces)
    for x in range(OX1 - 6, OX2 + 7):
        for z in range(OZ1 - 6, OZ2 + 7):
            out = max(OX1 - x, x - OX2, OZ1 - z, z - OZ2)   # >0 outside the wall's footprint
            if out <= 0:
                W.set(x, gy, z, W.mix("grass_block*6,moss_block*1,coarse_dirt*1"))
                for y in range(gy + 1, gy + 40):
                    W.set(x, y, z, "air")
            elif 2 <= out <= 4:
                for y in range(gy - 3, gy + 1):
                    W.set(x, y, z, "water" if y >= gy - 2 else "gravel")
                for y in range(gy + 1, gy + 6):
                    W.set(x, y, z, "air")
            elif out in (1, 5):
                W.set(x, gy, z, "mossy_stone_bricks" if out == 1 else "stone_bricks")
                W.set(x, gy - 1, z, "stone")
    # Drawbridge over the moat, chained to the gatehouse.
    for z in range(OZ2 + 1, OZ2 + 6):
        for x in range(-2, 3):
            W.set(x, gy, z, "spruce_planks" if x % 2 else "dark_oak_planks")
        W.set(-3, gy + 1, z, "dark_oak_fence")
        W.set(3, gy + 1, z, "dark_oak_fence")
    for x in (-3, 3):
        for y in range(gy + 2, gy + 9):
            W.set(x, y, OZ2 + 5 - (y - gy - 2) * 5 // 7, "chain")

    # ------------------------------------------------------------ walls and towers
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
                    if (x + z) % 5 == 0 and gy + 4 < gy + h - 3:
                        W.set(x, gy + h - 4, z, "air")
                        W.set(x, gy + h - 5, z, "air")
                elif d == thick - 1:
                    W.set(x, gy + h, z, "stone_brick_slab[type=top]")
        # Corbels under the parapet, a sloped base, banners on the outside, lanterns on the walk.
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

    def tower(cx, cz, r, h, flag="red", roof=ROOF, rst=RSTAIRS, walk=None):
        t = gy + h
        for y in range(gy - 8, t + 1):
            W.disk(cx, y, cz, r, wall_block(y), ring=1.3)
            W.disk(cx, y, cz, r - 1.3, "air" if y > gy else "stone_bricks")
        for fy in sorted(set(list(range(gy + 6, t, 6)) + ([gy + walk] if walk else []))):
            W.disk(cx, fy, cz, r - 1.3, "spruce_planks")
        # Doorways from the tower onto every wall walk that meets it.
        if walk:
            ri = int(round(r))
            for ox, oz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if W.solid(cx + ox * (ri + 1), gy + walk, cz + oz * (ri + 1)):
                    for k in (ri - 1, ri, ri + 1):
                        for yy in (gy + walk + 1, gy + walk + 2):
                            W.set(cx + ox * k, yy, cz + oz * k, "air")
        # Guard room on the first floor: table and stools, a cot, a barrel of supplies.
        g = gy + 7
        W.set(cx - 1, g, cz + 1, "spruce_fence")
        W.set(cx - 1, g + 1, cz + 1, "lantern")
        W.set(cx - 2, g, cz + 1, "spruce_stairs[facing=west]")
        W.set(cx, g, cz + 1, "spruce_stairs[facing=east]")
        W.set(cx - 2, g, cz - 1, "white_bed[part=foot,facing=north]")
        W.set(cx - 2, g, cz - 2, "white_bed[part=head,facing=north]")
        W.set(cx, g, cz - 2, "barrel[facing=up]")
        # A ladder up the inside, through every floor.
        lx = cx + int(r) - 2
        for y in range(gy + 1, t + 1):
            W.set(lx, y, cz, "ladder[facing=west]")
        for y in range(gy + 4, t - 1, 6):
            for ox, oz, pane in ((int(r), 0, "glass_pane[north=true,south=true]"), (-int(r), 0, "glass_pane[north=true,south=true]"),
                                 (0, int(r), "glass_pane[east=true,west=true]"), (0, -int(r), "glass_pane[east=true,west=true]")):
                W.set(cx + ox, y, cz + oz, pane)
                W.set(cx + ox, y + 1, cz + oz, pane)
            W.set(cx - 1, y - 1, cz - 1, "lantern")
        W.disk(cx, t, cz, r + 1, "stone_bricks", ring=1.2)
        W.disk(cx, t, cz, r - 0.2, "spruce_planks")
        W.set(lx, t, cz, "ladder[facing=west]")
        n = int(r) + 3
        for dx in range(-n, n + 1):
            for dz in range(-n, n + 1):
                d = math.hypot(dx, dz)
                if r + 0.2 < d <= r + 1.3:
                    W.set(cx + dx, t - 1, cz + dz, "stone_brick_stairs[facing=" + ("east" if dx < 0 and abs(dx) >= abs(dz) else "west" if abs(dx) >= abs(dz) else "south" if dz < 0 else "north") + ",half=top]")
                    if (dx + dz) % 2 == 0:
                        W.set(cx + dx, t + 1, cz + dz, top)
        tip = W.cone(cx, t + 2, cz, r - 0.5, roof, rst, step=0.45, top=None)
        W.box(cx, tip + 1, cz, cx, tip + 4, cz, "oak_fence")
        W.box(cx + 1, tip + 3, cz, cx + 3, tip + 4, cz, f"{flag}_wool")
        W.set(cx, tip + 5, cz, "gold_block")

    curtain(OX1, OZ1, OX2, OZ2, 14)
    for cx, cz in ((OX1, OZ1), (OX2, OZ1), (OX1, OZ2), (OX2, OZ2)):
        tower(cx, cz, 6, 24, "red", walk=14)
    for cx, cz in ((0, OZ1), (OX1, -72), (OX2, -72)):
        tower(cx, cz, 5, 20, "blue", walk=14)

    # Gatehouse: two big round towers and a vaulted gate passage with a portcullis.
    for sx in (-7, 7):
        tower(sx, OZ2, 5, 22, "yellow", walk=14)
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
            W.set(-3, gy + 4, z, "lantern")
    for x in range(-2, 3):
        W.set(x, gy + 7, OZ2 + 1, "iron_bars")
        W.set(x, gy + 8, OZ2 + 1, "chiseled_stone_bricks")
    # Coat of arms above the gate: blue field, gold cross, emerald jewel.
    for x in range(-3, 4):
        for y in range(gy + 9, gy + 14):
            W.set(x, y, OZ2 + 1, "blue_wool")
    for y in range(gy + 9, gy + 14):
        W.set(0, y, OZ2 + 1, "gold_block")
    for x in range(-3, 4):
        W.set(x, gy + 12, OZ2 + 1, "gold_block")
    W.set(0, gy + 12, OZ2 + 1, "emerald_block")
    for x in range(-5, 6):
        if x % 2 == 0:
            W.set(x, gy + 15, OZ2 + 1, top)

    # Inner curtain wall with four towers and an inner gate.
    IX1, IZ1, IX2, IZ2 = -22, -94, 22, -60
    curtain(IX1, IZ1, IX2, IZ2, 20, thick=2)
    for cx, cz in ((IX1, IZ1), (IX2, IZ1), (IX1, IZ2), (IX2, IZ2)):
        tower(cx, cz, 5, 28, "purple", walk=20)
    for x in range(-2, 3):
        for z in (IZ2 - 1, IZ2):
            for y in range(gy + 1, gy + 7):
                W.set(x, y, z, "air")
        W.set(x, gy + 7, IZ2, "chiseled_stone_bricks")

    # ------------------------------------------------------------ the keep
    KX1, KZ1, KX2, KZ2 = -17, -92, 17, -66
    floors = [gy, gy + 7, gy + 14, gy + 21]
    KH = gy + 26
    for x in range(KX1, KX2 + 1):
        for z in range(KZ1, KZ2 + 1):
            edge = x in (KX1, KX2) or z in (KZ1, KZ2)
            corner = x in (KX1, KX2) and z in (KZ1, KZ2)
            for y in range(gy - 1, KH + 1):
                if corner:
                    W.set(x, y, z, "polished_andesite")
                elif edge:
                    W.set(x, y, z, wall_block(y))
                elif y in floors:
                    W.set(x, y, z, "dark_oak_planks" if y > gy else ("polished_andesite" if (x + z) % 2 else "polished_diorite"))
                else:
                    W.set(x, y, z, "air")
    # String courses and tall arched windows on every side.
    for x in range(KX1 - 1, KX2 + 2):
        for z, f in ((KZ1 - 1, "south"), (KZ2 + 1, "north")):
            for fy in floors[1:]:
                W.set(x, fy, z, f"stone_brick_stairs[facing={f},half=top]")
    for z in range(KZ1 - 1, KZ2 + 2):
        for x, f in ((KX1 - 1, "east"), (KX2 + 1, "west")):
            for fy in floors[1:]:
                W.set(x, fy, z, f"stone_brick_stairs[facing={f},half=top]")
    for fy in floors:
        for x in range(KX1 + 3, KX2 - 2, 4):
            for z in (KZ1, KZ2):
                for y in range(fy + 2, fy + 5):
                    W.set(x, y, z, "glass_pane[east=true,west=true]")
                W.set(x, fy + 5, z, "chiseled_stone_bricks")
        for z in range(KZ1 + 3, KZ2 - 2, 4):
            for x in (KX1, KX2):
                for y in range(fy + 2, fy + 5):
                    W.set(x, y, z, "glass_pane[north=true,south=true]")
                W.set(x, fy + 5, z, "chiseled_stone_bricks")
    # Grand doors with a porch and braziers.
    for x in range(-2, 3):
        for y in range(gy + 1, gy + 6):
            W.set(x, y, KZ2, "air")
    W.set(-2, gy + 6, KZ2, "stone_brick_stairs[facing=east,half=top]")
    W.set(2, gy + 6, KZ2, "stone_brick_stairs[facing=west,half=top]")
    for x in range(-1, 2):
        W.set(x, gy + 6, KZ2, "air")
    W.set(0, gy + 7, KZ2, "gold_block")
    for x in range(-4, 5):
        W.set(x, gy, KZ2 + 1, "polished_andesite")
        W.set(x, gy, KZ2 + 2, "stone_brick_slab[type=top]")
    for x in (-4, 4):
        W.set(x, gy + 1, KZ2 + 2, "polished_blackstone_wall")
        W.set(x, gy + 2, KZ2 + 2, "campfire[lit=true]")

    # Ground floor: the throne hall.
    y0 = gy + 1
    F.rug(-2, KZ1 + 4, 2, KZ2 - 1, y0, "yellow", "red")
    for z in range(KZ1 + 5, KZ2 - 1, 4):
        for x in (-7, 7):
            for y in range(y0, gy + 6):
                W.set(x, y, z, "quartz_pillar")
            W.set(x, gy + 6, z, "gold_block")
            W.set(x, y0, z, "chiseled_quartz_block")
        F.chandelier(0, gy + 7, z, drop=1)
        F.chandelier(-11, gy + 7, z, drop=1)
        F.chandelier(11, gy + 7, z, drop=1)
    # Throne dais: gold steps, emerald inlay, a diamond crown above the throne.
    for i, half in enumerate((4, 3, 2)):
        for x in range(-half, half + 1):
            for z in range(KZ1 + 1, KZ1 + 4 - i):
                W.set(x, y0 + i, z, "gold_block" if (x + z) % 3 else "emerald_block")
    W.set(0, y0 + 3, KZ1 + 1, "quartz_stairs[facing=north]")
    W.set(-1, y0 + 3, KZ1 + 1, "gold_block")
    W.set(1, y0 + 3, KZ1 + 1, "gold_block")
    W.set(0, y0 + 4, KZ1 + 1, "air")
    for y in range(y0 + 1, gy + 6):
        W.set(-3, y, KZ1 + 1, "red_wool" if y < gy + 5 else "gold_block")
        W.set(3, y, KZ1 + 1, "red_wool" if y < gy + 5 else "gold_block")
    W.set(0, gy + 5, KZ1 + 1, "diamond_block")
    W.set(-1, gy + 5, KZ1 + 1, "emerald_block")
    W.set(1, gy + 5, KZ1 + 1, "emerald_block")
    # Banquet tables down both sides, fireplaces in the side walls, tapestries.
    F.long_table(-12, KZ1 + 6, -12, KZ2 - 4, y0, wood="dark_oak", cloth="white")
    F.long_table(12, KZ1 + 6, 12, KZ2 - 4, y0, wood="dark_oak", cloth="white")
    for x, f in ((KX1 + 1, "east"), (KX2 - 1, "west")):
        F.fireplace(x, y0, -79, f, height=6, stone="stone_bricks")
        for z in (-86, -72):
            F.banner_wall(x, gy + 5, z, ["red", "red", "yellow", "red"])
    for x, z in ((-15, KZ2 - 1), (15, KZ2 - 1), (-15, KZ1 + 1), (15, KZ1 + 1)):
        F.plant(x, y0, z, "potted_azalea_bush")

    # Staircase in the south-east corner, and one stair run per floor up the east side.
    sx = KX2 - 2
    F.stairs_up(sx, y0, KZ2 - 1, "north", 7, wood="dark_oak")            # ground -> 1st, ends at z = KZ2-7
    F.stairs_up(sx, floors[1] + 1, KZ2 - 9, "north", 7, wood="dark_oak")  # 1st -> 2nd
    F.stairs_up(sx, floors[2] + 1, KZ2 - 17, "north", 7, wood="dark_oak")  # 2nd -> 3rd
    for fy, z0 in ((floors[1], KZ2 - 1), (floors[2], KZ2 - 9), (floors[3], KZ2 - 17)):
        for z in range(z0 - 5, z0 + 1):
            W.set(sx, fy, z, "air")
        for z in range(z0 - 6, z0 + 1):
            W.set(sx - 1, fy + 1, z, "dark_oak_fence")      # banister on the landing above

    # 1st floor: library (west), treasury and armory (east).
    y1 = floors[1] + 1
    def partition(x1, z1, x2, z2, y, door=None, mat="spruce_planks"):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                for yy in range(y, y + 6):
                    W.set(x, yy, z, mat)
        if door:
            dx, dz, facing = door
            W.set(dx, y, dz, f"spruce_door[half=lower,facing={facing},hinge=left]")
            W.set(dx, y + 1, dz, f"spruce_door[half=upper,facing={facing},hinge=left]")
    partition(-2, KZ1 + 1, -2, KZ2 - 4, y1, door=(-2, -76, "east"))
    partition(KX1 + 1, KZ2 - 4, -2, KZ2 - 4, y1)
    partition(2, KZ1 + 1, 2, KZ2 - 4, y1, mat="stone_bricks")
    partition(2, -80, KX2 - 4, -80, y1, mat="stone_bricks")
    partition(KX2 - 4, KZ1 + 1, KX2 - 4, KZ2 - 4, y1, mat="stone_bricks")
    partition(2, KZ2 - 4, KX2 - 4, KZ2 - 4, y1, door=(8, KZ2 - 4, "south"), mat="stone_bricks")
    # Library.
    F.bookcase(KX1 + 1, y1, KZ1 + 1, -3, y1 + 4, KZ1 + 1)
    F.bookcase(KX1 + 1, y1, KZ1 + 2, KX1 + 1, y1 + 4, KZ2 - 5)
    for z in range(KZ1 + 4, KZ2 - 6, 4):
        F.bookcase(-12, y1, z, -6, y1 + 2, z)
    W.set(-9, y1, -73, "enchanting_table")
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if max(abs(dx), abs(dz)) == 2 and not (dx == 0 and dz == 2):
                W.set(-9 + dx, y1, -73 + dz, "bookshelf")
    F.desk(-4, y1, -86, "east")
    F.desk(-4, y1, -80, "east")
    for z in (-88, -80):
        F.chandelier(-9, floors[2], z, drop=1)
    # Treasury: gold, emeralds and diamonds behind an iron door.
    for x in range(3, KX2 - 4):
        for z in range(KZ1 + 1, -80):
            n = (x * 7 + z * 3) % 10
            W.set(x, y1, z, "gold_block" if n < 4 else "emerald_block" if n < 6 else "diamond_block" if n < 7 else "raw_gold_block" if n < 8 else "air")
            if n < 2:
                W.set(x, y1 + 1, z, "gold_block")
    for x in range(3, KX2 - 4, 3):
        W.set(x, y1, -81, "chest[facing=south]")
        W.set(x + 1, y1, -81, "barrel[facing=up]")
    W.set(2, y1, -84, "iron_door[half=lower,facing=east,hinge=left]")
    W.set(2, y1 + 1, -84, "iron_door[half=upper,facing=east,hinge=left]")
    for z in range(KZ1 + 1, -80):
        W.set(3, y1 + 2, z, "iron_bars")
    F.chandelier(8, floors[2], -86, drop=1, metal="chain")
    # Armory: anvils, grindstones, smithing, racks of iron.
    for x in range(4, KX2 - 4, 2):
        W.set(x, y1, -79 + 0, "anvil[facing=east]" if x % 4 == 0 else "grindstone[face=floor,facing=east]")
        W.set(x, y1, KZ2 - 6, "smithing_table" if x % 4 == 0 else "blast_furnace[facing=north]")
    for x in range(4, KX2 - 4):
        W.set(x, y1 + 3, -79, "iron_bars")
        if x % 2 == 0:
            W.set(x, y1 + 2, -78, "chain")
    W.set(8, y1, -73, "target")
    W.set(8, y1 + 1, -73, "carved_pumpkin[facing=south]")
    F.chandelier(8, floors[2], -73, drop=1)

    # 2nd floor: the royal bedchamber (west) and two guest rooms (east).
    y2 = floors[2] + 1
    partition(-2, KZ1 + 1, -2, KZ2 - 4, y2, door=(-2, -76, "east"))
    partition(KX1 + 1, KZ2 - 4, -2, KZ2 - 4, y2)
    partition(2, KZ1 + 1, 2, KZ2 - 4, y2, door=(2, -86, "west"))
    partition(2, -80, KX2 - 4, -80, y2)
    partition(KX2 - 4, KZ1 + 1, KX2 - 4, KZ2 - 4, y2)
    partition(2, KZ2 - 4, KX2 - 4, KZ2 - 4, y2, door=(8, KZ2 - 4, "south"))
    W.set(2, y2, -74, "spruce_door[half=lower,facing=west,hinge=left]")
    W.set(2, y2 + 1, -74, "spruce_door[half=upper,facing=west,hinge=left]")
    # Four-poster royal bed with a canopy, gold posts.
    bx, bz = -10, -89
    F.double_bed(bx, y2, bz + 2, "north", "purple")
    for px, pz in ((bx - 2, bz), (bx + 1, bz), (bx - 2, bz + 3), (bx + 1, bz + 3)):
        W.set(px, y2, pz, "gold_block")
        W.box(px, y2 + 1, pz, px, y2 + 2, pz, "dark_oak_fence")
    W.box(bx - 2, y2 + 3, bz, bx + 1, y2 + 3, bz + 3, "purple_wool")
    F.rug(-15, -86, -4, -72, y2, "purple", "magenta")
    for x in (-14, -6):
        F.wardrobe(x, y2, KZ1 + 1, "south", wood="dark_oak")
    F.fireplace(KX1 + 1, y2, -78, "east", height=5)
    F.sofa(-12, y2, -74, "south", length=3, wood="dark_oak")
    F.desk(-4, y2, -84, "east", wood="dark_oak")
    W.set(-4, y2, -82, "chest[facing=east]")
    W.set(-15, y2, -73, "potted_flowering_azalea_bush")
    W.set(-5, y2, -73, "potted_cactus")
    F.chandelier(-9, floors[3], -82, drop=1)
    # Guest rooms.
    for z0, colour in ((-89, "light_blue"), (-77, "lime")):
        F.bed(5, y2, z0 + 1, "north", colour)
        F.bed(9, y2, z0 + 1, "north", colour)
        F.wardrobe(11, y2, z0 + 4 if z0 < -80 else z0 + 3, "west")
        F.table(7, y2, z0 + 4, chairs=("east", "west"))
        F.rug(4, z0, 10, z0 + 3, y2, colour, "white")
        F.chandelier(7, floors[3], z0 + 3, drop=1)

    # 3rd floor: the war room under the roof.
    y3 = floors[3] + 1
    F.long_table(-8, -82, 8, -76, y3, wood="spruce", cloth="green", chairs=True)
    for x in range(-8, 9, 4):
        W.set(x, y3 + 1, -79, "cartography_table")
    for x, z in ((-14, -88), (14, -88), (-14, -70), (14, -70)):
        F.banner_wall(x, y3 + 4, z, ["blue", "yellow", "blue"])
        W.set(x, y3, z, "lectern[facing=south]")
    F.chandelier(0, KH, -79, drop=1)

    # Roof, corner turrets, and the great tower rising through it.
    W.gable(KX1, KZ1, KX2, KZ2, KH + 1, "x", RSTAIRS, ROOF, overhang=1, wall=STONE)
    for cx, cz in ((KX1, KZ1), (KX2, KZ1), (KX1, KZ2), (KX2, KZ2)):
        for y in range(KH - 6, KH + 8):
            W.disk(cx, y, cz, 2.6, stone if y < KH + 7 else "stone_bricks")
        W.cone(cx, KH + 8, cz, 2.8, ROOF, RSTAIRS, step=0.4, top="lightning_rod")
    tx1, tz1, tx2, tz2 = -5, -92, 5, -82
    tt = gy + 50
    for x in range(tx1, tx2 + 1):
        for z in range(tz1, tz2 + 1):
            edge = x in (tx1, tx2) or z in (tz1, tz2)
            for y in range(KH + 1, tt + 1):
                if edge:
                    win = (y - KH) % 6 in (2, 3) and (x == 0 or z == -87)
                    W.set(x, y, z, ("glass_pane[east=true,west=true]" if z in (tz1, tz2) else "glass_pane[north=true,south=true]") if win else wall_block(y))
                else:
                    W.set(x, y, z, "air" if (y - KH) % 8 else "spruce_planks")
            if edge and (x + z) % 2 == 0:
                W.set(x, tt + 1, z, top)
    for i in range(7):
        for x in range(tx1 + i, tx2 - i + 1):
            for z in range(tz1 + i, tz2 - i + 1):
                W.set(x, tt + 2 + i * 2, z, ROOF)
                W.set(x, tt + 3 + i * 2, z, ROOF)
    W.box(0, tt + 16, -87, 0, tt + 19, -87, "gold_block")
    W.set(0, tt + 20, -87, "lightning_rod")
    # A great clock face of the tower's south side: gold ring, quartz face.
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            d = math.hypot(dx, dy)
            if d <= 2.5:
                W.set(dx, tt - 6 + dy, tz2 + 1, "gold_block" if d > 1.6 else "quartz_block")
    W.set(0, tt - 6, tz2 + 1, "emerald_block")

    # ------------------------------------------------------------ outer bailey buildings
    def hall(x1, z1, x2, z2, h, door, walls, roofb, rstairs, ridge="z", floor="spruce_planks"):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                edge = x in (x1, x2) or z in (z1, z2)
                for y in range(gy, gy + h + 1):
                    W.set(x, y, z, (walls if not isinstance(walls, str) else W.P(walls)) if edge and y > gy else floor if y == gy else "air")
        dx, dz, facing = door
        W.set(dx, gy + 1, dz, f"spruce_door[half=lower,facing={facing},hinge=left]")
        W.set(dx, gy + 2, dz, f"spruce_door[half=upper,facing={facing},hinge=left]")
        return W.gable(x1, z1, x2, z2, gy + h + 1, ridge, rstairs, roofb, overhang=1, wall=walls)

    # Chapel (west): stained glass, pews, an altar of gold and emerald, a bell tower.
    cx1, cz1, cx2, cz2 = -33, -92, -25, -72
    hall(cx1, cz1, cx2, cz2, 9, (-29, cz2, "south"), "smooth_quartz*3,calcite*2,quartz_bricks*1", "dark_oak_planks", "dark_oak_stairs")
    glass = ["red", "orange", "yellow", "lime", "light_blue", "blue", "purple", "magenta"]
    for z in range(cz1 + 2, cz2 - 1, 3):
        for x in (cx1, cx2):
            for y in range(gy + 2, gy + 8):
                W.set(x, y, z, f"{glass[(z + y) % len(glass)]}_stained_glass")
    for z in range(cz1 + 6, cz2 - 1, 2):
        for x in (cx1 + 2, cx1 + 3, cx2 - 3, cx2 - 2):
            W.set(x, gy + 1, z, "dark_oak_stairs[facing=south]")
    F.rug(-29, cz1 + 3, -29, cz2 - 1, gy + 1, "red", "red")
    W.box(-31, gy + 1, cz1 + 2, -27, gy + 1, cz1 + 3, "polished_diorite")
    W.box(-30, gy + 2, cz1 + 2, -28, gy + 2, cz1 + 2, "gold_block")
    W.set(-29, gy + 3, cz1 + 2, "emerald_block")
    W.set(-31, gy + 2, cz1 + 3, "candle[candles=4,lit=true]")
    W.set(-27, gy + 2, cz1 + 3, "candle[candles=4,lit=true]")
    for y in range(gy + 10, gy + 18):
        W.disk(-29, y, cz2 - 1, 1.6, "quartz_bricks", ring=0.8)
    W.set(-29, gy + 16, cz2 - 1, "bell[attachment=ceiling,facing=south]")
    W.cone(-29, gy + 18, cz2 - 1, 2.2, "dark_oak_planks", "dark_oak_stairs", step=0.5, top="lightning_rod")
    F.chandelier(-29, gy + 10, -82, drop=2, metal="chain")
    label(-29, gy + 21, cz2, "Chapel", "light_purple")

    # Barracks (east): bunks, lockers, a long table, a fireplace.
    bx1, bz1, bx2, bz2 = 25, -92, 33, -78
    hall(bx1, bz1, bx2, bz2, 7, (bx1, -85, "west"), "spruce_planks*3,stripped_spruce_log*1", "spruce_planks", "spruce_stairs")
    for z in range(bz1 + 1, bz2 - 1, 3):
        F.bunk(bx2 - 2, gy + 1, z, "east", "red")
    F.long_table(28, bz1 + 2, 28, bz2 - 3, gy + 1, wood="spruce", chairs=True)
    F.fireplace(29, gy + 1, bz2 - 1, "north", height=7)
    F.chandelier(28, gy + 8, -85, drop=1)
    label(29, gy + 12, bz1 + 7, "Barracks", "gray")
    # Training yard: targets, dummies, weapon racks.
    for z in range(-75, -62, 3):
        W.set(31, gy + 1, z, "target")
        W.set(26, gy + 1, z, "hay_block")
        W.set(26, gy + 2, z, "carved_pumpkin[facing=east]")
    W.box(24, gy + 1, -62, 33, gy + 1, -62, "spruce_fence")

    # Forge and kitchen (south-east), stables (south-west).
    fx1, fz1, fx2, fz2 = 12, -58, 21, -51
    hall(fx1, fz1, fx2, fz2, 6, (16, fz2, "south"), "cobblestone*2,stone_bricks*2,andesite*1", "dark_oak_planks", "dark_oak_stairs", ridge="x")
    W.set(14, gy + 1, -56, "blast_furnace[facing=south]")
    W.set(15, gy + 1, -56, "lava_cauldron")
    W.set(16, gy + 1, -56, "anvil[facing=east]")
    W.set(17, gy + 1, -56, "grindstone[face=floor,facing=east]")
    W.set(18, gy + 1, -56, "smithing_table")
    W.set(19, gy + 1, -56, "water_cauldron[level=3]")
    for y in range(gy + 1, gy + 13):
        W.set(15, y, fz1, "bricks")
    W.set(15, gy + 13, fz1, "campfire[lit=true]")
    label(16, gy + 11, fz2, "Forge", "gold")
    kx1, kz1, kx2, kz2 = 23, -58, 32, -51
    hall(kx1, kz1, kx2, kz2, 6, (27, kz2, "south"), "bricks*3,stone_bricks*1", "spruce_planks", "spruce_stairs", ridge="x")
    F.kitchen(24, gy + 1, -57, "south", length=6)
    F.long_table(25, -54, 30, -54, gy + 1, wood="oak", cloth="white", chairs=True)
    W.set(31, gy + 1, -52, "cake")
    for y in range(gy + 1, gy + 13):
        W.set(31, y, kz1, "bricks")
    W.set(31, gy + 13, kz1, "campfire[lit=true]")
    label(27, gy + 11, kz2, "Kitchen", "gold")
    sx1, sz1, sx2, sz2 = -32, -58, -12, -51
    for x in range(sx1, sx2 + 1):
        W.set(x, gy + 1, sz1, "spruce_planks")
        for y in range(gy + 2, gy + 5):
            W.set(x, y, sz1, "spruce_planks" if x % 4 else "spruce_log")
        if x % 4 == 0:
            for z in range(sz1 + 1, sz2 + 1):
                W.set(x, gy + 1, z, "spruce_fence")
            for y in range(gy + 2, gy + 5):
                W.set(x, y, sz2, "spruce_fence")
        else:
            W.set(x, gy + 1, sz1 + 1, "hay_block")
            W.set(x, gy + 1, sz1 + 2, "water_cauldron[level=3]" if x % 4 == 2 else "air")
        for z in range(sz1, sz2 + 1):
            W.set(x, gy + 5, z, "spruce_slab[type=bottom]")
    label(-22, gy + 8, sz2, "Stables", "gray")

    # Gardens in the inner bailey: hedges, flower beds, a fountain.
    for x in range(-21, 22):
        for z in (-65, -62):
            if abs(x) > 3:
                W.set(x, gy + 1, z, "oak_leaves[persistent=true]")
    for x in range(-20, 21):
        if abs(x) > 3:
            W.set(x, gy, -63, "rooted_dirt")
            W.set(x, gy + 1, -63, ["rose_bush[half=lower]", "peony[half=lower]", "lilac[half=lower]"][abs(x) % 3])
            W.set(x, gy + 2, -63, ["rose_bush[half=upper]", "peony[half=upper]", "lilac[half=upper]"][abs(x) % 3])
    W.walls(-31, gy + 1, -68, -27, gy + 1, -64, "mossy_stone_bricks")
    W.box(-30, gy, -67, -28, gy, -65, "water")
    W.box(-30, gy + 1, -67, -28, gy + 1, -65, "water")
    W.set(-29, gy + 2, -66, "quartz_pillar")
    W.set(-29, gy + 3, -66, "gold_block")

    details(W, F, gy, stone, wall_block, OX1, OZ1, OX2, OZ2, KX1, KZ1, KX2, KZ2, KH, floors, tt, label)
    label(0, gy + 20, OZ2 + 2, "Survival Citadel", "green")
    label(0, gy + 4, KZ2 + 3, "The Keep: throne hall, library, treasury, royal chambers", "gold")
    return {"x1": OX1 - 6, "z1": OZ1 - 6, "x2": OX2 + 6, "z2": OZ2 + 6}
