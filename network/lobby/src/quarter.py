"""The Spire Quarter: things to do right round the central plaza, on land the island already has
(docs/main-island-design.md, "The Spire Quarter").

    the plaza       benches round its edge (people gather at edges and seats; click a seat to sit)
    the promenade   a walking ring round the plaza that every venue fronts, so none is more than a short walk
    food court      stalls, vendors and tables beside the spawn
    archery range   take a bow from the barrel, 10 arrows make a round; best round goes on the leaderboard
    hedge maze      a timed run from the gate plate to the centre plate
    fishing pier    a rod from the barrel at the Moonlit Lake; catches are counted
    bounce park     slime pools, launch plates and a diving tower
    bandstand       note blocks and bells anyone can play, and seats round it
    petting farm    pens of animals, gates to walk in
    hall of champions  live leaderboards
    scenic railway  an elevated loop over all of it; step on the station plate to ride
    explorer        each venue found counts towards "explorer" (the reason to visit them all)

The Activities class in the Network plugin runs the scores, seats, rides and kits from the lists written to
layout.json here. build() runs before the trees (its claims keep the forest out); railway() after them.
"""
from __future__ import annotations

import math
import random

Y = 64
G = Y + 1                                    # feet height
BENCH = "spruce_stairs"
RIDE_Y = Y + 9                               # the rails
RAIL = (-70, -66, 72, 58)                    # x1, z1, x2, z2 of the railway loop
PROMENADE = [(0, 52), (34, 52), (60, 30), (62, -30), (36, -58), (0, -60), (-30, -58), (-44, -42), (-44, -14),
             (-60, 10), (-60, 30), (-36, 52), (0, 52)]


def _lists(I):
    for k in ("seats", "gives", "launchers", "zones", "boards", "archery", "maze", "ride"):
        I.layout.setdefault(k, [])


def pad(I, x1, z1, x2, z2, mat, clear=6):
    W = I.W
    p = W.P(mat)
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            W.set(x, Y, z, p)
            for y in range(G, G + clear):
                W.set(x, y, z, "air")
            I.TOPS[(x, z)] = Y
    I.claim_box(x1 - 1, z1 - 1, x2 + 1, z2 + 1)


def zone(I, name, x1, z1, x2, z2):
    I.layout["zones"].append({"name": name, "x1": x1, "z1": z1, "x2": x2, "z2": z2})


def seat(I, x, y, z, facing, wood=BENCH):
    """A stair you can sit on; `facing` is its back."""
    I.W.set(x, y, z, f"{wood}[facing={facing}]")
    I.layout["seats"].append({"x": x, "y": y, "z": z})


def give(I, x, y, z, item, name, zone_name):
    """A barrel that hands out `item`; it is taken back when the player leaves the zone."""
    I.W.set(x, y, z, "barrel[facing=up]")
    I.layout["gives"].append({"x": x, "y": y, "z": z, "item": item, "name": name, "zone": zone_name})


def spur(I, a, b, mat="dirt_path*5,coarse_dirt*1,gravel*1", width=2):
    I.path([a, b], width, mat)


def lamp_post(I, x, z, y=G):
    W = I.W
    W.box(x, y, z, x, y + 2, z, "dark_oak_fence")
    W.set(x, y + 3, z, "lantern")
    I.claim_circle(x, z, 1)


# ------------------------------------------------------------------------------------------ the plaza
def plaza_seats(I):
    """Benches on the plaza's rim between the arches and the paths in, facing the Spire."""
    W = I.W
    cx, cz = I.SPIRE
    for ang in (22, 68, 112, 158, 202, 248, 292, 338):
        a = math.radians(ang)
        bx, bz = cx + round(22.5 * math.cos(a)), cz + round(22.5 * math.sin(a))
        along_x = abs(math.sin(a)) > abs(math.cos(a))
        back = ("south" if math.sin(a) > 0 else "north") if along_x else ("east" if math.cos(a) > 0 else "west")
        for k in range(-2, 3):
            x, z = (bx + k, bz) if along_x else (bx, bz + k)
            if abs(k) == 2:                                    # a planter at each end of the bench
                W.set(x, G, z, "moss_block")
                W.set(x, G + 1, z, ["azure_bluet", "red_tulip", "oxeye_daisy", "allium"][ang % 4])
            else:
                seat(I, x, G, z, back, "dark_oak_stairs")


