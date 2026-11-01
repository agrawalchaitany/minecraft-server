"""The Citadel: a full-scale palace-fortress on its own island north of the Sky Spire (docs/citadel-design.md).

    Viaduct -> Bridge Gate (barbican) -> LOWER CASTLE (outer ward, G0) -> Great Stair -> Middle Gate ->
    MIDDLE CASTLE (courtyard, Great Hall, Royal Chapel, Refectory; G1 = G0 + 10) -> twin flights ->
    High Gate -> HIGH CASTLE (the Great Keep and gardens; G2 = G1 + 10)

Coordinates are world coordinates; north is -z. build() returns nothing; rooms are in citadel_rooms.py.
"""
from __future__ import annotations

import math

from citadel_lib import Lib, face_of
from furniture import Furnisher
from world import fbm, rnd

Y = 64
G0, G1, G2 = Y + 2, Y + 12, Y + 22              # ground blocks of the three wards (feet one higher)
ICX, ICZ, IA, IB = 0, -224, 185, 124            # the island: an ellipse, narrowed to 120 at its south end
OUTER = [(-52, -140), (52, -140), (130, -178), (150, -240), (118, -300), (58, -326), (-58, -326), (-118, -300),
         (-150, -240), (-130, -178)]
MID = (-64, -248, 64, -172)                      # middle castle walls (outer faces): x1, z1, x2, z2
HIGH = (-56, -326, 56, -249)                     # high castle plateau
CHECKS = []
MOBS = []                                        # townsfolk and animals: written to layout.json


def isle_a(z):
    """Half-width of the island at z: 185 over the wards, narrowing to 120 by the Bridge Gate (south), clear of
    the skywars islets."""
    return 120 + (IA - 120) * min(1.0, max(0.0, (-150 - z) / 50))


def isle_e(x, z):
    return math.hypot((x - ICX) / isle_a(z), (z - ICZ) / IB) + 0.05 * fbm(x, z, 10, 301)


def in_rect(x, z, r):
    return r[0] <= x <= r[2] and r[1] <= z <= r[3]


def terrain(W):
    """The island: a flat outer ward at G0 with two rock plateaus (middle G1, high G2), a deep teardrop
    underside of banded rock with hanging spires."""
    from world import shell_land
    rock1, rock2, rock3 = W.mix("stone*5,andesite*2,tuff*1"), W.mix("stone*3,tuff*3,deepslate*1"), W.mix("deepslate*3,tuff*2,cobbled_deepslate*1")
    dirt = W.mix("dirt*6,coarse_dirt*1,rooted_dirt*1")
    grass = W.mix("grass_block*12,moss_block*1")
    cols, spires = {}, []
    for x in range(ICX - IA - 6, ICX + IA + 7):
        for z in range(ICZ - IB - 6, ICZ + IB + 7):
            e = isle_e(x, z)
            if e > 1:
                continue
            top = G2 if in_rect(x, z, HIGH) else G1 if in_rect(x, z, MID) else G0
            depth = int(18 + 46 * (1 - e * e) ** 0.6 + 5 * fbm(x, z, 12, 302))
            cols[(x, z)] = (top, max(G0 - depth, W.y0))
            if e < 0.85 and rnd(x, z, 303) < 0.004:
                spires.append((x, z, G0 - depth))

    def block_at(x, y, z, top, bot):
        k = top - y
        if y == top:
            return grass if top == G0 else "stone"
        if k <= 3 and top == G0:
            return dirt
        kk = G0 - y
        return rock1 if kk < 12 else rock2 if kk < 28 else rock3

    # Solid down to y 48 everywhere: the undercroft, cistern, crypt, dungeon, passages and the Crossing are
    # carved out of that rock and need it for their walls.
    n = shell_land(W, cols, block_at, solid_to=lambda x, z: 48)
    print(f"  citadel rock: {n} blocks")
    for x, z, bottom in spires:
        ln = 8 + int(rnd(x, z, 304) * 16)
        for i in range(ln):
            W.disk(x, bottom - i, z, 3 * (1 - i / ln), "stone*3,tuff*2,dripstone_block*2")


