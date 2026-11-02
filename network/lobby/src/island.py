"""The lobby, generated from scratch (docs/main-island-design.md, docs/citadel-design.md): the main island
with the Sky Spire and its portal arches, York (york.py), Silverstone (circuit.py),
the colossi Steve and Alex (giants.py), the KitPvP Arena after Verona (arena.py), the Spire Quarter (quarter.py), the
SkyWars, BedWars and Anarchy islands, the Crystal Cave; and the Citadel on its own island (citadel*.py).
Writes structure tiles + layout.json for the Network plugin.

    docker run --rm -v "$PWD/network/lobby:/lobby" --entrypoint python local/lobby-designer /lobby/src/island.py
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, "/lobby/src")
from world import World, fbm, rnd, FACE  # noqa: E402
from furniture import Furnisher, DIRS, OPP  # noqa: E402
import citadel  # noqa: E402

Y = 64
W = World(-400, 20, -370, 800, 190, 780)
OUT = Path("/lobby/island")
SPIRE = (0, -4)
claims = []          # (kind, a, b, c, d): areas trees and rocks stay out of
labels = []          # floating text: x, y, z, text, colour
layout = {"labels": labels, "mobs": []}   # mobs: townsfolk and animals the plugin spawns (see Npcs.java)
CHECKS = []          # (name, x, feet y, z): places a player must be able to walk to from spawn


CLAIM_GRID = {}       # (x // 16, z // 16) -> claims touching that cell: claimed() stays fast with thousands


def _index(c, x1, z1, x2, z2):
    claims.append(c)
    for gx in range(int(x1) // 16, int(x2) // 16 + 1):
        for gz in range(int(z1) // 16, int(z2) // 16 + 1):
            CLAIM_GRID.setdefault((gx, gz), []).append(c)


def claim_circle(x, z, r):
    _index(("c", x, z, r), x - r, z - r, x + r, z + r)


def claim_box(x1, z1, x2, z2):
    c = ("b", min(x1, x2), min(z1, z2), max(x1, x2), max(z1, z2))
    _index(c, c[1], c[2], c[3], c[4])


def claimed(x, z):
    for c in CLAIM_GRID.get((x // 16, z // 16), ()):
        if c[0] == "c" and math.hypot(x - c[1], z - c[2]) <= c[3]:
            return True
        if c[0] == "b" and c[1] <= x <= c[3] and c[2] <= z <= c[4]:
            return True
    return False


def mob(kind, x, y, z, yaw=0, name=None, job=None, still=False, baby=False, say=None, n=1, spread=0, seated=False):
    """A villager, golem or animal for the plugin to keep here (checked against the blocks before export).
    seated: a spectator sitting on the seat block at (x, y, z) (the plugin seats it on an invisible marker)."""
    if seated:
        layout["mobs"].append({"type": kind, "x": x + 0.5, "y": y + 0.5, "z": z + 0.5, "yaw": yaw, "still": True,
                               "seated": True, "profession": job or "spectator"})
        return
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
        layout["mobs"].append(m)


def label(x, y, z, text, colour="white"):
    labels.append({"x": x + 0.5, "y": y, "z": z + 0.5, "text": text, "colour": colour})


# ===================================================================== terrain

MAIN_CZ, MAIN_A, MAIN_B = 110, 360, 270        # the main island: a great ellipse south of the Citadel


def edge_r(x, z):
    """Kept for the satellite helpers: the distance from the middle to the edge along (x, z)."""
    f = island_frac(x, z)
    return math.hypot(x, z) / f if f > 0 else 1e9


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


import circuit  # noqa: E402  (its placement is fixed geometry, needed by the terrain)

YORK_DX = 18          # york.py keeps its real-world plan round x -200; the whole city is moved this far east
YORK_X = -200 + YORK_DX

FLATS = [  # x, z, radius, blend, level
    (0, 20, 92, 12, Y),         # the Spire Quarter's ground (later flats win)
    (0, -4, 27, 6, Y),          # spire plaza
    (0, 33, 10, 5, Y),          # spawn terrace
    (-48, 2, 12, 6, Y + 1),     # the Old Well green
    (-58, -30, 10, 4, Y + 1),   # lake banks
    (YORK_X, 40, 108, 8, Y + 1), # York, inside its walls
    (-80, 172, 52, 10, Y),      # the Arena (after Verona)
    (-44, 92, 52, 10, Y),       # level round the Hedge Maze, so nobody steps up onto the hedges
    (-38, -78, 24, 6, Y),       # Steve's plinth
    (38, -78, 24, 6, Y),        # Alex's plinth
]
HILLS = []  # x, z, radius, height


# Rectangular flats: x1, z1, x2, z2, blend, level. The castle plateau matches the castle's footprint
# (moat included), so the ground between it and the Spire plaza slopes down to the plaza naturally.
BOX_FLATS = [circuit.FLAT]


def top_y(x, z):
    h = Y + 1.2 + 3.2 * fbm(x, z, 30, 11) + 1.2 * fbm(x, z, 9, 12) + 4 * max(0.0, fbm(x, z, 80, 13))
    for hx, hz, r, hh in HILLS:
        d = math.hypot(x - hx, z - hz)
        if d < r:
            h += hh * (0.5 + 0.5 * math.cos(math.pi * d / r))
    for x1, z1, x2, z2, blend, level in BOX_FLATS:
        d = math.hypot(max(x1 - x, 0, x - x2), max(z1 - z, 0, z - z2))
        w = 1 - smooth(d / blend)
        h = h * (1 - w) + level * w
    for fx, fz, r, blend, level in FLATS:
        d = math.hypot(x - fx, z - fz)
        w = 1 - smooth((d - r) / blend)
        h = h * (1 - w) + level * w
    # Gentle rise towards the rim, so the edge reads as a cliff top.
    h += 2 * smooth((island_frac(x, z) - 0.82) / 0.18)
    return int(round(h))


UNDER_1 = "stone*5,andesite*2,tuff*1,coal_ore*0.08,copper_ore*0.06"
UNDER_2 = "stone*4,tuff*3,andesite*1,deepslate*1,iron_ore*0.05"
UNDER_3 = "deepslate*3,tuff*2,cobbled_deepslate*1,stone*1"
TOPS = {}


def island_frac(x, z):
    """0 in the middle, 1 at the edge of the main island: a great ellipse with a wavy coast, cut back where it
    faces the Citadel's island (which keeps a sky gap all round)."""
    dx, dz = x / MAIN_A, (z - MAIN_CZ) / MAIN_B
    t = math.atan2(dz, dx)
    e = math.hypot(dx, dz) * (1 + 0.035 * math.sin(3 * t + 0.7) + 0.025 * math.sin(5 * t + 2.1)
                              + 0.02 * math.sin(9 * t + 0.3)) + 0.025 * fbm(x, z, 20, 5)
    ce = citadel.isle_e(x, z)
    cut = (1.10 / ce) ** 8 if ce > 0 else 99
    return max(e, cut)


def land(cx, cz, rfun, depth_max, seed, top_fn, grass="grass_block"):
    """The main island, written as a shell (world.shell_land): surface layers, cliffs and underside, solid
    only where something is dug into it (the Crystal Cave, the Underway)."""
    from world import shell_land
    b1, b2, b3 = W.mix(UNDER_1), W.mix(UNDER_2), W.mix(UNDER_3)
    dirt = W.mix("dirt*6,coarse_dirt*1,rooted_dirt*1")
    cols, spires = {}, []
    for x in range(-MAIN_A - 20, MAIN_A + 21):
        for z in range(MAIN_CZ - MAIN_B - 20, MAIN_CZ + MAIN_B + 21):
            f = island_frac(x - cx, z - cz)
            if f > 1:
                continue
            ty = top_fn(x, z)
            depth = int(depth_max * (1 - f * f) ** 0.6 + 4 * fbm(x, z, 11, seed) + 3)
            cols[(x, z)] = (ty, max(ty - depth, W.y0))
            TOPS[(x, z)] = ty
            if f < 0.85 and rnd(x, z, seed + 7) < 0.0015:
                spires.append((x, z, ty - depth))
        if x % 80 == 0:
            print(f"  land x={x}", flush=True)

    def block_at(x, y, z, top, bot):
        k = top - y
        return grass if k == 0 else dirt if k <= 3 else b1 if k <= 10 else b2 if k <= 22 else b3

    def solid_to(x, z):
        return W.y0 if (-60 <= x <= 12 and -95 <= z <= 26) else None    # the Crystal Cave and the Underway

    print(f"  island rock: {shell_land(W, cols, block_at, solid_to)} blocks in {len(cols)} columns")
    for x, z, b in spires:
        spire_down(x, b, z, 2 + int(rnd(x, z, seed + 8) * 3), 6 + int(rnd(x, z, seed + 9) * 12))


def spire_down(x, y, z, r, length):
    for i in range(length):
        rr = r * (1 - i / length)
        mat = "stone*3,tuff*2,dripstone_block*2" if i < length - 2 else "dripstone_block"
        W.disk(x, y - i, z, rr, mat)
    W.set(x, y - length, z, "pointed_dripstone[vertical_direction=down,thickness=tip]")


def mini_island(cx, cz, ty, r, seed, grass="grass_block"):
    rf = lambda dx, dz: r + 1.2 * math.sin(3 * math.atan2(dz, dx) + seed) + fbm(dx, dz, 5, seed)
    tf = lambda x, z: ty + (1 if fbm(x, z, 6, seed) > 0.4 else 0)
    land_small(cx, cz, rf, r * 2.2 + 4, seed, tf, grass)


def land_small(cx, cz, rfun, depth_max, seed, top_fn, grass):
    b1, b2 = W.mix(UNDER_1), W.mix(UNDER_2)
    for x in range(cx - 30, cx + 31):
        for z in range(cz - 30, cz + 31):
            e = rfun(x - cx, z - cz)
            d = math.hypot(x - cx, z - cz)
            if d > e:
                continue
            ty = top_fn(x, z)
            f = d / e
            depth = int(depth_max * (1 - f * f) ** 0.7 + 2)
            W.set(x, ty, z, grass)
            for k in range(1, depth + 1):
                W.set(x, ty - k, z, "dirt" if k <= 2 else b1 if k <= 7 else b2)
            TOPS[(x, z)] = ty


def ground(x, z):
    return TOPS.get((x, z), Y)


def surface(x, z, st):
    if (x, z) in TOPS:
        W.set(x, ground(x, z), z, st)


PATHS = []           # every path drawn, for audit_paths()
PATH_CELLS = set()   # their cells: nothing may be put on them later (posts, lamps)


