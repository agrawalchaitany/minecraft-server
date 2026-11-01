"""Harvest Hollow: Survival #1's lobby world, laid out after the survival spawn surveyed on 2026-11-01
(docs/research/mineberry-lobbies.md): same coordinates, levels and feature positions, our own build.

    spawn           (0.5, 90, 0.5) on a raised stone square (floor 89), facing south
    info board      south, in a stone alcove between two houses: "Survival Server", world borders, PvP, griefing, version
    flanking NPCs   PvP Tournaments (-6.5, 90, 0.5) west, Coin Market (7.5, 90, 0.5) east
    tutorial        NPC + board at (-4.5, 90, -4.5)
    lower town      3 down (floor 86) round the square on the north, east and west
    quests          board (-11, 87, -11.5); Farmer (-24.5, 87, -10.5), Alchemist (-16.5, 87, -10.5), Armorer (-15.5, 87, -19.5)
    crates          five in a row east, x 17..33, z -6: Vote, Common, Rare, Epic, Legendary
    donator perks   NPC with item frames at (9.5, 87, -23)
    adventure       "Start Your Adventure" NPC and the Wild Gate at (-15.5, 87, -33.5), north-west
    south gate      a stone gatehouse with a portcullis at z 30..36

    docker run --rm -v "$PWD/network/lobby:/lobby" --entrypoint python local/lobby-designer /lobby/src/harvest.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, "/lobby/src")
import spawnkit as K  # noqa: E402
from world import World, rnd  # noqa: E402
import island as I  # noqa: E402

LOW = 86                      # lower town floor (stand at 87)
HIGH = 89                     # spawn square floor (stand at 90)
OUT = Path("/lobby/survival-spawn")


def npc(x, y, z, yaw, title, colour, who, job, say):
    """An NPC with the two-line sign over its head, as on the survey: title, then 'Click to open this NPC'."""
    I.mob("villager", x - 0.5, y, z - 0.5, yaw=yaw, name=title, job=job, still=True, say=say)
    I.layout["mobs"][-1]["desc"] = "Click to open this NPC"


def board(x, y, z, lines):
    for i, (t, c) in enumerate(lines):
        I.label(x, y - i * 0.28, z, t, c)


def house(W, x1, z1, x2, z2, gy, h, roof="red", face="south"):
    """A dark half-timbered house: stone base, spruce frame, white/grey infill, a steep coloured roof."""
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            edge = x in (x1, x2) or z in (z1, z2)
            corner = x in (x1, x2) and z in (z1, z2)
            W.set(x, gy, z, "spruce_planks")
            for y in range(gy - 6, gy):
                if not W.solid(x, y, z):
                    W.set(x, y, z, "cobbled_deepslate")
            for y in range(gy + 1, gy + h + 1):
                if not edge:
                    W.set(x, y, z, "air")
                elif corner or (y - gy) % 4 == 0:
                    W.set(x, y, z, "dark_oak_log")
                elif y <= gy + 2:
                    W.set(x, y, z, W.mix("deepslate_bricks*3,cobbled_deepslate*1"))
                else:
                    W.set(x, y, z, W.mix("pale_oak_planks*2,white_terracotta*2,light_gray_terracotta*1"))
    W.gable(x1, z1, x2, z2, gy + h + 1, "x" if (x2 - x1) >= (z2 - z1) else "z",
            f"{'red_nether_brick' if roof == 'red' else 'purpur'}_stairs",
            f"{'red_nether_bricks' if roof == 'red' else 'purpur_block'}", overhang=1, wall="dark_oak_planks")
    for x in range(x1 + 2, x2 - 1, 3):
        for z in (z1, z2):
            W.set(x, gy + 3, z, "glass_pane[east=true,west=true]")
    for z in range(z1 + 2, z2 - 1, 3):
        for x in (x1, x2):
            W.set(x, gy + 3, z, "glass_pane[north=true,south=true]")
    I.claim_box(x1 - 1, z1 - 1, x2 + 1, z2 + 1)


def pumpkin_hut(W, x1, z1, gy, size=6):
    """A pumpkin turned into a little house: orange walls with dark ribs, a green stalk."""
    x2, z2 = x1 + size - 1, z1 + size - 1
    cx, cz = (x1 + x2) / 2, (z1 + z2) / 2
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            for y in range(gy + 1, gy + size):
                d = math.hypot((x - cx) / (size / 2), (z - cz) / (size / 2)) + abs(y - gy - size / 2) / size
                if d <= 1.15:
                    rib = (x - x1) % 2 == 0
                    W.set(x, y, z, "orange_terracotta" if rib else "orange_concrete")
    W.box(round(cx), gy + size, round(cz), round(cx), gy + size + 1, round(cz), "dark_oak_log")
    W.set(round(cx) + 1, gy + size + 1, round(cz), "green_wool")
    I.claim_box(x1, z1, x2, z2)


def big_tree(W, x, gy, z, h=22, r=7):
    """A big old spruce of the surrounding forest."""
    for y in range(gy + 1, gy + h):
        W.disk(x, y, z, 1.2 if y < gy + h - 4 else 0.6, "spruce_log")
    for k in range(h - 6):
        rr = r * (1 - k / (h - 6)) + 0.6
        if k % 2 == 0:
            W.disk(x, gy + 6 + k, z, rr, "spruce_leaves[persistent=true]")
    I.claim_circle(x, z, 3)


def main():
    W = World(-80, 30, -84, 161, 110, 168)
    K.use(I, W, LOW)
    print("land")
    K.floating_land(I, 0, 0, 72, 74, LOW, depth=44, seed=29)
    autumn = W.mix("grass_block*5,podzol*2,coarse_dirt*1,moss_block*1")
    for (x, z) in list(I.TOPS):
        W.set(x, LOW, z, autumn)
    road = W.mix("dirt_path*3,coarse_dirt*2,packed_mud*1,rooted_dirt*1")
    stone = W.mix("cobbled_deepslate*2,deepslate_tiles*1,polished_deepslate*1,tuff_bricks*1")
    # ---------------------------------------------------------------- the raised spawn square (floor 89)
    for x in range(-10, 11):
        for z in range(-10, 11):
            for y in range(LOW + 1, HIGH + 1):
                W.set(x, y, z, stone if y == HIGH else W.mix("stone_bricks*3,mossy_stone_bricks*1"))
            if max(abs(x), abs(z)) == 10:
                W.set(x, HIGH + 1, z, "deepslate_brick_wall")
    for x in range(-2, 3):                                      # a smooth landing where you appear
        for z in range(-2, 3):
            W.set(x, HIGH, z, "polished_andesite")
    I.claim_box(-12, -12, 12, 12)
    I.layout["spawn"] = {"x": 0.5, "y": HIGH + 1, "z": 0.5, "yaw": 0}
    # Steps down to the lower town: north (to the quests and the adventure), east (to the crates).
    for i in range(3):
        for x in range(-3, 4):
            W.set(x, HIGH - i, -11 - i, "stone_brick_stairs[facing=south]")
            for y in range(HIGH - i + 1, HIGH + 4):
                W.set(x, y, -11 - i, "air")
            W.set(x, HIGH + 1, -10, "air")
        for z in range(-8, -3):
            W.set(11 + i, HIGH - i, z, "stone_brick_stairs[facing=west]")
            for y in range(HIGH - i + 1, HIGH + 4):
                W.set(11 + i, y, z, "air")
            W.set(10, HIGH + 1, z, "air")
    # ---------------------------------------------------------------- the info board, south, in a stone alcove
    for x in range(-4, 5):                                       # an open stone archway framing the board
        for z in range(5, 9):
            for y in range(HIGH + 1, HIGH + 10):
                side = abs(x) == 4
                top = y >= HIGH + 8
                W.set(x, y, z, W.mix("stone_bricks*3,cracked_stone_bricks*1,mossy_stone_bricks*1") if (side or top) else "air")
    for x in (-3, 3):
        W.set(x, HIGH + 7, 5, "lantern[hanging=true]")
        W.set(x, HIGH + 7, 8, "lantern[hanging=true]")
    for x in (-3, 3):
        W.box(x, HIGH + 1, 5, x, HIGH + 2, 5, "spruce_fence")
        W.set(x, HIGH + 1, 6, "barrel[facing=up]")
    board(0.5, HIGH + 2.1, 5.5, [("Survival Server", "aqua"), (" ", "white"), ("World borders", "gray"),
                                 ("Overworld - 30,000 x 30,000 blocks.", "gray"), ("Nether - 30,000 x 30,000 blocks.", "gray"),
                                 ("End - 30,000 x 30,000 blocks.", "gray"), (" ", "white"), ("PvP: Enabled", "green"),
                                 ("Griefing: Not allowed", "red"), (" ", "white"), ("Server version: 26.1.2", "yellow")])
    house(W, -24, 5, -6, 15, HIGH, 9, roof="red")
    house(W, 6, 5, 24, 15, HIGH, 9, roof="red")
    for x in range(-24, 25):
        for z in range(5, 16):
            for y in range(LOW + 1, HIGH):
                if not W.solid(x, y, z):
                    W.set(x, y, z, "stone_bricks")
    # ---------------------------------------------------------------- NPCs on the square
    npc(-6.5, HIGH + 1, 0.5, 90, "PvP Tournaments", "gold", "", "weaponsmith",
        "Tournaments are announced in chat. Bring your best gear!")
    npc(7.5, HIGH + 1, 0.5, 270, "Coin Market", "gold", "", "cartographer",
        "Spend coins from voting and events here. Opening soon!")
    npc(-4.5, HIGH + 1, -4.5, 135, "Tutorial", "green", "", "librarian",
        "The survival world can be quite confusing at first. Type /guide for the full guide.")
    board(-4.5, HIGH + 5.0, -4.5, [("Tutorial", "green"), ("The survival world can be quite confusing", "gray"),
                                    ("at first. You can view a full guide", "gray"),
                                    ("about anything from the survival server here.", "gray"), (" ", "white"),
                                    ("To view tutorial type /guide or", "gray")])
    # ---------------------------------------------------------------- lower town: roads
    for z in range(-60, -12):
        for x in range(-3, 4):
            W.set(x, LOW, z, "spruce_planks" if abs(x) == 3 else road)
        I.claim_box(-5, z, 5, z)
    for x in range(-40, -3):
        for z in range(-34, -27):
            W.set(x, LOW, z, "spruce_planks" if z in (-34, -28) else road)
    for x in range(14, 40):
        for z in range(-8, -2):
            W.set(x, LOW, z, road)
    I.claim_box(-42, -36, -3, -26)
    I.claim_box(12, -10, 40, 0)
    # ---------------------------------------------------------------- quests, north-west on the lower level
    for x in range(-28, -7):
        for z in range(-24, -6):
            W.set(x, LOW, z, W.mix("cobblestone*2,mossy_cobblestone*1,cobbled_deepslate*1"))
    I.claim_box(-29, -25, -7, -5)
    board(-10.8, LOW + 2.0, -11.5, [("Quests", "gold"), ("Complete quests to get awesome", "gray"),
                                     ("items and earn money.", "gray"), ("Farmer, Alchemist and Armorer", "yellow"),
                                     ("will give you tasks.", "gray"), ("Click NPC's to open", "gray")])
    for (x, z, title, job, say) in ((-24.5, -10.5, "Farmer", "farmer", "Bring me 64 wheat and I'll pay you well."),
                                    (-16.5, -10.5, "Alchemist", "cleric", "Nether wart, blaze powder... you know the list."),
                                    (-15.5, -19.5, "Armorer", "armorer", "Iron! I always need iron.")):
        I.mob("villager", x - 0.5, LOW + 1, z - 0.5, yaw=180, name=title, job=job, still=True, say=say)
        I.layout["mobs"][-1]["desc"] = "Quest NPC"
        W.set(round(x - 0.5) + 1, LOW + 1, round(z - 0.5), "barrel[facing=up]")
        W.set(round(x - 0.5) - 1, LOW + 1, round(z - 0.5), "composter" if title == "Farmer" else "brewing_stand" if title == "Alchemist" else "anvil[facing=north]")
    # ---------------------------------------------------------------- crates, east, five in a row
    crates = [("Vote Crate", "light_purple", "ender_chest[facing=south]"), ("Common Crate", "white", "chest[facing=south]"),
              ("Rare Crate", "aqua", "chest[facing=south]"), ("Epic Crate", "dark_purple", "trapped_chest[facing=south]"),
              ("Legendary Crate", "gold", "ender_chest[facing=south]")]
    for i, (name, col, blk) in enumerate(crates):
        x = 17 + i * 4 if i != 2 else 25
        z = -6 if i not in (0, 4) else -6
        W.box(x - 1, LOW + 1, z - 1, x + 1, LOW + 1, z + 1, "polished_blackstone_bricks")
        W.set(x, LOW + 2, z, blk)
        board(x + 0.5, LOW + 4.9, z + 0.5, [(name.upper(), col), ("Get keys with /vote", "gray"),
                                            ("Left click to view", "green"), ("Right click to open", "green")])
    # ---------------------------------------------------------------- donator perks, north-east
    W.box(7, LOW + 1, -24, 12, LOW + 5, -24, "spruce_planks")
    W.set(8, LOW + 2, -23, "item_frame") if False else None
    npc(9.5, LOW + 1, -22.5, 0, "Donator Perks", "yellow", "", "merchant",
        "Ranks unlock more commands, homes and kits. Type /buy to see them.")
    # ---------------------------------------------------------------- start your adventure: the Wild Gate, north-west
    npc(-15.5, LOW + 1, -36.5, 0, "Start Your Adventure", "green", "", "farmer",
        "Walk through the gate beside me and you'll land somewhere wild. Good luck!")
    board(-15.5, LOW + 5.2, -36.5, [("Start Your Adventure", "green"), ("Walk through the portal", "gray"),
                                     ("to be teleported to a random", "gray"), ("place in the survival world.", "gray"),
                                     ("You can also type /wild", "yellow")])
    portal = []
    for x in range(-20, -10):                                   # a wooden frame round a ring of glowing lanterns
        for y in range(LOW + 1, LOW + 7):
            edge = x in (-20, -11) or y == LOW + 6
            if edge:
                W.set(x, y, -31, "stripped_dark_oak_log")
    for x in range(-19, -11):
        for z in (-32, -31, -30):
            W.set(x, LOW, z, "purple_glazed_terracotta" if z == -31 else "obsidian")
            portal.append({"x": x, "y": LOW + 1, "z": z})
        W.set(x, LOW + 5, -31, "pale_hanging_moss[tip=true]")
    I.layout["rtp"] = portal
    # pumpkins and flowers by the gate, as in the survey photo
    for i, (x, z) in enumerate(((-22, -28), (-9, -28), (-24, -34), (-7, -35))):
        W.set(x, LOW + 1, z, "carved_pumpkin[facing=south]" if i % 2 else "pumpkin")
        W.set(x + 1, LOW + 1, z, "rose_bush[half=lower]")
        W.set(x + 1, LOW + 2, z, "rose_bush[half=upper]")
    # ---------------------------------------------------------------- the south gatehouse with a portcullis
    for x in range(-6, 7):
        for z in range(28, 38):
            edge = abs(x) >= 4 or z in (28, 37)
            for y in range(LOW + 1, LOW + 14):
                passage = abs(x) <= 2 and y <= LOW + 6
                W.set(x, y, z, "air" if passage or (not edge and y <= LOW + 11) else W.mix("stone_bricks*3,cracked_stone_bricks*1"))
            W.set(x, LOW, z, "stone_bricks")
            if (x + z) % 2 == 0 and edge:
                W.set(x, LOW + 14, z, "stone_bricks")
    for x in range(-2, 3):
        for y in range(LOW + 4, LOW + 7):
            W.set(x, y, 33, "iron_bars")
    for z in range(16, 28):
        for x in range(-2, 3):
            W.set(x, LOW, z, road)
    board(0.5, LOW + 9, 27.5, [("The South Gate", "gold"), ("Closed for now", "gray")])
    I.claim_box(-8, 16, 8, 40)
    # ---------------------------------------------------------------- houses and the forest round it all
    for (x1, z1, x2, z2, roof) in ((-44, -24, -32, -12, "purple"), (-44, -8, -32, 2, "red"), (30, -24, 44, -12, "purple"),
                                   (30, 6, 44, 18, "purple"), (-14, -52, -4, -42, "red"), (6, -52, 16, -42, "purple"),
                                   (16, -36, 28, -28, "red")):
        house(W, x1, z1, x2, z2, LOW, 7, roof=roof)
    for x1, z1 in ((-36, 18), (24, 24), (-30, -46), (22, -48)):
        pumpkin_hut(W, x1, z1, LOW, 6)
    for (x, z) in ((-52, -30), (52, -30), (-52, 22), (52, 22), (-30, 46), (30, 46), (0, -66), (-58, -4), (58, -4)):
        if (x, z) in I.TOPS:
            big_tree(W, x, LOW, z, h=20 + (abs(x + z) % 6), r=6)
    for (x, z), t in list(I.TOPS.items()):
        if I.claimed(x, z):
            continue
        r = rnd(x, z, 111)
        e = math.hypot(x / 72, z / 74)
        if (e > 0.62 and r < 0.03) or (r < 0.004):
            h = 10 + int(rnd(x, z, 112) * 8)
            for y in range(LOW + 1, LOW + h):
                W.set(x, y, z, "spruce_log")
            for k in range(h - 3):
                rr = 3.0 * (1 - k / (h - 3)) + 0.3
                if k % 2 == 0:
                    W.disk(x, LOW + 4 + k, z, rr, "spruce_leaves[persistent=true]")
                    W.set(x, LOW + 4 + k, z, "spruce_log")
            I.claim_circle(x, z, 3)
        elif r < 0.10 and W.get(x, LOW + 1, z) is None:
            W.set(x, LOW + 1, z, ["pumpkin", "short_grass", "fern", "short_grass", "hay_block", "sweet_berry_bush[age=3]"][int(rnd(z, x, 113) * 6)])
    for i, (x, z) in enumerate(((-30, -40), (34, -40), (-40, 28), (38, 30))):
        K.dead_tree(W, x, LOW, z, h=16, seed=71 + i, wood="dark_oak_log", moss=False)
    I.mob("cat", -6, LOW + 1, -20)
    I.mob("fox", 20, LOW + 1, -16)
    import lighting
    lighting.light_all(W, (0, HIGH + 1, 0), lambda x, y, z: True)
    import citadel_farm
    I.layout["mobs"] = citadel_farm.settle(W, I.layout["mobs"])
    I.layout.update({"rtp_radius": 4000, "name": K.NAME, "theme": "harvest"})
    import reach
    reach.check(W, (0, HIGH + 1, 0), [("wild gate", -15, LOW + 1, -29), ("crates", 25, LOW + 1, -3), ("quests", -16, LOW + 1, -14),
                                      ("donator perks", 9, LOW + 1, -21), ("south gate", 0, LOW + 1, 26)])
    K.export(W, OUT, I.layout)


if __name__ == "__main__":
    main()
