"""The castle north of the plaza. Gate faces south (+z), towards the plaza."""
import sys

sys.path.insert(0, "/lobby/src")
from kit import Piece  # noqa: E402

SX, SY, SZ = 47, 50, 45
p = Piece("castle", SX, SY, SZ, seed=7, pad=4)

STONE = "stone_bricks*10,cracked_stone_bricks*2,mossy_stone_bricks*2,andesite*1"
BASE = "cobblestone*4,mossy_cobblestone*2,stone*2,andesite*2"
TOP = "stone_bricks*10,mossy_stone_bricks*3,cracked_stone_bricks*1"
ROOF_BLOCK, ROOF_STAIRS = "deepslate_tiles", "deepslate_tile_stairs"

# ---- ground: courtyard and plinth ----
p.box(0, 0, 0, SX - 1, 0, SZ - 1, "grass_block")
p.box(4, 0, 4, 42, 0, 40, "grass_block*6,moss_block*1,coarse_dirt*1")


def wall_block(y):
    return BASE if y <= 2 else (TOP if y >= 10 else STONE)


# ---- curtain walls: 3 thick, 12 high, buttresses, corbels and battlements ----
X1, X2, Z1, Z2, H = 3, 43, 3, 41, 12
for x in range(X1, X2 + 1):
    for z in range(Z1, Z2 + 1):
        dx = min(x - X1, X2 - x)
        dz = min(z - Z1, Z2 - z)
        d = min(dx, dz)
        if d > 2:
            continue
        for y in range(1, H + 1):
            p.set(x, y, z, p.mix(wall_block(y)))
        p.set(x, 0, z, "stone_bricks")
        if d == 0:
            # Battlements on the outer edge, walkway behind.
            if (x + z) % 2 == 0:
                p.set(x, H + 1, z, p.mix(TOP))
                p.set(x, H + 2, z, "stone_brick_slab[type=bottom]")
            # Arrow slits.
            if (x + z) % 6 == 0 and 4 < x < 42 and 4 < z < 40:
                p.set(x, 7, z, "air")
                p.set(x, 8, z, "air")
        elif d == 2:
            p.set(x, H, z, "stone_brick_slab[type=top]")
# Corbels under the parapet and buttresses on the outer faces.
for x in range(X1 + 4, X2 - 3):
    p.set(x, H - 1, Z1 - 1, "stone_brick_stairs[facing=south,half=top]")
    p.set(x, H - 1, Z2 + 1, "stone_brick_stairs[facing=north,half=top]")
for z in range(Z1 + 4, Z2 - 3):
    p.set(X1 - 1, H - 1, z, "stone_brick_stairs[facing=east,half=top]")
    p.set(X2 + 1, H - 1, z, "stone_brick_stairs[facing=west,half=top]")
for x in range(X1 + 6, X2 - 5, 6):
    for y in range(1, 9):
        p.set(x, y, Z1 - 1, p.mix(BASE if y < 4 else STONE))
    p.set(x, 9, Z1 - 1, "stone_brick_stairs[facing=south,half=bottom]")
for z in range(Z1 + 6, Z2 - 5, 6):
    if abs(z - 22) <= 4:
        continue
    for side, face in ((X1 - 1, "east"), (X2 + 1, "west")):
        for y in range(1, 9):
            p.set(side, y, z, p.mix(BASE if y < 4 else STONE))
        p.set(side, 9, z, f"stone_brick_stairs[facing={face},half=bottom]")