def clear_paths():
    """Passes that run after the paths (lamp posts on verges, trees' crowns, corner boards) must not stand on them."""
    n = 0
    for (x, z) in PATH_CELLS:
        g = ground(x, z)
        for y in range(g + 1, g + 6):
            st = W.get(x, y, z) or ""
            if any(k in st for k in ("andesite_wall", "lantern", "_leaves", "dark_oak_fence", "iron_chain")):
                W.set(x, y, z, "air")
                n += 1
    print(f"  cleared {n} things off the paths")


def audit_paths():
    """Walk every path's centre line: report where the surface is not path any more or something blocks it."""
    bad_total = 0
    ALL_MATS = {m.split("*")[0] for _, _, st in PATHS for m in st.split(",")}
    for pts, width, st in PATHS:
        mats = ALL_MATS
        breaks = []
        for (ax, az), (bx, bz) in zip(pts, pts[1:]):
            n = int(max(abs(bx - ax), abs(bz - az))) + 1
            for i in range(n + 1):
                x, z = round(ax + (bx - ax) * i / n), round(az + (bz - az) * i / n)
                if (x, z) not in TOPS:
                    breaks.append((x, z, "off the island"))
                    continue
                g = ground(x, z)
                top = (W.get(x, g, z) or "air").split("[")[0].split(":")[-1]
                above = [(W.get(x, y, z) or "air").split("[")[0].split(":")[-1] for y in (g + 1, g + 2)]
                block = [b for b in above if b not in ("air", "short_grass", "fern", "poppy", "dandelion", "snow", "rail")]
                if block:
                    breaks.append((x, z, "blocked by " + block[0]))
                elif top not in mats:
                    breaks.append((x, z, "surface " + top))
        if breaks:
            bad_total += len(breaks)
            c = {}
            for b in breaks:
                c.setdefault(b[2], []).append(b[:2])
            print(f"  PATH {pts[0]}..{pts[-1]}: " + "; ".join(f"{k} x{len(v)} near {v[len(v) // 2]}" for k, v in c.items()))
    print(f"paths: {len(PATHS)} drawn, {bad_total} centre-line cells broken")


def path(points, width, st):
    p = W.P(st)
    PATHS.append((list(points), width, st))
    for (ax, az), (bx, bz) in zip(points, points[1:]):
        n = int(max(abs(bx - ax), abs(bz - az))) + 1
        for i in range(n + 1):
            x = ax + (bx - ax) * i / n
            z = az + (bz - az) * i / n
            for dx in range(-width, width + 1):
                for dz in range(-width, width + 1):
                    if dx * dx + dz * dz <= width * width + 0.5:
                        xx, zz = round(x + dx), round(z + dz)
                        if (xx, zz) in TOPS:
                            W.set(xx, ground(xx, zz), zz, p)
                            claim_circle(xx, zz, 0.6)
                            PATH_CELLS.add((xx, zz))


# ===================================================================== the Sky Spire, gallery and parkour

def spire():
    cx, cz = SPIRE
    claim_circle(cx, cz, 27)
    # Plaza paving: rings and spokes in pale stone, dark trim.
    for x in range(cx - 26, cx + 27):
        for z in range(cz - 26, cz + 27):
            d = math.hypot(x - cx, z - cz)
            if d > 25.4:
                continue
            a = math.atan2(z - cz, x - cx)
            if d > 24.5:
                st = "polished_deepslate"
            elif abs(d - 21) < 0.5 or abs(d - 13) < 0.5:
                st = "chiseled_quartz_block" if abs(d - 13) < 0.5 else "polished_deepslate"
            elif abs(math.sin(4 * a)) * d < 0.8:
                st = "smooth_quartz"
            else:
                st = W.mix("calcite*3,polished_diorite*2,smooth_stone*1") if d > 13 else W.mix("smooth_quartz*3,calcite*1")
            W.set(x, Y, z, st)
            for y in range(Y + 1, Y + 14):
                W.set(x, y, z, "air")
    # Pedestal: three stepped rings.
    for i, r in enumerate((10, 9, 8)):
        W.disk(cx, Y + 1 + i, cz, r, "polished_deepslate" if i == 0 else "quartz_bricks", ring=1.2 if i < 2 else None)
    W.disk(cx, Y + 3, cz, 8, "smooth_quartz")
    # Shaft: tapering, ribbed, banded, with windows.
    top = Y + 48
    for y in range(Y + 4, top):
        f = (y - Y - 4) / (top - Y - 4)
        r = 6.2 - 1.8 * f
        band = (y - Y) % 8 == 0
        n = int(r) + 2
        for dx in range(-n, n + 1):
            for dz in range(-n, n + 1):
                d = math.hypot(dx, dz)
                if d > r + 0.3:
                    continue
                if d < r - 1.0:
                    W.set(cx + dx, y, cz + dz, "air")
                    continue
                a = math.atan2(dz, dx)
                rib = abs(math.sin(4 * a)) < 0.22
                if band:
                    st = "dark_prismarine"
                elif rib:
                    st = "polished_deepslate"
                elif (y - Y) % 8 in (3, 4, 5) and abs(math.cos(4 * a)) < 0.3:
                    st = "light_blue_stained_glass"
                else:
                    st = W.mix("smooth_quartz*4,calcite*2,quartz_bricks*1")
                W.set(cx + dx, y, cz + dz, st)
    # Lookout platform with a railing, crystal spikes and a glass crown.
    W.disk(cx, top, cz, 8.5, "polished_deepslate")
    W.disk(cx, top, cz, 7.5, "smooth_quartz")
    W.disk(cx, top + 1, cz, 8.5, "quartz_slab[type=bottom]", ring=1.0)
    for i in range(8):
        a = i * math.pi / 4 + math.pi / 8
        x, z = cx + round(8 * math.cos(a)), cz + round(8 * math.sin(a))
        for y in range(top + 1, top + 4):
            W.set(x, y, z, "amethyst_block")
        W.set(x, top + 4, z, "amethyst_cluster[facing=up]")
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            for dz in range(-3, 4):
                d = math.sqrt(dx * dx + dy * dy + dz * dz)
                if 2.3 < d <= 3.3:
                    W.set(cx + dx, top + 5 + dy, cz + dz, "light_blue_stained_glass")
                elif d <= 2.3:
                    W.set(cx + dx, top + 5 + dy, cz + dz, "air")
    W.set(cx, top + 5, cz, "sea_lantern")
    W.box(cx, top + 1, cz, cx, top + 4, cz, "quartz_pillar")
    for y in range(top + 9, top + 13):
        W.set(cx, y, cz, "end_rod[facing=up]")
    layout["lookout"] = {"x": cx + 0.5, "y": top + 1, "z": cz + 4.5}
    label(cx, top + 3, cz + 5, "The Sky Spire", "aqua")


def parkour():
    """Spiral up the outside of the Spire: start at the plaza, checkpoints, finish on the lookout."""
    cx, cz = SPIRE
    steps = []
    a = math.pi / 2          # start south of the Spire, climbing clockwise seen from above
    y = Y + 1
    x0, z0 = cx, cz + 11
    steps.append({"x": x0, "y": y, "z": z0, "kind": "start"})
    W.box(x0 - 1, y, z0 - 1, x0 + 1, y, z0 + 1, "quartz_bricks")
    W.set(x0, y + 1, z0, "light_weighted_pressure_plate")
    pattern = [1, 1, 0]
    colours = ["red", "orange", "yellow", "lime", "light_blue", "blue", "purple", "magenta"]
    i, last = 0, (x0, z0)
    top = Y + 48
    while y < top - 1:
        r = 10.2 - 1.4 * (y - Y) / (top - Y)
        a -= 2.75 / r
        y += pattern[i % 3]
        x, z = cx + round(r * math.cos(a)), cz + round(r * math.sin(a))
        if (x, z) == last:
            continue
        last = (x, z)
        i += 1
        kind = "checkpoint" if i in (24, 48) else "jump"
        steps.append({"x": x, "y": y, "z": z, "kind": kind})
        if kind == "checkpoint":
            W.set(x, y, z, "emerald_block")
            W.set(x, y + 1, z, "heavy_weighted_pressure_plate")
        else:
            W.set(x, y, z, f"{colours[i % len(colours)]}_concrete")
    # The finish: a gold plate where the spiral reaches the lookout.
    fx, fz = cx + round(7 * math.cos(a)), cz + round(7 * math.sin(a))
    steps.append({"x": fx, "y": top, "z": fz, "kind": "finish"})
    W.set(fx, top, fz, "gold_block")
    W.set(fx, top + 1, fz, "light_weighted_pressure_plate")
    # Check every jump is possible: at most 1 up and about 3.2 blocks across.
    for s, t in zip(steps[1:], steps[2:]):
        dist = math.hypot(t["x"] - s["x"], t["z"] - s["z"])
        assert t["y"] - s["y"] <= 1 and dist <= 3.7, f"impossible jump {s} -> {t} ({dist:.1f})"
    layout["parkour"] = steps
    layout["parkour_board"] = {"x": x0 + 4.5, "y": Y + 5.5, "z": z0 + 1.5}
    print(f"  parkour: {len(steps)} steps, top at y={top}")


# Eight portal slots, two on each side of a square round the Spire, each facing out.
SLOTS = []
for side, (ux, uz) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
    for off in (-8, 8):
        tx, tz = -uz, ux
        SLOTS.append({"x": SPIRE[0] + 17 * ux + off * tx, "z": SPIRE[1] + 17 * uz + off * tz, "ux": ux, "uz": uz, "y": Y})


def portal_arch(s):
    x0, z0, ux, uz = s["x"], s["z"], s["ux"], s["uz"]
    tx, tz = -uz, ux
    at = lambda k, m: (x0 + k * tx + m * ux, z0 + k * tz + m * uz)
    for k in range(-3, 4):
        for m in range(-1, 2):
            x, z = at(k, m)
            W.set(x, Y, z, "smooth_quartz" if abs(k) <= 2 else "polished_deepslate")
            for y in range(Y + 1, Y + 11):
                W.set(x, y, z, "air")
    for k in (-3, 3):
        for m in (-1, 0, 1):
            x, z = at(k, m)
            for y in range(Y + 1, Y + 8):
                W.set(x, y, z, "chiseled_deepslate" if y in (Y + 1, Y + 7) else "polished_deepslate" if m else "deepslate_tiles")
        x, z = at(k, 0)
        W.set(x, Y + 8, z, "amethyst_block")
        W.set(x, Y + 9, z, "amethyst_cluster[facing=up]")
    for k in (-2, 2):
        x, z = at(k, 0)
        for y in range(Y + 1, Y + 7):
            W.set(x, y, z, "quartz_pillar")
    for k in range(-3, 4):
        for m in (-1, 0, 1):
            x, z = at(k, m)
            W.set(x, Y + 7, z, "polished_deepslate" if m else "deepslate_tiles")
    for k in (-1, 0, 1):
        x, z = at(k, 0)
        W.set(x, Y + 8, z, "chiseled_quartz_block")
        for y in (Y + 4, Y + 5, Y + 6):
            W.set(x, y, z, "white_stained_glass")
    x, z = at(0, 0)
    W.set(x, Y + 9, z, "amethyst_block")
    W.set(x, Y + 10, z, "end_rod[facing=up]")
    for k in (-1, 1):
        x, z = at(k * 2, 0)
        W.set(x, Y + 6, z, "white_stained_glass")
    for k in (-3, 3):
        for m in (-2, 2):
            x, z = at(k, m)
            W.set(x, Y + 1, z, "polished_deepslate_wall")
            W.set(x, Y + 2, z, "lantern")


