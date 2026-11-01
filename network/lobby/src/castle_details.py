"""Second pass on the castle: wall-walk stairs, the postern gate, the grand approach from the Spire plaza
(steps, landing, knight statues, barbican turrets), and the moat's spillway off the north cliff."""

ROOF, RSTAIRS = "deepslate_tiles", "deepslate_tile_stairs"
GLASS = ["red", "orange", "yellow", "lime", "light_blue", "blue", "purple", "magenta"]


def statue(W, x, y, z):
    """A knight on a pedestal, facing south with a sword planted in front, about 10 blocks tall."""
    W.box(x - 1, y, z - 1, x + 1, y + 1, z + 1, "chiseled_stone_bricks")
    W.box(x - 1, y + 2, z - 1, x + 1, y + 2, z + 1, "polished_andesite")
    s = y + 3
    for lx in (x - 1, x + 1):
        W.box(lx, s, z, lx, s + 2, z, "polished_andesite")
    W.box(x - 1, s + 3, z, x + 1, s + 5, z, "iron_block")
    W.set(x, s + 4, z + 1, "gold_block")
    for ax in (x - 2, x + 2):
        W.box(ax, s + 3, z, ax, s + 4, z, "polished_andesite")
    W.set(x, s + 6, z, "iron_block")
    W.set(x, s + 7, z, "chain")
    W.set(x, s + 6, z + 1, "iron_trapdoor[facing=south,half=top,open=true]")
    for yy in range(s, s + 4):
        W.set(x, yy, z + 1, "iron_bars" if yy < s + 3 else "gold_block")
    W.set(x - 1, s + 3, z + 1, "iron_bars")
    W.set(x + 1, s + 3, z + 1, "iron_bars")


def details(W, F, gy, stone, wall_block, OX1, OZ1, OX2, OZ2, label):
    Y = gy - 6

    # ---- wall-walk stairs up the inside of the south and north curtain walls
    def wall_stair(x0, z, direction, steps):
        dx = 1 if direction == "east" else -1
        for i in range(steps):
            x = x0 + dx * i
            for y in range(gy + 1, gy + 1 + i):
                W.set(x, y, z, stone)
            W.set(x, gy + 1 + i, z, f"stone_brick_stairs[facing={direction}]")
            for y in range(gy + 2 + i, gy + 5 + i):
                W.set(x, y, z, "air")

    wall_stair(-26, OZ2 - 3, "east", 14)      # south walk, west of the gate (x -26..-13)
    wall_stair(26, OZ2 - 3, "west", 14)       # south walk, east of the gate (x 26..13)

    # ---- postern gate in the west wall and a footbridge over the moat (path to the town)
    pz = -60
    for x in range(OX1 - 1, OX1 + 4):
        for y in (gy + 1, gy + 2):
            W.set(x, y, pz, "air")
    W.set(OX1 + 2, gy + 1, pz, "spruce_door[half=lower,facing=west,hinge=left]")
    W.set(OX1 + 2, gy + 2, pz, "spruce_door[half=upper,facing=west,hinge=left]")
    W.set(OX1, gy + 3, pz, "chiseled_stone_bricks")
    for x in range(OX1 - 6, OX1):
        W.set(x, gy, pz, "spruce_planks")
        W.set(x, gy + 1, pz - 1, "spruce_fence")
        W.set(x, gy + 1, pz + 1, "spruce_fence")
    W.set(OX1 - 1, gy + 2, pz - 1, "lantern")

    # ---- grand approach from the Spire plaza: six wide steps, a landing, statues, barbican turrets
    for i in range(6):
        z = OZ2 + 14 - i
        for x in range(-5, 6):
            for y in range(Y - 2, Y + 1 + i):
                W.set(x, y, z, "stone_bricks" if abs(x) == 5 else stone)
            if abs(x) == 5:
                W.set(x, Y + 1 + i, z, "stone_bricks")
                W.set(x, Y + 2 + i, z, "stone_brick_wall")
            else:
                W.set(x, Y + 1 + i, z, "stone_brick_stairs[facing=north]")
            for y in range(Y + (2 if abs(x) < 5 else 3) + i, Y + 14):
                W.set(x, y, z, "air")
    for z in range(OZ2 + 6, OZ2 + 9):
        for x in range(-14, 15):
            for y in range(Y - 2, gy):
                W.set(x, y, z, stone)
            W.set(x, gy, z, "polished_andesite" if (x + z) % 2 else "stone_bricks")
            for y in range(gy + 1, gy + 10):
                W.set(x, y, z, "air")
    for x in (-14, 14):
        for z in range(OZ2 + 6, OZ2 + 9):
            W.set(x, gy + 1, z, "stone_brick_wall")
    for sx in (-7, 7):
        statue(W, sx, gy + 1, OZ2 + 7)
    for sx in (-12, 12):
        for y in range(Y - 2, gy + 12):
            W.disk(sx, y, OZ2 + 7, 2.4, wall_block(y), ring=1.2)
            W.disk(sx, y, OZ2 + 7, 1.2, "air" if y > gy else "stone_bricks")
        W.disk(sx, gy + 12, OZ2 + 7, 3.0, "stone_bricks")
        W.cone(sx, gy + 13, OZ2 + 7, 2.6, ROOF, RSTAIRS, step=0.45, top="lightning_rod")
        W.set(sx, gy + 6, OZ2 + 9, "glass_pane[east=true,west=true]")
        W.set(sx, gy + 1, OZ2 + 9, "air")
        W.set(sx, gy + 2, OZ2 + 9, "air")
    label(0, gy + 13, OZ2 + 9, "Welcome to the Citadel", "gold")

    # ---- the moat's spillway: a stone channel north to the cliff, pouring off the edge
    for z in range(OZ1 - 5, OZ1 - 18, -1):
        for x in (10, 11):
            W.set(x, gy - 1, z, "water")
            W.set(x, gy - 2, z, "gravel")
            W.set(x, gy, z, "air")
        for x in (9, 12):
            W.set(x, gy - 1, z, "mossy_stone_bricks")
            W.set(x, gy, z, "mossy_stone_brick_wall" if z % 3 else "air")