# ---- towers ----
def tower(cx, cz, r, top, roof_h_step=0.5):
    p.disk(cx, 0, cz, r + 0.6, "stone_bricks")
    for y in range(1, top + 1):
        p.disk(cx, y, cz, r, p.mix(wall_block(y if y < top - 2 else 10)), ring=1.3)
        p.disk(cx, y, cz, r - 1.3, "air")
    # Floors inside every 6 blocks.
    for fy in range(6, top, 6):
        p.disk(cx, fy, cz, r - 1.3, "spruce_planks")
    # Corbelled crown, overhanging by one block.
    p.disk(cx, top, cz, r + 1, "stone_bricks", ring=1.2)
    for dx in range(-int(r) - 2, int(r) + 3):
        for dz in range(-int(r) - 2, int(r) + 3):
            d = (dx * dx + dz * dz) ** 0.5
            if r + 0.2 < d <= r + 1.3 and (dx + dz) % 2 == 0:
                p.set(cx + dx, top + 1, cz + dz, p.mix(TOP))
    p.disk(cx, top, cz, r - 0.2, "spruce_planks")
    # Windows in a vertical line on each side.
    for y in range(4, top - 2, 6):
        for ox, oz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            wx, wz = cx + ox * int(r), cz + oz * int(r)
            pane = "glass_pane[north=true,south=true]" if ox else "glass_pane[east=true,west=true]"
            p.set(wx, y, wz, pane)
            p.set(wx, y + 1, wz, pane)
    tip = p.cone(cx, top + 1, cz, r - 0.4, ROOF_BLOCK, ROOF_STAIRS, step=roof_h_step, top=None)
    p.set(cx, tip + 1, cz, "oak_fence")
    p.set(cx, tip + 2, cz, "oak_fence")
    p.set(cx, tip + 3, cz, "oak_fence")
    for i, c in enumerate(("red_wool", "red_wool", "yellow_wool")):
        p.set(cx + 1 + i, tip + 3, cz, c)
        p.set(cx + 1 + i, tip + 2, cz, "red_wool" if i < 2 else "yellow_wool")


for cx, cz in ((X1, Z1), (X2, Z1), (X1, Z2), (X2, Z2)):
    tower(cx, cz, 5.5, 20)
# Side towers in the middle of the east and west walls.
tower(X1, 22, 4.2, 16)
tower(X2, 22, 4.2, 16)

# ---- gatehouse ----
GX1, GX2 = 21, 25          # gate opening
for tx in (14, 26):
    for x in range(tx, tx + 7):
        for z in range(37, 45):
            edge = x in (tx, tx + 6) or z in (37, 44)
            for y in range(1, 19):
                p.set(x, y, z, p.mix(wall_block(y)) if edge else "air")
            p.set(x, 0, z, "stone_bricks")
            p.set(x, 12, z, "spruce_planks" if not edge else p.mix(STONE))
            if edge:
                if (x + z) % 2 == 0:
                    p.set(x, 19, z, p.mix(TOP))
                    p.set(x, 20, z, "stone_brick_slab[type=bottom]")
            else:
                p.set(x, 18, z, "stone_bricks")
    # Windows facing the plaza.
    for y in (6, 7, 14, 15):
        p.set(tx + 3, y, 44, "glass_pane[east=true,west=true]")
    p.set(tx + 3, 8, 44, "stone_brick_stairs[facing=south,half=top]")
# The wall between the towers over the gate.
for x in range(20, 27):
    for z in range(38, 44):
        for y in range(1, 15):
            p.set(x, y, z, p.mix(wall_block(y)))
        if z == 43 and (x + z) % 2 == 0:
            p.set(x, 15, z, p.mix(TOP))
            p.set(x, 16, z, "stone_brick_slab[type=bottom]")
# Arched gate passage, 5 wide, 7 high, through the gatehouse and the wall.
for z in range(Z2 - 2, 45):
    for x in range(GX1, GX2 + 1):
        top = 7 if GX1 < x < GX2 else 6
        for y in range(1, top + 1):
            p.set(x, y, z, "air")
        p.set(x, 0, z, "stone_bricks" if z % 2 else "polished_andesite")
    p.set(GX1, 7, z, "stone_brick_stairs[facing=east,half=top]")
    p.set(GX2, 7, z, "stone_brick_stairs[facing=west,half=top]")
for x in range(GX1, GX2 + 1):
    p.set(x, 8, 44, "chiseled_stone_bricks")
    p.set(x, 7, 43, "iron_bars")            # raised portcullis