def spawn_terrace():
    cx, cz = 0, 34
    claim_circle(cx, cz, 11)
    for x in range(cx - 10, cx + 11):
        for z in range(cz - 6, cz + 11):
            d = math.hypot(x - cx, (z - cz) * 1.2)
            if d > 9.6 or z < cz - 5:
                continue
            for y in range(Y + 1, Y + 3):
                W.set(x, y, z, W.mix("stone_bricks*4,mossy_stone_bricks*1,cracked_stone_bricks*1"))
            W.set(x, Y + 3, z, "polished_andesite" if d > 8 else W.mix("smooth_stone*2,polished_andesite*1"))
            for y in range(Y + 4, Y + 8):
                W.set(x, y, z, "air")
            if 8.6 < d <= 9.6:
                W.set(x, Y + 4, z, "stone_brick_wall")
    # Wide steps down towards the plaza.
    for i in range(3):
        for x in range(cx - 3, cx + 4):
            W.set(x, Y + 3 - i, cz - 6 - i, "stone_brick_stairs[facing=south,half=bottom]")
            for y in range(Y + 4 - i, Y + 7):
                W.set(x, y, cz - 6 - i, "air")
        for x in range(cx - 3, cx + 4):
            W.set(x, Y + 4, cz - 5, "air")
    # Flagpoles and lamps.
    for sx in (-7, 7):
        for y in range(Y + 4, Y + 13):
            W.set(cx + sx, y, cz + 4, "oak_fence" if y > Y + 4 else "andesite_wall")
        for fy in range(Y + 10, Y + 13):
            for fx in range(1, 5):
                W.set(cx + sx + (fx if sx > 0 else -fx), fy, cz + 4, "light_blue_wool" if fy != Y + 11 else "white_wool")
    for sx in (-4, 4):
        W.set(cx + sx, Y + 4, cz - 4, "andesite_wall")
        W.set(cx + sx, Y + 5, cz - 4, "lantern")
    layout["spawn"] = {"x": cx + 0.5, "y": Y + 4, "z": cz + 3.5, "yaw": 180}
    layout["welcome"] = {"x": cx + 0.5, "y": Y + 9.5, "z": cz - 3.5}


# ===================================================================== buildings

CW = {"north": "east", "east": "south", "south": "west", "west": "north"}


