"""Small building kit on top of minecraft-structure-mcp, for the lobby pieces.

Run a piece inside the designer image (nothing is installed on the host):
    docker run --rm -v "$PWD/network/lobby:/lobby" --entrypoint python local/lobby-designer /lobby/src/castle.py

Coordinates: x east, y up, z south. y = 0 is the ground layer (it replaces the island's top block when placed).
"""
from __future__ import annotations

import math
import random
from pathlib import Path

from mcstructure_mcp.assets import Assets
from mcstructure_mcp.render import Renderer
from mcstructure_mcp.shapes import Pattern, gable_roof
from mcstructure_mcp.structure import DATA_VERSIONS, Structure

OUT = Path("/lobby/structures")
RENDERS = Path("/lobby/renders")
FACE = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}


class Piece:
    def __init__(self, name: str, sx: int, sy: int, sz: int, seed: int = 1, pad: int = 0):
        """pad adds a margin on every side in x and z, so round towers at the edges are not cut off.
        Coordinates stay as if there were no margin (they are shifted by pad internally)."""
        self.name = name
        self.pad = pad
        self.s = Structure(size=(sx + 2 * pad, sy, sz + 2 * pad), data_version=DATA_VERSIONS["1.21.10"])
        self.rng = random.Random(seed)
        self.seed = seed

    # ---- single blocks and boxes ----

    def mix(self, text: str) -> Pattern:
        self.seed += 1
        return Pattern(text, seed=self.seed)

    def set(self, x, y, z, state):
        x, z = x + self.pad, z + self.pad
        if self.s.inside(x, y, z):
            self.s.set(x, y, z, state if isinstance(state, str) else state.pick())

    def get(self, x, y, z):
        x, z = x + self.pad, z + self.pad
        return self.s.get(x, y, z) if self.s.inside(x, y, z) else None

    def box(self, x1, y1, z1, x2, y2, z2, state):
        p = self.mix(state) if isinstance(state, str) and ("," in state or "*" in state) else state
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for y in range(min(y1, y2), max(y1, y2) + 1):
                for z in range(min(z1, z2), max(z1, z2) + 1):
                    self.set(x, y, z, p)

    def walls(self, x1, y1, z1, x2, y2, z2, state):
        p = self.mix(state) if isinstance(state, str) and ("," in state or "*" in state) else state
        for x in range(x1, x2 + 1):
            for y in range(y1, y2 + 1):
                for z in range(z1, z2 + 1):
                    if x in (x1, x2) or z in (z1, z2):
                        self.set(x, y, z, p)

    def air(self, x1, y1, z1, x2, y2, z2):
        self.box(x1, y1, z1, x2, y2, z2, "air")

    # ---- round things ----

    def disk(self, cx, y, cz, r, state, ring: float | None = None):
        """Filled disk of radius r (or only the ring r-ring..r)."""
        p = self.mix(state) if isinstance(state, str) and ("," in state or "*" in state) else state
        n = int(math.ceil(r)) + 1
        for dx in range(-n, n + 1):
            for dz in range(-n, n + 1):
                d = math.hypot(dx, dz)
                if d <= r + 0.3 and (ring is None or d > r - ring):
                    self.set(cx + dx, y, cz + dz, p)

    def cylinder(self, cx, y1, y2, cz, r, state, hollow=True):
        for y in range(y1, y2 + 1):
            self.disk(cx, y, cz, r, state, ring=1.2 if hollow else None)
            if hollow:
                self.disk(cx, y, cz, r - 1.2, "air")

    def cone(self, cx, y, cz, r, block: str, stairs: str, step=0.75, top="lightning_rod"):
        """Pointed roof: rings of stairs facing the centre, solid inside. Returns the tip height."""
        h = 0
        rr = r
        while rr > 0.6:
            n = int(math.ceil(rr)) + 1
            for dx in range(-n, n + 1):
                for dz in range(-n, n + 1):
                    d = math.hypot(dx, dz)
                    if d > rr + 0.3:
                        continue
                    if d > rr - 0.9:
                        fx, fz = (int(math.copysign(1, -dx)), 0) if abs(dx) >= abs(dz) else (0, int(math.copysign(1, -dz)))
                        self.set(cx + dx, y + h, cz + dz, f"{stairs}[facing={FACE[(fx, fz)]},half=bottom]")
                    else:
                        self.set(cx + dx, y + h, cz + dz, block)
            rr -= step
            h += 1
        self.set(cx, y + h, cz, block)
        if top:
            self.set(cx, y + h + 1, cz, top)
        return y + h

    def roof(self, x1, z1, x2, z2, y, axis, stairs, slab, block, gable=None, pitch=1.0):
        q = self.pad
        return gable_roof(self.s, x1 + q, z1 + q, x2 + q, z2 + q, y, axis, stairs, slab, block, pitch=pitch, gable=gable)

    # ---- details ----

    def battlements(self, x1, z1, x2, z2, y, state="stone_bricks", cap="stone_brick_slab[type=bottom]"):
        """Merlons every other block along the outline, with slab caps."""
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if x in (x1, x2) or z in (z1, z2):
                    if (x + z) % 2 == 0:
                        self.set(x, y, z, state)
                        self.set(x, y + 1, z, cap)

    def save(self):
        OUT.mkdir(parents=True, exist_ok=True)
        path = self.s.save(OUT / f"{self.name}.nbt")
        print(f"saved {path} size={self.s.size} pad={self.pad} blocks={len(self.s.blocks)}")

    def render(self, view="se", scale=12, cut_y=None, suffix=""):
        RENDERS.mkdir(parents=True, exist_ok=True)
        yaw = {"se": 0, "sw": 90, "nw": 180, "ne": 270}[view]
        img = Renderer(Assets()).iso(self.s, scale=scale, cut_y=cut_y, yaw=yaw)
        path = RENDERS / f"{self.name}-{view}{suffix}.png"
        img.save(path)
        print(f"render {path} {img.size}")
