"""The Citadel's buildings and interiors (layout in citadel.py, brief in docs/citadel-design.md)."""
from __future__ import annotations

import math

from citadel import G0, G1, G2
from citadel_lib import GLASS, LIGHT, ROOF, RSTAIRS, STONE, BASE, face_of
from world import rnd


class Rooms:
    def __init__(self, W, F, L):
        self.W, self.F, self.L = W, F, L

    # ------------------------------------------------------------------ helpers
    def building(self, x1, z1, x2, z2, y0, h, walls, axis, roofb=ROOF, rst=RSTAIRS, floor="spruce_planks",
                 base_mat=BASE, ceiling="dark_oak_planks", open_roof=False, overhang=1):
        """Walls x1..x2 / z1..z2 from y0+1 to y0+h, floor at y0, a flat ceiling at y0+h+1 (unless open_roof),
        a gable roof along axis on top, a stone plinth and an eaves course."""
        W = self.W
        wp, bp = W.P(walls), W.P(base_mat)
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                edge = x in (x1, x2) or z in (z1, z2)
                corner = x in (x1, x2) and z in (z1, z2)
                W.set(x, y0, z, "stone_bricks" if edge else floor)
                for y in range(y0 - 3, y0):
                    if not W.solid(x, y, z):
                        W.set(x, y, z, "stone")
                for y in range(y0 + 1, y0 + h + 1):
                    W.set(x, y, z, "air" if not edge else "polished_andesite" if corner else bp if y <= y0 + 1 else wp)
                if not open_roof or edge:
                    W.set(x, y0 + h + 1, z, ceiling if not edge else wp)
                elif open_roof:
                    W.set(x, y0 + h + 1, z, "air")
        for x in range(x1 - 1, x2 + 2):
            for z in (z1 - 1, z2 + 1):
                W.set(x, y0 + h, z, "stone_brick_stairs[facing=" + ("south" if z == z1 - 1 else "north") + ",half=top]")
        for z in range(z1, z2 + 1):
            for x in (x1 - 1, x2 + 1):
                W.set(x, y0 + h, z, "stone_brick_stairs[facing=" + ("east" if x == x1 - 1 else "west") + ",half=top]")
        return W.gable(x1, z1, x2, z2, y0 + h + 1, axis, rst, roofb, overhang=overhang, wall=walls)

    def door(self, x, y0, z, facing, wood="dark_oak", wide=1, tall=False):
        W = self.W
        half = wide // 2
        for k in range(-half, half + 1):
            ox, oz = (k, 0) if facing in ("north", "south") else (0, k)
            hinge = "left" if k <= 0 else "right"
            W.set(x + ox, y0 + 1, z + oz, f"{wood}_door[half=lower,facing={facing},hinge={hinge}]")
            W.set(x + ox, y0 + 2, z + oz, f"{wood}_door[half=upper,facing={facing},hinge={hinge}]")
            if tall:
                W.set(x + ox, y0 + 3, z + oz, "air")
                W.set(x + ox, y0 + 4, z + oz, "chiseled_stone_bricks")
            else:
                W.set(x + ox, y0 + 3, z + oz, "chiseled_stone_bricks")

    def opening(self, x, y0, z, along, width, height):
        """A plain doorway (no door) through a wall: width cells along `along`, height tall."""
        W = self.W
        for k in range(-(width // 2), width - width // 2):
            xx, zz = (x + k, z) if along == "x" else (x, z + k)
            for y in range(y0 + 1, y0 + height + 1):
                W.set(xx, y, zz, "air")
            W.set(xx, y0 + height + 1, zz, "chiseled_stone_bricks")

    def windows(self, walls, y0, y1, step=3, skip=()):
        W = self.W
        for kind, at, a, b in walls:
            for u in range(a + 2, b - 1, step):
                if u in skip:
                    continue
                x, z = (u, at) if kind == "z" else (at, u)
                pane = "glass_pane[east=true,west=true]" if kind == "z" else "glass_pane[north=true,south=true]"
                for y in range(y0, y1 + 1):
                    W.set(x, y, z, pane)
                W.set(x, y1 + 1, z, "chiseled_stone_bricks")
                W.set(x, y0 - 1, z, "polished_andesite")

    def lights(self, x1, z1, x2, z2, y, step=4):
        for x in range(x1 + 2, x2 - 1, step):
            for z in range(z1 + 2, z2 - 1, step):
                self.W.set(x, y, z, "sea_lantern")

    def pave(self, x1, z1, x2, z2, y, mat):
        p = self.W.P(mat)
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                self.W.set(x, y, z, p)

    def clear(self, x1, z1, x2, z2, y1, y2):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                for y in range(y1, y2 + 1):
                    self.W.set(x, y, z, "air")

    def tree(self, x, y, z, kind="oak", h=5, r=2.5):
        W = self.W
        for yy in range(y, y + h):
            W.set(x, yy, z, f"{kind}_log")
        for dy in range(-1, 3):
            W.disk(x, y + h - 1 + dy, z, r - abs(dy - 0.5) * 0.7, f"{kind}_leaves[persistent=true]")
        W.set(x, y + h, z, f"{kind}_log")

    def hedge(self, x1, z1, x2, z2, y, leaves="oak_leaves[persistent=true]", gaps=()):
        W = self.W
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if (x in (x1, x2) or z in (z1, z2)) and (x, z) not in gaps:
                    W.set(x, y, z, leaves)

    def check(self, name, x, y, z):
        self.L.check(name, x, y, z)

    def mob(self, kind, x, y, z, yaw=0, name=None, job=None, still=False, baby=False, say=None, n=1, spread=0):
        """A villager, golem or animal for the plugin to keep here (x, z block; y feet). n>1 scatters a herd
        over +-spread blocks."""
        import citadel
        from world import rnd
        for i in range(n):
            ox = int((rnd(x + i, z, 911) - 0.5) * 2 * spread) if spread else 0
            oz = int((rnd(x, z + i, 912) - 0.5) * 2 * spread) if spread else 0
            m = {"type": kind, "x": x + ox + 0.5, "y": y, "z": z + oz + 0.5, "yaw": yaw}
            for k, v in (("name", name), ("profession", job), ("greeting", say)):
                if v:
                    m[k] = v
            if still:
                m["still"] = True
            if baby and i % 3 == 2:
                m["baby"] = True
            citadel.MOBS.append(m)


def build(W, F, L):
    R = Rooms(W, F, L)
    import citadel_outer
    import citadel_middle
    import citadel_high
    citadel_outer.build(R)
    citadel_middle.build(R)
    citadel_high.build(R)
    import citadel_below
    citadel_below.build(R)
    import citadel_farm
    citadel_farm.build(R)
    # Cobwebs where nobody sweeps: the dungeon, the crypt, the undercroft, the barn rafters, the hermit's cell.
    from citadel import G0, G1, G2
    webs = 0
    for box in ((-24, G1 + 1, -314, 24, G2 - 2, -276), (41, G0 + 1, -243, 57, G1 - 2, -209),
                (-58, G0 + 1, -242, -40, G1 - 2, -200), (114, G0 + 3, -262, 134, G0 + 14, -228),
                (13, G0 + 1, -339, 23, G0 + 5, -331)):
        webs += W.cobwebs(*box, chance=0.16)
    print(f"  citadel: {webs} cobwebs")
