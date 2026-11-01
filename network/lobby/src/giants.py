"""The south of the main island: giants and ancient England (docs/main-island-design.md).

    the Giants' Avenue   from the spawn south to the Giants' Green
    Steve and Alex       the two players as colossi, 64 high: the real 32-pixel player model at 2 blocks a
                         pixel, every face coloured from its skin; Steve leans on a diamond sword
    the Winter Market    a giant snow golem (60 high, carved pumpkin head, stick arms) over a Christmas market
                         after Nuremberg and Strasbourg: huts, an ice rink, a great decorated tree
    Stonehenge           full size: the sarsen circle (33 m, lintels), the trilithon horseshoe, bluestones,
                         the Altar Stone, the Heel Stone, the henge bank and ditch; part ruined, as it is now
    the White Horse      the Uffington White Horse, 3,000 years old, cut in chalk on the north face of a down
"""
from __future__ import annotations

import math

from world import rnd

Y = 64


# ------------------------------------------------------------------------------------------------ the colossi
def figure(W, cx, gy, cz, s, colour, slim=False):
    """A player model facing north, feet on gy, centred on (cx, cz), s blocks per pixel. Parts are hollow
    shells. colour(part, face, u, v) -> block, with u, v the pixel on that face (u across, v down from top)."""
    aw = 3 if slim else 4
    parts = {   # name: (x0, x1, y0, y1, z0, z1) in pixels; +x is the figure's right (east), +z its back (south)
        "leg_r": (0, 4, 0, 12, -2, 2), "leg_l": (-4, 0, 0, 12, -2, 2),
        "body": (-4, 4, 12, 24, -2, 2),
        "arm_r": (4, 4 + aw, 12, 24, -2, 2), "arm_l": (-4 - aw, -4, 12, 24, -2, 2),
        "head": (-4, 4, 24, 32, -4, 4),
    }
    for name, (x0, x1, y0, y1, z0, z1) in parts.items():
        bx0, bx1 = cx + x0 * s, cx + x1 * s - 1
        bz0, bz1 = cz + z0 * s, cz + z1 * s - 1
        by0, by1 = gy + 1 + y0 * s, gy + y1 * s
        for x in range(bx0, bx1 + 1):
            for z in range(bz0, bz1 + 1):
                for y in range(by0, by1 + 1):
                    faces = []
                    if z == bz0:
                        faces.append("front")
                    if z == bz1:
                        faces.append("back")
                    if x == bx1:
                        faces.append("right")
                    if x == bx0:
                        faces.append("left")
                    if y == by1:
                        faces.append("top")
                    if y == by0:
                        faces.append("bottom")
                    if not faces:
                        continue                       # hollow inside
                    f = faces[0]
                    px, pz, pyd = (x - bx0) // s, (z - bz0) // s, (by1 - y) // s
                    w, d = (x1 - x0), (z1 - z0)
                    u, v = {"front": (w - 1 - px, pyd), "back": (px, pyd), "right": (d - 1 - pz, pyd),
                            "left": (pz, pyd), "top": (px, pz), "bottom": (px, pz)}[f]
                    W.set(x, y, z, colour(name, f, u, v))


STEVE_FACE = ["HHHHHHHH", "HHHHHHHH", "HSSSSSSH", "SSSSSSSS", "SWBSSBWS", "SSSNNSSS", "SSMMMMSS", "SSSSSSSS"]
ALEX_FACE = ["HHHHHHHH", "HHHHHSSH", "HHSSSSSH", "HSSSSSSS", "HWGSSGWS", "SSSSSSSS", "SSSPPSSS", "SSSSSSSS"]


def steve(part, face, u, v):
    H, S, Sd = "brown_terracotta", "terracotta", "brown_terracotta"
    if part == "head":
        if face == "front":
            return {"H": "dark_oak_planks", "S": "terracotta", "W": "white_concrete", "B": "blue_concrete",
                    "N": "brown_terracotta", "M": "brown_terracotta"}[STEVE_FACE[v][u]]
        if face in ("back", "top"):
            return "dark_oak_planks"
        if face in ("left", "right"):
            return "dark_oak_planks" if v < 2 or (v < 4 and u >= 5) else "terracotta"
        return "terracotta"
    if part == "body":
        if face == "front" and v == 0 and u in (3, 4):
            return "terracotta"                                       # the neck of the shirt
        return "cyan_terracotta" if rnd(u, v, 81) < 0.12 else "cyan_concrete"
    if part.startswith("arm"):
        return "cyan_concrete" if v < 4 else "terracotta"
    if part.startswith("leg"):
        return "gray_concrete" if v >= 10 else "blue_terracotta" if rnd(u, v, 82) < 0.12 else "blue_concrete"
    return "stone"


