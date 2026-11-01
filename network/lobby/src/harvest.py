"""Harvest Hollow: Survival #1's lobby world, rebuilt to the plan of the surveyed survival lobby.

data/survival1-plan.json is a survey taken with a client walking the reference lobby (2026-11-02): for every
second column in x, z -56..56, the height of the top surface and the block on top. From it this script takes
the layout - the ground and plaza levels, paths, water, the jump-in pit, the footprint and height of every
building and tree - and builds each one with its own walls, timber framing, windows, roofs and trees. Then it
puts the lobby's features where the survey found them: spawn, info board, NPCs, quests, crates, the
"Start Your Adventure" pit (jump in: a random spot in the wild) and the mineshaft down to the public mine.

    docker run --rm -v "$PWD/network/lobby:/lobby" --entrypoint python local/lobby-designer /lobby/src/harvest.py
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter, deque
from pathlib import Path

sys.path.insert(0, "/lobby/src")
import spawnkit as K  # noqa: E402
from world import World, rnd  # noqa: E402
import island as I  # noqa: E402

G = 86                         # the ground (stand at 87)
OUT = Path("/lobby/survival-spawn")
PLAN = Path("/lobby/data/survival1-plan.json")
STEP = 2

TREE_TOPS = ("green_wool", "lime_terracotta", "green_concrete_powder", "oak_leaves", "spruce_leaves", "moss_block")
HILL_TOPS = ("grass_block", "short_grass", "dirt", "coarse_dirt", "fern")
PAVING = {"mud_bricks": "mud_bricks", "packed_mud": "packed_mud", "light_gray_concrete_powder": "light_gray_concrete",
          "andesite": "andesite", "stone": "stone", "spruce_planks": "spruce_planks", "spruce_slab": "spruce_planks",
          "polished_andesite_stairs": "polished_andesite", "mud_brick_slab": "mud_bricks", "jungle_stairs": "jungle_planks",
          "grass_block": "grass_block", "dirt": "coarse_dirt", "coarse_dirt": "coarse_dirt", "gravel": "gravel"}


def roof_block(top):
    t = top or ""
    if "red" in t:
        return "red_concrete" if "concrete" in t else "red_wool" if "wool" in t else "red_nether_bricks"
    if "brown" in t:
        return "brown_terracotta"
    if "nether" in t:
        return "nether_bricks"
    if "spruce" in t:
        return "spruce_planks"
    if "stone" in t or "andesite" in t or "gray" in t:
        return "stone_bricks"
    return "dark_oak_planks"


def load_plan():
    raw = json.load(open(PLAN))
    plan = {}
    for k, (h, top) in raw.items():
        x, z = map(int, k.split(","))
        plan[(x, z)] = (h, top)
    # Columns the survey could not read ("air", "?"): take the most common neighbour.
    for (x, z), (h, top) in list(plan.items()):
        if top in ("air", "void_air", "?"):
            nb = [plan.get((x + dx, z + dz)) for dx, dz in ((2, 0), (-2, 0), (0, 2), (0, -2))]
            nb = [n for n in nb if n and n[1] not in ("air", "void_air", "?")]
            if nb:
                plan[(x, z)] = (round(sum(n[0] for n in nb) / len(nb)), Counter(n[1] for n in nb).most_common(1)[0][0])
    return plan


def kind(h, top):
    if top == "water" or "seagrass" in top:
        return "water"
    if top == "barrier":
        return "pit"
    if h <= G:
        return "ground"
    if h <= 90:
        return "plaza"
    if top in TREE_TOPS or top in HILL_TOPS or "leaves" in top:
        return "tree"                                   # canopies: grassy and wool tops above the ground
    return "building"


def components(plan, want):
    seen, out = set(), []
    for c, (h, top) in plan.items():
        if c in seen or kind(h, top) != want:
            continue
        comp, q = [], deque([c])
        seen.add(c)
        while q:
            x, z = q.popleft()
            comp.append((x, z))
            for nb in ((x + STEP, z), (x - STEP, z), (x, z + STEP), (x, z - STEP)):
                if nb in plan and nb not in seen and kind(*plan[nb]) == want:
                    seen.add(nb)
                    q.append(nb)
        out.append(comp)
    return out


def cells(c):
    x, z = c
    return [(x + a, z + b) for a in range(STEP) for b in range(STEP)]


def build_ground(W, plan):
    rock = W.mix("stone*4,andesite*2,tuff*1")
    grass = W.mix("grass_block*6,podzol*1,moss_block*1")
    path = W.mix("dirt_path*3,coarse_dirt*2,packed_mud*1,rooted_dirt*1")
    cols = {}
    for c, (h, top) in plan.items():
        for (x, z) in cells(c):
            cols[(x, z)] = (h, top)
            I.TOPS[(x, z)] = G
    for (x, z), (h, top) in cols.items():
        k = kind(h, top)
        e = max(abs(x), abs(z)) / 57
        depth = int(14 + 26 * (1 - e * e) + 3 * rnd(x, z, 5))
        for y in range(G - depth, G - 3):
            if y < G - 12 and not (x % 7 == 0 or z % 7 == 0 or y == G - depth):
                continue                                           # hollow underneath, with ribs
            W.set(x, y, z, rock)
        for y in range(G - 3, G):
            W.set(x, y, z, "dirt")
        if k == "water":
            for y in range(G - 2, G + 1):
                W.set(x, y, z, "water")
            W.set(x, G - 3, z, W.mix("sand*2,gravel*1,clay*1"))
            if rnd(x, z, 9) < 0.04:
                W.set(x, G + 1, z, "lily_pad")
        elif k == "plaza":
            for y in range(G, h):
                W.set(x, y, z, W.mix("stone_bricks*3,cobbled_deepslate*1"))
            W.set(x, h, z, PAVING.get(top, "packed_mud") if top not in TREE_TOPS else "moss_block")
            I.TOPS[(x, z)] = h
        elif top in ("dirt", "coarse_dirt", "packed_mud", "mud_bricks", "gravel", "dirt_path", "rooted_dirt", "spruce_planks", "jungle_stairs"):
            W.set(x, G, z, path if top not in ("spruce_planks", "jungle_stairs") else "spruce_planks")
        else:
            W.set(x, G, z, grass)
            if k == "ground" and top in ("short_grass", "fern") and rnd(x, z, 3) < 0.5:
                W.set(x, G + 1, z, top)


def build_buildings(W, plan):
    walls = W.mix("stripped_spruce_wood*2,white_terracotta*2,pale_oak_planks*1")
    base = W.mix("cobbled_deepslate*2,deepslate_bricks*2,stone_bricks*1")
    n = 0
    for comp in components(plan, "building"):
        if len(comp) < 2:
            continue
        n += 1
        top_of = {}
        for c in comp:
            h, top = plan[c]
            for cell in cells(c):
                top_of[cell] = (min(h, G + 30), top)
        lowest_roof = min(h for h, t in top_of.values())
        eave = max(G + 4, min(lowest_roof - 1, G + 9))
        for (x, z), (h, top) in top_of.items():
            edge = any((x + dx, z + dz) not in top_of for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            W.set(x, G, z, "spruce_planks")
            rb = roof_block(top)
            nb_min = min([top_of.get((x + dx, z + dz), (eave, ""))[0] for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))])
            for y in range(G + 1, h + 1):
                if y == h or (y > eave and y >= nb_min):
                    W.set(x, y, z, rb)                             # roof: the surface and its edges, closed
                elif edge and y <= eave:
                    post = (x + z) % 4 == 0
                    if y <= G + 2:
                        W.set(x, y, z, base)
                    elif post or (y - G) % 4 == 0:
                        W.set(x, y, z, "dark_oak_log")
                    elif (y - G) % 4 in (2,) and (x * 3 + z) % 3 == 0:
                        W.set(x, y, z, "glass_pane")
                    else:
                        W.set(x, y, z, walls)
                elif edge and y > eave:
                    W.set(x, y, z, "dark_oak_planks")              # gable / upper wall
                elif y == eave + 1 and not edge:
                    W.set(x, y, z, "spruce_planks")                # a ceiling under the roof space
        xs = [x for x, z in top_of]
        zs = [z for x, z in top_of]
        I.claim_box(min(xs), min(zs), max(xs), max(zs))
    print(f"  buildings: {n}")


def build_trees(W, plan):
    n = 0
    for comp in components(plan, "tree"):
        n += 1
        top_of = {}
        for c in comp:
            h, top = plan[c]
            for cell in cells(c):
                top_of[cell] = (h, top)
        cx = round(sum(x for x, z in top_of) / len(top_of))
        cz = round(sum(z for x, z in top_of) / len(top_of))
        hmax = max(h for h, t in top_of.values())
        trunk_top = max(G + 3, hmax - 3)
        trunks = [(cx, cz)]
        if len(top_of) > 120:                             # a big canopy stands on several trunks
            pts = sorted(top_of)
            trunks += [pts[len(pts) // 4], pts[3 * len(pts) // 4]]
        for tx, tz in trunks:
            for y in range(G + 1, trunk_top + 1):
                W.disk(tx, y, tz, 1.4 if (len(top_of) > 60 and y < G + 6) else 0.9, "dark_oak_wood" if y < G + 4 else "oak_wood")
            for k in range(6):                            # crooked branches out to the canopy
                a = k * 1.05 + tx
                for r in range(1, 5):
                    W.set(round(tx + r * math.cos(a)), trunk_top - 3 + r // 2, round(tz + r * math.sin(a)), "oak_wood")
        for (x, z), (h, top) in top_of.items():
            leaf = top if top in ("green_wool", "lime_terracotta", "green_concrete_powder") else "oak_leaves[persistent=true]"
            thick = 2 + (1 if math.hypot(x - cx, z - cz) < 4 else 0)
            for y in range(max(G + 5, h - thick), h + 1):
                W.set(x, y, z, leaf if (x + y + z) % 5 else "lime_terracotta")
        I.claim_circle(cx, cz, 3)
    print(f"  trees: {n}")


def build_hills(W, plan):
    for comp in components(plan, "hill"):
        for c in comp:
            h, top = plan[c]
            for (x, z) in cells(c):
                for y in range(G, h):
                    W.set(x, y, z, "dirt")
                W.set(x, h, z, "grass_block")
                I.TOPS[(x, z)] = h


def npc(x, y, z, yaw, title, job, say, desc="Click to open this NPC"):
    I.mob("villager", x - 0.5, y, z - 0.5, yaw=yaw, name=title, job=job, still=True, say=say)
    I.layout["mobs"][-1]["desc"] = desc


def board(x, y, z, lines):
    for i, (t, c) in enumerate(lines):
        I.label(x, y - i * 0.28, z, t, c)


def clear_stand(W, x, z, y, r=1):
    """Make sure a feature stands on a floor with head room (the plan may put a roof or a tree there)."""
    for dx in range(-r, r + 1):
        for dz in range(-r, r + 1):
            if not W.solid(x + dx, y - 1, z + dz):
                W.set(x + dx, y - 1, z + dz, "packed_mud")
            for yy in range(y, y + 3):
                W.set(x + dx, yy, z + dz, "air")


def open_way(W, a, b, y):
    """An open way (3 wide, 3 high) on the ground from a to b, L-shaped: through any wall in the way."""
    (ax, az), (bx, bz) = a, b
    pts = [(x, az) for x in range(min(ax, bx), max(ax, bx) + 1)] + [(bx, z) for z in range(min(az, bz), max(az, bz) + 1)]
    for (x, z) in pts:
        for d in (-1, 0, 1):
            for (xx, zz) in ((x + d, z), (x, z + d)):
                if W.get(xx, y, zz) and "barrier" in W.get(xx, y, zz):
                    continue
                for yy in range(y, y + 3):
                    st = W.get(xx, yy, zz) or ""
                    if "ladder" not in st and "chest" not in st:
                        W.set(xx, yy, zz, "air")
                if not W.solid(xx, y - 1, zz):
                    W.set(xx, y - 1, zz, "packed_mud")


def features(W, plan):
    stone = W.mix("stone_bricks*3,cracked_stone_bricks*1,mossy_stone_bricks*1")
    # ---- spawn: the raised square at 89 (stand at 90), facing south to the board
    clear_stand(W, 0, 0, 90, r=2)
    for x in range(-2, 3):
        for z in range(-2, 3):
            W.set(x, 89, z, "polished_andesite")
    I.layout["spawn"] = {"x": 0.5, "y": 90, "z": 0.5, "yaw": 0}
    # ---- the info board, south, its top line at y 91.7 over (0.5, 4.5)
    board(0.5, 91.7, 4.5, [("Survival Server", "aqua"), (" ", "white"), ("World borders", "gray"),
                           ("Overworld - 30,000 x 30,000 blocks.", "gray"), ("Nether - 30,000 x 30,000 blocks.", "gray"),
                           ("End - 30,000 x 30,000 blocks.", "gray"), (" ", "white"), ("PvP: Enabled", "green"),
                           ("Griefing: Not allowed", "red"), (" ", "white"), ("Server version: 26.1.2", "yellow")])
    for x in range(-3, 4):
        for y in range(90, 95):
            W.set(x, y, 7, stone)
    # ---- NPCs on the square
    for x, z, yaw, title, job, say in (
            (-6.5, 0.5, 90, "PvP Tournaments", "weaponsmith", "Tournaments are announced in chat. Bring your best gear!"),
            (7.5, 0.5, 270, "Coin Market", "cartographer", "Spend coins from voting and events here."),
            (-4.5, -4.5, 135, "Tutorial", "librarian", "The survival world can be quite confusing at first. Type /guide for the full guide.")):
        clear_stand(W, int(math.floor(x)), int(math.floor(z)), 90, r=0)
        npc(x, 90, z, yaw, title, job, say)
    board(-4.5, 92.9, -4.5, [("Tutorial", "green"), ("The survival world can be quite confusing", "gray"),
                             ("at first. You can view a full guide", "gray"),
                             ("about anything from the survival server here.", "gray"), (" ", "white"),
                             ("To view tutorial type /guide or", "gray"), ("Click to open this NPC", "gray")])
    # ---- quests, west, on the ground level
    board(-10.8, 88.0, -11.5, [("Quests", "gold"), ("Complete quests to get awesome", "gray"), ("items and earn money.", "gray"),
                                ("Farmer, Alchemist and Armorer", "yellow"), ("will give you tasks.", "gray"), ("Click NPC's to open", "gray")])
    for x, z, title, job, say in ((-24.5, -10.5, "Farmer", "farmer", "Bring me 64 wheat and I'll pay you well."),
                                  (-16.5, -10.5, "Alchemist", "cleric", "Nether wart, blaze powder... you know the list."),
                                  (-15.5, -19.5, "Armorer", "armorer", "Iron! I always need iron.")):
        clear_stand(W, int(math.floor(x)), int(math.floor(z)), 87, r=1)
        npc(x, 87, z, 180, title, job, say, desc="Quest NPC")
    open_way(W, (-25, -11), (-25, -17), 87)
    open_way(W, (-17, -11), (-12, -11), 87)
    open_way(W, (-16, -20), (-12, -20), 87)
    # ---- crates: five along the east street, holograms at x 17.5..33.5
    names = [("LIMITED BREEZE CRATE", "aqua", "/buy"), ("MEGA CRATE", "gold", "/buy"), ("VOTE CRATE", "light_purple", "/vote"),
             ("EPIC CRATE", "dark_purple", "/buy"), ("RARE CRATE", "blue", "/buy")]
    for (cx, cz), (name, col, how) in zip(((17.5, -6.5), (21.5, -5.5), (25.5, -5.5), (29.5, -5.5), (33.5, -6.5)), names):
        x, z = int(math.floor(cx)), int(math.floor(cz))
        floor = I.TOPS.get((x, z), G) + 1
        clear_stand(W, x, z, floor, r=1)
        W.set(x, floor, z, "ender_chest[facing=south]" if "VOTE" in name else "chest[facing=south]")
        board(cx, floor + 2.9, cz, [(name, col), (f"Get keys with {how}", "gray"), ("Left click to view", "green"), ("Right click to open", "green")])
    # ---- donator perks, north-east
    clear_stand(W, 9, -24, 87, r=1)
    npc(9.5, 87, -23.5, 0, "Donator Perks", "merchant", "Ranks unlock more commands, homes and kits. Type /buy.")
    open_way(W, (9, -24), (7, -18), 87)
    # ---- start your adventure: the pit, barrier floor at 77 (stand at 78) under x -26..-18, z -38..-30
    portal = []
    for x in range(-28, -15):
        for z in range(-40, -27):
            rim = x in (-28, -16) or z in (-40, -28)
            edge = x in (-27, -17) or z in (-39, -29)
            if rim:                                                   # a dark oak slab rim round the hole
                W.set(x, G, z, "dark_oak_planks")
                W.set(x, G + 1, z, "dark_oak_slab[type=bottom]")
                continue
            for y in range(78, G + 1):
                if edge:                                              # plank lining with log corners and bands
                    corner = x in (-27, -17) and z in (-39, -29)
                    W.set(x, y, z, "dark_oak_log" if corner or y % 4 == 0 else "spruce_planks")
                else:
                    W.set(x, y, z, "air")
            if not edge:
                W.set(x, 77, z, "barrier")
                W.set(x, 76, z, "deepslate_tiles")
                portal.append({"x": x, "y": 78, "z": z})
    I.layout["rtp"] = portal
    clear_stand(W, -16, -34, 87, r=0)
    npc(-13.5, 87, -33.5, 270, "Start Your Adventure", "farmer", "Jump down and you'll land somewhere wild. Good luck!")
    board(-15.5, 89.9, -33.5, [("Start Your Adventure", "green"), (" ", "white"), ("Jump down to get randomly teleported", "aqua"),
                               ("to wilderness in survival world", "aqua"), (" ", "white"), ("You can also type /wild", "gray")])
    # ---- the mineshaft: a timbered head-frame, ladders down to the public mine
    mx, mz = 15, 17
    clear_stand(W, mx, mz, 87, r=2)
    for x in range(mx - 2, mx + 3):
        for z in range(mz - 2, mz + 3):
            edge = abs(x - mx) == 2 or abs(z - mz) == 2
            for y in range(G - 20, G + 1):
                W.set(x, y, z, W.mix("cobbled_deepslate*2,stone*2,andesite*1") if edge else "air")
    for x in (mx - 2, mx + 2):
        for z in (mz - 2, mz + 2):
            W.box(x, G + 1, z, x, G + 6, z, "stripped_spruce_log")
    W.box(mx - 2, G + 6, mz, mx + 2, G + 6, mz, "stripped_spruce_log[axis=x]")
    W.box(mx, G + 3, mz, mx, G + 5, mz, "iron_chain")
    W.set(mx, G + 2, mz + 1, "lantern")
    board(mx + 0.5, G + 9, mz + 0.5, [("Mine", "gold"), ("Climb down, or type /warp mine", "gray"), ("Resets every 15 minutes", "gray")])
    # the mine: a chamber of ore under the town, its floor at G - 20
    MY = G - 20
    for x in range(mx - 14, mx + 15):
        for z in range(mz - 2, mz + 25):
            wall = x in (mx - 14, mx + 14) or z in (mz - 2, mz + 24)
            for y in range(MY - 1, MY + 12):
                if wall or y in (MY - 1, MY + 11):
                    W.set(x, y, z, "cobbled_deepslate" if y != MY + 11 else "stone")
                else:
                    W.set(x, y, z, "air")
    for y in range(MY, G + 1):                                     # the ladder, after the chamber is dug
        W.set(mx, y, mz - 2, "cobbled_deepslate")
        W.set(mx, y, mz - 1, "ladder[facing=south]")
    I.layout["mine"] = {"x1": mx - 12, "y1": MY, "z1": mz + 3, "x2": mx + 12, "y2": MY + 8, "z2": mz + 22,
                        "ores": "stone*40,coal_ore*10,iron_ore*8,copper_ore*6,gold_ore*3,redstone_ore*3,lapis_ore*2,diamond_ore*1,emerald_ore*1"}
    I.layout["mine_warp"] = {"x": mx + 0.5, "y": MY, "z": mz + 1.5}
    for x in range(mx - 13, mx + 14, 4):
        W.set(x, MY + 10, mz + 1, "lantern[hanging=true]")
    # ---- the south gate (reference: hologram at 0.5, 87, 35.5)
    clear_stand(W, 0, 35, 87, r=1)
    board(0.5, 89.1, 35.5, [("South Gate", "gold"), ("Closed for now", "gray")])


def main():
    W = World(-72, 30, -72, 145, 100, 145)
    K.use(I, W, G)
    plan = load_plan()
    print(f"plan: {len(plan)} surveyed columns; " + ", ".join(f"{k} {v}" for k, v in Counter(kind(*v) for v in plan.values()).most_common()))
    build_ground(W, plan)
    build_hills(W, plan)
    build_buildings(W, plan)
    build_trees(W, plan)
    features(W, plan)
    I.mob("cat", -6, 87, -20)
    I.mob("fox", 20, 87, -16)
    import lighting
    lighting.light_all(W, (0, 90, 0), lambda x, y, z: True)
    import citadel_farm
    I.layout["mobs"] = citadel_farm.settle(W, I.layout["mobs"])
    I.layout.update({"rtp_radius": 4000, "name": K.NAME, "theme": "harvest"})
    import reach
    reach.check(W, (0, 90, 0), [("pit edge", -22, 87, -29), ("crates", 25, 88, -4), ("farmer", -25, 87, -11),
                                ("alchemist", -17, 87, -11), ("armorer", -16, 87, -20), ("mineshaft", 15, 87, 20),
                                ("donator perks", 9, 87, -24), ("mine", 15, 67, 25)])
    K.export(W, OUT, I.layout)


if __name__ == "__main__":
    main()