def furnish(x1, z1, x2, z2, gy, storeys, door, trim, tavern=False):
    """Rooms that work: fireplace and chimney, kitchen, dining table, stairs up, beds, wardrobe, desk.
    Laid out in local (u, v): u across from the left wall, v inwards from the door wall."""
    F = Furnisher(W)
    inn = OPP[door]
    right = CW[inn]
    w, d = x2 - x1 + 1, z2 - z1 + 1
    corner, Wu, Dv = {"south": ((x1, z2), w, d), "north": ((x2, z1), w, d),
                      "east": ((x2, z2), d, w), "west": ((x1, z1), d, w)}[door]
    ru, iv = DIRS[right], DIRS[inn]
    L = lambda u, v: (corner[0] + u * ru[0] + v * iv[0], corner[1] + u * ru[1] + v * iv[1])
    um = (Wu - 1) // 2
    y = gy + 1
    wood = trim
    # Rug first, so furniture stands on it.
    a, b = L(2, 2), L(Wu - 3, Dv - 3)
    F.rug(a[0], a[1], b[0], b[1], y, "brown" if not tavern else "red", "white" if not tavern else "orange")
    if tavern:
        # Bar along the back: counter, kegs and brewing stands behind, stools in front.
        for u in range(2, Wu - 2):
            x, z = L(u, Dv - 4)
            W.set(x, y, z, f"stripped_{wood}_log[axis={'x' if ru[0] else 'z'}]" if wood != "spruce" else "stripped_spruce_log[axis=" + ('x' if ru[0] else 'z') + "]")
            W.set(x, y + 1, z, f"{wood}_slab[type=bottom]" if u % 3 else "candle[candles=2,lit=true]")
            kx, kz = L(u, Dv - 2)
            W.set(kx, y, kz, f"barrel[facing={door}]")
            W.set(kx, y + 1, kz, f"barrel[facing={door}]" if u % 2 else "brewing_stand")
            sx, sz = L(u, Dv - 5)
            if u % 2 == 0:
                W.set(sx, y, sz, f"{wood}_fence")
                W.set(sx, y + 1, sz, f"{wood}_pressure_plate")
        # Tables in the room, a fireplace on the left wall.
        for u, v in ((3, 2), (Wu - 4, 2), (um, Dv // 2 - 1)):
            x, z = L(u, v)
            F.table(x, y, z, wood, chairs=(right, OPP[right]))
            W.set(x, y + 1, z, "lantern")
        fx, fz = L(1, Dv // 2)
        F.fireplace(fx, y, fz, right, height=3)
        cx_, cz_ = L(0, Dv // 2)
    else:
        # Fireplace on the back wall, opening towards the door; the chimney rises through the wall.
        fx, fz = L(um, Dv - 2)
        F.fireplace(fx, y, fz, door, height=3)
        cx_, cz_ = L(um, Dv - 1)
        # Kitchen counter on the left wall, dining table in the middle.
        kx, kz = L(1, 2)
        F.kitchen(kx, y, kz, right, length=min(4, Dv - 5))
        tx, tz = L(um, Dv // 2)
        F.table(tx, y, tz, wood)
        W.set(tx, y + 1, tz, "lantern")
        px, pz = L(Wu - 2, Dv - 2)
        W.set(px, y, pz, "potted_fern")
        if storeys == 1:
            bx, bz = L(Wu - 2, Dv - 3)
            F.bed(bx, y, bz, inn, "light_blue")
            wx, wz = L(Wu - 2, 2)
            F.wardrobe(wx, y, wz, OPP[right], wood)
    if storeys > 1:
        # Stairs up the right wall, a hole in the floor above them, and a banister.
        sx, sz = L(Wu - 2, 1)
        F.stairs_up(sx, y, sz, inn, 4, wood=wood, clear=2)
        for v in (1, 2, 3):
            hx, hz = L(Wu - 2, v)
            W.set(hx, gy + 4, hz, "air")
            bx, bz = L(Wu - 3, v)
            W.set(bx, gy + 5, bz, f"{wood}_fence")
        # Upstairs: beds against the back wall, wardrobe, desk, chest, bookshelf, rug.
        y2 = gy + 5
        a, b = L(2, 3), L(Wu - 4, Dv - 3)
        F.rug(a[0], a[1], b[0], b[1], y2, "light_gray", "blue" if not tavern else "red")
        beds = [(1, "red"), (3, "yellow")] if not tavern else [(1, "red"), (3, "blue"), (Wu - 5, "green"), (Wu - 3, "yellow")]
        for u, colour in beds:
            bx, bz = L(u, Dv - 3)
            F.bed(bx, y2, bz, inn, colour)
        wx, wz = L(1, 1)
        F.wardrobe(wx, y2, wz, right, wood)
        if not tavern:
            dx, dz = L(um + 1, Dv - 2)
            F.desk(dx, y2, dz, door, wood)
        cx2, cz2 = L(Wu - 3, 1) if not tavern else L(um, Dv - 2)
        W.set(cx2, y2, cz2, f"chest[facing={inn}]")
        W.set(cx2, y2 + 1, cz2, "lantern")
        bx, bz = L(1, Dv // 2)
        W.set(bx, y2, bz, "bookshelf")
        W.set(bx, y2 + 1, bz, "bookshelf")
    return cx_, cz_


def house(x1, z1, w, d, storeys, door, style, sign=None, tavern=False, jetty=False, axis=None, gy=None):
    """A timber house on walls x1..x1+w-1, z1..z1+d-1. door = north/south/east/west wall.
    jetty: each upper storey oversails the street (door) side by one block on corbels, as on the Shambles.
    axis: the roof ridge ("x"/"z"); a ridge running away from the street puts the gable on the street."""
    styles = {
        "tudor": ("dark_oak_log", "white_terracotta*3,calcite*2", "stone_bricks*3,andesite*1", "brick_stairs", "bricks", "dark_oak"),
        "ochre": ("dark_oak_log", "yellow_terracotta*2,white_terracotta*2,calcite*1", "stone_bricks*3,cobblestone*1", "deepslate_tile_stairs", "deepslate_tiles", "spruce"),
        "georgian": ("stripped_dark_oak_log", "bricks*6,granite*1", "smooth_stone*2,stone_bricks*1", "deepslate_tile_stairs", "deepslate_tiles", "dark_oak"),
        "limestone": ("stripped_birch_log", "smooth_sandstone*3,cut_sandstone*2,calcite*1", "stone_bricks*3,andesite*1", "mud_brick_stairs", "mud_bricks", "oak"),
        "oak": ("stripped_oak_log", "white_terracotta*4,calcite*2", "cobblestone*3,mossy_cobblestone*1,stone*2", "spruce_stairs", "spruce_planks", "spruce"),
        "spruce": ("spruce_log", "spruce_planks*4,stripped_spruce_wood*1", "stone_bricks*3,mossy_stone_bricks*1", "deepslate_tile_stairs", "deepslate_tiles", "spruce"),
        "brick": ("dark_oak_log", "bricks*4,granite*1", "cobblestone*2,andesite*2", "dark_oak_stairs", "dark_oak_planks", "dark_oak"),
        "sand": ("stripped_birch_log", "smooth_sandstone*4,birch_planks*1", "cobblestone*2,stone*2", "mud_brick_stairs", "mud_bricks", "birch"),
    }
    log, wall, base, rstairs, rblock, trim = styles[style]
    x2, z2 = x1 + w - 1, z1 + d - 1
    if gy is None:
        gy = max(ground(x, z) for x in range(x1, x2 + 1) for z in range(z1, z2 + 1) if (x, z) in TOPS)
    claim_box(x1 - 2, z1 - 2, x2 + 2, z2 + 2)
    W.box(x1, gy - 3, z1, x2, gy, z2, base)
    top = gy + 4 * storeys
    walls, bases = W.mix(wall), W.mix(base)
    for y in range(gy + 1, top + 1):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                edge = x in (x1, x2) or z in (z1, z2)
                if not edge:
                    W.set(x, y, z, "air")
                    continue
                post = (x in (x1, x2) and (z in (z1, z2) or (z - z1) % 4 == 0)) or (z in (z1, z2) and (x - x1) % 4 == 0)
                if y == gy + 1:
                    W.set(x, y, z, bases)
                elif post:
                    W.set(x, y, z, f"{log}[axis=y]")
                elif (y - gy) % 4 == 0:
                    W.set(x, y, z, f"{log}[axis={'x' if z in (z1, z2) else 'z'}]")
                else:
                    W.set(x, y, z, walls)
    W.box(x1 + 1, gy, z1 + 1, x2 - 1, gy, z2 - 1, f"{trim}_planks")
    for fy in range(gy + 4, top, 4):
        W.box(x1 + 1, fy, z1 + 1, x2 - 1, fy, z2 - 1, f"{trim}_planks")
    jo = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}[door]
    if jetty and storeys > 1:
        # The upper storeys step out over the street: move that wall one block out, floor it, corbel it.
        along = door in ("north", "south")
        line = {"north": z1, "south": z2, "west": x1, "east": x2}[door]
        lo_, hi_ = (x1, x2) if along else (z1, z2)
        for y in range(gy + 4, top + 1):
            for c in range(lo_, hi_ + 1):
                x, z = (c, line) if along else (line, c)
                ox_, oz_ = jo
                if y == gy + 4:
                    W.set(x + ox_, y, z + oz_, f"{log}[axis={'x' if along else 'z'}]")
                    if c not in (lo_, hi_):
                        W.set(x, y, z, f"{trim}_planks")
                    W.set(x + ox_, y - 1, z + oz_, f"{rstairs.replace('brick_stairs', 'dark_oak_stairs').replace('mud_brick_stairs', 'spruce_stairs')}[facing={OPP[door]},half=top]" if (c - lo_) % 2 == 0 else "air")
                else:
                    st0 = W.get(x, y, z)
                    if st0:
                        W.set(x + ox_, y, z + oz_, st0)
                    if c not in (lo_, hi_):
                        W.set(x, y, z, "air" if (y - gy) % 4 else f"{trim}_planks")
    # Windows with sills and shutters, recessed one block.
    for floor in range(storeys):
        y = gy + 2 + 4 * floor
        for side in ("north", "south", "east", "west"):
            along_x = side in ("north", "south")
            fixed = {"north": z1, "south": z2, "west": x1, "east": x2}[side]
            if jetty and storeys > 1 and floor > 0 and side == door:
                fixed += {"north": -1, "south": 1, "west": -1, "east": 1}[side]
            lo, hi = (x1, x2) if along_x else (z1, z2)
            ox, oz = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}[side]
            for c in range(lo + 2, hi - 1, 4):
                if side == door and floor == 0 and abs(c - (lo + hi) // 2) <= 1:
                    continue
                pane = "glass_pane[east=true,west=true]" if along_x else "glass_pane[north=true,south=true]"
                for yy in (y, y + 1):
                    x, z = (c, fixed) if along_x else (fixed, c)
                    W.set(x, yy, z, pane)
                x, z = (c, fixed) if along_x else (fixed, c)
                W.set(x + ox, y - 1, z + oz, f"{trim}_trapdoor[facing={side},half=top,open=false]")
                W.set(x + ox, y, z + oz, ["potted_red_tulip", "potted_poppy", "potted_azure_bluet", "potted_allium"][(c + floor) % 4])
                for k in (-1, 1):
                    sx, sz = (x + k, z) if along_x else (x, z + k)
                    for yy in (y, y + 1):
                        W.set(sx + ox, yy, sz + oz, f"{trim}_trapdoor[facing={side},open=true,half=bottom]")
    # Door, porch and lamp.
    along_x = door in ("north", "south")
    fixed = {"north": z1, "south": z2, "west": x1, "east": x2}[door]
    mid = (x1 + x2) // 2 if along_x else (z1 + z2) // 2
    ox, oz = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}[door]
    dx, dz = (mid, fixed) if along_x else (fixed, mid)
    W.set(dx, gy + 1, dz, f"{trim}_door[half=lower,facing={door},hinge=left]")
    W.set(dx, gy + 2, dz, f"{trim}_door[half=upper,facing={door},hinge=left]")
    W.set(dx + ox, gy, dz + oz, "cobblestone_slab[type=top]")
    for k in (-1, 0, 1):
        px, pz = (dx + k, dz + oz) if along_x else (dx + ox, dz + k)
        W.set(px, gy + 4, pz, f"{trim}_slab[type=bottom]")
    lx, lz = (dx - 1 + ox, dz + oz) if along_x else (dx + ox, dz - 1 + oz)
    W.set(lx, gy + 3, lz, "lantern[hanging=true]")
    if sign:
        sx, sz = (dx + 2 + ox, dz + oz) if along_x else (dx + ox, dz + 2 + oz)
        W.set(sx, gy + 4, sz, f"{trim}_fence")
        W.set(sx, gy + 3, sz, sign)
    # Furniture, then the roof, then the chimney from the fireplace up through the roof.
    cx_, cz_ = furnish(x1, z1, x2, z2, gy, storeys, door, trim, tavern)
    axis = axis or ("x" if w >= d else "z")
    rx1, rz1, rx2, rz2 = x1, z1, x2, z2
    if jetty and storeys > 1:
        rx1, rz1 = min(x1, x1 + jo[0]), min(z1, z1 + jo[1])
        rx2, rz2 = max(x2, x2 + jo[0]), max(z2, z2 + jo[1])
    ridge = W.gable(rx1, rz1, rx2, rz2, top + 1, axis, rstairs, rblock, overhang=1, wall=wall)
    for y in range(gy + 4, ridge + 3):
        W.set(cx_, y, cz_, W.mix("bricks*4,stone_bricks*1"))
    W.set(cx_, ridge + 3, cz_, "campfire[lit=true,signal_fire=false]")
    return gy


def windmill(cx, cz):
    gy = ground(cx, cz)
    claim_circle(cx, cz, 7)
    for y in range(gy - 2, gy + 14):
        r = 4.2 - 0.12 * max(0, y - gy)
        W.disk(cx, y, cz, r, W.mix("stone_bricks*3,cobblestone*2,mossy_cobblestone*1"), ring=1.2)
        if y > gy:
            W.disk(cx, y, cz, r - 1.2, "air")
    W.disk(cx, gy, cz, 3.2, "spruce_planks")
    W.disk(cx, gy + 7, cz, 2.7, "spruce_planks")
    for y in (gy + 4, gy + 9):
        W.set(cx + 4, y, cz, "glass_pane[north=true,south=true]")
        W.set(cx, y, cz - 4, "glass_pane[east=true,west=true]")
    W.set(cx - 4, gy + 1, cz, "air")
    W.set(cx - 4, gy + 2, cz, "air")
    W.cone(cx, gy + 14, cz, 3.8, "spruce_planks", "spruce_stairs", step=0.7, top="lightning_rod")
    # Sails on the east face: four arms of white wool on spruce frames.
    hx, hy = cx + 4, gy + 13
    W.set(hx, hy, cz, "spruce_log[axis=x]")
    W.set(hx + 1, hy, cz, "spruce_log[axis=x]")
    for k in range(1, 9):
        for dy, dz in ((k, 0), (-k, 0), (0, k), (0, -k)):
            W.set(hx + 1, hy + dy, cz + dz, "spruce_fence")
        for dy, dz in ((k, 1), (-k, -1), (-1, k), (1, -k)):
            if k > 1:
                W.set(hx + 1, hy + dy, cz + dz, "white_wool")
        for dy, dz in ((k, 2), (-k, -2), (-2, k), (2, -k)):
            if k > 2:
                W.set(hx + 1, hy + dy, cz + dz, "white_wool")


def market_stall(x, z, facing, a, b, goods):
    ox, oz = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}[facing]
    tx, tz = -oz, ox
    gy = ground(x, z)
    for k in (-2, 2):
        for m in (0, 2):
            for y in range(gy + 1, gy + 4):
                W.set(x + k * tx - m * ox, y, z + k * tz - m * oz, "spruce_fence")
    for k in range(-2, 3):
        for m in range(-1, 3):
            W.set(x + k * tx - m * ox, gy + 4, z + k * tz - m * oz, a if k % 2 == 0 else b)
        W.set(x + k * tx + ox, gy + 3, z + k * tz + oz, (a if k % 2 == 0 else b).replace("_wool", "_carpet"))
    for k in (-1, 0, 1):
        W.set(x + k * tx, gy + 1, z + k * tz, "barrel[facing=up]")
        W.set(x + k * tx, gy + 2, z + k * tz, goods[(k + 1) % len(goods)])


def lamp(x, z, h=3, post="stone_brick_wall"):
    gy = ground(x, z)
    for y in range(gy + 1, gy + h + 1):
        W.set(x, y, z, post)
    W.set(x, gy + h + 1, z, "lantern")
    claim_circle(x, z, 1)


# ===================================================================== zones

def lake_and_falls():
    lx, lz = -58, -30
    claim_circle(lx, lz, 11)
    for x in range(lx - 10, lx + 11):
        for z in range(lz - 10, lz + 11):
            d = math.hypot(x - lx, (z - lz) * 1.2)
            if d > 8.5 + fbm(x, z, 4, 31):
                continue
            depth = 1 + int(3 * (1 - d / 9))
            for y in range(Y + 1 - depth, Y + 1):
                W.set(x, y, z, "water")
            W.set(x, Y - depth, z, W.mix("sand*2,gravel*2,clay*1"))
            for y in range(Y + 1, Y + 4):
                W.set(x, y, z, "air")
            if rnd(x, z, 77) < 0.05:
                W.set(x, Y + 1, z, "lily_pad")
    # A shelving shore one block down from the meadow all round, so anyone who wades in can step out.
    for x in range(lx - 12, lx + 13):
        for z in range(lz - 12, lz + 13):
            d = math.hypot(x - lx, (z - lz) * 1.2)
            if (x, z) in TOPS and W.get(x, Y, z) != "minecraft:water" and d <= 11.5:
                near = any(W.get(x + ox, Y, z + oz) == "minecraft:water" for ox in (-1, 0, 1) for oz in (-1, 0, 1))
                if near and ground(x, z) > Y:
                    for y in range(Y + 1, ground(x, z) + 1):
                        W.set(x, y, z, "air")
                    W.set(x, Y, z, "sand" if rnd(x, z, 78) < 0.5 else "grass_block")
                    TOPS[(x, z)] = Y
    # The stream north to the cliff, and the waterfall off the edge.
    x = lx
    for z in range(lz - 8, -158, -1):
        if (x, z) not in TOPS:
            break
        for dx in (0, 1):
            W.set(x + dx, Y, z, "water")
            W.set(x + dx, Y - 1, z, "gravel")
            for y in range(Y + 1, Y + 3):
                W.set(x + dx, y, z, "air")
        for dx in (-1, 2):
            if (x + dx, z) in TOPS:
                W.set(x + dx, Y, z, "mossy_cobblestone" if rnd(x, z, dx) < 0.3 else "grass_block")
        claim_box(x - 2, z - 1, x + 3, z + 1)
        x += 1 if fbm(x, z, 9, 4) > 0.35 else -1 if fbm(x, z, 9, 4) < -0.35 else 0
    label(lx, Y + 4, lz, "Moonlit Lake", "aqua")


class _ShiftWorld:
    """The world as seen from a plan drawn somewhere else: every coordinate moved by dx, dz."""
    def __init__(self, w, dx, dz):
        self.w, self.dx, self.dz = w, dx, dz

    def set(self, x, y, z, st):
        self.w.set(x + self.dx, y, z + self.dz, st)

    def get(self, x, y, z):
        return self.w.get(x + self.dx, y, z + self.dz)

    def solid(self, x, y, z):
        return self.w.solid(x + self.dx, y, z + self.dz)

    def box(self, x1, y1, z1, x2, y2, z2, st):
        self.w.box(x1 + self.dx, y1, z1 + self.dz, x2 + self.dx, y2, z2 + self.dz, st)

    def disk(self, cx, y, cz, r, st, ring=None):
        self.w.disk(cx + self.dx, y, cz + self.dz, r, st, ring=ring)

    def gable(self, x1, z1, x2, z2, y, axis, stairs, block, overhang=1, wall=None):
        return self.w.gable(x1 + self.dx, z1 + self.dz, x2 + self.dx, z2 + self.dz, y, axis, stairs, block, overhang=overhang, wall=wall)

    def mix(self, text):
        return self.w.mix(text)

    def P(self, st):
        return self.w.P(st)


class _ShiftTops:
    def __init__(self, tops, dx, dz):
        self.t, self.dx, self.dz = tops, dx, dz

    def __contains__(self, c):
        return (c[0] + self.dx, c[1] + self.dz) in self.t

    def __iter__(self):
        return ((x - self.dx, z - self.dz) for (x, z) in self.t)


class _ShiftChecks:
    def __init__(self, dx, dz):
        self.dx, self.dz = dx, dz

    def append(self, c):
        CHECKS.append((c[0], c[1] + self.dx, c[2], c[3] + self.dz))


class Shifted:
    """This module's building helpers for a district whose plan keeps its own coordinates (york.py)."""
    def __init__(self, mod, dx, dz):
        self.dx, self.dz = dx, dz
        self.W = _ShiftWorld(W, dx, dz)
        self.TOPS = _ShiftTops(TOPS, dx, dz)
        self.CHECKS = _ShiftChecks(dx, dz)
        self.Furnisher = Furnisher

    def ground(self, x, z):
        return ground(x + self.dx, z + self.dz)

    def label(self, x, y, z, text, colour="white"):
        label(x + self.dx, y, z + self.dz, text, colour)

    def mob(self, kind, x, y, z, **kw):
        mob(kind, x + self.dx, y, z + self.dz, **kw)

    def claim_circle(self, x, z, r):
        claim_circle(x + self.dx, z + self.dz, r)

    def house(self, x1, z1, *a, **kw):
        return house(x1 + self.dx, z1 + self.dz, *a, **kw)

    def market_stall(self, x, z, *a, **kw):
        market_stall(x + self.dx, z + self.dz, *a, **kw)

    def lamp(self, x, z, **kw):
        lamp(x + self.dx, z + self.dz, **kw)


def well_green():
    """The Old Well on its green between the Spire and York: its ladder goes down to the Crystal Cave."""
    cx, cz = -48, 2
    claim_circle(cx, cz, 9)
    for x in range(cx - 9, cx + 10):
        for z in range(cz - 9, cz + 10):
            if (x, z) in TOPS and math.hypot(x - cx, z - cz) <= 9.4:
                surface(x, z, W.mix("cobblestone*3,stone_bricks*2,andesite*1,gravel*1,mossy_cobblestone*1"))
    # The old well in the middle of the square: a ladder goes down to the crystal cave.
    gy = ground(cx, cz)
    W.walls(cx - 1, gy + 1, cz - 1, cx + 1, gy + 1, cz + 1, "mossy_cobblestone")
    for x, z in ((cx - 1, cz - 1), (cx + 1, cz - 1), (cx - 1, cz + 1), (cx + 1, cz + 1)):
        W.box(x, gy + 2, z, x, gy + 3, z, "oak_fence")
    W.box(cx - 1, gy + 4, cz - 1, cx + 1, gy + 4, cz + 1, "spruce_slab[type=bottom]")
    W.set(cx, gy + 3, cz, "iron_chain")
    for y in range(Y - 14, gy + 1):
        W.set(cx, y, cz, "air")
        W.set(cx, y, cz + 1, "mossy_cobblestone")
        W.set(cx, y, cz - 1, "mossy_cobblestone")
        W.set(cx + 1, y, cz, "mossy_cobblestone")
        W.set(cx - 1, y, cz, "mossy_cobblestone")
    for y in range(Y - 14, gy + 1):
        W.set(cx, y, cz, "ladder[facing=north]")
    layout["well"] = {"x": cx, "z": cz}
    for x, z in ((cx - 9, cz - 9), (cx + 9, cz - 9), (cx - 9, cz + 9), (cx + 9, cz + 9)):
        lamp(x, z, post="spruce_fence")
    label(cx, Y + 6, cz, "The Old Well", "green")


def airship():
    """Moored off the east cliff: a striped balloon, a wooden hull, a mooring tower and a gangplank."""
    mx, mz = head(1, 0.06, inset=4)     # mooring tower on the east cliff
    sx, sy, sz = mx + 18, Y + 14, mz    # ship centre (deck height)
    gy = ground(mx, mz) if (mx, mz) in TOPS else Y
    for y in range(gy + 1, sy + 1):
        W.disk(mx, y, mz, 1.6, "spruce_planks" if y % 4 else "stripped_spruce_log", ring=0.8)
        W.set(mx, y, mz, "ladder[facing=west]" if False else "air")
    W.disk(mx, sy, mz, 2.6, "spruce_planks")
    W.box(mx, gy + 1, mz, mx, sy, mz, "scaffolding")          # climb it; the top is level with the deck
    for y in (gy + 1, gy + 2):                                # a doorway on the island side
        W.set(mx - 1, y, mz, "air")
    for dz in (-1, 0, 1):                                     # a railing round the platform
        W.set(mx - 2, sy + 1, mz + dz, "spruce_fence")
    for dx in (-1, 0, 1):
        W.set(mx + dx, sy + 1, mz - 2, "spruce_fence")
        W.set(mx + dx, sy + 1, mz + 2, "spruce_fence")
    for x in range(mx + 1, sx - 4):
        W.set(x, sy, mz, "spruce_slab[type=top]")
        W.set(x, sy + 1, mz - 1, "spruce_fence")
        W.set(x, sy + 1, mz + 1, "spruce_fence")
    # Hull: 18 long, tapered at both ends.
    for x in range(sx - 9, sx + 10):
        half = 3 if abs(x - sx) < 6 else 2 if abs(x - sx) < 8 else 1
        for z in range(sz - half, sz + half + 1):
            for y in range(sy - 3, sy + 1):
                depth = sy - y
                if abs(z - sz) <= half - (1 if depth >= 2 else 0):
                    edge = abs(z - sz) == half - (1 if depth >= 2 else 0)
                    W.set(x, y, z, "dark_oak_planks" if edge or y < sy else "spruce_planks")
            W.set(x, sy + 1, sz - half, "dark_oak_fence")
            W.set(x, sy + 1, sz + half, "dark_oak_fence")
    W.box(sx - 3, sy + 1, sz - 1, sx + 2, sy + 3, sz + 1, "spruce_planks")
    W.box(sx - 2, sy + 1, sz, sx + 1, sy + 2, sz, "air")
    W.set(sx + 10, sy - 1, sz, "dark_oak_fence")
    for dy in (-1, -2, -3):                                   # the rudder, under the stern (clear of the gangplank)
        for dz in (-1, 0, 1) if dy > -3 else (0,):
            W.set(sx - 10, sy - 1 + dy, sz + dz, "oak_planks")
    # Balloon: an ellipsoid with red and white stripes, ropes down to the hull.
    by = sy + 10
    for dx in range(-13, 14):
        for dy in range(-6, 7):
            for dz in range(-6, 7):
                e = (dx / 13) ** 2 + (dy / 5.5) ** 2 + (dz / 5.5) ** 2
                if 0.78 < e <= 1.0:
                    W.set(sx + dx, by + dy, sz + dz, "red_wool" if (dx // 3) % 2 else "white_wool")
    for dx in (-6, 6):
        for dz in (-2, 2):
            for y in range(sy + 2, by - 4):
                W.set(sx + dx, y, sz + dz, "iron_chain")
    label(sx, by + 8, sz, "Airship (racing)", "yellow")
    CHECKS.append(("airship deck", sx + 5, sy + 1, sz))


def royal_avenue():
    """From the Spire plaza north to the Citadel's viaduct: a broad paved avenue lined with lamps and trees."""
    hx, hz = head(0, -1, inset=3)
    for z in range(-31, hz - 1, -1):
        for x in range(-4, 5):
            if (x, z) in TOPS:
                surface(x, z, "polished_andesite" if abs(x) < 4 and (x + z) % 2 else "stone_bricks" if abs(x) < 4 else "polished_andesite")
                for y in range(ground(x, z) + 1, ground(x, z) + 6):
                    W.set(x, y, z, "air")
        claim_box(-7, z, 7, z)
        if z % 8 == 0 and z > hz + 3:
            for x in (-6, 6):
                if (x, z) in TOPS:
                    g = ground(x, z)
                    W.box(x, g + 1, z, x, g + 2, z, "andesite_wall")
                    W.set(x, g + 3, z, "redstone_torch[lit=true]")                 # keeps the lamp above lit
                    W.set(x, g + 4, z, "redstone_lamp[lit=true]")
                    W.set(x, g + 5, z, "stone_brick_slab[type=bottom]")
        elif z % 8 == 4 and z > hz + 3:
            for x in (-7, 7):
                if (x, z) in TOPS:
                    g = ground(x, z)
                    for y in range(g + 1, g + 5):
                        W.set(x, y, z, "spruce_log")
                    for dy in range(3, 8):
                        W.disk(x, g + dy, z, max(0.6, 2.4 - abs(dy - 4.5) * 0.6), "spruce_leaves[persistent=true]")
    label(0, Y + 6, -40, "To the Citadel", "gold")
    citadel.build(W, Y, label, (hx, hz), ground(hx, hz))


def head(dx, dz, inset=6):
    """A bridgehead on the main island: walk out from the middle along (dx, dz) to the last land, back off inset."""
    n = math.hypot(dx, dz)
    last = None
    for r in range(20, 600):
        x, z = round(dx / n * r), round(dz / n * r)
        if (x, z) in TOPS and island_frac(x, z) <= 1:      # the main island only, not a satellite
            last = r
    r = last - inset
    return round(dx / n * r), round(dz / n * r)


def connect_fences(cells):
    """Fences placed in a structure don't connect by themselves; set their sides so rails have no gaps."""
    for (x, y, z) in cells:
        st = W.get(x, y, z)
        if not st or not st.endswith("_fence"):
            continue
        sides = []
        for d, (ox, oz) in (("north", (0, -1)), ("south", (0, 1)), ("east", (1, 0)), ("west", (-1, 0))):
            n = W.get(x + ox, y, z + oz)
            if n and (n.endswith("_fence") or (W.solid(x + ox, y, z + oz) and "slab" not in n and "stairs" not in n)):
                sides.append(f"{d}=true")
        if sides:
            W.set(x, y, z, f"{st}[{','.join(sides)}]")


def bridge(a, b, width=2, wood="spruce", rail=("spruce_fence",), beam="stripped_spruce_log", ends=None):
    """A continuous deck from land point a to land point b (x, z): every cell within `width` of the centre
    line, so diagonal bridges have no corner gaps; the surface follows half-block slabs (no step higher
    than half a block), railings two blocks high above the deck on both sides, lanterns, a gentle sag."""
    (ax, az), (bx, bz) = a, b
    L = math.hypot(bx - ax, bz - az)
    ux, uz = (bx - ax) / L, (bz - az) / L

    def edge(t0, step):
        """Height (feet) and position along the line of the last land before the gap, from one end."""
        t, last = t0, None
        while 0 <= t <= 1:
            x, z = round(ax + (bx - ax) * t), round(az + (bz - az) * t)
            if (x, z) in TOPS:
                last = (ground(x, z) + 1, t)
            elif last is not None:
                break
            t += step
        return last or (ground(round(ax), round(az)) + 1, t0)

    (ya, ta), (yb, tb) = edge(0.0, 0.5 / L), edge(1.0, -0.5 / L)
    if ends:
        ya, yb = ends
    sag = min(2.0, (tb - ta) * L / 25)
    deck, rails = {}, {}
    for x in range(int(min(ax, bx)) - width - 3, int(max(ax, bx)) + width + 4):
        for z in range(int(min(az, bz)) - width - 3, int(max(az, bz)) + width + 4):
            t = ((x - ax) * ux + (z - az) * uz) / L
            if not 0 <= t <= 1:
                continue
            d = abs((x - ax) * uz - (z - az) * ux)
            u = min(1.0, max(0.0, (t - ta) / max(tb - ta, 1e-6)))   # level with each edge, a gentle sag between
            s = round((ya + (yb - ya) * u - sag * math.sin(math.pi * u)) * 2) / 2
            if d <= width + 0.5:
                deck[(x, z)] = (s, t)
            elif d <= width + 1.5:
                rails[(x, z)] = (s, t)
    fences = []
    top, bottom = f"{wood}_slab[type=top]", f"{wood}_slab[type=bottom]"
    for (x, z), (s, t) in deck.items():
        if (x, z) in TOPS:
            g = ground(x, z)
            if g + 1 >= s - 0.5:
                continue                                      # on land at deck height: walk on the ground
            for y in range(g + 1, math.floor(s)):            # land lower than the deck: an embankment, so the
                W.set(x, y, z, "stone_bricks")               # deck never stands above the ground you step onto
        k = math.floor(s)
        if s == k:
            W.set(x, k - 1, z, top)
        else:
            W.set(x, k, z, bottom)
        for y in range(k + (1 if s > k else 0), k + 4):
            if not W.solid(x, y, z):
                W.set(x, y, z, "air")
    for (x, z), (s, t) in rails.items():
        if (x, z) in deck or (x, z) in TOPS:
            continue
        y = math.ceil(s)
        W.set(x, y - 1, z, beam)
        for i, r in enumerate(rail):
            W.set(x, y + i, z, r)
            fences.append((x, y + i, z))
        step = int(t * L)
        if step % 7 == 3 and abs(((x - ax) * uz - (z - az) * ux)) > 0:
            W.set(x, y + len(rail), z, "lantern")
    connect_fences(fences)
    return deck


SKY_HEAD = BED_HEAD = ANARCHY_HEAD = None


def plaza_disk(cx, cz, r, mat):
    for x in range(cx - r, cx + r + 1):
        for z in range(cz - r, cz + r + 1):
            if math.hypot(x - cx, z - cz) <= r + 0.3 and (x, z) in TOPS:
                surface(x, z, mat)


def skywars():
    """A hub island off the north-east cliff, with four cage islands round it, all joined by bridges."""
    global SKY_HEAD
    hx, hz, hy = 265, -120, Y + 2
    mini_island(hx, hz, hy, 13, 39)
    claim_circle(hx, hz, 15)
    plaza_disk(hx, hz, 5, W.mix("polished_andesite*3,stone_bricks*2"))
    W.box(hx, ground(hx, hz) + 1, hz, hx, ground(hx, hz) + 4, hz, "quartz_pillar")
    W.set(hx, ground(hx, hz) + 5, hz, "sea_lantern")
    isles = [(297, -120, Y + 3, 9), (265, -152, Y + 5, 9), (239, -144, Y + 1, 9), (291, -146, Y + 4, 8)]
    for i, (x, z, y, r) in enumerate(isles):
        mini_island(x, z, y, r, 40 + i)
        claim_circle(x, z, r + 2)
        gy = ground(x, z)
        # Glass cage on a pedestal, a loot chest, and a small tree.
        W.set(x, gy + 1, z, "polished_andesite")
        W.walls(x - 1, gy + 2, z - 1, x + 1, gy + 5, z + 1, "glass")
        W.box(x - 1, gy + 6, z - 1, x + 1, gy + 6, z + 1, "glass")
        W.set(x + 3, gy + 1, z + 3, "chest[facing=south]")
        tx, tz = x - 4, z + 3
        if (tx, tz) in TOPS:
            g = ground(tx, tz)
            for yy in range(g + 1, g + 5):
                W.set(tx, yy, tz, "oak_log")
            for dx in range(-2, 3):
                for dz in range(-2, 3):
                    for dy in range(3, 6):
                        if abs(dx) + abs(dz) + abs(dy - 4) <= 3 and not (dx == 0 and dz == 0 and dy < 5):
                            W.set(tx + dx, g + dy, tz + dz, "oak_leaves[persistent=true]")
        # Bridge from the hub to this island, landing a few blocks inside each shore.
        n = math.hypot(x - hx, z - hz)
        ux, uz = (x - hx) / n, (z - hz) / n
        bridge((round(hx + ux * 8), round(hz + uz * 8)), (round(x - ux * (r - 3)), round(z - uz * (r - 3))))
    SKY_HEAD = head(hx, hz)
    n = math.hypot(hx - SKY_HEAD[0], hz - SKY_HEAD[1])
    ux, uz = (hx - SKY_HEAD[0]) / n, (hz - SKY_HEAD[1]) / n
    bridge(SKY_HEAD, (round(hx - ux * 9), round(hz - uz * 9)), width=2)
    label(hx, ground(hx, hz) + 9, hz, "SkyWars Archipelago", "aqua")
    CHECKS.append(("skywars hub", hx + 6, ground(hx + 6, hz) + 1, hz))
    for i, (x, z, y, r) in enumerate(isles):
        CHECKS.append((f"skywars isle {i}", x + 2, ground(x + 2, z) + 1, z))


def bedwars():
    """A centre island off the south-east cliff with a diamond generator, four team islands round it."""
    global BED_HEAD
    cx, cz = 235, 370
    mini_island(cx, cz, Y + 2, 11, 70)
    claim_circle(cx, cz, 13)
    plaza_disk(cx, cz, 4, "polished_diorite")
    gy = ground(cx, cz)
    W.box(cx - 1, gy + 1, cz - 1, cx + 1, gy + 1, cz + 1, "diamond_block")
    W.set(cx, gy + 2, cz, "end_rod[facing=up]")
    teams = [("red", 265, 370), ("blue", 235, 340), ("lime", 207, 386), ("yellow", 241, 394)]
    for i, (c, x, z) in enumerate(teams):
        mini_island(x, z, Y + 1, 9, 60 + i)
        claim_circle(x, z, 11)
        g = ground(x, z)
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                if (x + dx, z + dz) in TOPS:
                    W.set(x + dx, ground(x + dx, z + dz), z + dz, f"{c}_concrete" if max(abs(dx), abs(dz)) == 3 else f"{c}_wool")
        W.set(x, g + 1, z, f"{c}_bed[part=foot,facing=north]")
        W.set(x, g + 1, z - 1, f"{c}_bed[part=head,facing=north]")
        W.set(x + 2, g + 1, z + 2, "iron_block")
        W.set(x + 2, g + 2, z + 2, "heavy_weighted_pressure_plate")
        for k in range(-2, 3):                     # a tent behind the bed
            W.set(x - 4, g + 1, z + k, f"{c}_wool")
            W.set(x - 4, g + 2, z + k, f"{c}_wool")
            W.set(x - 3, g + 3, z + k, f"{c}_wool")
        n = math.hypot(x - cx, z - cz)
        ux, uz = (x - cx) / n, (z - cz) / n
        bridge((round(cx + ux * 7), round(cz + uz * 7)), (round(x - ux * 6), round(z - uz * 6)), width=1,
               wood="smooth_quartz", rail=(f"{c}_stained_glass", f"{c}_stained_glass"), beam=f"{c}_concrete")
    BED_HEAD = head(cx, cz)
    n = math.hypot(cx - BED_HEAD[0], cz - BED_HEAD[1])
    ux, uz = (cx - BED_HEAD[0]) / n, (cz - BED_HEAD[1]) / n
    bridge(BED_HEAD, (round(cx - ux * 7), round(cz - uz * 7)), width=2, wood="smooth_quartz",
           rail=("white_stained_glass", "white_stained_glass"), beam="white_concrete")
    label(cx, gy + 8, cz, "BedWars Sky Camp", "red")
    CHECKS.append(("bedwars centre", cx + 3, ground(cx + 3, cz) + 1, cz))
    for c, x, z in teams:
        CHECKS.append((f"bedwars {c}", x + 1, ground(x + 1, z + 1) + 1, z + 1))


def anarchy():
    """Ruins on a scorched island off the north-west cliff, reached by an old stone bridge."""
    global ANARCHY_HEAD
    cx, cz = -265, -120
    rf = lambda dx, dz: 18 + 2 * math.sin(4 * math.atan2(dz, dx)) + 2 * fbm(dx, dz, 4, 90)
    tf = lambda x, z: Y - 1 + int(2 * fbm(x, z, 5, 91))
    land_small(cx, cz, rf, 22, 92, tf, "netherrack")
    claim_circle(cx, cz, 20)
    for x in range(cx - 22, cx + 23):
        for z in range(cz - 22, cz + 23):
            if (x, z) in TOPS:
                n = rnd(x, z, 93)
                surface(x, z, "blackstone" if n < 0.25 else "basalt[axis=y]" if n < 0.4 else "soul_sand" if n < 0.48 else "magma_block" if n < 0.53 else "netherrack")
                g = ground(x, z)
                if n < 0.03:
                    W.set(x, g + 1, z, "soul_campfire[lit=true]")
    # A ruined tower, broken off at different heights, with a way in.
    for y in range(Y - 2, Y + 16):
        for dx in range(-5, 6):
            for dz in range(-5, 6):
                d = math.hypot(dx, dz)
                if 4 < d <= 5.2:
                    a = math.atan2(dz, dx)
                    broken_at = Y + 4 + int(12 * (0.5 + 0.5 * math.sin(2 * a + 1)) * rnd(dx, dz, 94) ** 0.3)
                    if y <= broken_at and rnd(dx, y, dz) > 0.08:
                        W.set(cx + dx, y, cz + dz, W.mix("cracked_stone_bricks*3,mossy_stone_bricks*2,blackstone*2,cracked_polished_blackstone_bricks*2"))
    g = ground(cx + 5, cz)
    for dz in (-1, 0, 1):
        for y in range(g + 1, g + 4):
            W.set(cx + 4, y, cz + dz, "air")
            W.set(cx + 5, y, cz + dz, "air")
    ANARCHY_HEAD = head(cx, cz)
    n = math.hypot(cx - ANARCHY_HEAD[0], cz - ANARCHY_HEAD[1])
    ux, uz = (cx - ANARCHY_HEAD[0]) / n, (cz - ANARCHY_HEAD[1]) / n
    bridge(ANARCHY_HEAD, (round(cx - ux * 14), round(cz - uz * 14)), width=2, wood="cobblestone",
           rail=("cobblestone_wall", "cobblestone_wall"), beam="cracked_stone_bricks")
    label(cx, Y + 18, cz, "Anarchy Ruins", "dark_red")
    CHECKS.append(("anarchy ruins", cx + 2, ground(cx + 2, cz) + 1, cz))


def crystal_cave():
    """A hollow under the town side of the island, reached down the old well."""
    cx, cy, cz = -30, Y - 13, 4
    a, b, c = 22, 6, 13
    lights = 0
    for dx in range(-a - 1, a + 2):
        for dy in range(-b - 1, b + 2):
            for dz in range(-c - 1, c + 2):
                e = (dx / a) ** 2 + (dy / b) ** 2 + (dz / c) ** 2 + 0.15 * fbm(dx + dy, dz, 5, 33)
                x, y, z = cx + dx, cy + dy, cz + dz
                if e <= 1.0:
                    W.set(x, y, z, "air")
                elif e <= 1.35 and W.get(x, y, z) is not None:
                    n = rnd(x, y, z)
                    W.set(x, y, z, "amethyst_block" if n < 0.3 else "calcite" if n < 0.45 else "smooth_basalt" if n < 0.55 else W.get(x, y, z))
                    if n > 0.985:
                        W.set(x, y, z, "sea_lantern")
                        lights += 1
    # Crystals on the floor, a pool, and the hidden chamber at the east end.
    for dx in range(-a, a + 1):
        for dz in range(-c, c + 1):
            x, z = cx + dx, cz + dz
            for y in range(cy - b, cy + 1):
                if W.get(x, y, z) == "minecraft:air" and W.solid(x, y - 1, z):
                    n = rnd(x, z, 34)
                    if n < 0.06:
                        W.set(x, y, z, "amethyst_cluster[facing=up]")
                    elif n < 0.1:
                        W.set(x, y, z, "large_amethyst_bud[facing=up]")
                    elif math.hypot(dx + 8, dz) < 4:
                        W.set(x, y, z, "water")
                    break
    # The well's shaft comes down through the cave's roof: continue its ladder down a stone pillar to the floor.
    wx, wz = layout["well"]["x"], layout["well"]["z"]
    top = max((y for y in range(Y - 30, Y + 1) if (W.get(wx, y, wz) or "").startswith("minecraft:ladder")), default=Y - 14)
    lowest = min(y for y in range(Y - 30, top + 1) if (W.get(wx, y, wz) or "").startswith("minecraft:ladder"))
    floor_y = next((y for y in range(lowest - 1, Y - 40, -1) if W.solid(wx, y, wz) and not W.solid(wx, y + 1, wz)
                    and y < cy), None)
    if floor_y is not None:
        for y in range(floor_y + 1, top + 1):
            W.set(wx, y, wz, "ladder[facing=north]")
            W.set(wx, y, wz + 1, "mossy_cobblestone")
    hx, hz = cx + a - 3, cz
    W.box(hx - 1, cy - 2, hz - 1, hx + 1, cy - 2, hz + 1, "gold_block")
    W.set(hx, cy - 1, hz, "enchanting_table")
    W.set(hx + 1, cy - 1, hz + 1, "chest[facing=west]")
    W.set(hx - 1, cy - 1, hz - 1, "bookshelf")
    layout["secret"] = {"x": hx + 0.5, "y": cy + 1, "z": hz + 0.5}
    CHECKS.append(("crystal cave chamber", hx - 1, cy - 1, hz + 1))
    print(f"  cave: {lights} lights")


# ===================================================================== nature

def castle_grounds():
    """Orchards and flower terraces on the slopes either side of the castle's grand stair."""
    F = Furnisher(W)
    n = 0
    for x in list(range(-36, -12, 6)) + list(range(14, 38, 6)):
        for z in range(-40, -24, 5):
            if (x, z) not in TOPS or claimed(x, z) or math.hypot(x, z + 4) < 29:
                continue
            g = ground(x, z)
            if W.get(x, g, z) not in ("minecraft:grass_block", None):
                continue
            for y in range(g + 1, g + 4):
                W.set(x, y, z, "oak_log")
            for dx in range(-2, 3):
                for dz in range(-2, 3):
                    for dy in range(2, 5):
                        if abs(dx) + abs(dz) + abs(dy - 3) <= 3 and not (dx == 0 and dz == 0 and dy < 4):
                            leaf = "flowering_azalea_leaves[persistent=true]" if rnd(x + dx, dy, z + dz) < 0.25 else "oak_leaves[persistent=true]"
                            W.set(x + dx, g + dy, z + dz, leaf)
            for dx, dz in ((2, 0), (-2, 0)):
                if (x + dx, z + dz) in TOPS and not claimed(x + dx, z + dz):
                    W.set(x + dx, ground(x + dx, z + dz) + 1, z + dz, ["rose_bush[half=lower]", "peony[half=lower]"][n % 2])
                    W.set(x + dx, ground(x + dx, z + dz) + 2, z + dz, ["rose_bush[half=upper]", "peony[half=upper]"][n % 2])
            claim_circle(x, z, 3)
            n += 1
    print(f"  orchard trees: {n}")


def trees():
    n = 0
    for gx in range(-MAIN_A, MAIN_A + 1, 7):
        for gz in range(MAIN_CZ - MAIN_B, MAIN_CZ + MAIN_B + 1, 7):
            x = gx + int(rnd(gx, gz, 1) * 5) - 2
            z = gz + int(rnd(gx, gz, 2) * 5) - 2
            if (x, z) not in TOPS or claimed(x, z):
                continue
            d = island_frac(x, z)
            if d > 0.9 or rnd(x, z, 3) < 0.45:
                continue
            g = ground(x, z)
            if W.get(x, g, z) != "minecraft:grass_block":
                continue
            kind = "spruce" if z < -30 else "cherry" if x < -20 and z > 10 else "birch" if rnd(x, z, 4) < 0.35 else "oak"
            h = 5 + int(rnd(x, z, 5) * 3) + (3 if kind == "spruce" else 0)
            for y in range(g + 1, g + h + 1):
                W.set(x, y, z, f"{kind}_log")
            leaves = f"{kind}_leaves[persistent=true]"
            if kind == "spruce":
                for i in range(h - 1):
                    r = 2.6 * (1 - i / (h - 1)) + 0.4
                    if i % 2 == 0:
                        W.disk(x, g + 3 + i, z, r, leaves)
                        W.set(x, g + 3 + i, z, "spruce_log")
                W.set(x, g + h + 1, z, leaves)
            else:
                rr = 2.8 if kind != "cherry" else 3.4
                for dx in range(-4, 5):
                    for dy in range(-2, 4):
                        for dz in range(-4, 5):
                            dd = math.sqrt(dx * dx + dz * dz + (dy * 1.4) ** 2)
                            if dd <= rr and not (dx == 0 and dz == 0 and dy < 2) and rnd(x + dx, dy, z + dz) > 0.08:
                                if W.get(x + dx, g + h - 1 + dy, z + dz) is None:
                                    W.set(x + dx, g + h - 1 + dy, z + dz, leaves)
            claim_circle(x, z, 2)
            n += 1
    # Grass, flowers, bushes and boulders on open ground.
    flowers = ["poppy", "dandelion", "cornflower", "azure_bluet", "oxeye_daisy", "allium", "lily_of_the_valley"]
    for (x, z), g in list(TOPS.items()):
        if claimed(x, z) or W.get(x, g, z) != "minecraft:grass_block" or W.get(x, g + 1, z) is not None:
            continue
        r = rnd(x, z, 6)
        if r < 0.10:
            W.set(x, g + 1, z, "short_grass")
        elif r < 0.13:
            W.set(x, g + 1, z, flowers[int(rnd(x, z, 7) * len(flowers))])
        elif r < 0.135:
            W.disk(x, g + 1, z, 1.2, "azalea_leaves[persistent=true]")
        elif r < 0.137:
            W.disk(x, g + 1, z, 1.3, "mossy_cobblestone*2,cobblestone*1,andesite*1")
            W.set(x, g + 2, z, "mossy_cobblestone")
    print(f"  trees: {n}")


FALLING = ("sand", "red_sand", "gravel", "suspicious_sand", "suspicious_gravel", "anvil", "dragon_egg")


def support_falling_blocks():
    """Sand, gravel and concrete powder fall the moment anything updates them. Any that ended up over air
    (a path laid over a hollow floor, a hollow figure) gets a solid block under it, so nothing caves in."""
    n = 0
    x0, y0, z0 = W.x0, W.y0, W.z0
    for (x, y, z), st in list(W.s.blocks.items()):
        name = str(st).split("[", 1)[0].split(":", 1)[-1]
        if name in FALLING or name.endswith("concrete_powder"):
            ax, ay, az = x + x0, y + y0, z + z0
            below = W.get(ax, ay - 1, az)
            if below is None or below == "minecraft:air" or below.split("[")[0].endswith(("water", "lava")):
                W.set(ax, ay - 1, az, "stone" if name != "sand" else "sandstone")
                n += 1
    print(f"  supported {n} sand/gravel blocks that were over air")


def fill_small_pits():
    """A last safety pass: any place you can drop into but not walk out of that is only one to three cells
    big (a gap between grandstand columns, a corner between walls) has its floor raised to its lowest
    neighbour's, so nobody is ever stuck in it."""
    import reach
    r = reach.Reach(W)
    r.search((0, 68, 37))
    import io
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        clusters = r.traps((0, 68, 37), show=0)
    n = 0
    for c in clusters:
        if len(c) > 3:
            continue
        for (x, t, z) in c:
            tops = []
            for nx, nz in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                ts = [tt for tt in r.nodes.get((nx, nz), ()) if t <= tt <= t + 30]
                if ts:
                    tops.append(min(ts))
            if not tops:
                continue
            fill_to = int(math.ceil(min(tops))) - 1
            below = W.get(x, int(t) - 1, z) or "minecraft:stone"
            for y in range(int(t), fill_to + 1):
                W.set(x, y, z, below)
            n += 1
    print(f"  filled {n} small pits")


# ===================================================================== build it

def main():
    print("terrain")
    land(0, 0, edge_r, 44, 1, top_y)
    print("spire and gallery")
    spire()
    for s in SLOTS:
        portal_arch(s)
    layout["portals"] = SLOTS
    parkour()
    spawn_terrace()
    print("zones")
    lake_and_falls()
    royal_avenue()
    well_green()
    I = sys.modules[__name__]
    print("york")
    import york
    york.build(Shifted(I, YORK_DX, 0))
    print("silverstone")
    circuit_at, circuit_wing = circuit.build(I)
    print("the colossi")
    import giants
    giants.build(I)
    import arena
    arena.build(I)
    airship()
    skywars()
    bedwars()
    anarchy()
    crystal_cave()
    import citadel_below
    citadel_below.link_to_main(W, label, CHECKS)          # the Underway's last stretch, into the Crystal Cave
    print("paths")
    stone = "dirt_path*5,coarse_dirt*1,gravel*1"
    path([(-25, -4), (-40, 0)], 2, stone)            # plaza to the Old Well
    path([(-54, 4), (-66, 26), (YORK_X + 104, 40)], 3, stone)  # on to York, Micklegate Bar
    # To Silverstone: it meets the track just before the Wing (the pit building stands on the straight beyond).
    ex, ez = circuit_at(-84 * 2, circuit_wing * 6)
    path([(25, -4), (60, -4), (78, 10), (round(ex), round(ez))], 3, stone)
    label(round(ex), Y + 4, round(ez), "Silverstone - follow the track to the start line", "yellow")
    path([(0, 46), (0, 172)], 4, "polished_andesite*3,stone_bricks*2")   # the south avenue
    path([(-4, 172), (-33, 172)], 3, stone)                # to the Arena's east gate
    path([(16, -18), (40, -32)] + [SKY_HEAD], 2, stone)        # to the SkyWars bridge
    path([(16, 12), (36, 40), (60, 170), (66, 290), (165, 340)] + [BED_HEAD], 2, stone)   # round the circuit to BedWars
    path([(-16, -18), (-40, -40)] + [ANARCHY_HEAD], 2, stone)  # to the anarchy bridge
    path([(0, 22), (0, 27)], 2, "polished_andesite")    # spawn steps to the plaza
    import quarter
    quarter.build(I)
    circuit.fan_camp(I)
    castle_grounds()
    trees()
    quarter.railway(I)
    import lighting
    fx1, fz1, fx2, fz2 = circuit.FLAT[:4]
    on_circuit = lambda x, z: fx1 <= x <= fx2 and fz1 <= z <= fz2      # a race track is not lit with posts
    import arena as _ar
    in_arena = lambda x, z: ((x - _ar.CX) / (_ar.A + 3)) ** 2 + ((z - _ar.CZ) / (_ar.B + 3)) ** 2 <= 1   # lit by braziers
    lighting.light_all(W, (0, 68, 37), lambda x, y, z: not on_circuit(x, z) and not in_arena(x, z))
    clear_paths()
    audit_paths()
    fill_small_pits()
    support_falling_blocks()
    from world import connect_all
    print(f"  connected {connect_all(W)} fences, walls, panes and bars")
    print(f"blocks: {len(W.s.blocks)}")
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("island_*.nbt"):
        f.unlink()
    tiles = []
    for tx, tz, t in W.tiles(56):
        name = f"island_{tx // 56}_{tz // 56}"
        t.save(OUT / f"{name}.nbt")
        tiles.append({"file": name, "x": W.x0 + tx, "y": W.y0, "z": W.z0 + tz})
    layout["tiles"] = tiles
    layout["bounds"] = {"x1": W.x0, "y1": W.y0, "z1": W.z0, "x2": W.x0 + W.s.size[0] - 1, "y2": W.y0 + W.s.size[1] - 1, "z2": W.z0 + W.s.size[2] - 1}
    layout["border"] = 1000
    import citadel as _c
    import citadel_farm
    layout["mobs"] = citadel_farm.settle(W, layout["mobs"] + _c.MOBS)
    (OUT / "layout.json").write_text(json.dumps(layout, indent=1))
    print(f"wrote {len(tiles)} tiles and layout.json")
    if "noreach" not in sys.argv:
        import reach
        for name, (x, z) in (("old well", (-44, 2)), ("south avenue", (0, 120))):
            CHECKS.append((name, x, ground(x, z) + 1, z))
        reach.check(W, (0, 68, 37), CHECKS + citadel.CHECKS)
        if "routes" in sys.argv:
            want = sys.argv[sys.argv.index("routes") + 1].split(";")
            allc = {c[0]: c for c in CHECKS + citadel.CHECKS}
            avoid = set()
            for pt in SLOTS:                          # game portal pads (stepping on one sends you to a game)
                tx, tz = -pt["uz"], pt["ux"]
                for k in range(-3, 4):
                    for m in range(-1, 2):
                        avoid.add((pt["x"] + k * tx + m * pt["ux"], pt["z"] + k * tz + m * pt["uz"]))
            for st in layout.get("parkour", []):             # and a margin round every parkour step: brushing
                for ox in (-1, 0, 1):                           # the start plate starts the course
                    for oz in (-1, 0, 1):
                        avoid.add((st["x"] + ox, st["z"] + oz))
            start = (0, 68, 37)
            if "from" in sys.argv:
                start = tuple(int(v) for v in sys.argv[sys.argv.index("from") + 1].split(","))
            reach.routes(W, start, [allc[w] for w in want], "/lobby/routes.json", avoid=avoid)
    if "render" in sys.argv:
        from mcstructure_mcp.assets import Assets
        from mcstructure_mcp.render import Renderer
        Path("/lobby/renders").mkdir(exist_ok=True)
        r = Renderer(Assets())
        def crop(x1, z1, x2, z2, y1=None, y2=None):
            y1 = W.y0 if y1 is None else y1
            y2 = W.y0 + W.s.size[1] - 1 if y2 is None else y2
            return W.s.crop(((x1 - W.x0, y1 - W.y0, z1 - W.z0), (x2 - W.x0, y2 - W.y0, z2 - W.z0)))
        jobs = sys.argv[2:] or ["island"]
        if "island" in jobs:
            for view in ("se", "nw"):
                img = r.iso(W.s, scale=4, yaw={"se": 0, "nw": 180}[view])
                img.save(f"/lobby/renders/island-{view}.png")
                print("render", view, img.size)
        if "castle" in jobs:
            c = crop(-112, -336, 112, -110, Y - 2)
            r.iso(c, scale=7, yaw=0).save("/lobby/renders/castle-se.png")
            # Plan cut-aways of the whole castle at ground level, then the upper ward and tower floors.
            r.iso(crop(-66, -250, 66, -170, Y + 11, Y + 19), scale=6, yaw=0).save("/lobby/renders/citadel-middle-plan.png")
            r.iso(crop(-106, -316, 106, -138, Y + 1, Y + 9), scale=4, yaw=0).save("/lobby/renders/citadel-outer-plan.png")
            for fl, name in ((86, "keep-0-ground"), (110, "keep-1-royal"), (118, "keep-2-library"), (126, "keep-3-ballroom")):
                r.iso(crop(-31, -321, 31, -265, fl, fl + 6), scale=8, yaw=0).save(f"/lobby/renders/{name}.png")
            r.iso(crop(-20, -175, 20, -110, Y - 30, Y + 40), scale=6, yaw=0).save("/lobby/renders/citadel-approach.png")
            r.iso(c, scale=7, yaw=180).save("/lobby/renders/castle-nw.png")
            print("castle renders done")
        if "town" in jobs:
            r.iso(crop(-82, -22, -28, 26, Y - 2), scale=8, yaw=0).save("/lobby/renders/town-se.png")
            r.iso(crop(-63, -16, -53, -6, Y, Y + 4), scale=24, yaw=0).save("/lobby/renders/house-ground.png")
            r.iso(crop(-63, -16, -53, -6, Y, Y + 8), scale=24, yaw=0).save("/lobby/renders/house-upper.png")
            r.iso(crop(-75, -5, -63, 9, Y, Y + 4), scale=20, yaw=0).save("/lobby/renders/tavern-ground.png")
            print("town renders done")


if __name__ == "__main__":
    main()
