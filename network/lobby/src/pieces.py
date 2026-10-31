"""Village houses, the spawn plaza with its fountain, the game portal arch and a market stall.
Each is saved as its own structure; `preview` lays them side by side for one render."""
import math
import sys

sys.path.insert(0, "/lobby/src")
from kit import Piece  # noqa: E402

STYLES = {
    # frame log, wall infill, base, roof stairs, roof block, roof slab, trim (trapdoors, doors)
    "a": ("stripped_dark_oak_log", "white_terracotta*5,calcite*2", "cobblestone*3,stone*2,mossy_cobblestone*1",
          "dark_oak_stairs", "dark_oak_planks", "dark_oak_slab", "dark_oak"),
    "b": ("spruce_log", "spruce_planks*4,stripped_spruce_wood*1", "stone_bricks*4,cracked_stone_bricks*1,mossy_stone_bricks*1",
          "deepslate_tile_stairs", "deepslate_tiles", "deepslate_tile_slab", "spruce"),
    "c": ("stripped_oak_log", "smooth_sandstone*4,sandstone*1", "cobblestone*3,andesite*2",
          "brick_stairs", "bricks", "brick_slab", "oak"),
}


def house(name, style, w=9, d=11, storeys=2, seed=1):
    """Door on the south side (+z). Footprint x 0..w-1, z 0..d-1; the roof overhangs by 1."""
    log, wall, base, rstairs, rblock, rslab, trim = STYLES[style]
    p = Piece(name, w, 22, d, seed=seed, pad=2)
    W, D = w - 1, d - 1
    p.box(0, 0, 0, W, 0, D, base)
    top = 4 * storeys
    for y in range(1, top + 1):
        for x in range(0, w):
            for z in range(0, d):
                edge = x in (0, W) or z in (0, D)
                if not edge:
                    p.set(x, y, z, "air")
                    continue
                post = (x in (0, W) and z in (0, D)) or (x in (0, W) and z % 4 == 0) or (z in (0, D) and x % 4 == 0)
                beam = y % 4 == 0
                if y == 1:
                    p.set(x, y, z, p.mix(base))
                elif post:
                    p.set(x, y, z, f"{log}[axis=y]")
                elif beam:
                    p.set(x, y, z, f"{log}[axis={'x' if z in (0, D) else 'z'}]")
                else:
                    p.set(x, y, z, p.mix(wall))
    # Floors and a ceiling beam line.
    for fy in range(4, top, 4):
        p.box(1, fy, 1, W - 1, fy, D - 1, f"{trim}_planks")
    p.box(1, 0, 1, W - 1, 0, D - 1, f"{trim}_planks")
    # Windows with shutters and flower boxes on every wall, each storey.
    flowers = ["potted_red_tulip", "potted_poppy", "potted_azure_bluet", "potted_dandelion", "potted_allium"]
    for floor in range(storeys):
        y = 2 + 4 * floor
        spots = [(x, D, "south") for x in range(2, W - 1, 4)] + [(x, 0, "north") for x in range(2, W - 1, 4)]
        spots += [(W, z, "east") for z in range(2, D - 1, 4)] + [(0, z, "west") for z in range(2, D - 1, 4)]
        for x, z, face in spots:
            if face == "south" and floor == 0 and abs(x - W // 2) <= 1:
                continue
            ox, oz = {"south": (0, 1), "north": (0, -1), "east": (1, 0), "west": (-1, 0)}[face]
            sx, sz = (1, 0) if face in ("south", "north") else (0, 1)
            pane = "glass_pane[east=true,west=true]" if sx else "glass_pane[north=true,south=true]"
            for i in (0, 1):
                p.set(x + i * sx, y, z + i * sz, pane)
                p.set(x + i * sx, y + 1, z + i * sz, pane)
                p.set(x + i * sx + ox, y - 1, z + i * sz + oz, f"{trim}_trapdoor[facing={face},half=top,open=false]")
                p.set(x + i * sx + ox, y, z + i * sz + oz, flowers[(x + z + i) % len(flowers)])
            # Shutters either side.
            p.set(x - sx + ox, y, z - sz + oz, f"{trim}_trapdoor[facing={face},open=true,half=bottom]")
            p.set(x - sx + ox, y + 1, z - sz + oz, f"{trim}_trapdoor[facing={face},open=true,half=bottom]")
            p.set(x + 2 * sx + ox, y, z + 2 * sz + oz, f"{trim}_trapdoor[facing={face},open=true,half=bottom]")
            p.set(x + 2 * sx + ox, y + 1, z + 2 * sz + oz, f"{trim}_trapdoor[facing={face},open=true,half=bottom]")
    # Door with a porch roof and lanterns.
    mx = W // 2
    p.set(mx, 1, D, f"{trim}_door[half=lower,facing=south,hinge=left]")
    p.set(mx, 2, D, f"{trim}_door[half=upper,facing=south,hinge=left]")
    p.set(mx, 3, D, f"{log}[axis=x]")
    for x in range(mx - 1, mx + 2):
        p.set(x, 4, D + 1, f"{rslab}[type=bottom]")
    p.set(mx - 1, 3, D + 1, "lantern[hanging=true]")
    p.set(mx + 1, 3, D + 1, "lantern[hanging=true]")
    p.set(mx, 0, D + 1, "cobblestone_slab[type=top]")
    # Gable roof along z, overhanging by one block, with the gables filled with the wall material.
    p.roof(-1, -1, W + 1, D + 1, top + 1, "z", rstairs, rslab, rblock, gable=None)
    for z in (0, D):
        for x in range(1, W):
            hgt = min(x, W - x)
            for y in range(top + 1, top + 1 + hgt):
                p.set(x, y, z, p.mix(wall))
        p.set(W // 2, top + 2, z, "glass_pane[east=true,west=true]")
    # Chimney with a smoking campfire.
    cx, cz = W - 1, 2
    for y in range(1, top + W // 2 + 4):
        p.set(cx + 1, y, cz, p.mix("bricks*4,stone_bricks*1"))
    p.set(cx + 1, top + W // 2 + 4, cz, "campfire[lit=true,signal_fire=false]")
    # Inside: table, chairs, bed, bookshelf, light.
    p.set(2, 1, 2, "crafting_table")
    p.set(3, 1, 2, "barrel")
    p.set(W - 2, 1, D - 3, "oak_stairs[facing=north]")
    p.set(W - 2, 1, D - 2, f"{trim}_fence")
    p.set(W - 2, 2, D - 2, f"{trim}_pressure_plate")
    p.set(2, 1, D - 2, "bookshelf")
    p.set(2, 2, D - 2, "bookshelf")
    p.set(mx, 3, D // 2, "lantern[hanging=true]")
    if storeys > 1:
        p.set(2, 5, 2, "red_bed[part=foot,facing=south]")
        p.set(2, 5, 3, "red_bed[part=head,facing=south]")
        for y in range(1, 5):
            p.set(W - 1, y, 1 + y, f"{trim}_stairs[facing=north]")   # stairs up
            p.set(W - 1, 4, 1 + y, "air")
    return p


def fountain_plaza():
    """Spawn plaza, radius 15, centred at (15, 15): two-tier fountain, paving, benches, planters, lamps."""
    R = 15
    p = Piece("plaza", 2 * R + 1, 12, 2 * R + 1, seed=3)
    C = R
    for x in range(2 * R + 1):
        for z in range(2 * R + 1):
            dx, dz = x - C, z - C
            r = math.hypot(dx, dz)
            if r > R + 0.4:
                continue
            a = math.atan2(dz, dx)
            if r > R - 0.6:
                st = "polished_andesite"
            elif abs(r - 11) < 0.6:
                st = "chiseled_stone_bricks"
            elif abs(r - 7.5) < 0.5:
                st = "polished_deepslate"
            elif abs(math.sin(4 * a)) * r < 0.8 and r > 8:
                st = "smooth_stone"
            elif r > 8:
                st = "stone_bricks*5,andesite*2,polished_andesite*2"
            else:
                st = "polished_andesite*3,smooth_stone*1"
            p.set(x, 0, z, p.mix(st) if "*" in st else st)
    # Fountain: lower basin r 6 with a stair rim, inner pedestal with a raised bowl, spout on top.
    for x in range(2 * R + 1):
        for z in range(2 * R + 1):
            dx, dz = x - C, z - C
            r = math.hypot(dx, dz)
            if r <= 6.4:
                p.set(x, 0, z, "stone_bricks")
            if 5.5 < r <= 6.4:
                f = "north" if abs(dz) >= abs(dx) and dz < 0 else "south" if abs(dz) >= abs(dx) else "west" if dx < 0 else "east"
                face = {"north": "south", "south": "north", "west": "east", "east": "west"}[f]
                p.set(x, 1, z, f"stone_brick_stairs[facing={face},half=top]")
            elif r <= 5.5:
                p.set(x, 1, z, "water")
            if r <= 1.5:
                p.set(x, 1, z, "polished_diorite")
                p.set(x, 2, z, "polished_diorite")
    for y in (3, 4):
        p.disk(C, y, C, 0.4, "quartz_pillar")
    p.disk(C, 5, C, 2.6, "quartz_block")
    p.disk(C, 6, C, 2.6, "quartz_stairs[facing=north,half=top]", ring=0.9)
    p.disk(C, 6, C, 1.6, "water")
    p.set(C, 6, C, "quartz_pillar")
    p.set(C, 7, C, "quartz_pillar")
    p.set(C, 8, C, "sea_lantern")
    p.set(C, 9, C, "water")
    # Lily pads and light under the water.
    for dx, dz in ((3, 2), (-2, 3), (-3, -2), (2, -3)):
        p.set(C + dx, 0, C + dz, "sea_lantern")
        p.set(C + dx, 2, C + dz, "lily_pad")
    # Benches facing the fountain, and planters with small trees between them.
    for i in range(8):
        a = i * math.pi / 4
        x, z = C + round(9.5 * math.cos(a)), C + round(9.5 * math.sin(a))
        if i % 2 == 0:
            ux, uz = round(math.cos(a)), round(math.sin(a))
            face = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}[(ux, uz)]
            tx, tz = -uz, ux
            for k in (-1, 0, 1):
                p.set(x + k * tx, 1, z + k * tz, f"spruce_stairs[facing={face}]")
            p.set(x + 2 * tx, 1, z + 2 * tz, f"spruce_trapdoor[facing={face if tx == 0 else 'south'},open=true]")
        else:
            p.box(x - 1, 1, z - 1, x + 1, 1, z + 1, "stone_brick_wall")
            p.set(x, 1, z, "grass_block")
            for y in range(2, 5):
                p.set(x, y, z, "birch_log")
            p.disk(x, 5, z, 1.6, "birch_leaves[persistent=true]")
            p.disk(x, 6, z, 1.0, "birch_leaves[persistent=true]")
            for ox, oz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                p.set(x + ox, 2, z + oz, "azalea_leaves[persistent=true]")
    # Lamp posts on the outer ring.
    for i in range(12):
        a = i * math.pi / 6 + math.pi / 12
        x, z = C + round(13.5 * math.cos(a)), C + round(13.5 * math.sin(a))
        p.set(x, 1, z, "polished_deepslate_wall")
        p.set(x, 2, z, "polished_deepslate_wall")
        p.set(x, 3, z, "polished_deepslate_wall")
        p.set(x, 4, z, "lantern")
    return p


def portal_arch():
    """An arch 9 wide, opening 5 wide and 6 high, facing south. The glow inside is white glass: the plugin
    recolours it per game. Centre of the opening is x=4, z=2."""
    p = Piece("portal", 9, 12, 5, seed=5)
    for z in range(5):
        for x in range(9):
            p.set(x, 0, z, "polished_andesite" if x in (0, 8) or z in (0, 4) else "smooth_quartz")
    for x in (0, 1, 7, 8):
        for z in (1, 2, 3):
            for y in range(1, 8):
                inner = x in (1, 7)
                p.set(x, y, z, "quartz_pillar" if inner and z == 2 else "quartz_bricks" if inner else "chiseled_quartz_block" if y in (1, 7) else "smooth_quartz")
        p.set(x, 8, 2, "quartz_bricks")
    for x in range(1, 8):
        for z in (1, 2, 3):
            p.set(x, 8, z, "quartz_bricks")
            p.set(x, 9, z, "smooth_quartz_slab[type=bottom]" if z != 2 else "chiseled_quartz_block")
    p.set(4, 10, 2, "gold_block")
    p.set(4, 11, 2, "end_rod")
    # Curved top of the opening.
    for z in (1, 2, 3):
        p.set(2, 7, z, "quartz_stairs[facing=east,half=top]")
        p.set(6, 7, z, "quartz_stairs[facing=west,half=top]")
    # Gold trim and the glowing portal (placeholder colour), plus lanterns.
    for y in range(1, 8):
        p.set(1, y, 1, "gold_block" if y in (3, 6) else "quartz_bricks")
        p.set(7, y, 1, "gold_block" if y in (3, 6) else "quartz_bricks")
    for x in range(3, 6):
        for y in range(4, 8):
            p.set(x, y, 2, "white_stained_glass")
    p.set(2, 6, 2, "white_stained_glass")
    p.set(6, 6, 2, "white_stained_glass")
    for x, z in ((0, 0), (8, 0), (0, 4), (8, 4)):
        p.set(x, 1, z, "polished_andesite_wall")
        p.set(x, 2, z, "lantern")
    return p


def market_stall(name, canopy_a, canopy_b, goods):
    """5x4 stall facing south with a striped canopy and goods on the counter."""
    p = Piece(name, 5, 6, 4, seed=9)
    for x in (0, 4):
        for z in (0, 3):
            for y in range(1, 4):
                p.set(x, y, z, "spruce_fence")
    for x in range(5):
        for z in range(4):
            p.set(x, 4, z, canopy_a if x % 2 == 0 else canopy_b)
        p.set(x, 3, 3, f"{(canopy_a if x % 2 == 0 else canopy_b).replace('_wool', '_carpet')}")
    for x in range(1, 4):
        p.set(x, 1, 2, "barrel[facing=up]")
        p.set(x, 2, 2, goods[x % len(goods)])
    p.set(1, 1, 0, "composter")
    p.set(3, 1, 0, "barrel[facing=up]")
    p.set(2, 1, 0, "hay_block")
    return p


pieces = [
    house("house_a", "a", seed=11),
    house("house_b", "b", seed=12),
    house("tavern", "c", w=13, d=11, seed=13),
    fountain_plaza(),
    portal_arch(),
    market_stall("stall_red", "red_wool", "white_wool", ["pumpkin", "melon", "hay_block"]),
    market_stall("stall_blue", "blue_wool", "yellow_wool", ["barrel[facing=up]", "chest[facing=south]", "cake"]),
]
for piece in pieces:
    piece.save()

# Preview: everything side by side.
if "preview" in sys.argv:
    gap = 3
    width = sum(pc.s.size[0] for pc in pieces) + gap * len(pieces)
    depth = max(pc.s.size[2] for pc in pieces)
    pv = Piece("preview", width, 22, depth)
    ox = 0
    for pc in pieces:
        for (x, y, z), st in pc.s.blocks.items():
            pv.s.set(ox + x, y, z, st)
        ox += pc.s.size[0] + gap
    pv.render("se", scale=9)
