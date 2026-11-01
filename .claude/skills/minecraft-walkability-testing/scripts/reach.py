"""Can a player walk from spawn to every room? A breadth-first search over a build's blocks.

Moves are what a player can do without tricks: step up half a block, jump up one block (with head room),
drop down up to MAX_FALL blocks onto something, climb ladders and scaffolding, swim, walk through doors.
No diagonal moves, so a bridge whose blocks only touch at their corners counts as broken. Blocks that are
not set are air (the lobby is a void world).

Input is any object with a `blocks` dict {(x, y, z): "minecraft:name[props]"} in absolute coordinates
(see `BlockMap` and `load_build` below), or run it from the command line:

    python reach.py BUILD --start X,Y,Z [--checks checks.json] [--routes "name1;name2" --out routes.json]

BUILD is a layout.json ({"tiles": [{"file", "x", "y", "z"}]}) or one .nbt; checks.json is
[[name, x, feet_y, z], ...]. Needs: pip install nbtlib
"""
from __future__ import annotations

import math
from collections import defaultdict, deque

# Blocks with no collision at all (plants, torches, signs, rails, buttons, plates...).
_OPEN = ("air", "cave_air", "void_air", "structure_void", "light", "short_grass", "tall_grass", "fern",
         "large_fern", "dead_bush", "torch", "wall_torch", "soul_torch", "soul_wall_torch", "redstone_torch",
         "redstone_wall_torch", "redstone_wire", "tripwire", "lever", "rail", "powered_rail", "detector_rail",
         "activator_rail", "sugar_cane", "wheat", "carrots", "potatoes", "beetroots", "sweet_berry_bush",
         "cobweb", "snow", "lily_pad", "seagrass", "tall_seagrass", "kelp", "kelp_plant", "pink_petals",
         "glow_lichen", "nether_portal", "end_portal", "moss_carpet")
_OPEN_SUFFIX = ("_sign", "_button", "_pressure_plate", "_banner", "_sapling", "_tulip", "_flower", "_orchid",
                "_carpet", "_coral", "_coral_fan", "_mushroom", "_roots", "_vines")
_FLOWERS = ("dandelion", "poppy", "allium", "azure_bluet", "oxeye_daisy", "cornflower", "lily_of_the_valley",
            "wither_rose", "torchflower", "sunflower", "lilac", "rose_bush", "peony", "blue_orchid")


def is_open(state: str) -> bool:
    n = state.split("[", 1)[0].split(":", 1)[-1]
    return n in _OPEN or n in _FLOWERS or n.endswith(_OPEN_SUFFIX)

import sys

BODY = 1.8
# Trapdoor kinds used only as openable hatches in your build (a player clicks them open). Others count as
# floors/ledges when closed. Change to suit your palette.
HATCHES = ("dark_oak_trapdoor",)
MAX_FALL = 12
CLIMB = ("ladder", "scaffolding", "water", "vine", "twisting_vines", "weeping_vines")


def _boxes(state: str):
    """Vertical collision extents (lo, hi) of a block within its cell, or None for no collision."""
    name = state.split("[", 1)[0].split(":", 1)[-1]
    props = state[state.index("[") + 1:-1] if "[" in state else ""
    if name in ("lava",):
        return (0.0, 1.0)
    if name.startswith(CLIMB) or name == "iron_door" or name.endswith("_door") or name.endswith("fence_gate"):
        return None
    if is_open(state) or name in ("lantern", "soul_lantern", "iron_chain", "bell", "end_rod", "flower_pot",
                                  "lightning_rod") or name.startswith("potted_") or name.endswith("_candle_cake"):
        return None
    if name.endswith("_slab"):
        return (0.5, 1.0) if "type=top" in props else (0.0, 1.0) if "type=double" in props else (0.0, 0.5)
    if name.endswith("_trapdoor"):
        if "open=true" in props or name in HATCHES:                 # hatches: trapdoors a player opens
            return None
        return (0.8125, 1.0) if "half=top" in props else (0.0, 0.1875)
    if name.endswith(("_fence", "_wall", "fence_gate")) and not name.endswith("_wall_sign"):
        return (0.0, 1.5)
    if name.endswith("_bed"):
        return (0.0, 0.5625)
    if name in ("chest", "trapped_chest", "ender_chest", "lectern"):
        return (0.0, 0.875)
    if name in ("enchanting_table",):
        return (0.0, 0.75)
    if name in ("cake",) or name.endswith("_carpet"):
        return (0.0, 0.5) if name == "cake" else None
    if name.endswith("campfire"):
        return (0.0, 0.4375)
    return (0.0, 1.0)


class BlockMap:
    """The minimal world the checker needs: blocks in absolute coordinates."""
    def __init__(self, blocks):
        self.blocks = blocks


