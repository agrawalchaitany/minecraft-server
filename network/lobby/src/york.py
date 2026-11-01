"""York, the walled city, west of the Sky Spire (docs/main-island-design.md).

Taken from the real city:
    the walls        a circuit of limestone walls with a wall-walk, crenellated outside and railed inside,
                     entered by four "bars" (gatehouses): Micklegate (east, towards the Spire; the monarch's
                     gate), Bootham (north), Monk (west) and Walmgate (south, with its barbican)
    the Minster      a Gothic cathedral: aisled nave, transepts, crossing tower, two west towers, the Great
                     East Window, the Five Sisters (north transept) and a rose (south transept)
    the streets      Micklegate and Stonegate crossing at the market; Petergate, Goodramgate, Coney Street,
                     Fossgate, Blake Street, Skeldergate, Bishophill; and the Shambles, a three-wide lane whose
                     jettied houses almost touch overhead
    the river        the Ouse across the south of the city: Ouse Bridge, King's Staith (quay, crane, boats),
                     a water gate through the walls, and out to the west cliff in a waterfall
    landmarks        the market and its cross, Clifford's Tower on its motte, the Guildhall, the Merchant
                     Adventurers' Hall, the ruins of St Mary's Abbey
"""
from __future__ import annotations

import math

from world import fbm, rnd

C = (-200, 40)
Y = 64
G = Y + 1                                     # the ground inside the walls (the terrain is flat here)
# Wall circuit: 12 vertices at 30 degree steps (0 = east, 90 = south); gates at 0, 90, 180, 270.
RADII = [100, 100, 104, 104, 100, 100, 104, 100, 100, 98, 98, 100]
GATES = {0: "Micklegate Bar", 3: "Walmgate Bar", 6: "Monk Bar", 9: "Bootham Bar"}
WALL_TOP = G + 9                              # wall blocks up to here; the walk is stood on at WALL_TOP + 1
RIVER = (92, 100)                             # the Ouse: z range of the water
STREETS = [  # name, x1, z1, x2, z2 (paved rectangle), sides that get houses
    ("Micklegate", -296, 37, -104, 43, "ns"),
    ("Stonegate", -203, -52, -197, 138, "ew"),
    ("Petergate", -195, -8, -112, -4, "ns"),
    ("Goodramgate", -150, -50, -146, -9, "ew"),
    ("Blake Street", -270, 24, -205, 28, "s"),
    ("The Shambles", -195, 58, -128, 60, "ns"),
    ("Fossgate", -150, 44, -146, 57, "ew"),
    ("Coney Street", -285, 76, -112, 80, "ns"),
    ("Bishophill", -255, 44, -251, 75, "ew"),
    ("Skeldergate", -285, 112, -182, 116, "ns"),
    ("Davygate", -195, -40, -152, -37, "ns"),
    ("Aldwark", -125, -42, -121, 30, "ew"),
    ("Trinity Lane", -290, 64, -207, 66, "ns"),
    ("Toft Green", -292, 44, -288, 86, "e"),
    ("Tanner Row", -262, 126, -192, 128, "ns"),
    ("Nessgate", -191, 103, -188, 138, "w"),
]


def vertices():
    return [(C[0] + r * math.cos(math.radians(30 * i)), C[1] + r * math.sin(math.radians(30 * i)))
            for i, r in enumerate(RADII)]


