"""Furniture and room fittings, built from vanilla blocks. Directions are north/south/east/west.

A chair is a stair with its back away from the table: a stair's `facing` is the side of its high back.
"""
from __future__ import annotations

DIRS = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
OPP = {"north": "south", "south": "north", "east": "west", "west": "east"}
LEFT = {"north": "west", "west": "south", "south": "east", "east": "north"}


class Furnisher:
    def __init__(self, w):
        self.W = w

    def s(self, x, y, z, st):
        self.W.set(x, y, z, st)

    # ---- sleeping ----

    def bed(self, x, y, z, head, colour="red"):
        """Foot at (x, z); the pillow end lies one block towards `head`."""
        dx, dz = DIRS[head]
        self.s(x, y, z, f"{colour}_bed[part=foot,facing={head}]")
        self.s(x + dx, y, z + dz, f"{colour}_bed[part=head,facing={head}]")

    def double_bed(self, x, y, z, head, colour="red"):
        lx, lz = DIRS[LEFT[head]]
        self.bed(x, y, z, head, colour)
        self.bed(x - lx, y, z - lz, head, colour)

    def bunk(self, x, y, z, head, colour="white"):
        """Two beds stacked with a slab between, for barracks."""
        self.bed(x, y, z, head, colour)
        dx, dz = DIRS[head]
        self.s(x, y + 1, z, "spruce_slab[type=bottom]")
        self.s(x + dx, y + 1, z + dz, "spruce_slab[type=bottom]")
        self.bed(x, y + 2, z, head, colour)

    # ---- tables and seating ----

    def table(self, x, y, z, wood="spruce", chairs=("north", "south", "east", "west")):
        """A one-block table (fence + pressure plate) with chairs on the given sides."""
        self.s(x, y, z, f"{wood}_fence")
        self.s(x, y + 1, z, f"{wood}_pressure_plate")
        for side in chairs:
            dx, dz = DIRS[side]
            self.s(x + dx, y, z + dz, f"{wood}_stairs[facing={side}]")

    def long_table(self, x1, z1, x2, z2, y, wood="dark_oak", cloth=None, chairs=True):
        """A long table on slabs, chairs down both long sides, candles on top."""
        along_x = abs(x2 - x1) >= abs(z2 - z1)
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for z in range(min(z1, z2), max(z1, z2) + 1):
                self.s(x, y, z, f"{wood}_slab[type=top]" if not cloth else f"{wood}_slab[type=top]")
                if cloth:
                    self.s(x, y + 1, z, f"{cloth}_carpet")
                if (x + z) % 3 == 0:
                    self.s(x, y + 1, z, "candle[candles=3,lit=true]")
        if not chairs:
            return
        if along_x:
            for x in range(min(x1, x2), max(x1, x2) + 1):
                self.s(x, y, min(z1, z2) - 1, f"{wood}_stairs[facing=north]")
                self.s(x, y, max(z1, z2) + 1, f"{wood}_stairs[facing=south]")
        else:
            for z in range(min(z1, z2), max(z1, z2) + 1):
                self.s(min(x1, x2) - 1, y, z, f"{wood}_stairs[facing=west]")
                self.s(max(x1, x2) + 1, y, z, f"{wood}_stairs[facing=east]")

    def sofa(self, x, y, z, back, length=3, wood="spruce", colour="red"):
        """Seats facing away from `back`, with arm rests made of trapdoors."""
        lx, lz = DIRS[LEFT[back]]
        for i in range(length):
            self.s(x + lx * i, y, z + lz * i, f"{wood}_stairs[facing={back}]")
        self.s(x - lx, y, z - lz, f"{wood}_trapdoor[facing={LEFT[back]},open=true]")
        self.s(x + lx * length, y, z + lz * length, f"{wood}_trapdoor[facing={OPP[LEFT[back]]},open=true]")

    # ---- storage and work ----

    def wardrobe(self, x, y, z, facing, wood="spruce"):
        self.s(x, y, z, f"barrel[facing={facing}]")
        self.s(x, y + 1, z, f"barrel[facing={facing}]")
        dx, dz = DIRS[facing]
        self.s(x + dx, y, z + dz, f"{wood}_trapdoor[facing={facing},open=true,half=bottom]")
        self.s(x + dx, y + 1, z + dz, f"{wood}_trapdoor[facing={facing},open=true,half=bottom]")

    def bookcase(self, x1, y1, z1, x2, y2, z2):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for y in range(y1, y2 + 1):
                for z in range(min(z1, z2), max(z1, z2) + 1):
                    self.s(x, y, z, "chiseled_bookshelf[facing=north]" if (x + y + z) % 5 == 0 else "bookshelf")

    def desk(self, x, y, z, facing, wood="spruce"):
        """A lectern-and-chair writing desk."""
        dx, dz = DIRS[facing]
        self.s(x, y, z, f"lectern[facing={OPP[facing]}]")
        self.s(x + dx, y, z + dz, f"{wood}_stairs[facing={facing}]")
        lx, lz = DIRS[LEFT[facing]]
        self.s(x + lx, y, z + lz, f"{wood}_slab[type=top]")
        self.s(x + lx, y + 1, z + lz, "candle[candles=2,lit=true]")

    def kitchen(self, x, y, z, facing, length=4):
        """A counter run along a wall: smoker, cauldron sink, crafting, barrels, with shelves above."""
        lx, lz = DIRS[LEFT[facing]]
        parts = ["smoker", "water_cauldron[level=3]", "crafting_table", "barrel", "furnace", "barrel"]
        for i in range(length):
            p = parts[i % len(parts)]
            st = f"{p}[facing={facing}]" if p in ("smoker", "furnace", "barrel") else p
            self.s(x + lx * i, y, z + lz * i, st)
            self.s(x + lx * i, y + 2, z + lz * i, f"spruce_trapdoor[facing={facing},half=top,open=false]")
            if i % 2 == 0:
                self.s(x + lx * i, y + 1, z + lz * i, "flower_pot" if i == 0 else "air")

    def fireplace(self, x, y, z, facing, height=6, stone="bricks"):
        """Against a wall, opening towards `facing`: a stone surround, a fire, a chimney up to height."""
        dx, dz = DIRS[facing]
        lx, lz = DIRS[LEFT[facing]]
        for k in (-1, 0, 1):
            for yy in range(y, y + height):
                self.s(x + lx * k, yy, z + lz * k, stone)
        self.s(x, y, z, "campfire[lit=true,signal_fire=false]")
        self.s(x, y + 1, z, "air")
        self.s(x + dx, y + 2, z + dz, f"{stone.replace('bricks', 'brick')}_slab[type=top]" if stone == "bricks" else "stone_brick_slab[type=top]")
        self.s(x + lx + dx, y + 2, z + lz + dz, f"stone_brick_stairs[facing={OPP[facing]},half=top]")
        self.s(x - lx + dx, y + 2, z - lz + dz, f"stone_brick_stairs[facing={OPP[facing]},half=top]")

    # ---- light and decoration ----

    def chandelier(self, x, y_ceiling, z, drop=2, metal="iron_chain"):
        for yy in range(y_ceiling - drop, y_ceiling):
            self.s(x, yy, z, metal)
        y = y_ceiling - drop - 1
        self.s(x, y, z, "lantern[hanging=true]")
        for d in DIRS.values():
            self.s(x + d[0], y + 1, z + d[1], "iron_chain")
            self.s(x + d[0], y, z + d[1], "lantern[hanging=true]")

    def rug(self, x1, z1, x2, z2, y, edge, middle):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for z in range(min(z1, z2), max(z1, z2) + 1):
                border = x in (x1, x2) or z in (z1, z2)
                self.s(x, y, z, f"{edge if border else middle}_carpet")

    def plant(self, x, y, z, kind="potted_fern"):
        self.s(x, y, z, kind)

    def banner_wall(self, x, y, z, colours):
        """A hanging tapestry: a column of wool, top colour first."""
        for i, c in enumerate(colours):
            self.s(x, y - i, z, f"{c}_wool")

    def stairs_up(self, x, y, z, direction, steps, wood="spruce", clear=3):
        """A straight staircase climbing towards `direction`, clearing head room above it."""
        dx, dz = DIRS[direction]
        for i in range(steps):
            xx, yy, zz = x + dx * i, y + i, z + dz * i
            self.s(xx, yy, zz, f"{wood}_stairs[facing={direction}]")
            for h in range(1, clear + 1):
                self.s(xx, yy + h, zz, "air")