def load_build(path):
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from tiles import blocks as iter_blocks
    return BlockMap({(x, y, z): st for x, y, z, st in iter_blocks(path)})


class Reach:
    def __init__(self, W):
        self.cols = defaultdict(list)        # (x, z) -> [(lo, hi)] absolute heights
        self.climb = defaultdict(set)        # (x, z) -> {y} of climbable cells
        self.stairs = set()                  # (x, y, z) of stair blocks: walked up without jumping
        self.water = set()                   # (x, y, z) of water: swim up through it, never stand on top
        for (ax, ay, az), st in W.blocks.items():
            st = str(st)
            name = st.split("[", 1)[0].split(":", 1)[-1]
            if name.startswith(CLIMB):
                self.climb[(ax, az)].add(ay)
            if name == "water":
                self.water.add((ax, ay, az))
            if name.endswith("_stairs") and "half=top" not in st:
                self.stairs.add((ax, ay, az))
            b = _boxes(st)
            if b:
                self.cols[(ax, az)].append((ay + b[0], ay + b[1]))
        for k in self.cols:
            self.cols[k].sort()
        self.nodes = {}
        for key in set(self.cols) | set(self.climb):
            self.nodes[key] = self._stands(key)

    def clear(self, key, lo, hi):
        for a, b in self.cols.get(key, ()):
            if a < hi - 1e-6 and b > lo + 1e-6:
                return False
        return True

    def _stands(self, key):
        tops = {b for _, b in self.cols.get(key, ())}
        for y in self.climb.get(key, ()):
            tops.add(float(y))
            if (key[0], y, key[1]) not in self.water:
                tops.add(float(y + 1))              # the top of a ladder or scaffolding (not of water)
        return sorted(t for t in tops if self.clear(key, t, t + BODY))

    def node_near(self, x, y, z):
        best = None
        for t in self.nodes.get((x, z), ()):
            if abs(t - y) <= 1.01 and (best is None or abs(t - y) < abs(best - y)):
                best = t
        return best

    def moves(self, x, z, t):
        key = (x, z)
        climb = self.climb.get(key, ())
        for t2 in self.nodes.get(key, ()):              # climbing up and down a ladder / water / scaffolding
            if t2 != t and abs(t2 - t) <= 1.0 and (math.floor(t) in climb or math.floor(t2) in climb
                                                    or math.floor(min(t, t2)) in climb):
                yield x, z, t2
        for t2 in self.nodes.get(key, ()):              # dropping straight down (off a ladder's foot)
            if t - MAX_FALL <= t2 < t - 1.01 and self.clear(key, t2, t):
                yield x, z, t2
        for nx, nz in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            nk = (nx, nz)
            for t2 in self.nodes.get(nk, ()):
                d = t2 - t
                if (d <= 0.6 and d >= -0.6) or (0.6 < d <= 1.0 and (nx, round(t2) - 1, nz) in self.stairs):
                    ok = self.clear(nk, t2, max(t, t2) + BODY) and self.clear(key, t, max(t, t2) + BODY)
                elif 0.6 < d <= 1.25:
                    ok = self.clear(key, t, t2 + BODY + 0.05) and self.clear(nk, t2, t2 + BODY)   # head room to rise to t2
                elif -MAX_FALL <= d < -0.6:
                    ok = self.clear(nk, t2, t + BODY)
                else:
                    ok = False
                if ok:
                    yield nx, nz, t2

    def search(self, start):
        x, y, z = start
        t = self.node_near(x, y, z)
        if t is None:
            raise ValueError(f"no place to stand at {start}")
        seen = {(x, z, t)}
        parent = {(x, z, t): None}
        q = deque([(x, z, t)])
        while q:
            cur = q.popleft()
            for n in self.moves(*cur):
                if n not in seen:
                    seen.add(n)
                    parent[n] = cur
                    q.append(n)
        self.seen = seen
        self.parent = parent
        self.by_col = defaultdict(list)
        for (a, b, c) in seen:
            self.by_col[(a, b)].append(c)
        return seen

    def traps(self, start, show=20):
        """Places you can get into from spawn but cannot walk back out of (a pit, a sunken pool, a ledge).
        Reported in clusters, biggest first."""
        x, y, z = start
        s0 = (x, z, self.node_near(x, y, z))
        rev = defaultdict(list)
        for n in self.seen:
            for m in self.moves(*n):
                if m in self.seen:
                    rev[m].append(n)
        back = {s0}
        q = deque([s0])
        while q:
            cur = q.popleft()
            for n in rev.get(cur, ()):
                if n not in back:
                    back.add(n)
                    q.append(n)
        stuck = self.seen - back
        clusters = defaultdict(list)
        for (a, b, t) in stuck:
            clusters[(a // 6, b // 6, int(t) // 6)].append((a, round(t, 1), b))
        big = sorted(clusters.values(), key=len, reverse=True)
        print(f"reach: {len(stuck)} places you can get into but not back out of, in {len(big)} clusters")
        for c in big[:show]:
            c.sort()
            print(f"  TRAP {len(c):4d} places around {c[len(c) // 2]}")
        return big

    def reached(self, x, y, z, r=1):
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                for t in self.by_col.get((x + dx, z + dz), ()):
                    if abs(t - y) <= 1.01:
                        return True
        return False

    def nearest(self, x, y, z):
        best, bd = None, 1e9
        for (a, b), ts in self.by_col.items():
            if abs(a - x) > 30 or abs(b - z) > 30:
                continue
            for t in ts:
                d = math.dist((a, t, b), (x, y, z))
                if d < bd:
                    best, bd = (a, round(t, 2), b), d
        return best, bd


def check(W, start, checks):
    r = Reach(W)
    seen = r.search(start)
    print(f"reach: {len(seen)} places reachable from spawn")
    fails = []
    for name, x, y, z in checks:
        if r.reached(x, y, z):
            continue
        stand = r.node_near(x, y, z)
        near, d = r.nearest(x, y, z)
        fails.append(name)
        print(f"  UNREACHABLE {name} at ({x}, {y}, {z}){'' if stand is not None else ' [no place to stand there]'}"
              f"; closest reachable {near} ({d:.1f} away)")
    print(f"reach: {len(checks) - len(fails)}/{len(checks)} checkpoints reachable")
    traps = r.traps(start)
    return r, fails, traps


def routes(W, start, stops, out_path, avoid=frozenset()):
    """Walking routes from start through each stop in turn, for driving a real client: a list of legs, each
    a list of [x, feet y, z] cells. Cheapest by effort, not steps: jumps and big drops cost extra, so routes
    keep to paths and stairs; cells in `avoid` (x, z) (portal pads, parkour) are never used."""
    import heapq
    import json
    r = Reach(W)
    legs = []
    cur = start
    for name, x, y, z in stops:
        sx, sy, sz = cur
        t0 = r.node_near(sx, sy, sz)
        src = (sx, sz, t0)
        dist, parent = {src: 0}, {src: None}
        heap = [(0, src)]
        goal = None
        while heap:
            d, node = heapq.heappop(heap)
            if d > dist.get(node, 1e18):
                continue
            nx, nz, nt = node
            if abs(nx - x) <= 1 and abs(nz - z) <= 1 and abs(nt - y) <= 1.01:
                goal = node
                break
            for m in r.moves(*node):
                if (m[0], m[1]) in avoid and (abs(m[0] - x) > 1 or abs(m[1] - z) > 1):
                    continue
                dy = m[2] - nt
                stair = (m[0], round(m[2]) - 1, m[1]) in r.stairs
                cost = 1 + (8 if dy > 0.6 and not stair else 0) + (2 * -dy if dy < -0.6 else 0)
                if m[0] != nx and m[1] != nz:
                    cost += 1
                nd = d + cost
                if nd < dist.get(m, 1e18):
                    dist[m] = nd
                    parent[m] = node
                    heapq.heappush(heap, (nd, m))
        if goal is None:
            print(f"  route: no way to {name}")
            continue
        nodes = []
        n = goal
        while n is not None:
            nodes.append([n[0], n[2], n[1]])
            n = parent[n]
        nodes.reverse()
        legs.append({"name": name, "nodes": nodes})
        cur = (goal[0], math.floor(goal[2]), goal[1])
        print(f"  route to {name}: {len(nodes)} steps")
    with open(out_path, "w") as f:
        json.dump({"start": start, "legs": legs}, f)


def main():
    import argparse
    import json
    ap = argparse.ArgumentParser(description="Reachability check of a Minecraft build")
    ap.add_argument("build")
    ap.add_argument("--start", required=True, help="x,feet_y,z of the spawn")
    ap.add_argument("--checks", help="JSON list of [name, x, feet_y, z]")
    ap.add_argument("--routes", help="names from --checks to walk to, in order, separated by ;")
    ap.add_argument("--avoid", help="JSON list of [x, z] cells routes must not use (portal pads, parkour)")
    ap.add_argument("--out", default="routes.json")
    a = ap.parse_args()
    start = tuple(int(v) for v in a.start.split(","))
    W = load_build(a.build)
    checks = [tuple(c) for c in json.load(open(a.checks))] if a.checks else []
    check(W, start, checks)
    if a.routes:
        by = {c[0]: c for c in checks}
        avoid = {tuple(c) for c in json.load(open(a.avoid))} if a.avoid else frozenset()
        routes(W, start, [by[n] for n in a.routes.split(";")], a.out, avoid=avoid)


if __name__ == "__main__":
    main()
