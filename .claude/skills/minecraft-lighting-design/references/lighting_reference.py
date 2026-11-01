# REFERENCE IMPLEMENTATION of the fixture-lighting pass (see SKILL.md, section 3), from the project this skill
# was extracted from. It expects:
#   W        a world with .get(x, y, z) -> "minecraft:name[props]" or None, .set(x, y, z, state),
#            .solid(x, y, z) -> bool, and .s.blocks {(x, y, z): state} relative to W.x0, W.y0, W.z0
#            (adapt the first loop if your blocks are already absolute)
#   reach    a reachability module with Reach(W).search(start) -> {(x, z, feet_t)} and .water
#            (the minecraft-walkability-testing skill has one)
# Tune DESIGNED (rooms lit by hand), LAWN and target/gap to your build.
"""Light the Citadel the way a real castle is lit, with fixtures rather than glowing blocks set into floors and
ceilings. Every place a player can stand gets enough light to see by (and so that no monster can spawn), and
where a place would be dark the pass adds one fixture that fits where it is:

    under a high ceiling   a lantern hung on an iron chain from the ceiling
    in a low room/passage  a torch on the nearest wall, like a sconce
    paths out of doors     a lamp post on the verge beside the path (lawns are left dark, as at night)

Fixtures are spaced out: a new one is only added where the light estimate is below `target`, and the
estimate counts the fixture just added, so they end up a room's bay apart, not on every block.

Light is estimated (no wall shadowing): level minus distance, as block light falls off in game.
"""
from __future__ import annotations

from collections import defaultdict

import reach

LEVEL = {"sea_lantern": 15, "glowstone": 15, "lantern": 15, "shroomlight": 15, "ochre_froglight": 15,
         "verdant_froglight": 15, "pearlescent_froglight": 15, "jack_o_lantern": 15, "redstone_lamp": 15,
         "redstone_torch": 7, "beacon": 15, "lava": 15, "campfire": 15, "end_rod": 14, "torch": 14,
         "wall_torch": 14, "soul_lantern": 10, "soul_campfire": 10, "soul_torch": 10, "soul_wall_torch": 10,
         "crying_obsidian": 10, "glow_lichen": 7}
# Rooms whose lighting is designed (chandeliers, wall lights): the pass leaves them alone.
# (x1, y1, z1, x2, y2, z2)
DESIGNED = [(-18, 86, -318, 18, 108, -282)]          # the Throne Room
LAWN = ("grass_block", "moss_block", "podzol", "coarse_dirt", "dirt", "rooted_dirt")
SOFT = ("air", "short_grass", "tall_grass", "fern", "large_fern", "dandelion", "poppy", "cornflower", "allium",
        "azure_bluet", "oxeye_daisy", "lily_of_the_valley", "blue_orchid", "pink_petals")


def _name(st):
    return st.split("[", 1)[0].split(":", 1)[-1] if st else "air"


def _level(st):
    n = _name(st)
    if n.endswith("candle"):
        try:
            return 3 * int(st.split("candles=")[1].split(",")[0].split("]")[0])
        except (IndexError, ValueError):
            return 3
    if "lit=false" in st:
        return 0
    return LEVEL.get(n, 0)


def light_all(W, start, zone, target=9, gap=5):
    """zone(x, y, z) -> bool: places to light. Returns how many fixtures were added."""
    grid = defaultdict(list)
    x0, y0, z0 = W.x0, W.y0, W.z0
    for (x, y, z), st in W.s.blocks.items():
        lv = _level(st)
        if lv:
            ax, ay, az = x + x0, y + y0, z + z0
            grid[(ax // 8, az // 8)].append((ax, ay, az, lv))
    print(f"  lighting: {sum(len(v) for v in grid.values())} light sources")

    def estimate(x, t, z):
        best = 0
        for gx in range(x // 8 - 2, x // 8 + 3):
            for gz in range(z // 8 - 2, z // 8 + 3):
                for (sx, sy, sz, lv) in grid.get((gx, gz), ()):
                    if sy < t - 3 or sy > t + 12:
                        continue
                    d = abs(sx - x) + abs(sz - z) + max(0, abs(sy - (t + 1)) - 2)
                    if lv - d > best:
                        best = lv - d
        return best

    def free(x, y, z):
        return _name(W.get(x, y, z)) == "air"

    def solid(x, y, z):
        n = _name(W.get(x, y, z))
        return n != "air" and W.solid(x, y, z) and not any(k in n for k in ("glass", "pane", "leaves", "door",
                                                                            "stairs", "slab"))

    r = reach.Reach(W)
    seen = r.search(start)
    nodes = sorted({(x, int(t), z) for (x, z, t) in seen if zone(x, t, z) and (x, int(t), z) not in r.water},
                   key=lambda p: (p[0] // gap, p[2] // gap, p[0], p[2], p[1]))
    del r
    counts = defaultdict(int)

    def add(x, y, z, kind):
        grid[(x // 8, z // 8)].append((x, y, z, 15 if kind != "torch" else 14))
        counts[kind] += 1

    for (x, t, z) in nodes:
        if estimate(x, t, z) >= target:
            continue
        if any(a[0] <= x <= a[3] and a[1] <= t <= a[4] and a[2] <= z <= a[5] for a in DESIGNED):
            continue
        # Find the ceiling over this place.
        ceil = None
        for y in range(t + 2, t + 16):
            if not free(x, y, z):
                ceil = y if solid(x, y, z) else None
                break
        if ceil is not None and ceil - t >= 5:              # high enough to hang a lantern clear of heads
            low = max(t + 3, ceil - 4)
            for y in range(low + 1, ceil):
                W.set(x, y, z, "iron_chain[axis=y]")
            W.set(x, low, z, "lantern[hanging=true]")
            add(x, low, z, "hanging lantern")
            continue
        if ceil is not None:                                 # a low room or passage: a torch on a wall
            done = False
            for dx, dz, face in ((1, 0, "west"), (-1, 0, "east"), (0, 1, "north"), (0, -1, "south")):
                y = t + 2
                if solid(x + dx, y, z + dz) and free(x, y, z):
                    W.set(x, y, z, f"wall_torch[facing={face}]")
                    add(x, y, z, "torch")
                    done = True
                    break
            if done:
                continue
        if ceil is not None:
            continue
        # Out of doors only paths and paved places are lit, by a lamp post set on the verge beside them.
        floor = _name(W.get(x, t - 1, z))
        if floor in LAWN or estimate(x, t, z) >= target - 4:
            continue
        for r in (1, 2, 3):
            spot = None
            for dx, dz in ((r, 0), (-r, 0), (0, r), (0, -r)):
                px, pz = x + dx, z + dz
                near_door = any("door" in _name(W.get(px + ex, t + ey, pz + ez)) or "gate" in _name(W.get(px + ex, t + ey, pz + ez))
                                for ex in (-2, -1, 0, 1, 2) for ez in (-2, -1, 0, 1, 2) for ey in (0, 1))
                if not near_door and _name(W.get(px, t - 1, pz)) in LAWN and all(_name(W.get(px, y, pz)) in SOFT for y in range(t, t + 4)):
                    spot = (px, pz)
                    break
            if spot:
                px, pz = spot
                W.set(px, t, pz, "andesite_wall")
                W.set(px, t + 1, pz, "andesite_wall")
                W.set(px, t + 2, pz, "lantern")
                add(px, t + 2, pz, "lamp post")
                break
    print(f"  lighting: {dict(counts)} added for {len(nodes)} places")
    return sum(counts.values())