for z in (39, 42):
    p.set(GX1, 5, z, "lantern")
    p.set(GX2, 5, z, "lantern")
# Coat of arms above the gate.
for x in range(21, 26):
    for y in range(10, 14):
        p.set(x, y, 44, "blue_wool")
for y in range(10, 14):
    p.set(23, y, 44, "yellow_wool")
for x in range(21, 26):
    p.set(x, 12, 44, "yellow_wool")
p.set(23, 14, 44, "gold_block")

# ---- the keep: 3 storeys, buttresses, arched windows, gable roof ----
KX1, KX2, KZ1, KZ2, KH = 11, 35, 8, 24, 17
for x in range(KX1, KX2 + 1):
    for z in range(KZ1, KZ2 + 1):
        edge = x in (KX1, KX2) or z in (KZ1, KZ2)
        corner = x in (KX1, KX2) and z in (KZ1, KZ2)
        p.set(x, 0, z, "polished_andesite" if (x + z) % 2 else "polished_diorite")
        for y in range(1, KH + 1):
            if corner:
                p.set(x, y, z, "polished_andesite")
            elif edge:
                p.set(x, y, z, p.mix(wall_block(y)))
            else:
                p.set(x, y, z, "air")
        if not edge:
            p.set(x, 6, z, "dark_oak_planks")
            p.set(x, 12, z, "dark_oak_planks")
        p.set(x, KH, z, p.mix(STONE))
# String courses between storeys.
for x in range(KX1, KX2 + 1):
    for z in (KZ1 - 1, KZ2 + 1):
        p.set(x, 6, z, f"stone_brick_stairs[facing={'south' if z < KZ1 else 'north'},half=top]")
        p.set(x, 12, z, f"stone_brick_stairs[facing={'south' if z < KZ1 else 'north'},half=top]")
# Tall arched windows on the long walls, between buttresses.
for x in range(KX1 + 2, KX2 - 1, 4):
    for z, face in ((KZ1, "north"), (KZ2, "south")):
        for y in (2, 3, 4, 8, 9, 10, 14, 15):
            p.set(x, y, z, "glass_pane[east=true,west=true]")
            p.set(x + 1, y, z, "glass_pane[east=true,west=true]")
        for y in (5, 11, 16):
            p.set(x, y, z, f"stone_brick_stairs[facing={'east'},half=top]")
            p.set(x + 1, y, z, f"stone_brick_stairs[facing={'west'},half=top]")
    bx = x + 3
    if bx < KX2:
        for z, face in ((KZ1 - 1, "south"), (KZ2 + 1, "north")):
            for y in range(1, 15):
                p.set(bx, y, z, p.mix(STONE))
            p.set(bx, 15, z, f"stone_brick_stairs[facing={face},half=bottom]")
# Door: double height, arched, with a porch.
for x in range(21, 26):
    for y in range(1, 5):
        p.set(x, y, KZ2, "air")
p.set(21, 5, KZ2, "stone_brick_stairs[facing=east,half=top]")
p.set(25, 5, KZ2, "stone_brick_stairs[facing=west,half=top]")
for x in range(22, 25):
    p.set(x, 5, KZ2, "air")
p.set(23, 6, KZ2, "chiseled_stone_bricks")
for x in range(20, 27):
    p.set(x, 0, KZ2 + 1, "polished_andesite")
    p.set(x, 0, KZ2 + 2, "stone_brick_slab[type=top]")
p.set(20, 1, KZ2 + 1, "lantern")
p.set(26, 1, KZ2 + 1, "lantern")
# Gable roof along x, with slate tiles and stone gables.
p.roof(KX1 - 1, KZ1 - 1, KX2 + 1, KZ2 + 1, KH + 1, "x", ROOF_STAIRS, "deepslate_tile_slab", ROOF_BLOCK, gable="stone_bricks")
# Great tower at the back of the keep.
tower(23, 12, 5.0, 36, roof_h_step=0.4)

