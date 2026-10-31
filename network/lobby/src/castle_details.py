"""Second pass on the castle: circulation (wall-walk stairs, postern), the grand approach from the Spire
plaza, keep exterior (buttresses, chimneys, dormers, balcony, crest), great tower belfry, dungeon, chapel
rose window, and the moat's spillway off the north cliff."""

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


def details(W, F, gy, stone, wall_block, OX1, OZ1, OX2, OZ2, KX1, KZ1, KX2, KZ2, KH, floors, tt, label):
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

    wall_stair(-22, OZ2 - 3, "east", 14)      # south walk, west of the gate
    wall_stair(22, OZ2 - 3, "west", 14)       # south walk, east of the gate
    wall_stair(-14, OZ1 + 3, "west", 14)      # north walk
    wall_stair(14, OZ1 + 3, "east", 14)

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

    # ---- keep exterior: stepped corner buttresses
    for cx, cz in ((KX1, KZ1), (KX2, KZ1), (KX1, KZ2), (KX2, KZ2)):
        ox, oz = (1 if cx > 0 else -1), (1 if cz > (KZ1 + KZ2) // 2 else -1)
        for step, height in ((1, 16), (2, 9)):
            for y in range(gy + 1, gy + height):
                W.set(cx + ox * step, y, cz, wall_block(y))
                W.set(cx, y, cz + oz * step, wall_block(y))
            W.set(cx + ox * step, gy + height, cz, f"stone_brick_stairs[facing={'west' if ox > 0 else 'east'}]")
            W.set(cx, gy + height, cz + oz * step, f"stone_brick_stairs[facing={'north' if oz > 0 else 'south'}]")
    # Chimney stacks for the hall fireplaces, up the outside of the side walls.
    ridge = KH + 1 + ((KZ2 + 1) - (KZ1 - 1)) // 2
    for x in (KX1 - 1, KX2 + 1):
        for z in (-80, -79, -78):
            for y in range(gy + 1, ridge + 4):
                W.set(x, y, z, W.mix("bricks*3,stone_bricks*1"))
        W.set(x, ridge + 4, -79, "campfire[lit=true,signal_fire=false]")
    # Dormer windows on both roof slopes.
    for x in range(KX1 + 4, KX2 - 2, 8):
        for z0, o in ((KZ2, 1), (KZ1, -1)):
            for dx in (-1, 0, 1):
                for y in range(KH + 1, KH + 5):
                    W.set(x + dx, y, z0, wall_block(y) if dx else "glass_pane[east=true,west=true]" if y > KH + 1 else wall_block(y))
                    W.set(x + dx, y, z0 - o, "air" if not dx else wall_block(y))
            W.set(x - 1, KH + 5, z0, f"{RSTAIRS}[facing=east]")
            W.set(x + 1, KH + 5, z0, f"{RSTAIRS}[facing=west]")
            W.set(x, KH + 5, z0, ROOF)
            W.set(x, KH + 6, z0, "deepslate_tile_slab[type=bottom]")
    # A crest of posts along the ridge.
    for x in range(KX1, KX2 + 1, 3):
        W.set(x, ridge + 1, (KZ1 + KZ2) // 2, "deepslate_tile_wall")
    # Royal balcony on the south front, from the 2nd floor passage, with banners under it.
    fy = floors[2]
    for x in range(-12, -5):
        for z in (KZ2 + 1, KZ2 + 2):
            W.set(x, fy, z, "polished_andesite")
        W.set(x, fy - 1, KZ2 + 2, "stone_brick_stairs[facing=north,half=top]")
        W.set(x, fy + 1, KZ2 + 2, "stone_brick_wall")
    for z in (KZ2 + 1, KZ2 + 2):
        W.set(-13, fy + 1, z, "stone_brick_wall")
        W.set(-5, fy + 1, z, "stone_brick_wall")
    W.set(-9, fy + 1, KZ2, "spruce_door[half=lower,facing=south,hinge=left]")
    W.set(-9, fy + 2, KZ2, "spruce_door[half=upper,facing=south,hinge=left]")
    W.set(-13, fy + 2, KZ2 + 2, "lantern")
    W.set(-5, fy + 2, KZ2 + 2, "lantern")
    for x in (-11, -7):
        F.banner_wall(x, fy - 2, KZ2 + 1, ["purple", "purple", "yellow", "purple"])

    # ---- great tower: a ladder from the war room up to the belfry, open arches, a bell
    for y in range(floors[3] + 1, tt):
        W.set(-4, y, -90, "ladder[facing=east]")
    for y in range(tt - 4, tt - 1):
        for x in (-1, 0, 1):
            W.set(x, y, -92, "air")
            W.set(x, y, -82, "air")
    W.set(0, tt - 1, -87, "bell[attachment=ceiling,facing=south]")

    # ---- dungeon under the keep: cells behind iron bars off a central corridor
    dy1, dy2 = gy - 6, gy - 1
    walls = W.mix("cobblestone*3,mossy_cobblestone*2,stone_bricks*2,cracked_stone_bricks*1")
    for x in range(-16, 17):
        for z in range(KZ1 + 2, KZ2 - 1):
            for y in range(dy1, dy2 + 1):
                edge = x in (-16, 16) or z in (KZ1 + 2, KZ2 - 2) or y in (dy1, dy2)
                W.set(x, y, z, walls if edge else "air")
    for x in range(-15, 16):
        for z in (-82, -78):
            for y in range(dy1 + 1, dy2):
                W.set(x, y, z, "iron_bars" if x % 4 else "stone_bricks")
    for x in range(-12, 13, 4):
        for z in list(range(KZ1 + 3, -82)) + list(range(-77, KZ2 - 2)):
            for y in range(dy1 + 1, dy2):
                W.set(x, y, z, "stone_bricks")
    for x in range(-10, 13, 4):
        W.set(x, dy2 - 1, -86, "chain")
        W.set(x, dy1 + 1, -86, "cobweb" if x % 8 == 2 else "hay_block")
        W.set(x, dy1 + 1, -74, "cauldron")
        W.set(x, dy2 - 1, -74, "chain")
    for x in range(-12, 13, 6):
        W.set(x, dy2 - 1, -80, "soul_lantern[hanging=true]")
    W.set(10, dy1 + 1, -88, "chest[facing=south]")
    # A ladder down from the throne hall's west side (beside the fireplace) into the corridor,
    # on the dungeon's west wall, with a railing round the hole.
    lx, lz = KX1 + 2, -81
    for y in range(dy1 + 1, gy + 1):
        W.set(lx, y, lz, "ladder[facing=east]")
        W.set(lx - 1, y, lz, "stone_bricks")
    W.set(lx + 1, gy + 1, lz, "iron_bars")
    W.set(lx, gy + 1, lz - 1, "iron_bars")
    label(lx, gy + 3, lz, "Dungeon", "dark_gray")

    # ---- chapel: buttresses and a gold-rimmed rose window over the door
    cx1, cz1, cx2, cz2 = -33, -92, -25, -72
    for z in range(cz1 + 2, cz2 - 1, 4):
        for x, f in ((cx1 - 1, "east"), (cx2 + 1, "west")):
            for y in range(gy + 1, gy + 8):
                W.set(x, y, z, "smooth_quartz")
            W.set(x, gy + 8, z, f"quartz_stairs[facing={f}]")
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            d = (dx * dx + dy * dy) ** 0.5
            if d <= 3.2:
                W.set(-29 + dx, gy + 8 + dy, cz2, "gold_block" if d > 2.6 else f"{GLASS[(int(d * 2) + dx) % len(GLASS)]}_stained_glass")

    # ---- the moat's spillway: a stone channel north to the cliff, pouring off the edge
    for z in range(OZ1 - 5, OZ1 - 18, -1):
        for x in (10, 11):
            W.set(x, gy - 1, z, "water")
            W.set(x, gy - 2, z, "gravel")
            W.set(x, gy, z, "air")
        for x in (9, 12):
            W.set(x, gy - 1, z, "mossy_stone_bricks")
            W.set(x, gy, z, "mossy_stone_brick_wall" if z % 3 else "air")