def wall_radius(x, z):
    """The wall's distance from the centre in the direction of (x, z)."""
    a = math.degrees(math.atan2(z - C[1], x - C[0])) % 360
    i = int(a // 30)
    t = (a - 30 * i) / 30
    return RADII[i] * (1 - t) + RADII[(i + 1) % 12] * t


def inside(x, z, margin=0):
    return math.hypot(x - C[0], z - C[1]) <= wall_radius(x, z) - margin


def build(I):
    W = I.W
    occ = set()                                   # cells already used in the city

    def take(x1, z1, x2, z2, pad=0):
        for x in range(x1 - pad, x2 + pad + 1):
            for z in range(z1 - pad, z2 + pad + 1):
                occ.add((x, z))

    why = {}

    def free(x1, z1, x2, z2, pad=0):
        for x in range(x1 - pad, x2 + pad + 1):
            for z in range(z1 - pad, z2 + pad + 1):
                r = "taken" if (x, z) in occ else "off-island" if (x, z) not in I.TOPS else "walls" if not inside(x, z, 6) else None
                if r:
                    why[r] = why.get(r, 0) + 1
                    return False
        return True
    I.york_why = why

    I.claim_circle(C[0], C[1], 112)
    river(I, take)
    walls(I, take)
    paving = W.mix("cobblestone*3,stone*1,andesite*1,gravel*1,mossy_cobblestone*1")
    main = W.mix("stone_bricks*3,polished_andesite*2,cobblestone*1")
    for name, x1, z1, x2, z2, sides in STREETS:
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if (x, z) in I.TOPS and inside(x, z, 3) and not (RIVER[0] - 6 <= z <= RIVER[1] + 6 and name != "Stonegate"):
                    if RIVER[0] <= z <= RIVER[1]:
                        continue                  # Ouse Bridge carries Stonegate over the river
                    W.set(x, I.ground(x, z), z, main if name in ("Micklegate", "Stonegate") else paving)
                    for y in range(I.ground(x, z) + 1, I.ground(x, z) + 5):
                        W.set(x, y, z, "air")
        take(x1, z1, x2, z2)
        mx, mz = (x1 + x2) // 2, (z1 + z2) // 2
        I.label(mx, G + 4, mz, name, "white")
    market(I, take)
    minster(I, take)
    cliffords_tower(I, take)
    guildhall(I, take)
    adventurers_hall(I, take)
    abbey_ruins(I, take)
    houses(I, free, take)
    folk(I)
    I.label(C[0], G + 30, C[1], "YORK", "gold")
    I.label(C[0], G + 29, C[1], "Eboracum - Jorvik - York", "gray")


# ------------------------------------------------------------------------------------------------ the river
def river(I, take):
    W = I.W
    z1, z2 = RIVER
    xs = sorted(x for (x, z) in I.TOPS if z == (z1 + z2) // 2 and x < -100)
    west_edge = xs[0] if xs else -360
    for x in range(-140, west_edge - 1, -1):
        for z in range(z1 - 3, z2 + 4):
            if (x, z) not in I.TOPS:
                continue
            g = I.ground(x, z)
            for y in range(Y - 2, g + 6):
                W.set(x, y, z, "air")
            if z1 <= z <= z2:
                W.set(x, Y - 3, z, I.W.mix("gravel*2,sand*1,clay*1"))
                W.set(x, Y - 2, z, "water")
                W.set(x, Y - 1, z, "water")
                if rnd(x, z, 51) < 0.03 and z not in (z1, z2):
                    W.set(x, Y, z, "lily_pad")
            else:
                # quay walls (inside the city) or grassy banks (outside), with landing steps out of the water
                bank = W.mix("stone_bricks*3,mossy_stone_bricks*1") if inside(x, z, 2) else W.mix("dirt*2,coarse_dirt*1")
                for y in range(Y - 3, g):
                    W.set(x, y, z, bank)
                W.set(x, g, z, "stone_bricks" if inside(x, z, 2) else "grass_block")
        # landing steps every 18 blocks on both banks: no one is trapped in the river
        if x % 18 == 0:
            for edge, out, face in ((z1, -1, "north"), (z2, 1, "south")):
                W.set(x, Y - 1, edge, f"stone_brick_stairs[facing={face}]")          # top at Y: out of the water
                W.set(x, Y, edge + out, f"stone_brick_stairs[facing={face}]")        # top at Y + 1
                W.set(x, G, edge + 2 * out, f"stone_brick_stairs[facing={face}]")    # top at the bank, G + 1
                for zz, y0 in ((edge, Y), (edge + out, Y + 1), (edge + 2 * out, G + 1)):
                    for y in range(y0, y0 + 3):
                        W.set(x, y, zz, "air")
    take(west_edge, z1 - 3, -140, z2 + 3)
    # The Foss basin where the river rises, at the east end.
    for x in range(-150, -137):
        for z in range(z1 - 4, z2 + 5):
            if math.hypot((x + 143) / 7, (z - (z1 + z2) / 2) / 8) <= 1 and (x, z) in I.TOPS:
                for y in range(Y - 2, G + 4):
                    W.set(x, y, z, "air")
                W.set(x, Y - 3, z, "gravel")
                W.set(x, Y - 2, z, "water")
                W.set(x, Y - 1, z, "water")
    take(-152, z1 - 5, -136, z2 + 5)
    # Ouse Bridge: Stonegate over the river on three arches, parapets both sides.
    for z in range(z1 - 3, z2 + 4):
        for x in range(-204, -195):
            W.set(x, G, z, "polished_andesite" if -203 <= x <= -197 else "stone_bricks")
            if x in (-204, -196):
                W.set(x, G + 1, z, "stone_brick_wall")
            for y in range(Y - 3, G):
                bank = z < z1 or z > z2
                pier = (z - z1) % 4 == 0 and not bank
                if bank or pier:
                    W.set(x, y, z, "stone_bricks")
                else:
                    W.set(x, y, z, "water" if y in (Y - 2, Y - 1) else "gravel" if y == Y - 3 else "air")
    I.label(-200, G + 4, (z1 + z2) // 2, "Ouse Bridge", "white")
    I.label(-230, G + 3, (z1 + z2) // 2, "River Ouse", "aqua")
    # King's Staith: the quay east of the bridge, a crane, barrels, a moored boat.
    for x in range(-192, -150, 9):
        W.box(x, G + 1, z1 - 3, x, G + 6, z1 - 3, "stripped_oak_log")
        W.box(x, G + 6, z1 - 3, x, G + 6, z1 - 1, "stripped_oak_log[axis=z]")
        W.box(x, G + 2, z1 - 1, x, G + 5, z1 - 1, "iron_chain")
        W.set(x + 2, G + 1, z1 - 3, "barrel[facing=up]")
        W.set(x + 3, G + 1, z1 - 3, "barrel[facing=up]")
        W.set(x + 2, G + 2, z1 - 3, "barrel[facing=up]")
    for x in range(-182, -172):                       # a moored keel boat
        half = 1 if abs(x + 177) < 4 else 0
        for z in range(z1 + 1 - half, z1 + 2 + half):
            W.set(x, Y, z, "spruce_planks" if abs(x + 177) == 4 or z in (z1 + 1 - half, z1 + 1 + half) else "spruce_slab[type=bottom]")
    I.label(-170, G + 4, z1 - 3, "King's Staith", "white")
    I.mob("villager", -186, G + 1, z1 - 3, name="Waterman", job="fisherman", still=True,
          say="Coal down from Selby, wool up to the Staith. Mind the steps, they're slippy.")


# ------------------------------------------------------------------------------------------------ the walls
def walls(I, take):
    W = I.W
    stone = W.mix("end_stone_bricks*4,sandstone*1,cut_sandstone*1,stone_bricks*1")
    v = vertices()
    n = len(v)
    for i in range(n):
        (ax, az), (bx, bz) = v[i], v[(i + 1) % n]
        L = math.hypot(bx - ax, bz - az)
        nx, nz = (bz - az) / L, -(bx - ax) / L        # a unit normal; flip it to point out of the city
        mx, mz = (ax + bx) / 2, (az + bz) / 2
        if (mx + nx - C[0]) ** 2 + (mz + nz - C[1]) ** 2 < (mx - C[0]) ** 2 + (mz - C[1]) ** 2:
            nx, nz = -nx, -nz
        for k in range(int(L * 3) + 1):
            t = k / (L * 3)
            px, pz = ax + (bx - ax) * t, az + (bz - az) * t
            for o10 in range(-20, 21, 5):
                o = o10 / 10                           # -2 .. 2 across: inner rail, walk, walk, crenels
                x, z = round(px + nx * o), round(pz + nz * o)
                if (x, z) not in I.TOPS:
                    continue
                g = I.ground(x, z)
                river_gap = RIVER[0] <= z <= RIVER[1] and x < -140      # the water gate (west) only
                for y in range(g - 2, WALL_TOP + 1):
                    if river_gap and y <= Y + 3:
                        W.set(x, y, z, "water" if y in (Y - 2, Y - 1) else "air" if y >= Y else "gravel")
                        continue
                    W.set(x, y, z, stone)
                for y in range(WALL_TOP + 1, WALL_TOP + 4):
                    W.set(x, y, z, "air")
                if o >= 1.5:                                       # crenellations on the outer edge
                    if (x + z) % 2 == 0:
                        W.set(x, WALL_TOP + 1, z, stone)
                        W.set(x, WALL_TOP + 2, z, "end_stone_brick_slab[type=bottom]")
                elif o <= -1.5:
                    W.set(x, WALL_TOP + 1, z, "end_stone_brick_wall")       # the railing on the city side
                I.claim_circle(x, z, 0.8)
                take(x, z, x, z)
        if i in GATES:
            continue                                  # the bar stands there instead
        # a round bastion at each angle, flush with the walk, a parapet round its outer half
        tx, tz = round(ax), round(az)
        ox, oz = (ax - C[0]) / RADII[i], (az - C[1]) / RADII[i]
        for y in range(G - 2, WALL_TOP + 1):
            W.disk(tx, y, tz, 3.4, stone)
        for dx in range(-4, 5):
            for dz in range(-4, 5):
                d = math.hypot(dx, dz)
                if d > 3.4:
                    continue
                for y in range(WALL_TOP + 1, WALL_TOP + 4):
                    W.set(tx + dx, y, tz + dz, "air")
                if d > 2.4 and dx * ox + dz * oz > 1.0 and (dx + dz) % 2 == 0:
                    W.set(tx + dx, WALL_TOP + 1, tz + dz, stone)
    # Water gate where the Ouse goes out under the west wall: an arch with an iron grille.
    for i, name in GATES.items():
        bar(I, i, name, stone, take)


def bar(I, i, name, stone, take):
    """A gatehouse ('bar'): 13 along the wall, 11 through it, 20 high, a 5-wide passage, a portcullis,
    corner turrets, a room over the passage on the wall-walk, and stairs up to the walk inside."""
    W = I.W
    a = math.radians(30 * i)
    gx, gz = round(C[0] + RADII[i] * math.cos(a)), round(C[1] + RADII[i] * math.sin(a))
    ox, oz = round(math.cos(a)), round(math.sin(a))       # outwards
    tx, tz = -oz, ox                                        # along the wall
    P = lambda u, v: (gx + u * tx + v * ox, gz + u * tz + v * oz)
    for u in range(-6, 7):
        for v in range(-5, 6):
            x, z = P(u, v)
            g = I.ground(x, z) if (x, z) in I.TOPS else G
            edge = abs(u) == 6 or abs(v) == 5
            for y in range(g - 2, G + 19):
                passage = abs(u) <= 2 and y <= G + 7
                walk = abs(u) <= 6 and abs(v) <= 1 and WALL_TOP + 1 <= y <= WALL_TOP + 3   # the walk goes through
                room = abs(u) <= 5 and abs(v) <= 4 and WALL_TOP + 1 <= y <= G + 16
                if y <= G and passage:                     # the passage floor, solid all the way down
                    W.set(x, y, z, "stone_bricks")
                elif passage or walk or (room and not edge):
                    W.set(x, y, z, "air")
                else:
                    W.set(x, y, z, stone)
            if edge and (u + v) % 2 == 0:
                W.set(x, G + 19, z, stone)
            take(x, z, x, z)
            I.claim_circle(x, z, 0.8)
    for u in range(-5, 6):                                 # floor of the room, roof walk on top
        for v in range(-4, 5):
            x, z = P(u, v)
            W.set(x, G + 17, z, stone if abs(u) < 5 and abs(v) < 4 else stone)
    for u in (-2, -1, 0, 1, 2):                            # the portcullis, half raised
        x, z = P(u, 3)
        for y in range(G + 5, G + 8):
            W.set(x, y, z, "iron_bars")
    for u in (-6, 6):                                      # corner turrets
        for v in (-5, 5):
            x, z = P(u, v)
            for y in range(G + 17, G + 23):
                W.disk(x, y, z, 1.6, stone, ring=None if y == G + 22 else 1.0)
            W.set(x, G + 23, z, "end_stone_brick_wall")
    x, z = P(0, 5)                                         # the city's arms over the gate, outside
    for y in range(G + 9, G + 14):
        for u in (-1, 0, 1):
            xx, zz = P(u, 6)
            W.set(xx, y, zz, "red_wool" if (y + u) % 2 else "white_wool")
    # The stair up to the wall-walk, inside the bar beside the passage: a door from the city side, nine
    # steps rising outwards, and out through the room's floor onto the walk.
    face = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}[(ox, oz)]
    for u in (4, 5):
        x, z = P(u, -5)
        for y in range(G + 1, G + 4):
            W.set(x, y, z, "air")
        for k in range(9):
            x, z = P(u, -4 + k)
            y = G + 1 + k
            for yy in range(G, y):
                W.set(x, yy, z, stone)
            W.set(x, y, z, f"end_stone_brick_stairs[facing={face}]")
            for yy in range(y + 1, y + 4):
                W.set(x, yy, z, "air")
    x, z = P(4, -5)
    W.set(x, G + 4, z, "lantern")
    x, z = P(0, -7)
    I.label(x, G + 9, z, name, "gold")
    I.CHECKS.append((f"{name} (wall-walk)", *P(0, 0)[:1], WALL_TOP + 1, P(0, 0)[1]))
    I.mob("iron_golem", *P(-4, 7)[:1], G + 1, P(-4, 7)[1], still=True)
    if name == "Walmgate Bar":                             # the only barbican left in England
        for u in (-4, 4):
            for v in range(6, 16):
                x, z = P(u, v)
                for y in range(G - 2, G + 12):
                    W.set(x, y, z, stone)
                if v % 2 == 0:
                    W.set(x, G + 12, z, stone)
        for u in range(-4, 5):
            x, z = P(u, 15)
            for y in range(G + 8, G + 12):
                W.set(x, y, z, stone)
            for v in range(6, 16):
                x, z = P(u, v)
                if abs(u) < 4:
                    W.set(x, G, z, "stone_bricks")
                    for y in range(G + 1, G + 8):
                        W.set(x, y, z, "air")


# ------------------------------------------------------------------------------------------------ the market
def market(I, take):
    W = I.W
    x1, z1, x2, z2 = -194, 4, -156, 32
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            W.set(x, I.ground(x, z), z, W.mix("stone_bricks*3,polished_andesite*2,smooth_stone*1"))
            for y in range(G + 1, G + 6):
                W.set(x, y, z, "air")
    take(x1, z1, x2, z2)
    cx, cz = (x1 + x2) // 2, (z1 + z2) // 2
    for i, r in enumerate((3, 2, 1)):                     # the market cross on its steps
        W.box(cx - r, G + 1 + i, cz - r, cx + r, G + 1 + i, cz + r, "stone_bricks")
    W.box(cx, G + 4, cz, cx, G + 9, cz, "stone_brick_wall")
    W.set(cx - 1, G + 8, cz, "stone_brick_wall")
    W.set(cx + 1, G + 8, cz, "stone_brick_wall")
    W.set(cx, G + 10, cz, "lantern")
    goods = [["pumpkin", "melon", "hay_block"], ["barrel[facing=up]", "chest[facing=south]", "cake"],
             ["carved_pumpkin[facing=north]", "beehive[facing=north]", "composter"],
             ["white_wool", "red_wool", "blue_wool"], ["bookshelf", "lectern[facing=south]", "chest[facing=south]"]]
    colours = [("red_wool", "white_wool"), ("blue_wool", "yellow_wool"), ("green_wool", "white_wool"),
               ("orange_wool", "white_wool"), ("purple_wool", "yellow_wool")]
    k = 0
    for x in range(x1 + 4, x2 - 3, 8):
        for z, face in ((z1 + 3, "south"), (z2 - 3, "north")):
            a, b = colours[k % 5]
            I.market_stall(x, z, face, a, b, goods[k % 5])
            I.mob("villager", x, G + 1, z + (2 if face == "south" else -2), yaw=0 if face == "south" else 180,
                  name="Market Trader", job=["farmer", "butcher", "fletcher", "shepherd", "librarian"][k % 5], still=True)
            k += 1
    for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
        I.lamp(x, z, h=3, post="stone_brick_wall")
    I.label(cx, G + 6, cz, "Market Square", "green")
    I.CHECKS.append(("york market", cx + 4, G + 1, cz))


# ------------------------------------------------------------------------------------------------ the Minster
def minster(I, take):
    """York Minster at about 0.4: nave and aisles x -270..-206 along the east-west axis, transepts at the
    crossing x -246..-234, a central tower and two west towers."""
    W = I.W
    ls = W.mix("end_stone_bricks*5,sandstone*1,cut_sandstone*1,smooth_sandstone*1")
    X1, X2 = -270, -206                                   # west front, east end
    N1, N2 = -16, -4                                      # the nave (between the arcades), z
    A1, A2 = -23, 3                                       # outer aisle walls
    T1, T2 = -34, 14                                      # transept ends
    CX1, CX2 = -246, -234                                 # the crossing
    HA, HN = G + 13, G + 26                               # aisle and nave wall tops
    # Yard round it.
    for x in range(X1 - 6, X2 + 4):
        for z in range(T1 - 4, T2 + 6):
            if (x, z) in I.TOPS and inside(x, z, 5):
                W.set(x, I.ground(x, z), z, "grass_block")
    take(X1 - 6, T1 - 4, X2 + 3, T2 + 5)

    def walls_box(x1, z1, x2, z2, top):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                edge = x in (x1, x2) or z in (z1, z2)
                W.set(x, G, z, "polished_diorite" if (x + z) % 2 else "polished_andesite")
                for y in range(G + 1, top + 1):
                    W.set(x, y, z, ls if edge else "air")
    walls_box(X1, A1, X2, A2, HA)                        # the aisled body
    walls_box(CX1, T1, CX2, T2, HN)                       # transepts
    for x in range(X1, X2 + 1):                           # clerestory walls over the arcades, nave roof
        for z in (N1, N2):
            for y in range(HA + 1, HN + 1):
                W.set(x, y, z, ls)
    for x in range(X1 + 1, X2):
        for z in range(N1 + 1, N2):
            for y in range(HA + 1, HN + 1):
                W.set(x, y, z, "air")
    for z in (A1, A2):                                    # lean-to aisle roofs
        for x in range(X1, X2 + 1):
            for k in range(0, 7):
                zz = z + (k if z == A1 else -k)
                W.set(x, HA + 1 + k // 2, zz, "deepslate_tile_slab[type=" + ("bottom" if k % 2 == 0 else "top") + "]")
    W.gable(X1, N1, X2, N2, HN + 1, "x", "deepslate_tile_stairs", "deepslate_tiles", overhang=1, wall=ls)
    W.gable(CX1, T1, CX2, T2, HN + 1, "z", "deepslate_tile_stairs", "deepslate_tiles", overhang=1, wall=ls)
    # Open the crossing: the transept walls must not cut across the nave and aisles.
    for x in (CX1, CX2):
        for z in range(A1 + 1, A2):
            top = HN - 3 if N1 <= z <= N2 else HA - 2
            for y in range(G + 1, top + 1):
                W.set(x, y, z, "air")
    for x in range(CX1 + 1, CX2):
        for z in (N1, N2):
            for y in range(G + 1, HN - 2):
                W.set(x, y, z, "air")
    # Arcades: piers every 6 between nave and aisles, open between them.
    for x in range(X1 + 1, X2):
        for z in (N1, N2):
            pier = (x - X1) % 6 == 0
            for y in range(G + 1, HA + 1):
                if not pier and y <= HA - 2 - (1 if (x - X1) % 6 in (1, 5) else 0):
                    W.set(x, y, z, "air")
                elif pier:
                    W.set(x, y, z, "polished_diorite")
    # Windows: tall lancets in the aisle walls and clerestory, stained glass.
    glass = ["blue", "red", "yellow", "light_blue", "purple", "green", "orange"]
    for x in range(X1 + 3, X2 - 2, 6):
        for z in (A1, A2):
            for y in range(G + 3, HA - 1):
                W.set(x, y, z, f"{glass[(x + y) % 7]}_stained_glass_pane[east=true,west=true]")
        for z in (N1, N2):
            for y in range(HA + 3, HN - 1):
                W.set(x, y, z, f"{glass[(x + y + 3) % 7]}_stained_glass_pane[east=true,west=true]")
    # The Great East Window: the size of a tennis court in the real thing.
    for z in range(N1 - 2, N2 + 3):
        for y in range(G + 3, HN):
            if abs(z - (N1 + N2) / 2) <= 6 - max(0, y - (HN - 6)) * 1.0:
                W.set(X2, y, z, f"{glass[(z * 3 + y) % 7]}_stained_glass_pane[north=true,south=true]")
    # The Five Sisters, north transept: five tall grisaille lancets.
    for k, x in enumerate(range(CX1 + 2, CX2 - 1, 2)):
        for y in range(G + 3, HN - 3 - abs(k - 2)):
            W.set(x, y, T1, "white_stained_glass_pane[east=true,west=true]" if (x + y) % 3 else "light_gray_stained_glass_pane[east=true,west=true]")
    _rose(W, (CX1 + CX2) // 2, HN - 7, T2, 4)
    # West front: two towers, the great west door.
    for tz1, tz2 in ((A1, A1 + 7), (A2 - 7, A2)):
        for x in range(X1 - 2, X1 + 7):
            for z in range(tz1, tz2 + 1):
                edge = x in (X1 - 2, X1 + 6) or z in (tz1, tz2)
                for y in range(G + 1, G + 46):
                    W.set(x, y, z, ls if edge else "air")
                if edge and (x + z) % 2 == 0:
                    W.set(x, G + 46, z, ls)
        for x, z in ((X1 - 2, tz1), (X1 + 6, tz1), (X1 - 2, tz2), (X1 + 6, tz2)):
            W.box(x, G + 46, z, x, G + 50, z, "end_stone_brick_wall")
            W.set(x, G + 51, z, "lightning_rod")
        for y in range(G + 20, G + 42, 6):
            for z in range(tz1 + 2, tz2 - 1):
                for yy in range(y, y + 4):
                    W.set(X1 - 2, yy, z, "glass_pane[north=true,south=true]")
    zc = (N1 + N2) // 2
    for z in range(zc - 2, zc + 3):                       # great west door, pointed
        for y in range(G + 1, G + 9 - (1 if abs(z - zc) == 2 else 0)):
            W.set(X1, y, z, "air")
        W.set(X1, G + 1, z, f"dark_oak_door[half=lower,facing=west,hinge={'left' if z <= zc else 'right'}]")
        W.set(X1, G + 2, z, f"dark_oak_door[half=upper,facing=west,hinge={'left' if z <= zc else 'right'}]")
    for z in range(zc - 2, zc + 3):
        for y in range(G + 14, G + 24):
            if abs(z - zc) <= 2 - max(0, y - (G + 21)):
                W.set(X1, y, z, f"{glass[(z + y) % 7]}_stained_glass_pane[north=true,south=true]")
    # South transept door.
    xc = (CX1 + CX2) // 2
    for x in (xc - 1, xc, xc + 1):
        W.set(x, G + 1, T2, f"dark_oak_door[half=lower,facing=south,hinge={'left' if x <= xc else 'right'}]")
        W.set(x, G + 2, T2, f"dark_oak_door[half=upper,facing=south,hinge={'left' if x <= xc else 'right'}]")
        W.set(x, G + 3, T2, "air")
    # The central tower, over the crossing.
    for x in range(CX1, CX2 + 1):
        for z in range(N1 - 1, N2 + 2):
            edge = x in (CX1, CX2) or z in (N1 - 1, N2 + 1)
            for y in range(HN + 1, G + 58):
                W.set(x, y, z, ls if edge else "air")
            if edge and (x + z) % 2 == 0:
                W.set(x, G + 58, z, ls)
    for y in range(HN + 6, G + 54, 8):
        for x in range(CX1 + 3, CX2 - 2, 2):
            for yy in range(y, y + 5):
                W.set(x, yy, N1 - 1, "glass_pane[east=true,west=true]")
                W.set(x, yy, N2 + 1, "glass_pane[east=true,west=true]")
    for x, z in ((CX1, N1 - 1), (CX2, N1 - 1), (CX1, N2 + 1), (CX2, N2 + 1)):
        W.box(x, G + 58, z, x, G + 62, z, "end_stone_brick_wall")
        W.set(x, G + 63, z, "lightning_rod")
    # Inside: a lantern crown over the crossing, pews facing east, the quire screen, the high altar.
    for x in range(CX1 + 1, CX2):
        for z in range(N1, N2 + 1):
            W.set(x, HN, z, ls)                           # ceiling of the crossing
    F = I.Furnisher(W)
    F.chandelier(xc, HN - 1, zc, drop=8)
    for x in range(X1 + 4, CX1 - 1):
        for z in range(N1 + 1, N2):
            if z != zc and (x - X1) % 2 == 0:
                W.set(x, G + 1, z, "spruce_stairs[facing=west]")
    for z in range(N1 + 1, N2):
        W.set(CX2 + 1, G + 1, z, "polished_andesite" if z != zc else "air")
        W.set(CX2 + 1, G + 2, z, "polished_andesite" if abs(z - zc) > 1 else "air")
    W.box(X2 - 4, G + 1, zc - 2, X2 - 3, G + 1, zc + 2, "gold_block")
    W.set(X2 - 3, G + 2, zc, "candle[candles=4,lit=true]")
    for x in range(X1 + 6, X2 - 2, 8):
        F.chandelier(x, HN, zc, drop=5)
    I.label(X1 - 4, G + 54, zc, "York Minster", "light_purple")
    I.CHECKS.append(("york minster nave", X1 + 10, G + 1, zc))
    I.mob("villager", X2 - 6, G + 1, zc, yaw=90, name="The Dean", job="cleric", still=True,
          say="Two hundred and fifty years to build. Look up at the East Window: the size of a tennis court.")


def _rose(W, cx, cy, z, r):
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            d = math.hypot(dx, dy)
            if d <= r + 0.3:
                ring = d > r - 1
                spoke = abs(math.sin(4 * math.atan2(dy, dx))) < 0.25
                W.set(cx + dx, cy + dy, z, "gold_block" if ring else "yellow_stained_glass_pane[east=true,west=true]"
                      if spoke else ["red", "blue", "purple"][int(d) % 3] + "_stained_glass_pane[east=true,west=true]")


# ------------------------------------------------------------------------------------------------ landmarks
def cliffords_tower(I, take):
    """Clifford's Tower: a quatrefoil keep on William the Conqueror's motte, by the river."""
    W = I.W
    cx, cz, r, h = -165, 120, 13, 13
    for x in range(cx - r - 2, cx + r + 3):
        for z in range(cz - r - 2, cz + r + 3):
            d = math.hypot(x - cx, z - cz)
            if d <= r and (x, z) in I.TOPS:
                top = G + int(round(h * min(1, (r - d) / (r - 6)))) if d > 6 else G + h
                for y in range(G, top + 1):
                    W.set(x, y, z, "grass_block" if y == top else "dirt")
    take(cx - r, cz - r, cx + r, cz + r)
    top = G + h
    stone = W.mix("end_stone_bricks*3,stone_bricks*1,cut_sandstone*1")
    lobes = [(-3, -3), (3, -3), (-3, 3), (3, 3)]
    for y in range(top + 1, top + 11):
        for dx in range(-8, 9):
            for dz in range(-8, 9):
                d = min(math.hypot(dx - lx, dz - lz) for lx, lz in lobes)
                if 3.6 < d <= 4.8:
                    if y < top + 10 or (dx + dz) % 2 == 0:
                        W.set(cx + dx, y, cz + dz, stone)
                elif d <= 3.6:
                    W.set(cx + dx, y, cz + dz, "air")
    for dx in range(-7, 8):
        for dz in range(-7, 8):
            if min(math.hypot(dx - lx, dz - lz) for lx, lz in lobes) <= 3.6:
                W.set(cx + dx, top, cz + dz, "stone_bricks")
    # The long flight of steps up the motte's north side, to a door in the keep.
    for i in range(h):
        z = cz - r - 1 + i
        y = G + 1 + i
        for x in (cx - 1, cx, cx + 1):
            W.set(x, y, z, "stone_brick_stairs[facing=south]")
            for yy in range(G, y):
                W.set(x, yy, z, "stone_bricks")
            for yy in range(y + 1, y + 4):
                W.set(x, yy, z, "air")
        for x in (cx - 2, cx + 2):
            W.set(x, y + 1, z, "stone_brick_wall")
            for yy in range(G, y + 1):
                W.set(x, yy, z, "stone_bricks")
    for x in (cx - 1, cx, cx + 1):
        for y in range(top + 1, top + 4):
            W.set(x, y, cz - 8, "air")
            W.set(x, y, cz - 7, "air")
    I.label(cx, top + 13, cz, "Clifford's Tower", "gold")
    I.CHECKS.append(("clifford's tower", cx, top + 1, cz))


def guildhall(I, take):
    W = I.W
    x1, z1, x2, z2 = -248, 82, -222, 90
    stone = W.mix("end_stone_bricks*3,cut_sandstone*1")
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            edge = x in (x1, x2) or z in (z1, z2)
            W.set(x, G, z, "polished_andesite")
            for y in range(G + 1, G + 11):
                W.set(x, y, z, stone if edge else "air")
    W.gable(x1, z1, x2, z2, G + 11, "x", "deepslate_tile_stairs", "deepslate_tiles", overhang=1, wall=stone)
    for x in range(x1 + 3, x2 - 2, 4):
        for z in (z1, z2):
            for y in range(G + 4, G + 9):
                W.set(x, y, z, "glass_pane[east=true,west=true]")
    for x in range(x1 + 4, x2 - 3, 6):
        W.box(x, G + 1, (z1 + z2) // 2, x, G + 10, (z1 + z2) // 2, "stripped_oak_log")
    xc = (x1 + x2) // 2
    for x in (xc - 1, xc, xc + 1):
        W.set(x, G + 1, z1, "air")
        W.set(x, G + 2, z1, "air")
        W.set(x, G + 3, z1, "air")
    I.Furnisher(W).long_table(x1 + 3, (z1 + z2) // 2 - 2, x2 - 3, (z1 + z2) // 2 - 2, G + 1, wood="dark_oak")
    take(x1, z1, x2, z2, 1)
    I.label(xc, G + 15, (z1 + z2) // 2, "Guildhall", "gold")
    I.CHECKS.append(("guildhall", xc, G + 1, z1 + 2))
    I.mob("villager", xc + 4, G + 1, z1 + 3, name="Lord Mayor", job="cartographer", still=True,
          say="The Guildhall, five hundred years a council chamber. Welcome to York!")


def adventurers_hall(I, take):
    x1, z1 = -142, 63
    I.house(x1, z1, 17, 11, 2, "north", "tudor", jetty=True, axis="x")
    take(x1 - 1, z1 - 2, x1 + 18, z1 + 12)
    I.label(x1 + 8, G + 14, z1 + 5, "Merchant Adventurers' Hall", "gold")


def abbey_ruins(I, take):
    """The ruined north aisle of St Mary's Abbey: a long wall of broken pointed windows, pier stumps."""
    W = I.W
    x1, x2, z = -285, -262, 52
    stone = W.mix("end_stone_bricks*3,mossy_stone_bricks*1,cracked_stone_bricks*1,cut_sandstone*1")
    for x in range(x1, x2 + 1):
        broken = G + 6 + int(10 * (0.5 + 0.5 * math.sin(x * 0.4)) * rnd(x, 0, 61) ** 0.5)
        for y in range(G + 1, broken + 1):
            window = (x - x1) % 5 in (2, 3) and G + 4 <= y <= G + 11
            W.set(x, y, z, "air" if window else stone)
    for x in range(x1, x2 + 1, 5):                         # pier stumps of the vanished nave
        W.box(x, G + 1, z + 8, x, G + 1 + int(rnd(x, 1, 62) * 5), z + 8, stone)
    for x in range(x1 - 2, x2 + 3):
        for zz in range(z - 2, z + 12):
            if (x, zz) in I.TOPS:
                W.set(x, I.ground(x, zz), zz, "grass_block")
    take(x1 - 2, z - 2, x2 + 2, z + 11)
    I.label((x1 + x2) // 2, G + 18, z, "St Mary's Abbey (ruins)", "gray")


# ------------------------------------------------------------------------------------------------ houses
STYLES = ["tudor", "tudor", "ochre", "georgian", "limestone", "brick", "oak", "tudor"]


def houses(I, free, take):
    n = 0
    for name, x1, z1, x2, z2, sides in STREETS:
        along_x = (x2 - x1) >= (z2 - z1)
        shambles = name == "The Shambles"
        for side in sides:
            # the strip of lots on this side of the street, fronting it
            p = (x1 if along_x else z1) + 1
            end = x2 if along_x else z2
            k = 0
            while p < end - 5:
                r = rnd(p, k, hash(name) % 997)
                w = 7 + int(r * 4) if not shambles else 7 + int(r * 2)
                d = 9 + int(rnd(k, p, 7) * 4)
                # as deep as the gap behind the street allows (7 at least), so close-set streets still fill
                for dd in range(d, 6, -1):
                    if along_x:
                        tz1, tz2 = (z1 - 1 - dd, z1 - 2) if side == "n" else (z2 + 2, z2 + 1 + dd)
                        ok = free(p, tz1, p + w - 1, tz2)
                    else:
                        tx1, tx2 = (x1 - 1 - dd, x1 - 2) if side == "w" else (x2 + 2, x2 + 1 + dd)
                        ok = free(tx1, p, tx2, p + w - 1)
                    if ok:
                        d = dd
                        break
                storeys = 3 if shambles or r > 0.55 else 2
                if along_x:
                    lx1, lx2 = p, p + w - 1
                    if side == "n":
                        lz2 = z1 - 2 if not shambles else z1 - 2
                        lz1, door = lz2 - d + 1, "south"
                    else:
                        lz1 = z2 + 2
                        lz2, door = lz1 + d - 1, "north"
                else:
                    lz1, lz2 = p, p + w - 1
                    if side == "w":
                        lx2 = x1 - 2
                        lx1, door = lx2 - d + 1, "east"
                    else:
                        lx1 = x2 + 2
                        lx2, door = lx1 + d - 1, "west"
                gap_ok = (free(lx1 - 1, lz1, lx1 - 1, lz1) and free(lx2 + 1, lz1, lx2 + 1, lz1)) if along_x else \
                    (free(lx1, lz1 - 1, lx1, lz1 - 1) and free(lx1, lz2 + 1, lx1, lz2 + 1))
                if free(lx1, lz1, lx2, lz2) and gap_ok:            # an alley (snickelway) either side
                    style = STYLES[int(rnd(p, k, 3) * len(STYLES))] if not shambles else ["tudor", "ochre", "tudor"][k % 3]
                    jetty = style in ("tudor", "ochre") and storeys > 1
                    # gable to the street (ridge running back from it), as most York houses have
                    axis = "z" if door in ("north", "south") else "x"
                    sign = None
                    tavern = False
                    if name == "Stonegate" and k == 2:
                        tavern = True
                        sign = "dark_oak_hanging_sign[rotation=4,attached=true]"
                    I.house(lx1, lz1, lx2 - lx1 + 1, lz2 - lz1 + 1, storeys, door, style, sign=sign,
                            tavern=tavern, jetty=jetty, axis=axis, gy=G)
                    take(lx1, lz1, lx2, lz2)
                    if tavern:
                        I.label((lx1 + lx2) // 2, G + 14, (lz1 + lz2) // 2, "Ye Olde Starre Inne", "gold")
                    if shambles and k % 2 == 0:               # butchers' shop boards out front
                        bx, bz = ((lx1 + lx2) // 2 + 2, lz2 + 1) if door == "south" else ((lx1 + lx2) // 2 + 2, lz1 - 1)
                        I.W.set(bx, G + 1, bz, "smooth_stone_slab[type=top]")
                        I.mob("villager", bx + 1, G + 1, bz, name="Butcher", job="butcher", still=True,
                              say="Best mutton in York! The Shambles has been butchers' row since the Domesday Book.")
                    n += 1
                    p += w + 1                                 # a snickelway (alley) between houses
                else:
                    p += 1
                k += 1
    print(f"  york: {n} houses; lots refused: {getattr(I, 'york_why', {})}")


def folk(I):
    for x, z, name, job, say in (
            (-196, 36, "Town Crier", "cartographer", "Oyez! The Minster to the north-west, the Shambles south of the market, the Ouse beyond."),
            (-160, 46, "Shambles Guide", "librarian", "Down there's the Shambles: so narrow the top floors nearly kiss."),
            (-106, 46, "Gatekeeper", "weaponsmith", "Micklegate Bar: kings enter York by this gate. Traitors' heads went on top.")):
        I.mob("villager", x, G + 1, z, name=name, job=job, still=True, say=say)
    for x, z in ((-180, 20), (-230, 60), (-170, 70), (-215, 30), (-140, -20)):
        I.mob("cat", x, G + 1, z)
