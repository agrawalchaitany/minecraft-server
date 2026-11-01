"""The KitPvP Arena, after the Arena di Verona (AD 30): a Roman amphitheatre at 0.6 scale, 91 x 74.

    the outer ring   two storeys of arches in pink and white Verona stone; the "Ala", the one surviving piece
                     of the tall outer ring, stands at the north-west, four arches high
    the cavea        rising rows of seats all round, reached by stairs (vomitoria) from the arena floor
    the arena        a sand floor, gates at both ends of the long axis and in the middle of each side
"""
from __future__ import annotations

import math

from world import FACE, rnd

Y = 64
CX, CZ, A, B = -195, 230, 45, 37


def build(I):
    W = I.W
    stone = W.mix("granite*2,white_terracotta*2,smooth_sandstone*1,pink_terracotta*1")
    seats = "smooth_sandstone_stairs"
    I.claim_circle(CX, CZ, A + 4)
    H = 16                                          # the outer wall's height
    for dx in range(-A - 2, A + 3):
        for dz in range(-B - 2, B + 3):
            e = math.hypot(dx / A, dz / B)
            x, z = CX + dx, CZ + dz
            if e > 1.0:
                continue
            ang = math.atan2(dz / B, dx / A)
            if e > 0.93:                            # the outer ring: two storeys of arches
                bay = int(ang / (2 * math.pi) * 72) % 2 == 0
                ala = 2.2 < ang < 2.8               # the Ala, north-west
                top = Y + (H + 12 if ala else H)
                for y in range(Y, top + 1):
                    lvl = (y - Y) % 8
                    opening = bay and 1 <= lvl <= 5 and e > 0.965
                    W.set(x, y, z, "air" if opening else stone)
                for y in range(top + 1, Y + H + 14):
                    W.set(x, y, z, "air")
            elif e > 0.55:                          # the cavea
                tier = int((e - 0.55) / 0.38 * (H - 2))
                fx, fz = (int(math.copysign(1, -dx)), 0) if abs(dx / A) >= abs(dz / B) else (0, int(math.copysign(1, -dz)))
                for y in range(Y, Y + 1 + tier):
                    W.set(x, y, z, stone)
                W.set(x, Y + 1 + tier, z, f"{seats}[facing={FACE[(-fx, -fz)]}]")
                for y in range(Y + 2 + tier, Y + H + 14):
                    W.set(x, y, z, "air")
            else:                                   # the arena floor
                W.set(x, Y, z, W.mix("sand*4,smooth_sandstone*1,coarse_dirt*1"))
                for y in range(Y + 1, Y + H + 14):
                    W.set(x, y, z, "air")
    # A podium wall round the arena floor, with a gap at each gate.
    for dx in range(-A, A + 1):
        for dz in range(-B, B + 1):
            e = math.hypot(dx / A, dz / B)
            if 0.53 < e <= 0.56:
                W.set(CX + dx, Y + 1, CZ + dz, stone)
    # Gates: at both ends of the long axis and in the middle of each side, through ring, cavea and podium.
    for (ux, uz, length) in ((1, 0, A), (-1, 0, A), (0, 1, B), (0, -1, B)):
        for k in range(int(length * 0.5) - 2, length + 3):
            for w in (-2, -1, 0, 1, 2):
                x = CX + ux * k + (w if uz else 0)
                z = CZ + uz * k + (w if ux else 0)
                W.set(x, Y, z, "smooth_sandstone")
                for y in range(Y + 1, Y + 6):
                    W.set(x, y, z, "air")
                W.set(x, Y + 6, z, stone)
    # Stairs (vomitoria) up the cavea from the arena floor, on the diagonals.
    for qx, qz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        for k in range(H):
            e = 0.56 + 0.38 * k / (H - 1)
            ang = math.atan2(qz * 0.7, qx * 0.7)
            x = CX + round(A * e * math.cos(ang))
            z = CZ + round(B * e * math.sin(ang))
            face = FACE[(int(math.copysign(1, x - CX)), 0)] if abs(x - CX) / A >= abs(z - CZ) / B else FACE[(0, int(math.copysign(1, z - CZ)))]
            for w in (-1, 0, 1):
                xx, zz = (x, z + w) if abs(x - CX) / A >= abs(z - CZ) / B else (x + w, z)
                for y in range(Y, Y + 1 + k):
                    W.set(xx, y, zz, stone)
                W.set(xx, Y + 1 + k, zz, f"{seats}[facing={face}]")
                for y in range(Y + 2 + k, Y + 5 + k):
                    W.set(xx, y, zz, "air")
    # Banners on poles round the top of the ring.
    for i in range(16):
        a = i * math.pi / 8
        x, z = CX + round((A - 0.5) * math.cos(a)), CZ + round((B - 0.5) * math.sin(a))
        top = Y + H + (12 if 2.2 < math.atan2(math.sin(a), math.cos(a)) < 2.8 else 0)
        W.box(x, top + 1, z, x, top + 5, z, "oak_fence")
        W.box(x, top + 4, z, x, top + 5, z, "red_wool" if i % 2 else "yellow_wool")
    # Braziers round the rim light the arena at night (no posts on the sand), and two thousand years of
    # cobwebs in the arcades and gate tunnels.
    for i in range(24):
        a = i * math.pi / 12
        x, z = CX + round((A - 1.5) * math.cos(a)), CZ + round((B - 1.5) * math.sin(a))
        top = Y + H + (12 if 2.2 < math.atan2(math.sin(a), math.cos(a)) < 2.8 else 0)
        W.set(x, top + 1, z, "campfire[lit=true]")
    print(f"  arena: {W.cobwebs(CX - A, Y + 1, CZ - B, CX + A, Y + H + 12, CZ + B, chance=0.3, seed=21)} cobwebs")
    # The emperor's box (the pulvinar), midway up the north side: a canopy, a throne, guards.
    bz = CZ - round(B * 0.74)
    tier_y = Y + 1 + int((0.74 - 0.55) / 0.38 * (H - 2))
    for x in range(CX - 5, CX + 6):
        for z in range(bz - 2, bz + 3):
            for y in range(Y, tier_y + 1):
                W.set(x, y, z, stone)
            W.set(x, tier_y + 1, z, "purple_carpet" if abs(x - CX) < 4 else "air")
            for y in range(tier_y + 2, tier_y + 6):
                W.set(x, y, z, "air")
            W.set(x, tier_y + 6, z, "purple_wool" if (x + z) % 2 else "yellow_wool")
        W.set(x, tier_y + 1, bz + 2, "sandstone_wall")
    for x in (CX - 5, CX + 5):
        for z in (bz - 2, bz + 2):
            W.box(x, tier_y + 1, z, x, tier_y + 5, z, "quartz_pillar")
    W.set(CX, tier_y + 1, bz - 1, "quartz_stairs[facing=north]")
    W.set(CX - 1, tier_y + 1, bz - 1, "gold_block")
    W.set(CX + 1, tier_y + 1, bz - 1, "gold_block")
    I.label(CX, tier_y + 8, bz, "The Emperor's Box", "light_purple")
    I.mob("villager", CX, tier_y + 1, bz - 1, yaw=0, job="emperor", seated=True)
    # Kit racks inside each gate: weapons and armour on display, chests of kits.
    for (ux, uz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        k = int((A if ux else B) * 0.62)
        for w in (-3, 3):
            x = CX + ux * k + (w if uz else 0)
            z = CZ + uz * k + (w if ux else 0)
            W.set(x, Y + 1, z, "chest[facing=" + ("east" if ux < 0 else "west" if ux > 0 else "south" if uz < 0 else "north") + "]")
            W.set(x, Y + 2, z, "barrel[facing=up]")
            x2 = CX + ux * (k + 2) + (w if uz else 0)
            z2 = CZ + uz * (k + 2) + (w if ux else 0)
            W.set(x2, Y + 1, z2, "anvil[facing=north]" if ux else "anvil[facing=east]")
            W.set(x2, Y + 2, z2, "grindstone[face=floor,facing=north]")
    # The crowd: a spectator on roughly one seat in twenty-five, facing the arena floor.
    n = 0
    for dx in range(-A, A + 1):
        for dz in range(-B, B + 1):
            e = math.hypot(dx / A, dz / B)
            if not 0.58 < e < 0.92 or rnd(dx, dz, 47) > 0.04:
                continue
            x, z = CX + dx, CZ + dz
            for y in range(Y + 1, Y + H + 1):
                st = W.get(x, y, z) or ""
                if st.startswith("minecraft:smooth_sandstone_stairs") and W.get(x, y + 1, z) in (None, "minecraft:air"):
                    yaw = math.degrees(math.atan2(-(CX - x), CZ - z))
                    I.mob("villager", x, y, z, yaw=round(yaw), job="crowd", seated=True)
                    n += 1
                    break
    print(f"  arena: {n} spectators")
    for dx, dz in ((-10, -5), (10, 5), (0, 8), (-4, -8)):
        W.set(CX + dx, Y + 1, CZ + dz, "target")
        W.set(CX + dx, Y + 2, CZ + dz, "carved_pumpkin[facing=south]")
    I.label(CX, Y + H + 18, CZ, "KitPvP Arena", "red")
    I.label(CX, Y + H + 17, CZ, "after the Arena di Verona, AD 30", "gray")
    I.CHECKS.append(("arena floor", CX, Y + 1, CZ))
    I.mob("villager", CX + 6, Y + 1, CZ, name="Lanista", job="weaponsmith", still=True,
          say="Kits on the left, glory on the right. The crowd likes a good fight.")