# ------------------------------------------------------------------------------------------ food court
def food_court(I):
    W = I.W
    x1, z1, x2, z2 = -34, 20, -13, 44
    pad(I, x1, z1, x2, z2, "polished_andesite*2,stone_bricks*2,andesite*1")
    zone(I, "Food Court", x1, z1, x2, z2)
    colours = [("red_wool", "white_wool"), ("orange_wool", "white_wool"), ("yellow_wool", "white_wool"),
               ("green_wool", "white_wool"), ("blue_wool", "white_wool")]
    goods = [["cake", "pumpkin", "melon"], ["hay_block", "barrel[facing=up]", "cake"], ["melon", "honey_block", "cake"],
             ["pumpkin", "cake", "hay_block"], ["barrel[facing=up]", "cake", "melon"]]
    vendors = ["Pie Seller", "Bread Stall", "Honey Stall", "Fruit Seller", "Cider Stall"]
    says = ["Fresh pies! Sit down, eat, stay a while.", "Warm from the oven.", "Straight from the Citadel's own hives.",
            "Melons fresh from the Citadel's farm.", "Cold cider, and the Spire view for free."]
    for i, x in enumerate(range(x1 + 3, x2 - 1, 4)):           # stalls along the north side
        I.market_stall(x, z1 + 2, "south", *colours[i % 5], goods[i % 5])
        I.mob("villager", x, G, z1 + 1, yaw=0, name=vendors[i % 5], job="farmer", still=True, say=says[i % 5])
    for x in range(x1 + 3, x2 - 1, 6):                         # tables with seats, in the open middle
        for z in range(z1 + 9, z2 - 2, 6):
            W.set(x, G, z, "dark_oak_fence")
            W.set(x, G + 1, z, "dark_oak_pressure_plate")
            seat(I, x - 1, G, z, "west")
            seat(I, x + 1, G, z, "east")
            seat(I, x, G, z - 1, "north")
            seat(I, x, G, z + 1, "south")
    for x, z in ((x1, z1 + 7), (x2, z1 + 7), (x1, z2), (x2, z2)):
        lamp_post(I, x, z)
    I.label((x1 + x2) // 2, G + 6, (z1 + z2) // 2, "Food Court", "gold")
    I.path([(-16, 18), (-11, 20), (-11, 34)], 1, "polished_andesite*3,stone_bricks*2")   # in from the plaza, its open east side
    spur(I, (-24, 44), (-24, 52), "polished_andesite*3,stone_bricks*2")
    I.CHECKS.append(("food court", x1 + 8, G, z1 + 7))


# ------------------------------------------------------------------------------------------ archery
def archery(I):
    W = I.W
    x1, z1, x2, z2 = 34, -25, 57, -13
    pad(I, x1, z1, x2, z2, "grass_block", clear=10)
    zone(I, "Archery Range", x1, z1, x2, z2)
    for z in range(z1, z2 + 1):
        W.set(x1 + 3, G, z, "spruce_fence")                    # the firing line: nobody walks downrange
    for x in range(x1, x1 + 3):
        for z in range(z1, z2 + 1):
            W.set(x, Y, z, "spruce_planks")
    for x in range(x1 + 3, x2):
        W.set(x, G, z1, "spruce_fence")
        W.set(x, G, z2, "spruce_fence")
    rings = ["gold_block", "red_concrete", "blue_concrete"]
    tx = x2 - 1
    for tz in (-22, -16):                                       # two targets, 5 x 5, on a back wall
        for dz in range(-2, 3):
            for dy in range(-2, 3):
                W.set(tx, G + 3 + dy, tz + dz, rings[max(abs(dz), abs(dy))])
    for z in range(z1, z2 + 1):                                 # the backstop
        for y in range(G, G + 8):
            W.set(x2, y, z, "stone_bricks")
    give(I, x1 + 1, G, -24, "bow", "Archery Bow", "Archery Range")
    give(I, x1 + 1, G, -14, "bow", "Archery Bow", "Archery Range")
    I.layout["archery"].append({"x1": tx, "y1": G, "z1": z1, "x2": tx, "y2": G + 6, "z2": z2, "line": x1 + 3})
    I.label(x1 + 1, G + 5, -19, "Archery Range", "gold")
    I.label(x1 + 1, G + 4.5, -19, "Bow in the barrel - 10 arrows, a round - shoot from behind the fence", "gray")
    I.mob("villager", x1, G, -19, yaw=90, name="Range Master", job="fletcher", still=True,
          say="Gold ten, red five, blue three. Stay behind the fence. Best round of ten goes in the Hall of Champions.")
    spur(I, (35, -6), (35, -12))
    I.CHECKS.append(("archery line", x1 + 2, G, -21))


# ------------------------------------------------------------------------------------------ hedge maze
def maze(I):
    W = I.W
    x1, z1, N, CELL = -74, 62, 15, 4                            # 15 x 15 cells, 3-wide walks, 1-thick hedges
    size = N * CELL
    x2, z2 = x1 + size, z1 + size
    pad(I, x1, z1, x2, z2, "gravel*3,coarse_dirt*1", clear=5)
    I.claim_box(x1 - 5, z1 - 5, x2 + 5, z2 + 5)                 # no tree near enough to climb onto the hedges from
    zone(I, "Hedge Maze", x1, z1, x2, z2)
    hedge = "azalea_leaves[persistent=true]"
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if (x - x1) % CELL == 0 or (z - z1) % CELL == 0:
                for y in range(G, G + 3):
                    W.set(x, y, z, hedge)
    for x in range(x1, x2 + 1):                                 # the outer hedge stands taller
        for z in range(z1, z2 + 1):
            if x in (x1, x2) or z in (z1, z2):
                for y in range(G + 3, G + 5):
                    W.set(x, y, z, hedge)
    rng = random.Random(1791)
    seen = {(N // 2, 0)}
    stack = [(N // 2, 0)]

    def carve_between(a, b):
        ax, az = a
        bx, bz = b
        if ax == bx:
            wz = z1 + max(az, bz) * CELL
            xs = [x1 + ax * CELL + k for k in (1, 2, 3)]
            zs = [wz]
        else:
            wx = x1 + max(ax, bx) * CELL
            xs = [wx]
            zs = [z1 + az * CELL + k for k in (1, 2, 3)]
        for x in xs:
            for z in zs:
                for y in range(G, G + 3):
                    W.set(x, y, z, "air")

    while stack:
        c = stack[-1]
        opts = [n for n in ((c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1))
                if 0 <= n[0] < N and 0 <= n[1] < N and n not in seen]
        if not opts:
            stack.pop()
            continue
        n = rng.choice(opts)
        carve_between(c, n)
        seen.add(n)
        stack.append(n)
    # The centre: a clearing with a fountain of gold, the end plate.
    mx, mz = x1 + size // 2, z1 + size // 2
    for x in range(mx - 5, mx + 6):
        for z in range(mz - 5, mz + 6):
            W.set(x, Y, z, "polished_andesite")
            for y in range(G, G + 3):
                W.set(x, y, z, "air")
    W.set(mx, G, mz - 2, "heavy_weighted_pressure_plate")
    W.box(mx, G, mz, mx, G + 2, mz, "gold_block")
    W.set(mx, G + 3, mz, "lantern")
    # The gate, north side, on the promenade's spur.
    gx = x1 + (N // 2) * CELL + 2
    for k in (-1, 0, 1):
        for y in range(G, G + 5):
            W.set(gx + k, y, z1, "air")
    W.set(gx, G, z1 + 2, "light_weighted_pressure_plate")
    for k in (-2, 2):
        W.box(gx + k, G, z1, gx + k, G + 4, z1, "stripped_spruce_log")
    W.box(gx - 2, G + 4, z1, gx + 2, G + 4, z1, "stripped_spruce_log[axis=x]")
    I.layout["maze"].append({"sx": gx, "sy": G, "sz": z1 + 2, "ex": mx, "ey": G, "ez": mz - 2})
    I.label(gx, G + 6, z1, "Hedge Maze", "green")
    I.label(gx, G + 5.5, z1, "Step on the plate to start the clock", "gray")
    spur(I, (gx, 47), (gx, z1 - 1))
    I.CHECKS.append(("maze centre", mx + 2, G, mz - 2))


# ------------------------------------------------------------------------------------------ fishing
def fishing(I):
    W = I.W
    lx, lz = -58, -30                                           # the Moonlit Lake
    zone(I, "Fishing Pier", lx - 12, lz - 12, -34, lz + 12)
    for x in range(lx, -46):                                    # the pier, west from the east bank
        for z in (lz - 1, lz, lz + 1):
            W.set(x, Y + 1, z, "spruce_slab[type=bottom]")
            W.set(x, Y + 2, z, "air")
        W.set(x, Y + 2, lz - 2, "spruce_fence")
        W.set(x, Y + 2, lz + 2, "spruce_fence")
    # (a walkable slab is half a block above the bank: an easy step)
    for z in (lz - 2, lz - 1, lz, lz + 1, lz + 2):
        W.set(lx - 1, Y + 2, z, "spruce_fence")
    for z in (lz - 1, lz + 1):
        W.box(lx, Y + 2, z, lx, Y + 4, z, "spruce_fence")
    # The dock hut, on the promenade's far side.
    x1, z1, x2, z2 = -41, lz - 1, -34, lz + 8
    pad(I, x1, z1, x2, z2, "spruce_planks", clear=7)
    for x in (x1, x2):
        for z in (z1, z2):
            W.box(x, G, z, x, G + 3, z, "stripped_spruce_log")
    W.gable(x1, z1, x2, z2, G + 4, "z", "spruce_stairs", "spruce_planks", overhang=1)
    for z in range(z1 + 1, z2):
        W.set(x2, G, z, "spruce_slab[type=top]")
    W.set(x2 - 2, G + 3, lz + 3, "lantern[hanging=true]")
    give(I, -46, Y + 1, lz + 3, "fishing_rod", "Fishing Rod", "Fishing Pier")
    give(I, -38, G, z1 + 1, "fishing_rod", "Fishing Rod", "Fishing Pier")
    I.mob("villager", -37, G, lz + 3, yaw=90, name="Dock Master", job="fisherman", still=True,
          say="Rod's in the barrel. Most catches of the day goes in the Hall of Champions.")
    I.label((x1 + x2) // 2, G + 8, lz + 3, "Fishing Pier", "aqua")
    I.label(-46, Y + 4, lz + 3, "Rod in the barrel", "gray")
    for kind in ("cod", "salmon", "tropical_fish"):
        I.mob(kind, lx, Y, lz + 3, n=2, spread=2)
    spur(I, (-41, lz + 3), (-46, lz), "spruce_planks")
    I.CHECKS.append(("fishing pier end", lx + 1, Y + 2, lz))


# ------------------------------------------------------------------------------------------ bounce park
def bounce(I):
    W = I.W
    x1, z1, x2, z2 = 8, -55, 32, -36
    pad(I, x1, z1, x2, z2, "moss_block*2,grass_block*3", clear=14)
    zone(I, "Bounce Park", x1, z1, x2, z2)
    for x, z, r, st in ((14, -46, 5, "slime_block"), (25, -43, 4, "slime_block"), (25, -51, 3, "honey_block")):
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                d = math.hypot(dx, dz)
                if d <= r + 0.3:
                    W.set(x + dx, Y, z + dz, st if st != "slime_block" or (dx + dz) % 2 else "slime_block")
                elif d <= r + 1.3:
                    W.set(x + dx, Y, z + dz, "yellow_concrete")
    for x, z, pw in ((19, -40, 1.6), (14, -40, 1.2), (30, -38, 2.0)):       # launch plates
        W.set(x, Y, z, "emerald_block")
        W.set(x, G, z, "light_weighted_pressure_plate")
        I.layout["launchers"].append({"x": x, "y": G, "z": z, "power": pw})
    # A diving tower over the big pool: a stair round a post, a board at 12 high.
    tx, tz = 14, -52
    for i in range(12):
        ang = i * math.pi / 2
        for r in (1, 2):
            sx, sz = tx + round(r * math.cos(ang)), tz + round(r * math.sin(ang))
            W.box(sx, G, sz, sx, G + i - 1, sz, "spruce_planks") if i else None
            W.set(sx, G + i, sz, "spruce_planks" if i % 3 else "spruce_slab[type=bottom]")
    W.box(tx, G, tz, tx, G + 12, tz, "stripped_spruce_log")
    I.label(19, G + 3, -40, "Launch plates", "yellow")
    I.label(20, G + 11, -47, "Bounce Park", "green")
    spur(I, (20, -56), (20, -58))
    spur(I, (20, -35), (24, -24))
    I.CHECKS.append(("bounce park", 18, G, -38))


# ------------------------------------------------------------------------------------------ bandstand
def bandstand(I):
    W = I.W
    cx, cz = -46, 22
    pad(I, cx - 10, cz - 9, cx + 11, cz + 10, "grass_block", clear=11)
    zone(I, "Bandstand", cx - 11, cz - 9, cx + 11, cz + 11)
    W.disk(cx, G, cz, 5.3, "polished_diorite")
    W.disk(cx, G + 1, cz, 4.6, "smooth_quartz_slab[type=bottom]")
    for i in range(8):
        a = i * math.pi / 4 + math.pi / 8
        x, z = cx + round(4.4 * math.cos(a)), cz + round(4.4 * math.sin(a))
        W.box(x, G + 1, z, x, G + 5, z, "quartz_pillar")
    W.cone(cx, G + 6, cz, 6.0, "red_nether_bricks", "red_nether_brick_stairs", step=0.6, top="lightning_rod")
    for x, z in ((cx - 2, cz), (cx - 1, cz - 1), (cx, cz - 2), (cx + 1, cz - 1), (cx + 2, cz)):   # anyone can play
        W.set(x, G + 2, z, "note_block")
    W.set(cx, G + 2, cz + 2, "bell[attachment=floor,facing=north]")
    W.set(cx, G + 5, cz, "lantern[hanging=true]")
    W.box(cx - 2, G, cz + 4, cx + 2, G, cz + 5, "polished_diorite")
    for k in (-1, 0, 1):
        W.set(cx + k, G, cz + 6, "quartz_stairs[facing=north]")
    # Seats in arcs round the south and east, facing the stage.
    for r in (8, 10):
        for deg in range(-50, 171, 12):
            a = math.radians(deg)
            x, z = cx + round(r * math.cos(a)), cz + round(r * math.sin(a))
            if W.get(x, G, z) in (None, "minecraft:air") and abs(x - cx) > 2:
                back = ("east" if x > cx else "west") if abs(x - cx) > abs(z - cz) else ("south" if z > cz else "north")
                seat(I, x, G, z, back)
    I.label(cx, G + 12, cz, "Bandstand", "light_purple")
    I.label(cx, G + 11.5, cz, "Click the note blocks and the bell", "gray")
    I.mob("villager", cx + 3, G + 2, cz - 3, yaw=180, name="Bandleader", job="librarian", still=True,
          say="Right-click to tune, left-click to play. Go on, the Spire can't hear you.")
    spur(I, (cx - 2, cz + 12), (-48, 41))
    I.CHECKS.append(("bandstand", cx, G + 1, cz + 7))


# ------------------------------------------------------------------------------------------ petting farm
def farm(I):
    from citadel_farm import fence_ring
    W = I.W
    x1, z1, x2, z2 = 10, 62, 34, 92
    pad(I, x1, z1, x2, z2, "grass_block*4,moss_block*1", clear=8)
    zone(I, "Petting Farm", x1, z1, x2, z2)
    pens = [("sheep", 11, 63, 21, 73), ("pig", 23, 63, 33, 73), ("cow", 11, 76, 21, 91), ("chicken", 23, 76, 27, 91),
            ("rabbit", 29, 76, 33, 91)]
    for kind, a, b, c, d in pens:
        fence_ring(W, a, b, c, d, G, gates=[((a + c) // 2, b, "north")] if b > 70 else [((a + c) // 2, d, "south")])
        W.set(a + 1, G, b + 1, "hay_block")
        W.set(a + 2, G, b + 1, "water_cauldron[level=3]")
        I.mob(kind, (a + c) // 2, G, (b + d) // 2, n=6, spread=max(1, min(c - a, d - b) // 2 - 1), baby=True)
        I.label((a + c) // 2, G + 3, (b + d) // 2, kind.capitalize() + "s", "yellow")
    for z in range(74, 76):
        for x in range(x1 + 1, x2):
            W.set(x, Y, z, "dirt_path")
    I.mob("villager", 22, G, 75, yaw=0, name="Farmhand Nell", job="shepherd", still=True,
          say="Mind the gates. The lambs bite, but only a bit.")
    I.label(22, G + 5, 75, "Petting Farm", "green")
    spur(I, (22, 54), (22, 61))
    for z in range(62, 76):
        W.set(22, Y, z, "dirt_path")
        W.set(22, G, z, "air")
    I.CHECKS.append(("petting farm", 22, G, 74))


# ------------------------------------------------------------------------------------------ hall of champions
def hall(I):
    W = I.W
    x1, z1, x2, z2 = 34, 8, 54, 28
    pad(I, x1, z1, x2, z2, "polished_andesite*3,smooth_stone*1", clear=9)
    zone(I, "Hall of Champions", x1, z1, x2, z2)
    for x in range(x1, x2 + 1, 4):
        for z in (z1, z2):
            W.box(x, G, z, x, G + 6, z, "quartz_pillar")
    for z in range(z1, z2 + 1, 4):
        for x in (x1, x2):
            W.box(x, G, z, x, G + 6, z, "quartz_pillar")
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            W.set(x, G + 7, z, "smooth_quartz")
    W.gable(x1, z1, x2, z2, G + 8, "x", "deepslate_tile_stairs", "deepslate_tiles", overhang=1, wall="smooth_quartz")
    I.claim_box(x1 - 2, z1 - 2, x2 + 2, z2 + 2)
    for k, (game, title, bx, bz) in enumerate((("archery", "Archery - best round", 39, 12), ("maze", "Hedge Maze - fastest", 49, 12),
                                               ("fishing", "Fishing Pier - most caught", 44, 24))):
        W.box(bx - 1, G, bz - 1, bx + 1, G, bz + 1, "polished_blackstone_bricks")
        W.set(bx, G + 1, bz, "gold_block")
        I.layout["boards"].append({"game": game, "title": title, "x": bx + 0.5, "y": G + 5, "z": bz + 0.5})
    for bx, bz in ((35, 26), (53, 26)):
        seat(I, bx, G, bz, "south", "quartz_stairs")
        seat(I, bx, G, bz - 1, "south", "quartz_stairs") if False else None
    I.label(44, G + 11, 18, "Hall of Champions", "gold")
    spur(I, (24, 20), (33, 18), "polished_andesite*3,stone_bricks*2")
    for z in (17, 18, 19):
        W.set(x1, G, z, "air")
        W.box(x1, G + 1, z, x1, G + 6, z, "air")
    I.CHECKS.append(("hall of champions", 44, G, 18))


# ------------------------------------------------------------------------------------------ build
def build(I):
    _lists(I)
    I.path(PROMENADE, 2, "polished_andesite*2,stone_bricks*2,andesite*1")
    for tx in (-7, 7):                                          # the avenue tree where the promenade crosses it
        for x in range(tx - 3, tx + 4):
            for z in range(-63, -56):
                for y in range(G, G + 12):
                    if "spruce" in (I.W.get(x, y, z) or ""):
                        I.W.set(x, y, z, "air")
    plaza_seats(I)
    food_court(I)
    archery(I)
    maze(I)
    fishing(I)
    bounce(I)
    bandstand(I)
    farm(I)
    hall(I)
    # Benches and lamps along the promenade, a few steps apart: edges are where people stop.
    for (ax, az), (bx, bz) in zip(PROMENADE, PROMENADE[1:]):
        n = int(math.hypot(bx - ax, bz - az))
        for t in range(6, n - 4, 14):
            x, z = ax + (bx - ax) * t / n, az + (bz - az) * t / n
            ux, uz = (bx - ax) / n, (bz - az) / n
            ox, oz = round(x - uz * 4), round(z + ux * 4)
            if I.claimed(ox, oz) or (ox, oz) not in I.TOPS:
                continue
            I.W.set(ox, I.ground(ox, oz) + 1, oz, "dark_oak_fence")
            I.W.set(ox, I.ground(ox, oz) + 2, oz, "lantern")
            I.claim_circle(ox, oz, 2)
    # Paths the promenade must stay clear of the fall through: signposts where it meets the plaza's roads.
    for x, z, txt in ((30, -8, "Archery - Bounce Park - Hall"), (-30, 2, "Bandstand - Fishing - Food Court"),
                      (6, 50, "Maze - Petting Farm - Railway")):
        I.label(x, G + 3, z, txt, "yellow")


def railway(I):
    """An elevated loop over the Quarter, built after the trees (it clears a way through them)."""
    _lists(I)
    W = I.W
    x1, z1, x2, z2 = RAIL
    deck = RIDE_Y - 1
    path = [(x, z1) for x in range(x1, x2)] + [(x2, z) for z in range(z1, z2)] + \
           [(x, z2) for x in range(x2, x1, -1)] + [(x1, z) for z in range(z2, z1, -1)]
    corners = {(x1, z1): "south_east", (x2, z1): "south_west", (x2, z2): "north_west", (x1, z2): "north_east"}
    for i, (x, z) in enumerate(path):
        for dx in (-2, -1, 0, 1, 2):
            for dz in (-2, -1, 0, 1, 2):
                for y in range(deck, RIDE_Y + 4):
                    st = W.get(x + dx, y, z + dz) or ""
                    if "leaves" in st or "log" in st:
                        W.set(x + dx, y, z + dz, "air")
    for i, (x, z) in enumerate(path):
        along_x = z in (z1, z2) and (x, z) not in corners
        W.set(x, deck, z, "spruce_planks")
        for d in (-1, 1):
            cx, cz = (x, z + d) if along_x else (x + d, z)
            if (x, z) not in corners:
                W.set(cx, deck, cz, "spruce_slab[type=top]")
        shape = corners.get((x, z)) or ("east_west" if along_x else "north_south")
        if i % 12 == 0 and (x, z) not in corners:
            W.set(x, deck, z, "redstone_block")                 # keeps the booster rail on
            W.set(x, RIDE_Y, z, f"powered_rail[shape={shape},powered=true]")
        else:
            W.set(x, RIDE_Y, z, f"rail[shape={shape}]")
        if i % 8 == 0 and (x, z) in I.TOPS and not any((x + a, z + b) in I.PATH_CELLS for a in (-1, 0, 1) for b in (-1, 0, 1)):
            g = I.ground(x, z)
            if W.get(x, g, z) != "minecraft:water":
                W.box(x, g + 1, z, x, deck - 1, z, "stripped_spruce_log")
        if i % 16 == 4 and (x, z) not in corners:               # hanging lanterns under the deck
            W.set(x, deck - 1, z, "lantern[hanging=true]")
    # The station, on the south run, a stair up from the promenade.
    sx1, sx2, sz = 6, 12, 56
    for x in range(sx1, sx2 + 1):
        for z in (sz - 1, sz):
            W.box(x, Y, z, x, deck - 1, z, "stone_bricks") if x in (sx1, sx2) else None
            W.set(x, deck, z, "spruce_planks")
            for y in range(RIDE_Y, RIDE_Y + 3):
                W.set(x, y, z, "air")
    W.set(sx1, deck, sz + 1, "spruce_planks")
    for i in range(8):                                          # 8 steps, rising west to the platform
        x = 20 - i
        y = G + i
        for z in (sz - 1, sz):
            for yy in range(Y, y):
                W.set(x, yy, z, "stone_bricks")
            W.set(x, y, z, "stone_brick_stairs[facing=west]")
            for yy in range(y + 1, y + 4):
                W.set(x, yy, z, "air")
    for x in range(sx1, sx2 + 1):
        W.set(x, RIDE_Y, sz - 1, "spruce_fence" if x != sx2 else "air")
    W.set(9, RIDE_Y, sz, "light_weighted_pressure_plate")
    for x in range(sx1, 22):                                    # the rails are for carts: no walking out on the deck
        W.set(x, RIDE_Y, sz + 1, "spruce_fence")
    for x in (sx1, sx2):
        W.box(x, RIDE_Y, sz, x, RIDE_Y + 3, sz, "stripped_spruce_log")
    for x in range(sx1, sx2 + 1):
        W.set(x, RIDE_Y + 4, sz, "spruce_slab[type=bottom]")
    W.set(9, RIDE_Y + 3, sz, "lantern[hanging=true]")
    I.label(9, RIDE_Y + 6, sz, "Scenic Railway", "gold")
    I.label(9, RIDE_Y + 5.5, sz, "Step on the plate to ride - sneak to get off", "gray")
    I.layout["ride"].append({"px": 9, "py": RIDE_Y, "pz": sz, "x": 9.5, "y": RIDE_Y, "z": z2 + 0.5, "vx": -0.6, "vz": 0.0})
    zone(I, "Scenic Railway", sx1, sz - 1, sx2 + 8, sz)
    I.CHECKS.append(("railway station", 12, RIDE_Y, sz - 1))