def viaduct(W, L, head_xz, ground_y):
    """A stone viaduct of semicircular arches from the main island to the Bridge Gate, statues on the piers."""
    hx, hz = head_xz
    z_end = -122
    sA, sB = ground_y + 1, G0 + 1
    span = 13
    zs = list(range(hz, z_end - 1, -1))
    n = len(zs) - 1
    deck = {}
    for i, z in enumerate(zs):
        t = i / n
        s = round((sA + (sB - sA) * t) * 2) / 2
        deck[z] = s
        k = math.floor(s)
        top = f"stone_brick_slab[type=top]" if s == k else "stone_brick_slab[type=bottom]"
        ty = k - 1 if s == k else k
        for x in range(-5, 6):
            W.set(x, ty, z, top if abs(x) < 5 else "polished_andesite" if s == k else top)
            for y in range(ty + 1, ty + 5):
                if not W.solid(x, y, z) or y > ty:
                    W.set(x, y, z, "air")
        for x in (-6, 6):
            W.set(x, math.ceil(s) - 1, z, "stone_bricks")
            W.set(x, math.ceil(s), z, "stone_brick_wall")
            if i % 6 == 3:
                W.set(x, math.ceil(s) + 1, z, "lantern")
        # piers and arches below the deck
        u = (i % span) - span // 2                  # distance from the span centre
        pier = abs(u) >= span // 2 - 1
        R = span // 2 - 1
        if pier:
            depth = 46
            for y in range(ty - depth, ty):
                w = 7 - max(0, (ty - y) // 9)
                for x in range(-w, w + 1):
                    W.set(x, y, z, L.stone if y > ty - 30 else "stone_bricks")
        else:
            intr = ty - 2 - R + int(round(math.sqrt(max(0, R * R - u * u))))
            for y in range(intr, ty):
                for x in range(-6, 7):
                    W.set(x, y, z, L.stone)
            for x in range(-6, 7):
                W.set(x, intr - 1, z, "stone_brick_stairs[facing=" + ("north" if u > 0 else "south") + ",half=top]") if abs(u) > 1 else None
    # Statues on every other pier, facing the road.
    piers = [z for i, z in enumerate(zs) if (i % span) == 0 and 4 < i < n - 4]
    for j, z in enumerate(piers):
        y = math.ceil(deck[z]) - 1
        for x in range(-9, 10):
            for zz in (z - 1, z, z + 1):
                W.set(x, y, zz, "polished_andesite") if abs(x) > 6 else None
        if j % 2 == 0:
            L.statue(-8, y + 1, z, facing="east")
            L.statue(8, y + 1, z, facing="west")
        else:
            for x in (-8, 8):
                L.lamp(x, y + 1, z, h=5)
    L.label(0, G0 + 6, (hz + z_end) // 2, "The Royal Viaduct", "gold")


def fortifications(W, L):
    # ---------------------------------------------------------------- middle and high castle walls
    x1, z1, x2, z2 = MID
    L.rect_wall(x1, z1, x2, z2, G1, 16, thick=4, banded=True, foot=G0 - 8, sides="sew")
    for xa, xb in ((x1, HIGH[0] - 1), (HIGH[2] + 1, x2)):          # north corners, outside the high castle
        for x in range(xa, xb + 1):
            for z in range(z1, z1 + 4):
                for y in range(G0 - 8, G1 + 17):
                    W.set(x, y, z, L.wall_block(y, G1, G1 + 16, True))
                if z == z1 and (x + z) % 3 == 0:
                    W.set(x, G1 + 17, z, L.top)
                    W.set(x, G1 + 18, z, L.top)
    hx1, hz1, hx2, hz2 = HIGH
    L.rect_wall(hx1, hz1, hx2, hz2, G2, 14, thick=4, banded=True, foot=G0 - 8, sides="wen")
    # Glacis at the foot of the middle and high walls, in the outer ward.
    L.glacis(x1, z2, x2, z2, "s", G0 + 8, G0, skip=lambda x, z: abs(x) <= 9)
    L.glacis(x1, z1, x1, z2, "w", G0 + 8, G0)
    L.glacis(x2, z1, x2, z2, "e", G0 + 8, G0)
    L.glacis(hx1, hz1, hx1, z1, "w", G0 + 8, G0)
    L.glacis(hx2, hz1, hx2, z1, "e", G0 + 8, G0)

    # ---------------------------------------------------------------- outer curtain
    inside = L.curtain(OUTER, G0, 18, thick=4)
    walk0 = G0 + 18
    n = len(OUTER)
    spots = list(OUTER)
    for i in range(n):
        (ax, az), (bx, bz) = OUTER[i], OUTER[(i + 1) % n]
        if (ax, az, bx, bz) != (-52, -140, 52, -140):
            spots.append(((ax + bx) // 2, (az + bz) // 2))
    for (tx, tz) in spots:
        if in_rect(tx, tz, HIGH):
            continue                                  # the high castle's own wall stands there
        door = face_of(ICX - tx, ICZ - tz)
        d = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}[door]
        L.tower(tx, tz, 7, G0, 28, "red", walks=(walk0,), door=d)

    # ---------------------------------------------------------------- Bridge Gate (barbican)
    for x in range(-10, 11):
        for z in range(-139, -123):
            for y in range(G0 - 10, walk0 + 1):
                W.set(x, y, z, L.wall_block(y, G0, walk0))
            if z == -124 or abs(x) == 10:
                W.set(x, walk0 + 1, z, "stone_brick_wall")
                if (x + z) % 3 == 0:
                    W.set(x, walk0 + 1, z, L.top)
                    W.set(x, walk0 + 2, z, L.top)
    for x in range(-10, 11):
        W.set(x, walk0 - 1, -123, "stone_brick_stairs[facing=north,half=top]")
    for x in range(-9, 10):                            # join the barbican's top to the curtain walk
        for z in (-141, -140, -139):
            for y in range(walk0 + 1, walk0 + 4):
                W.set(x, y, z, "air")
    for sx in (-13, 13):
        L.tower(sx, -131, 7, G0, 26, "yellow", walks=(walk0,), name=f"bridge gate tower {sx}")
    L.gate_passage(-3, 3, -146, -121, G0, 8, portcullis=(-125, -137, -144), murder=(-128, -131, -134, -140))
    for x in range(-4, 5):                             # arms over the gate
        for y in range(G0 + 10, G0 + 16):
            W.set(x, y, -123, "blue_wool" if abs(x) < 4 else "gold_block")
    for y in range(G0 + 10, G0 + 16):
        W.set(0, y, -123, "gold_block")
    for x in range(-4, 5):
        W.set(x, G0 + 13, -123, "gold_block")
    W.set(0, G0 + 13, -123, "emerald_block")
    L.label(0, G0 + 18, -121, "The Citadel", "gold")
    L.label(0, G0 + 10, -120, "Bridge Gate", "yellow")

    # ---------------------------------------------------------------- Middle Gate (Caernarfon's King's Gate)
    for x in range(-8, 9):
        for z in range(-184, -170):
            for y in range(G0 - 8, G1 + 19):
                W.set(x, y, z, L.wall_block(y, G1, G1 + 18, True))
            if (z == -170 or abs(x) == 8) and (x + z) % 3 == 0:
                W.set(x, G1 + 19, z, L.top)
                W.set(x, G1 + 20, z, L.top)
    for sx in (-12, 12):
        L.tower(sx, -177, 7, G1, 32, "blue", walks=(G1 + 16,), door=(0, -1), shape="oct", banded=True,
                roof="pyramid", foot=G0 - 8, name=f"middle gate tower {sx}")
    L.gate_passage(-3, 3, -186, -168, G1, 8, portcullis=(-171, -181), murder=(-174, -176, -178))
    for x in range(-5, 6):
        for y in range(G1 + 10, G1 + 17):
            W.set(x, y, -169, "purple_wool" if abs(x) < 5 else "gold_block")
    for y in range(G1 + 10, G1 + 17):
        W.set(0, y, -169, "gold_block")
    W.set(0, G1 + 14, -169, "diamond_block")
    L.label(0, G1 + 21, -167, "Middle Castle", "gold")

    # ---------------------------------------------------------------- the Great Stair, G0 -> G1
    # Ten steps climbing north from z -158 to the landing in front of the Middle Gate.
    for z in range(-171, -167):
        for x in range(-9, 10):
            for y in range(G0 - 6, G1 + 1):
                W.set(x, y, z, L.stone if y < G1 else "polished_andesite")
            for y in range(G1 + 1, G1 + 5):
                if abs(x) <= 7:
                    W.set(x, y, z, "air")
    L.flight(-7, -158, 7, -158, G0, "north", 10, mat="stone_brick", rail="stone_brick_wall")
    for x in (-9, 9):
        for z in range(-171, -167):
            W.set(x, G1 + 1, z, "stone_brick_wall")
    for sx in (-10, 10):
        L.statue(sx, G0 + 1, -156, facing="south")
    for k, z in enumerate(range(-160, -168, -3)):
        for x in (-8, 8):
            W.set(x, G0 + 2 + (-z - 158) + 1, z, "lantern")

    # ---------------------------------------------------------------- the Royal Stair, G1 -> G2
    # One broad flight (11 wide) up the courtyard's axis to a wide landing before the High Gate.
    for x in range(-8, 9):                                   # the landing, z -248..-241
        for z in range(-248, -240):
            for y in range(G0, G2 + 1):
                W.set(x, y, z, L.stone if y < G2 else "polished_andesite" if (x + z) % 2 else "stone_bricks")
            for y in range(G2 + 1, G2 + 7):
                W.set(x, y, z, "air")
    for x in range(-8, 9):                                   # balustrade round the landing's open edges
        if abs(x) > 5:
            W.set(x, G2 + 1, -241, "stone_brick_wall")
    for z in range(-248, -240):
        W.set(-9, G2 + 1, z, "stone_brick_wall")
        W.set(9, G2 + 1, z, "stone_brick_wall")
    L.flight(-5, -231, 5, -231, G1, "north", 10, mat="stone_brick", rail="stone_brick_wall")
    for sx in (-7, 7):                                       # statues at the head of the stair
        L.statue(sx, G2 + 1, -245, facing="south")
    for sx in (-7, 7):                                       # lamps at its foot
        L.lamp(sx, G1 + 1, -229, h=5)
    # The gatehouse at the top, its passage on the axis.
    for x in range(-8, 9):
        for z in range(-258, -248):
            for y in range(G2 - 10, G2 + 17):
                W.set(x, y, z, L.wall_block(y, G2, G2 + 16, True))
            if (z == -249 or abs(x) == 8) and (x + z) % 3 == 0:
                W.set(x, G2 + 17, z, L.top)
                W.set(x, G2 + 18, z, L.top)
    for sx in (-12, 12):
        L.tower(sx, -253, 6, G2, 26, "purple", walks=(G2 + 14,), door=(0, -1), shape="oct", banded=True,
                roof="pyramid", foot=G0 - 8, name=f"high gate tower {sx}")
    L.gate_passage(-3, 3, -260, -249, G2, 8, portcullis=(-251,), murder=(-254, -256))
    for x in range(-4, 5):
        for y in range(G2 + 10, G2 + 15):
            W.set(x, y, -248, "red_wool" if abs(x) < 4 else "gold_block")
    W.set(0, G2 + 12, -248, "diamond_block")
    L.label(0, G2 + 19, -247, "High Castle", "gold")
    # Balustrade along the top of the retaining wall either side of the gatehouse.
    for x in list(range(-55, -12)) + list(range(13, 56)):
        W.set(x, G2 + 1, -249, "stone_brick_wall")


def build(W, Y_, label, head_xz, ground_y):
    F = Furnisher(W)
    L = Lib(W, F, label, CHECKS)
    print("citadel: terrain")
    terrain(W)
    print("citadel: viaduct")
    viaduct(W, L, head_xz, ground_y)
    print("citadel: fortifications")
    fortifications(W, L)
    import citadel_rooms
    print("citadel: rooms")
    citadel_rooms.build(W, F, L)
