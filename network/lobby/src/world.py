"""A big sparse block world in real coordinates (x east, y up, z south), exported as structure tiles."""
from __future__ import annotations

import math
import random

from mcstructure_mcp.shapes import Pattern
from mcstructure_mcp.structure import DATA_VERSIONS, Structure, normalize_state

FACE = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}
OPP = {"north": "south", "south": "north", "east": "west", "west": "east"}


def h32(*v: int) -> int:
    h = 0x9E3779B1
    for n in v:
        h ^= (n * 0x85EBCA6B) & 0xFFFFFFFF
        h = ((h << 13) | (h >> 19)) & 0xFFFFFFFF
        h = (h * 5 + 0xE6546B64) & 0xFFFFFFFF
    h ^= h >> 16
    h = (h * 0x85EBCA6B) & 0xFFFFFFFF
    h ^= h >> 13
    return h


def rnd(*v: int) -> float:
    """Deterministic 0..1 for a position."""
    return h32(*v) / 0xFFFFFFFF


def vnoise(x: float, z: float, scale: float, seed: int) -> float:
    """Smooth value noise in -1..1."""
    gx, gz = x / scale, z / scale
    x0, z0 = math.floor(gx), math.floor(gz)
    fx, fz = gx - x0, gz - z0
    fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    a, b = rnd(x0, z0, seed), rnd(x0 + 1, z0, seed)
    c, d = rnd(x0, z0 + 1, seed), rnd(x0 + 1, z0 + 1, seed)
    return 2 * ((a * (1 - fx) + b * fx) * (1 - fz) + (c * (1 - fx) + d * fx) * fz) - 1


def fbm(x, z, scale, seed, octaves=3):
    v, amp, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        v += amp * vnoise(x, z, scale / (2 ** o), seed + o * 101)
        tot += amp
        amp *= 0.5
    return v / tot