def alex(part, face, u, v):
    hair, skin = "orange_concrete", "white_terracotta"
    if part == "head":
        if face == "front":
            return {"H": hair, "S": skin, "W": "white_concrete", "G": "lime_concrete", "P": "pink_terracotta"}[ALEX_FACE[v][u]]
        if face in ("back", "top"):
            return hair if (u + v) % 4 else "orange_terracotta"
        if face in ("left", "right"):
            return hair if v < 3 or u >= 4 else skin
        return skin
    if part == "body":
        if face == "back" and v < 6:
            return hair if v < 5 else "orange_terracotta"             # her hair falls down her back
        return "green_concrete" if rnd(u, v, 83) < 0.12 else "lime_terracotta"
    if part.startswith("arm"):
        return "lime_terracotta" if v < 4 else skin
    if part.startswith("leg"):
        return "gray_concrete" if v >= 10 else "brown_terracotta" if rnd(u, v, 84) < 0.12 else "brown_concrete"
    return "stone"


def colossi(I):
    W = I.W
    gy = Y
    for cx, cz, fn, slim, name in ((-28, 220, steve, False, "Steve"), (28, 220, alex, True, "Alex")):
        # plinth, three steps
        for i, r in enumerate((19, 18, 17)):
            for x in range(cx - r, cx + r + 1):
                for z in range(cz - 11 + i, cz + 11 - i + 1):
                    W.set(x, gy + i, z, "polished_andesite" if i else "stone_bricks")
                    for y in range(gy + i + 1, gy + 4):
                        if W.get(x, y, z) is not None and i == 2:
                            W.set(x, y, z, "air")
        top = gy + 2
        figure(W, cx, top, cz, 2, fn, slim)
        I.claim_circle(cx, cz, 24)
        I.label(cx, top + 70, cz, name, "aqua" if name == "Steve" else "gold")
        I.label(cx, top + 2, cz - 12, f"{name}, 64 blocks high", "gray")
        I.CHECKS.append((f"{name}'s plinth", cx - 16, top + 1, cz - 10))
    # Steve leans on a diamond sword: blade into the ground at his right hand, crossguard, grip in the fist.
    sx, sz = -28 + 10, 220                         # under his right fist; the grip goes up inside the hand
    for y in range(gy + 3, gy + 3 + 22):
        for dx in (0, 1):
            W.set(sx + dx, y, sz, "diamond_block" if y > gy + 4 else "light_blue_concrete")
    for x in range(sx - 3, sx + 5):
        W.set(x, gy + 25, sz, "gold_block")
    for y in range(gy + 26, gy + 29):
        W.set(sx, y, sz, "dark_oak_log")
        W.set(sx + 1, y, sz, "dark_oak_log")
    I.label(0, Y + 6, 200, "The Giants' Green", "gold")