# ---- inside: throne hall on the ground floor ----
for z in range(KZ1 + 2, KZ2):
    p.set(23, 1, z, "red_carpet")
    if (z - KZ1) % 4 == 2:
        for x in (16, 30):
            for y in range(1, 6):
                p.set(x, y, z, "quartz_pillar")
        p.set(19, 5, z, "lantern[hanging=true]")
        p.set(27, 5, z, "lantern[hanging=true]")
p.box(21, 1, KZ1 + 1, 25, 1, KZ1 + 2, "gold_block")
p.set(23, 2, KZ1 + 1, "quartz_stairs[facing=north]")
for x in (22, 24):
    p.set(x, 2, KZ1 + 1, "quartz_slab[type=bottom]")
for x in range(KX1 + 1, KX2):
    if x % 3 == 0:
        p.set(x, 3, KZ1 + 1, "red_wool")
        p.set(x, 4, KZ1 + 1, "red_wool")

# ---- courtyard: paths, a well, stables, haystacks, trees, flowers ----
for z in range(KZ2 + 1, Z2 - 1):
    for x in range(21, 26):
        p.set(x, 0, z, "stone_bricks*4,polished_andesite*2,gravel*1" if True else None)
p.box(21, 0, KZ2 + 1, 25, 0, Z2 - 2, "stone_bricks*4,polished_andesite*2,cobblestone*1")
# Well.
WX, WZ = 33, 32
p.walls(WX - 1, 1, WZ - 1, WX + 1, 1, WZ + 1, "cobblestone")
p.set(WX, 0, WZ, "water")
p.set(WX, 1, WZ, "water")
for x, z in ((WX - 1, WZ - 1), (WX + 1, WZ - 1), (WX - 1, WZ + 1), (WX + 1, WZ + 1)):
    p.set(x, 2, z, "oak_fence")
    p.set(x, 3, z, "oak_fence")
p.box(WX - 1, 4, WZ - 1, WX + 1, 4, WZ + 1, "oak_slab[type=bottom]")
p.set(WX, 3, WZ, "chain")
# Stables along the west wall: a lean-to roof on posts, hay inside.
for z in range(28, 38):
    for y in range(1, 5):
        p.set(14, y, z, "spruce_fence" if z in (28, 31, 34, 37) else "air")
    p.set(14, 5, z, "spruce_stairs[facing=west,half=bottom]")
    for x in range(6, 14):
        p.set(x, 5, z, "spruce_planks")
    if z % 3 == 0:
        p.set(8, 1, z, "hay_block")
        p.set(8, 2, z, "hay_block")
        p.set(10, 1, z, "hay_block")
# Training yard on the east side: targets and barrels.
for z in (28, 33, 37):
    p.set(40, 1, z, "barrel")
p.set(38, 1, 36, "target")
p.set(38, 2, 36, "hay_block")
# Trees and flower beds in the courtyard.
for tx, tz in ((9, 9), (37, 9), (9, 26), (37, 26)):
    for y in range(1, 6):
        p.set(tx, y, tz, "oak_log")
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            for dy in range(4, 8):
                if abs(dx) + abs(dz) + abs(dy - 5) <= 4 and not (dx == 0 and dz == 0 and dy < 6):
                    p.set(tx + dx, dy, tz + dz, "oak_leaves[persistent=true]")
for x in range(17, 30):
    if x not in range(21, 26):
        p.set(x, 0, KZ2 + 3, "rooted_dirt")
        p.set(x, 1, KZ2 + 3, ["poppy", "dandelion", "cornflower", "allium"][x % 4])
# Lanterns on posts along the path.
for z in range(KZ2 + 4, Z2 - 2, 4):
    for x in (20, 26):
        p.set(x, 1, z, "stone_brick_wall")
        p.set(x, 2, z, "stone_brick_wall")
        p.set(x, 3, z, "lantern")

p.save()
for v in sys.argv[1:] or ["se"]:
    p.render(v, scale=10)
