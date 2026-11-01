"""The Town: a second lobby (docs/research/mineberry-lobbies.md for the ideas behind it, our own build).

A compact, dense fantasy village on a floating island at dusk. You arrive on a raised platform at the south
end; steps lead down a plank-edged avenue into a cobbled plaza where the game NPCs stand on barrel pedestals
in an arc, each glowing in its game's colour with its name and live player count over its head (the Network
plugin spawns them from "game_npcs"). The network's name hangs over the north end in giant gold letters,
with a welcome board under it. Half-timbered houses, giant twisted pale-oak trees, pumpkins, hay and candles
close the space in on every side.

    docker run --rm -v "$PWD/network/lobby:/lobby" --entrypoint python local/lobby-designer /lobby/src/town.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, "/lobby/src")
import spawnkit as K  # noqa: E402
from world import World, rnd  # noqa: E402
import island as I  # noqa: E402

T = 99                                         # ground level of the town (players stand at T + 1)
OUT = Path("/lobby/town")
GAMES = ["survival", "bedwars", "skywars", "kitpvp", "racing", "anarchy"]   # the games.yml ids, left to right
PLAZA = (0, -14, 16)


def main():
    W = World(-80, 50, -84, 161, 110, 168)
    K.use(I, W, T)
    print("land")
    K.floating_land(I, 0, -6, 66, 72, T, depth=40, seed=11)
    cobble = W.mix("cobbled_deepslate*3,deepslate_tiles*1,polished_blackstone_bricks*1,tuff*1,deepslate_bricks*1")
    # ---------------------------------------------------------------- the plaza and the avenue
    px, pz, pr = PLAZA
    for x in range(px - pr - 1, px + pr + 2):
        for z in range(pz - pr - 1, pz + pr + 2):
            if math.hypot(x - px, z - pz) <= pr + 0.4:
                W.set(x, T, z, cobble)
    for z in range(-64, 24):
        for x in range(-4, 5):
            if math.hypot(x - px, z - pz) <= pr:
                continue
            edge = abs(x) == 4
            W.set(x, T, z, "spruce_planks" if edge else W.mix("dirt_path*4,coarse_dirt*2,rooted_dirt*1"))
        I.claim_box(-6, z, 6, z)
    I.claim_circle(px, pz, pr + 2)
    # A ring of cobbles round a planter in the middle: a pale oak, flowers, a lantern.
    W.disk(px, T + 1, pz, 2.6, "polished_blackstone_brick_wall", ring=1.0)
    W.disk(px, T + 1, pz, 1.8, "moss_block")
    W.set(px, T + 2, pz, "pale_oak_sapling") if False else None
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        W.set(px + dx, T + 2, pz + dz, ["red_tulip", "allium", "azure_bluet", "oxeye_daisy"][(dx + 2 * dz) % 4])
    W.box(px, T + 2, pz, px, T + 4, pz, "dark_oak_fence")
    W.set(px, T + 5, pz, "lantern")
    # ---------------------------------------------------------------- the arrival platform
    for x in range(-6, 7):
        for z in range(25, 37):
            if math.hypot(x, (z - 31) * 1.1) > 7:
                continue
            for y in range(T + 1, T + 3):
                W.set(x, y, z, W.mix("stone_bricks*3,mossy_stone_bricks*1,cracked_stone_bricks*1"))
            W.set(x, T + 3, z, "polished_andesite" if math.hypot(x, (z - 31) * 1.1) < 5 else "stone_bricks")
            for y in range(T + 4, T + 8):
                W.set(x, y, z, "air")
            if math.hypot(x, (z - 31) * 1.1) > 6:
                W.set(x, T + 4, z, "stone_brick_wall")
    for i, z in enumerate((24, 23, 22)):                      # steps down north to the avenue
        for x in range(-3, 4):
            W.set(x, T + 3 - i, z + 1, "stone_brick_stairs[facing=south]")
            W.set(x, T + 4 - i, z + 1, "air")
        for x in range(-3, 4):
            W.set(x, T + 4, 25, "air")
    for sx in (-5, 5):
        W.box(sx, T + 4, 27, sx, T + 5, 27, "dark_oak_fence")
        W.set(sx, T + 6, 27, "candle[candles=4,lit=true]")
    I.claim_box(-8, 22, 8, 38)
    I.layout["spawn"] = {"x": 0.5, "y": T + 4, "z": 31.5, "yaw": 180}
    # ---------------------------------------------------------------- the wordmark and the welcome board
    name = K.NAME
    lines = [name] if len(name) <= 6 else [name[: (len(name) + 1) // 2], name[(len(name) + 1) // 2:]]
    y = T + 16 + 16 * (len(lines) - 1)
    for line in lines:
        K.wordmark(W, line, 0, y, -58, scale=2)
        y -= 16
    # stone frames either side of the wordmark, like two gate towers holding it up
    for sx in (-34, 34):
        for yy in range(T + 1, T + 44):
            W.disk(sx, yy, -58, 2.2, W.mix("deepslate_bricks*3,cracked_deepslate_bricks*1"), ring=None if yy < T + 3 else 1.0)
        W.cone(sx, T + 44, -58, 3.2, "deepslate_tiles", "deepslate_tile_stairs", step=0.5, top="lightning_rod")
        for yy in range(T + 8, T + 40, 8):
            W.set(sx, yy, -56, "lantern")
    I.layout["welcome"] = {"x": 0.5, "y": T + 9.5, "z": -40.5}
    I.label(0, T + 9, -40, f"✦ {name} ✦", "gold")
    I.label(0, T + 8.4, -40, "Select a game with your compass or the people ahead", "white")
    I.label(0, T + 7.8, -40, "Thanks for playing - enjoy your time here!", "gray")
    I.layout["parkour_board"] = {"x": 0.5, "y": T + 5, "z": 20.5}
    # Server links board left of the arrival platform.
    I.label(-11, T + 4, 26, "SERVER LINKS", "aqua")
    I.label(-11, T + 3.5, 26, "type /links to join our community", "gray")
    W.box(-11, T + 1, 26, -11, T + 2, 26, "dark_oak_fence")
    W.set(-11, T + 3, 26, "lantern")
    # ---------------------------------------------------------------- the game people on their pedestals
    npcs = []
    n = len(GAMES)
    for i, g in enumerate(GAMES):
        a = math.radians(-160 + i * (140 / (n - 1)))
        x = round(px + 11 * math.cos(a))
        z = round(pz + 11 * math.sin(a))
        W.set(x, T + 1, z, "barrel[facing=up]")
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if W.get(x + dx, T + 1, z + dz) in (None, "minecraft:air"):
                W.set(x + dx, T + 1, z + dz, "cobbled_deepslate_slab[type=bottom]")
        yaw = math.degrees(math.atan2(-(px - x), pz - z))
        npcs.append({"game": g, "x": x + 0.5, "y": T + 2, "z": z + 0.5, "yaw": round(yaw)})
        I.claim_circle(x, z, 2)
    I.layout["game_npcs"] = npcs
    # ---------------------------------------------------------------- houses closing the town in
    lots = [  # x1, z1, w, d, storeys, door, style
        (-21, 4, 10, 9, 2, "east", "tudor"), (12, 4, 10, 9, 2, "west", "tudor"),
        (-21, 14, 10, 8, 2, "east", "spruce"), (12, 14, 10, 8, 2, "west", "brick"),
        (-44, -26, 12, 11, 3, "east", "tudor"), (33, -26, 12, 11, 3, "west", "tudor"),
        (-42, -9, 11, 10, 2, "east", "spruce"), (32, -9, 11, 10, 2, "west", "spruce"),
        (-40, -44, 11, 10, 2, "south", "brick"), (30, -44, 11, 10, 2, "south", "brick"),
        (-24, -54, 12, 10, 3, "south", "tudor"), (13, -54, 12, 10, 3, "south", "tudor"),
        (-30, 26, 10, 9, 2, "north", "oak"), (21, 26, 10, 9, 2, "north", "oak"),
        (-48, 8, 10, 10, 2, "east", "brick"), (39, 8, 10, 10, 2, "west", "brick"),
    ]
    for x1, z1, w, d, st, door, style in lots:
        jetty = style in ("tudor",) and st > 1
        axis = "z" if door in ("north", "south") else "x"
        I.house(x1, z1, w, d, st, door, style, jetty=jetty, axis=axis, gy=T)
    # The inn behind the welcome board, its door on the avenue.
    I.house(-7, -74, 15, 12, 3, "south", "tudor", sign="dark_oak_hanging_sign[rotation=8,attached=true]",
            tavern=True, jetty=True, axis="z", gy=T)
    I.label(0, T + 15, -60, "The Lantern Inn", "gold")
    # ---------------------------------------------------------------- giant twisted trees, forest round the edge
    for i, (x, z) in enumerate(((-22, -30), (22, -30), (-28, 0), (28, 0), (-14, -44), (14, -44), (-34, 20), (34, 20))):
        K.dead_tree(W, x, T, z, h=15 + i % 3 * 3, seed=31 + i)
        I.claim_circle(x, z, 3)
    for (x, z), t in list(I.TOPS.items()):
        e = math.hypot(x / 66, (z + 6) / 72)
        if 0.82 < e < 0.95 and rnd(x, z, 77) < 0.03 and not I.claimed(x, z):
            h = 8 + int(rnd(x, z, 78) * 6)
            for y in range(T + 1, T + h):
                W.set(x, y, z, "spruce_log")
            for k in range(h - 3):
                r = 2.6 * (1 - k / (h - 3)) + 0.3
                if k % 2 == 0:
                    W.disk(x, T + 4 + k, z, r, "spruce_leaves[persistent=true]")
                    W.set(x, T + 4 + k, z, "spruce_log")
            I.claim_circle(x, z, 2)
    # ---------------------------------------------------------------- clutter: pumpkins, hay, candles, lamps
    for (x, z), t in I.TOPS.items():
        if I.claimed(x, z) or W.get(x, T + 1, z) not in (None,):
            continue
        r = rnd(x, z, 91)
        if r < 0.012:
            W.set(x, T + 1, z, "pumpkin" if r < 0.006 else "carved_pumpkin[facing=south]")
        elif r < 0.02:
            W.set(x, T + 1, z, "hay_block")
        elif r < 0.12:
            W.set(x, T + 1, z, "short_grass" if r < 0.09 else "fern")
    for z in range(-50, 22, 8):
        for x in (-5, 5):
            if not (math.hypot(x - px, z - pz) <= pr + 1):
                W.box(x, T + 1, z, x, T + 2, z, "dark_oak_fence")
                W.set(x, T + 3, z, "candle[candles=3,lit=true]")
    # ---------------------------------------------------------------- townsfolk
    I.mob("villager", 3, T + 4, 28, name="Town Guide", job="cartographer", still=True,
          say="Welcome! Talk to the people on the barrels ahead to pick a game, or use your compass.")
    I.mob("cat", -8, T + 1, -8)
    I.mob("cat", 9, T + 1, 10)
    I.mob("villager", -3, T + 1, -60, name="Innkeeper", job="butcher", still=True, say="Warm cider inside, traveller.")
    import lighting
    lighting.light_all(W, (0, T + 4, 31), lambda x, y, z: True)
    import citadel_farm
    I.layout["mobs"] = citadel_farm.settle(W, I.layout["mobs"])
    I.layout.update({"portals": [], "parkour": [], "border": 300, "time": 13000, "name": name, "theme": "town"})
    import reach
    r, fails, traps = reach.check(W, (0, T + 4, 31), [("plaza", 0, T + 1, -4), ("inn", 0, T + 1, -66)])
    K.export(W, OUT, I.layout)


if __name__ == "__main__":
    main()