class World:
    def __init__(self, x0, y0, z0, sx, sy, sz):
        self.x0, self.y0, self.z0 = x0, y0, z0
        self.s = Structure(size=(sx, sy, sz), data_version=DATA_VERSIONS["1.21.10"])
        self._seed = 1
        self._norm: dict[str, str] = {}
        self._fills = {}        # (x, z) -> (y1, y2, top, bottom, block_at): solid rock added when tiles are written

    def mix(self, text: str) -> Pattern:
        self._seed += 1
        return Pattern(text, seed=self._seed)

    def _state(self, st):
        if not isinstance(st, str):
            st = st.pick()
        n = self._norm.get(st)
        if n is None:
            n = self._norm[st] = normalize_state(st)
        return n

    def set(self, x, y, z, st):
        lx, ly, lz = x - self.x0, y - self.y0, z - self.z0
        if 0 <= lx < self.s.size[0] and 0 <= ly < self.s.size[1] and 0 <= lz < self.s.size[2]:
            self.s.blocks[(lx, ly, lz)] = self._state(st)

    def get(self, x, y, z):
        return self.s.blocks.get((x - self.x0, y - self.y0, z - self.z0))

    def solid(self, x, y, z):
        b = self.get(x, y, z)
        return b is not None and b != "minecraft:air" and "water" not in b

    def P(self, st):
        return self.mix(st) if isinstance(st, str) and ("," in st or "*" in st) else st

    def box(self, x1, y1, z1, x2, y2, z2, st):
        p = self.P(st)
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for y in range(min(y1, y2), max(y1, y2) + 1):
                for z in range(min(z1, z2), max(z1, z2) + 1):
                    self.set(x, y, z, p)

    def air(self, x1, y1, z1, x2, y2, z2):
        self.box(x1, y1, z1, x2, y2, z2, "air")

    def walls(self, x1, y1, z1, x2, y2, z2, st):
        p = self.P(st)
        for x in range(x1, x2 + 1):
            for y in range(y1, y2 + 1):
                for z in range(z1, z2 + 1):
                    if x in (x1, x2) or z in (z1, z2):
                        self.set(x, y, z, p)

    def disk(self, cx, y, cz, r, st, ring=None):
        p = self.P(st)
        n = int(math.ceil(r)) + 1
        for dx in range(-n, n + 1):
            for dz in range(-n, n + 1):
                d = math.hypot(dx, dz)
                if d <= r + 0.3 and (ring is None or d > r - ring):
                    self.set(cx + dx, y, cz + dz, p)

    def ellipse_ring(self, cx, y, cz, a, b, st, width=1.0):
        p = self.P(st)
        for dx in range(-int(a) - 2, int(a) + 3):
            for dz in range(-int(b) - 2, int(b) + 3):
                e = math.hypot(dx / a, dz / b)
                if 1 - width / min(a, b) < e <= 1.0:
                    self.set(cx + dx, y, cz + dz, p)

    def cone(self, cx, y, cz, r, block, stairs, step=0.6, top="lightning_rod"):
        h, rr = 0, r
        while rr > 0.6:
            n = int(math.ceil(rr)) + 1
            for dx in range(-n, n + 1):
                for dz in range(-n, n + 1):
                    d = math.hypot(dx, dz)
                    if d > rr + 0.3:
                        continue
                    if d > rr - 0.9:
                        f = (int(math.copysign(1, -dx)), 0) if abs(dx) >= abs(dz) else (0, int(math.copysign(1, -dz)))
                        self.set(cx + dx, y + h, cz + dz, f"{stairs}[facing={FACE[f]},half=bottom]")
                    else:
                        self.set(cx + dx, y + h, cz + dz, block)
            rr -= step
            h += 1
        self.set(cx, y + h, cz, block)
        if top:
            self.set(cx, y + h + 1, cz, top)
        return y + h

    def gable(self, x1, z1, x2, z2, y, axis, stairs, block, overhang=1, wall=None):
        """Stair roof over walls x1..x2, z1..z2, ridge along axis ("x" or "z"), overhanging the walls.
        wall fills the triangular gable ends. Returns the ridge height."""
        if axis == "x":
            lo, hi, run = z1 - overhang, z2 + overhang, range(x1 - overhang, x2 + overhang + 1)
        else:
            lo, hi, run = x1 - overhang, x2 + overhang, range(z1 - overhang, z2 + overhang + 1)
        width = hi - lo + 1
        for i in range((width + 1) // 2):
            for u, face in ((lo + i, "south" if axis == "x" else "east"), (hi - i, "north" if axis == "x" else "west")):
                ridge = lo + i == hi - i
                for v in run:
                    x, z = (v, u) if axis == "x" else (u, v)
                    self.set(x, y + i, z, block if ridge else f"{stairs}[facing={face},half=bottom]")
        if wall:
            ends = (x1, x2) if axis == "x" else (z1, z2)
            wlo, whi = (z1, z2) if axis == "x" else (x1, x2)
            p = self.P(wall)
            for u in range(wlo + 1, whi):
                k = min(u - lo, hi - u)
                for yy in range(y, y + k):
                    for e in ends:
                        x, z = (e, u) if axis == "x" else (u, e)
                        self.set(x, yy, z, p)
        return y + (width - 1) // 2

    def cobwebs(self, x1, y1, z1, x2, y2, z2, chance=0.35, seed=7):
        """Cobwebs in the neglected corners of a space: only in air cells with something solid overhead and
        against a wall, and at least two blocks above the floor, so they are never in anyone's way."""
        n = 0
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for z in range(min(z1, z2), max(z1, z2) + 1):
                for y in range(min(y1, y2), max(y1, y2) + 1):
                    if self.get(x, y, z) not in (None, "minecraft:air"):
                        continue
                    if not self.solid(x, y + 1, z):
                        continue
                    walls = sum(self.solid(x + dx, y, z + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                    if walls == 0 or self.solid(x, y - 1, z) or self.solid(x, y - 2, z):
                        continue
                    if rnd(x * 7 + y, z, seed) < chance * (1.6 if walls >= 2 else 0.6):
                        self.set(x, y, z, "cobweb")
                        n += 1
        return n

    def tiles(self, size):
        """Yields (tx, tz, structure) for each non-empty tile of size x size columns."""
        sx, sy, sz = self.s.size
        buckets = {}                                   # one pass over the blocks, not one per tile
        for (x, y, z), st in self.s.blocks.items():
            tx, tz = x - x % size, z - z % size
            buckets.setdefault((tx, tz), {})[(x - tx, y, z - tz)] = st
        # Land interiors (world.shell_land) are filled in here, a tile at a time, so the checks and passes while
        # generating work on the small shell but the island that gets placed is solid rock all through.
        fills = {}
        for (x, z), f in self._fills.items():
            lx, lz = x - self.x0, z - self.z0
            fills.setdefault((lx - lx % size, lz - lz % size), []).append((lx, lz, f))
        for key in sorted(set(buckets) | set(fills)):
            tx, tz = key
            t = Structure(size=(min(size, sx - tx), sy, min(size, sz - tz)), data_version=self.s.data_version)
            t.blocks = buckets.pop(key, {})
            for lx, lz, (y1, y2, top, bot, block_at) in fills.pop(key, ()):
                for y in range(y1, y2 + 1):
                    k = (lx - tx, y - self.y0, lz - tz)
                    if k not in t.blocks:          # anything dug or built there stays
                        t.blocks[k] = self._state(block_at(lx + self.x0, y, lz + self.z0, top, bot))
            yield tx, tz, t


def shell_land(W, cols, block_at, solid_to=None, top_skin=7, bottom_skin=3):
    """Write a floating landmass as a shell while generating: the surface layers, the underside and every
    column at the edge (the cliffs). The hidden middle is kept out of the generator's memory and filled with
    rock when the tiles are written (World.tiles), so the placed island is solid.

    cols: {(x, z): (top, bottom)} absolute heights (inclusive). block_at(x, y, z, top, bottom) -> state.
    solid_to(x, z) -> a height the column must be solid down to (tunnels, caves, cellars), or None.
    Each column is also kept solid wherever a neighbour's surface or underside is lower/higher, so no step
    in the terrain ever exposes the hollow."""
    n = 0
    for (x, z), (top, bot) in cols.items():
        nb = [cols.get((x + 1, z)), cols.get((x - 1, z)), cols.get((x, z + 1)), cols.get((x, z - 1))]
        if any(c is None for c in nb):
            lo_top, hi_bot = bot, top                   # an edge column: solid all the way (the cliff face)
        else:
            lo_top = min(top - top_skin, min(c[0] for c in nb) - 1)
            hi_bot = max(bot + bottom_skin, max(c[1] for c in nb) + 1)
            if solid_to:
                s = solid_to(x, z)
                if s is not None:
                    lo_top = min(lo_top, s)
        if lo_top <= hi_bot + 1:
            ys = range(bot, top + 1)
        else:
            ys = list(range(lo_top, top + 1)) + list(range(bot, hi_bot + 1))
            W._fills[(x, z)] = (hi_bot + 1, lo_top - 1, top, bot, block_at)
        for y in ys:
            W.set(x, y, z, block_at(x, y, z, top, bot))
            n += 1
    return n


# ----------------------------------------------------------------------------- connecting blocks
_NOT_STURDY = ("stairs", "slab", "fence", "_wall", "pane", "iron_bars", "door", "carpet", "lantern", "iron_chain",
               "torch", "sign", "banner", "button", "pressure_plate", "rod", "candle", "_bed", "chest", "lectern",
               "anvil", "campfire", "cauldron", "leaves", "flower_pot", "potted_", "head", "skull", "scaffolding",
               "ladder", "vine", "bell", "cake", "grindstone", "brewing_stand", "enchanting_table", "amethyst_cluster",
               "_bud", "dripstone", "cobweb", "decorated_pot", "farmland", "snow", "composter", "bamboo", "lily_pad",
               "azalea", "sapling", "rail", "beehive", "observer", "smithing_table", "jukebox", "note_block")
_WALL_NOT = ("_wall_sign", "_wall_banner", "wall_torch", "_wall_head", "_wall_skull", "_wall_hanging_sign", "_wall_fan")


def _base(st):
    return st.split("[", 1)[0].split(":", 1)[-1] if st else ""


def _kind(name):
    if name.endswith("_fence"):
        return "fence"
    if name.endswith("fence_gate"):
        return "gate"
    if name.endswith("_wall") and not name.endswith(_WALL_NOT):
        return "wall"
    if name.endswith("pane") or name == "iron_bars":
        return "pane"
    return None


def _sturdy(name):
    if not name or name in ("air", "cave_air", "water", "lava") or name.endswith(("_flower", "tulip", "grass", "fern")):
        return False
    return not any(k in name for k in _NOT_STURDY)


def connect_all(W):
    """Give every fence, wall, glass pane and iron bar the connections the game would give it, as if each
    had been placed by hand (blocks placed from a structure get no neighbour updates, so they would stay as
    lone posts: fences you can slip between and railings that don't join up)."""
    b = W.s.blocks
    sides = (("north", 0, -1), ("south", 0, 1), ("east", 1, 0), ("west", -1, 0))
    changed = 0
    for (x, y, z), st in list(b.items()):
        name = _base(st)
        k = _kind(name)
        if k is None or k == "gate":
            continue
        props, links = {}, []
        for side, dx, dz in sides:
            n = _base(b.get((x + dx, y, z + dz)))
            nk = _kind(n)
            if k == "fence":
                ok = nk in ("fence", "gate") or _sturdy(n)
            elif k == "wall":
                ok = nk in ("wall", "pane", "gate") or _sturdy(n)
            else:
                ok = nk in ("pane", "wall") or _sturdy(n) or "glass" in n
            links.append(side) if ok else None
            if k == "wall":
                props[side] = "low" if ok else "none"
            else:
                props[side] = "true" if ok else "false"
        if k == "wall":
            straight = links in (["north", "south"], ["east", "west"])
            props["up"] = "false" if straight and _base(b.get((x, y + 1, z))) in ("", "air") else "true"
        state = f"minecraft:{name}[" + ",".join(f"{p}={v}" for p, v in sorted(props.items())) + "]"
        b[(x, y, z)] = W._state(state)
        changed += 1
    return changed
