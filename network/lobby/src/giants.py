"""The colossi: Steve and Alex, 64 high (the real 32-pixel player model at 2 blocks a pixel, every face coloured
from its skin), north of the Spire facing the spawn. Steve leans on a diamond sword.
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


class Turned:
    """Writes through to the world turned 180 degrees about (cx, cz): the model faces south, at the spawn."""
    def __init__(self, W, cx, cz):
        self.W, self.cx, self.cz = W, cx, cz

    def set(self, x, y, z, st):
        self.W.set(2 * self.cx - 1 - x, y, 2 * self.cz - 1 - z, st)


# Either side of the Spire as you look north from the spawn, 64 high: the first thing a player sees.
STEVE, ALEX, CZ = -38, 38, -78


def colossi(I):
    W = I.W
    gy = Y
    for cx, fn, slim, name in ((STEVE, steve, False, "Steve"), (ALEX, alex, True, "Alex")):
        for i, r in enumerate((19, 18, 17)):                   # plinth, three steps
            for x in range(cx - r, cx + r + 1):
                for z in range(CZ - 10 + i, CZ + 10 - i + 1):
                    W.set(x, gy + i, z, "polished_andesite" if i else "stone_bricks")
            I.claim_box(cx - r - 1, CZ - 12, cx + r + 1, CZ + 12)
        top = gy + 2
        T = Turned(W, cx, CZ)
        figure(T, cx, top, CZ, 2, fn, slim)
        I.label(cx, top + 70, CZ, name, "aqua" if name == "Steve" else "gold")
        I.label(cx, top + 2, CZ + 11, f"{name}, 64 blocks high", "gray")
        I.CHECKS.append((f"{name}'s plinth", cx, top + 1, CZ + 9))
    # Steve leans on a diamond sword: blade into the plinth at his right hand, crossguard, grip in the fist.
    T = Turned(W, STEVE, CZ)
    sx, sz = STEVE + 10, CZ
    for y in range(gy + 3, gy + 25):
        for dx in (0, 1):
            T.set(sx + dx, y, sz, "diamond_block" if y > gy + 4 else "light_blue_concrete")
    for x in range(sx - 3, sx + 5):
        T.set(x, gy + 25, sz, "gold_block")
    for y in range(gy + 26, gy + 29):
        T.set(sx, y, sz, "dark_oak_log")
        T.set(sx + 1, y, sz, "dark_oak_log")


def build(I):
    colossi(I)