# ------------------------------------------------------------------------------------------------ winter market
def snow_golem(W, cx, gy, cz, s=2):
    """Minecraft's snow golem: lower 12 cube, upper 10 cube, a carved pumpkin head 8 cube, stick arms."""
    face = ["OOOOOOOO", "OOOOOOOO", "OBBOOBBO", "OBBOOBBO", "OOOOOOOO", "OBBBBBBO", "OOBOOBOO", "OOOOOOOO"]
    y = gy + 1
    for size, kind in ((12, "low"), (10, "up"), (8, "head")):
        n = size * s
        x0, z0 = cx - n // 2, cz - n // 2
        for dx in range(n):
            for dz in range(n):
                for dy in range(n):
                    if 0 < dx < n - 1 and 0 < dz < n - 1 and 0 < dy < n - 1:
                        continue
                    x, yy, z = x0 + dx, y + dy, z0 + dz
                    if kind != "head":
                        W.set(x, yy, z, "snow_block" if rnd(x, yy, z) > 0.07 else "white_concrete")
                        continue
                    u, v = (n - 1 - dx) // s, (n - 1 - dy) // s
                    if dz == 0:                                  # the carved face, lit from within
                        W.set(x, yy, z, "black_concrete" if face[v][u] == "B" and v < 4 else
                              "ochre_froglight" if face[v][u] == "B" else
                              "orange_concrete" if (u % 3) else "orange_terracotta")
                    elif dy == n - 1 and abs(dx - n // 2) < s and abs(dz - n // 2) < s:
                        W.set(x, yy, z, "green_concrete")
                    else:
                        W.set(x, yy, z, "orange_concrete" if (dx // s) % 3 else "orange_terracotta")
        y += n
    # stick arms out of the upper body, rising outwards
    ay = gy + 1 + 12 * s + 5 * s
    for side in (-1, 1):
        for k in range(22):
            x = cx + side * (5 * s + k)
            yy = ay + k // 2
            W.set(x, yy, cz, "dark_oak_log[axis=x]")
            if k in (16, 19):
                W.set(x, yy + 1, cz, "dark_oak_fence")
                W.set(x, yy + 2, cz, "dark_oak_fence")


def winter_market(I):
    W = I.W
    cx, cz = -40, 140
    for x in range(cx - 40, cx + 41):
        for z in range(cz - 40, cz + 41):
            if math.hypot(x - cx, z - cz) <= 38 and (x, z) in I.TOPS:
                g = I.ground(x, z)
                W.set(x, g, z, "snow_block")
                if W.get(x, g + 1, z) is None:
                    W.set(x, g + 1, z, "snow[layers=1]")
    I.claim_circle(cx, cz, 40)
    snow_golem(W, cx, Y, cz + 22, s=2)
    I.label(cx, Y + 66, cz + 22, "The Snow Golem", "white")
    # the ice rink
    for x in range(cx - 30, cx - 9):
        for z in range(cz - 14, cz + 1):
            if ((x - (cx - 20)) / 10.5) ** 2 + ((z - (cz - 7)) / 7.5) ** 2 <= 1:
                W.set(x, Y, z, "packed_ice")
                W.set(x, Y + 1, z, "air")
            elif ((x - (cx - 20)) / 11.5) ** 2 + ((z - (cz - 7)) / 8.5) ** 2 <= 1 and (x + z) % 9:
                W.set(x, Y + 1, z, "spruce_fence")
    I.label(cx - 20, Y + 4, cz - 7, "Ice Rink", "aqua")
    # the great tree, decorated
    tx, tz = cx + 18, cz - 8
    for y in range(Y + 1, Y + 30):
        W.set(tx, y, tz, "spruce_log")
    for i in range(26):
        r = 7.5 * (1 - i / 26) + 0.6
        if i % 2 == 0:
            W.disk(tx, Y + 4 + i, tz, r, "spruce_leaves[persistent=true]")
            W.set(tx, Y + 4 + i, tz, "spruce_log")
            for k in range(8):
                a = k * math.pi / 4 + i
                x, z = tx + round(r * math.cos(a)), tz + round(r * math.sin(a))
                W.set(x, Y + 4 + i, z, ["red_concrete", "gold_block", "shroomlight", "light_blue_concrete"][(k + i) % 4])
    W.set(tx, Y + 31, tz, "gold_block")
    W.set(tx, Y + 32, tz, "end_rod[facing=up]")
    # market huts round the square, pitched roofs in red and white
    goods = [["cake", "pumpkin_pie" if False else "cake", "honey_block"], ["candle[candles=4,lit=true]", "lantern", "bell[attachment=floor,facing=north]"],
             ["red_wool", "white_wool", "green_wool"], ["barrel[facing=up]", "brewing_stand", "cauldron"]]
    k = 0
    for ang in range(0, 360, 30):
        if 60 <= ang <= 120:
            continue                                         # the golem stands there
        a = math.radians(ang)
        hx, hz = cx + round(30 * math.cos(a)), cz + round(30 * math.sin(a))
        for x in range(hx - 2, hx + 3):
            for z in range(hz - 2, hz + 3):
                edge = x in (hx - 2, hx + 2) or z in (hz - 2, hz + 2)
                for y in range(Y + 1, Y + 4):
                    W.set(x, y, z, "spruce_planks" if edge else "air")
        face = "north" if math.sin(a) > 0.5 else "south" if math.sin(a) < -0.5 else "west" if math.cos(a) > 0 else "east"
        ox, oz = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}[face]
        for t in (-1, 0, 1):
            x, z = (hx + t, hz + 2 * oz) if oz else (hx + 2 * ox, hz + t)
            W.set(x, Y + 2, z, "air")
            W.set(x, Y + 1, z, "spruce_slab[type=top]")
            W.set(x, Y + 2, z, goods[k % 4][t + 1])
        W.gable(hx - 2, hz - 2, hx + 2, hz + 2, Y + 4, "x" if oz else "z", "red_nether_brick_stairs" if k % 2 else "quartz_stairs",
                "red_nether_bricks" if k % 2 else "quartz_block", overhang=1)
        I.mob("villager", hx + 3 * ox, Y + 1, hz + 3 * oz, name="Stallholder", job=["farmer", "cleric", "shepherd", "butcher"][k % 4], still=True)
        k += 1
    I.mob("villager", cx + 4, Y + 1, cz - 2, name="Father Christmas", job="cleric", still=True,
          say="Ho ho ho! Mulled cider by the tree, skates by the rink, and mind the giant snowman.")
    I.mob("fox", cx - 6, Y + 1, cz + 6, n=2, spread=3)
    I.label(cx, Y + 8, cz - 20, "Winter Market", "aqua")
    I.CHECKS.append(("winter market", cx, Y + 1, cz - 14))


# ------------------------------------------------------------------------------------------------ Stonehenge
def stonehenge(I):
    W = I.W
    cx, cz = -95, 300
    sarsen = W.mix("andesite*3,stone*2,tuff*1,cobblestone*1")
    blue = W.mix("deepslate*2,tuff*1,polished_basalt*1")
    g = lambda x, z: I.ground(x, z) if (x, z) in I.TOPS else Y
    # henge: a ring ditch with a bank inside it, the avenue's banks to the north-east
    for x in range(cx - 58, cx + 59):
        for z in range(cz - 58, cz + 59):
            d = math.hypot(x - cx, z - cz)
            if (x, z) not in I.TOPS:
                continue
            a = math.degrees(math.atan2(z - cz, x - cx)) % 360
            entrance = 300 <= a <= 320
            if 52 <= d < 55 and not entrance:
                I.W.set(x, g(x, z), z, "coarse_dirt")
                I.W.set(x, g(x, z) + 1, z, "air")
            elif 49 <= d < 52 and not entrance:
                W.set(x, g(x, z) + 1, z, "grass_block")
    I.claim_circle(cx, cz, 56)
    # the sarsen circle: 30 uprights 2 wide, 4 high, lintels round the top (half of it fallen or gone)
    standing = set()
    for i in range(30):
        a = math.radians(i * 12)
        if i in (3, 4, 9, 13, 14, 15, 16, 19, 20, 22, 24, 25, 26):
            if i in (9, 20):                                   # a fallen one, lying outwards
                for k in range(4):
                    x, z = cx + round((17 + k) * math.cos(a)), cz + round((17 + k) * math.sin(a))
                    W.set(x, g(x, z) + 1, z, sarsen)
            continue
        standing.add(i)
        for w in (-0.6, 0.6):
            x = cx + round(16 * math.cos(a) - w * math.sin(a))
            z = cz + round(16 * math.sin(a) + w * math.cos(a))
            for y in range(g(x, z) + 1, Y + 6):
                W.set(x, y, z, sarsen)
    for i in range(30):
        if i in standing and (i + 1) % 30 in standing and i not in (0, 7, 17):
            for k in range(7):
                a = math.radians(i * 12 + k * 2)
                x, z = cx + round(16 * math.cos(a)), cz + round(16 * math.sin(a))
                W.set(x, Y + 6, z, sarsen)
    # the trilithon horseshoe, opening to the north-east (towards the midsummer sunrise)
    for k, (ang, h) in enumerate(((150, 7), (195, 8), (240, 9), (285, 8), (330, 7))):
        if k == 2:
            h = 9                                             # the Great Trilithon
        a = math.radians(ang + 180)
        for w in (-2, 2):
            x = cx + round(9 * math.cos(a) - w * math.sin(a))
            z = cz + round(9 * math.sin(a) + w * math.cos(a))
            for y in range(g(x, z) + 1, Y + h + 1):
                W.set(x, y, z, sarsen)
                W.set(x + (1 if abs(math.sin(a)) > 0.7 else 0), y, z + (1 if abs(math.cos(a)) > 0.7 else 0), sarsen)
        if k != 4:                                            # one lintel has fallen
            for w in range(-2, 3):
                x = cx + round(9 * math.cos(a) - w * math.sin(a))
                z = cz + round(9 * math.sin(a) + w * math.cos(a))
                W.set(x, Y + h + 1, z, sarsen)
    # bluestones: a circle at 12 and a horseshoe at 6
    for i in range(24):
        if i % 5 == 3:
            continue
        a = math.radians(i * 15 + 7)
        x, z = cx + round(12.5 * math.cos(a)), cz + round(12.5 * math.sin(a))
        W.box(x, g(x, z) + 1, z, x, Y + 2 + (i % 2), z, blue)
    for i in range(9):
        a = math.radians(140 + i * 25)
        x, z = cx + round(6 * math.cos(a)), cz + round(6 * math.sin(a))
        W.box(x, g(x, z) + 1, z, x, Y + 3, z, blue)
    W.box(cx - 2, g(cx, cz) + 1, cz, cx + 2, g(cx, cz) + 1, cz, "polished_granite")     # the Altar Stone, fallen
    a = math.radians(310)                                       # the Heel Stone, out on the avenue
    hx, hz = cx + round(42 * math.cos(a)), cz + round(42 * math.sin(a))
    for y in range(g(hx, hz) + 1, Y + 6):
        W.disk(hx, y, hz, 1.3 - 0.1 * (y - Y), sarsen)
    I.label(cx, Y + 12, cz, "Stonehenge", "gold")
    I.label(cx, Y + 11, cz, "full size: raised about 2500 BC", "gray")
    I.CHECKS.append(("stonehenge", cx + 3, g(cx + 3, cz + 3) + 1, cz + 3))
    I.mob("sheep", cx - 30, Y + 1, cz + 20, n=8, spread=10, baby=True)


# ------------------------------------------------------------------------------------------------ White Horse
HORSE = [  # strokes in a 1 x 0.45 frame, (0, 0) bottom left; the horse runs to the left
    [(0.92, 0.33), (0.75, 0.37), (0.55, 0.385), (0.40, 0.38), (0.30, 0.37)],      # back
    [(0.84, 0.25), (0.65, 0.235), (0.48, 0.235), (0.36, 0.26), (0.30, 0.31)],      # belly
    [(0.92, 0.33), (0.97, 0.27), (1.0, 0.20)],                                      # tail
    [(0.30, 0.37), (0.24, 0.40), (0.17, 0.425), (0.07, 0.42), (0.01, 0.40)],      # neck, head, muzzle
    [(0.17, 0.39), (0.06, 0.375), (0.02, 0.38)],                                    # jaw
    [(0.36, 0.25), (0.31, 0.15), (0.30, 0.06), (0.24, 0.08)],                       # near foreleg
    [(0.44, 0.23), (0.43, 0.13), (0.40, 0.03)],                                     # far foreleg
    [(0.78, 0.24), (0.83, 0.14), (0.87, 0.05), (0.82, 0.04)],                       # near hind leg
    [(0.68, 0.23), (0.66, 0.12), (0.63, 0.02)],                                     # far hind leg
]


def white_horse(I):
    W = I.W
    x0, z0, wid = 10, 266, 100                     # on the north face of the down at (60, 330)
    I.claim_box(x0 - 10, z0 - 10, x0 + wid + 10, z0 + 60)   # open chalk downland: no trees hide the horse
    cells = set()
    for stroke in HORSE:
        for (au, av), (bu, bv) in zip(stroke, stroke[1:]):
            n = int(max(abs(bu - au), abs(bv - av)) * wid * 2) + 1
            for i in range(n + 1):
                u = au + (bu - au) * i / n
                v = av + (bv - av) * i / n
                # seen from the plaza (looking south, up the slope) it runs to the left (east), head uphill
                x, z = x0 + (1 - u) * wid, z0 + v * wid
                for dx in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        cells.add((round(x + dx), round(z + dz)))
    # the eye: a ring of chalk round a dot of turf
    ex, ez = x0 + (1 - 0.11) * wid, z0 + 0.405 * wid
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if 1.2 < math.hypot(dx, dz) <= 2.2:
                cells.add((round(ex + dx), round(ez + dz)))
    for (x, z) in cells:
        if (x, z) in I.TOPS:
            g = I.ground(x, z)
            W.set(x, g, z, "calcite" if rnd(x, z, 71) > 0.2 else "white_concrete")
            W.set(x, g - 1, z, "calcite")
            if W.get(x, g + 1, z) is not None:
                W.set(x, g + 1, z, "air")
            I.claim_circle(x, z, 0.8)
    I.label(x0 + wid // 2, Y + 40, z0 + 30, "The Uffington White Horse", "white")
    I.label(x0 + wid // 2, Y + 39, z0 + 30, "chalk, about 1000 BC", "gray")


def build(I):
    colossi(I)
    winter_market(I)
    stonehenge(I)
    white_horse(I)
