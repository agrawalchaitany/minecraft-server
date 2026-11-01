"""The Home Farm and the castle's people and animals (docs/citadel-design.md, "Home Farm" and "Townsfolk").

East ward (opened up when the outer curtain was pushed out to x ~ +-150):
    Farm Road     7 wide, straight from the east road to the Great Tithe Barn's wagon doors
    Farm Lane     5 wide, north-south across the farm road: to the byre and paddocks (south), coop and bees (north)
    Farmyard      where the barn used to stand: haystacks, a well, a frog pond, a rabbit hutch, a hay wain
    Cattle Byre   a long stone byre: a centre aisle, ten stalls with gates (cows, pigs, goats, sheep, llamas)
    Paddocks      two fenced paddocks south of the byre, water troughs and hay
    Hen House     a coop with nest boxes and a fenced run
    Bee Garden    an orchard of flowering trees with bee hives
West ward:
    Sheepfold     a walled fold with a shepherd's hut;  Kennels: the castle's hounds
"""
from __future__ import annotations

from citadel import G0, G1, G2
from citadel_below import U

g = G0 + 1
ROAD = "dirt_path*5,coarse_dirt*1,gravel*1"
FENCE = "oak_fence"


def build(R):
    roads(R)
    farmyard(R)
    byre(R)
    paddocks(R)
    hen_house(R)
    bee_garden(R)
    sheepfold(R)
    kennels(R)
    cow_pasture(R)
    physic_garden(R)
    townsfolk(R)


# ------------------------------------------------------------------------------------------------ helpers
def fence_ring(W, x1, z1, x2, z2, y, gates=(), mat=FENCE):
    """A fence round x1..x2, z1..z2 at y; gates is a list of (x, z, facing)."""
    gd = {(x, z): f for x, z, f in gates}
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if x in (x1, x2) or z in (z1, z2):
                if (x, z) in gd:
                    W.set(x, y, z, f"{mat}_gate[facing={gd[(x, z)]},open=false]")
                else:
                    W.set(x, y, z, mat)
                    W.set(x, y + 1, z, "air")


def trough(W, x, z, along="x", n=3):
    for k in range(n):
        W.set(x + (k if along == "x" else 0), g, z + (k if along == "z" else 0), "water_cauldron[level=3]")


# ------------------------------------------------------------------------------------------------ roads
def roads(R):
    W = R.W
    R.pave(74, -248, 110, -242, G0, ROAD)                         # Farm Road to the barn's west wagon door
    R.pave(95, -290, 99, -176, G0, ROAD)                          # Farm Lane
    R.pave(-103, -224, -74, -222, G0, ROAD)                       # west: to the sheepfold
    R.pave(-108, -262, -104, -225, G0, ROAD)                      # and on to the kennels
    for z in range(-286, -176, 14):
        R.L.lamp(94, g, z, h=4)
    for x in range(80, 110, 12):
        R.L.lamp(x, g, -249, h=4)
        R.L.lamp(x, g, -241, h=4)
    R.L.label(86, g + 3, -245, "Farm Road", "yellow")


# ------------------------------------------------------------------------------------------------ farmyard
def farmyard(R):
    W, L = R.W, R.L
    # Haystacks and a hay wain north of the road.
    for i, (x, z) in enumerate(((78, -258), (84, -256), (78, -252))):
        for dx in range(-1, 2):
            for dz in range(-1, 2):
                W.set(x + dx, g, z + dz, "hay_block")
                if abs(dx) + abs(dz) < 2:
                    W.set(x + dx, g + 1, z + dz, "hay_block")
        W.set(x, g + 2, z, "hay_block")
    W.box(88, g + 1, -260, 91, g + 1, -258, "spruce_slab[type=bottom]")
    for x, z in ((88, -260), (91, -260), (88, -258), (91, -258)):
        W.set(x, g, z, "dark_oak_trapdoor[facing=north,open=true]")
    W.box(89, g + 2, -259, 90, g + 2, -259, "hay_block")
    # The well.
    wx, wz = 104, -256
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            W.set(wx + dx, g, wz + dz, "cobblestone_wall" if (dx, dz) != (0, 0) else "water")
            W.set(wx + dx, G0, wz + dz, "water" if (dx, dz) == (0, 0) else "cobblestone")
    for dx, dz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        W.box(wx + dx, g + 1, wz + dz, wx + dx, g + 2, wz + dz, "spruce_fence")
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            W.set(wx + dx, g + 3, wz + dz, "spruce_slab[type=bottom]")
    W.set(wx, g + 2, wz, "iron_chain[axis=y]")
    W.set(wx, g + 1, wz, "lantern[hanging=true]")
    # A frog pond south of the road, reeds round it.
    for x in range(78, 92):
        for z in range(-238, -229):
            d = ((x - 85) / 6.5) ** 2 + ((z + 234) / 4.0) ** 2
            if d <= 1:
                W.set(x, G0, z, "water")
                W.set(x, G0 - 1, z, "clay")
                if (x * 7 + z) % 9 == 0:
                    W.set(x, g, z, "lily_pad")
            elif d <= 1.4 and (x + z) % 3 == 0:
                W.set(x, g, z, "tall_grass[half=lower]" if (x + z) % 2 else "fern")
    # A rabbit hutch.
    fence_ring(W, 100, -238, 108, -230, g, gates=[(104, -238, "north")], mat="spruce_fence")
    W.box(101, g, -237, 103, g, -236, "spruce_planks")
    W.box(101, g + 1, -237, 103, g + 1, -236, "spruce_trapdoor[facing=north,half=top]")
    for x in range(101, 108):
        for z in range(-237, -230):
            if (x + z) % 4 == 0 and W.get(x, g, z) in (None, "minecraft:air"):
                W.set(x, g, z, "carrots[age=7]")
                W.set(x, G0, z, "farmland[moisture=7]")
    L.label(95, g + 6, -254, "Farmyard", "yellow")
    R.check("farmyard", 96, g, -252)
    R.mob("frog", 85, G0 + 1, -234, n=3, spread=4)
    R.mob("rabbit", 105, g, -233, n=4, spread=2, baby=True)
    R.mob("chicken", 84, g, -252, n=3, spread=3)
    R.mob("cat", 82, g, -254, name="Mouser")
    R.mob("villager", 96, g, -250, yaw=180, name="Reeve Godric", job="farmer", still=True,
          say="Grain to the barn, beasts to the byre, and mind you shut the gates.")


# ------------------------------------------------------------------------------------------------ cattle byre
def byre(R):
    """A long stone byre (a 'cattle shed' of the home farm): central aisle along x with a cart door at each
    end, five stalls each side behind gates, hay racks and water at the back of each stall."""
    W, L = R.W, R.L
    x1, z1, x2, z2 = 100, -224, 128, -200
    R.building(x1, z1, x2, z2, G0, 7, "stone_bricks*4,cobblestone*2,mossy_stone_bricks*1", "x",
               roofb="spruce_planks", rst="spruce_stairs", floor="coarse_dirt", open_roof=True)
    for x in range(x1 + 1, x2):
        for z in range(-214, -209):
            W.set(x, G0, z, "cobblestone" if (x + z) % 4 else "andesite")
    for xe in (x1, x2):
        R.opening(xe, G0, -212, "z", 5, 4)
    stalls = []
    for k in range(5):
        sx = x1 + 2 + 5 * k
        for zs, zf, back in ((range(z1 + 1, -215), -215, z1 + 1), (range(-208, z2), -209, z2 - 1)):
            for z in zs:
                W.set(sx - 1, g, z, "spruce_fence")
                W.set(sx + 4, g, z, "spruce_fence")
            for x in range(sx, sx + 4):
                W.set(x, g, zf, "spruce_fence_gate[facing=" + ("south" if zf == -215 else "north") + ",open=false]"
                      if x == sx + 1 else "spruce_fence")
            W.set(sx, g, back, "hay_block")
            W.set(sx + 3, g, back, "water_cauldron[level=3]")
            W.set(sx + 1, g + 2, back, "spruce_trapdoor[facing=" + ("south" if back < -212 else "north") + ",open=true]")
            stalls.append((sx + 2, (back + zf) // 2))
    # Timber posts and tie beams under the open roof; lanterns over the aisle.
    for x in range(x1 + 4, x2 - 2, 5):
        for z in (-215, -209):
            W.box(x, g, z, x, G0 + 7, z, "stripped_spruce_log")
        W.box(x, G0 + 7, z1 + 1, x, G0 + 7, z2 - 1, "stripped_spruce_log[axis=z]")
        W.set(x, G0 + 6, -212, "iron_chain[axis=y]")
        W.set(x, G0 + 5, -212, "lantern[hanging=true]")
    for x in range(x1 + 1, x2):                                     # stone channel along the aisle
        if (x - x1) % 6 == 3:
            W.set(x, g, -214, "composter")
    L.label((x1 + x2) // 2, G0 + 13, -212, "Cattle Byre", "yellow")
    R.check("cattle byre", 104, g, -212)
    beasts = ["cow", "cow", "cow", "mooshroom", "pig", "pig", "goat", "sheep", "llama", "donkey"]
    for (sx, sz), kind in zip(stalls, beasts):
        R.mob(kind, sx, g, sz, n=2 if kind in ("cow", "pig", "sheep") else 1, spread=1, baby=True)
    R.mob("villager", 114, g, -212, yaw=90, name="Cowherd Edwy", job="butcher", still=True,
          say="Ten stalls and never a quiet one. The mooshroom's the Queen's, mind.")
    R.mob("cat", 120, g, -211)


def paddocks(R):
    W, L = R.W, R.L
    x1, z1, x2, z2 = 101, -194, 125, -180
    fence_ring(W, x1, z1, x2, z2, g, gates=[(x1, -190, "west"), (x1, -184, "west")])
    for z in range(z1 + 1, z2):
        W.set(113, g, z, FENCE)
    for xa in (103, 115):
        trough(W, xa, z1 + 1, "x", 3)
        W.set(xa + 6, g, z1 + 1, "hay_block")
        W.set(xa + 7, g, z1 + 1, "hay_block")
    L.label(113, g + 4, -187, "Horse & Sheep Paddocks", "green")
    R.mob("horse", 107, g, -187, n=3, spread=3)
    R.mob("sheep", 119, g, -187, n=6, spread=3, baby=True)


# ------------------------------------------------------------------------------------------------ hen house
def hen_house(R):
    W, L = R.W, R.L
    x1, z1, x2, z2 = 100, -292, 108, -285
    R.building(x1, z1, x2, z2, G0, 4, "spruce_planks*3,stripped_spruce_log*1", "x", roofb="spruce_planks",
               rst="spruce_stairs", floor="coarse_dirt", ceiling="spruce_planks", open_roof=True)
    R.opening(104, G0, z2, "x", 3, 3)
    for x in range(x1 + 1, x2):                                     # nest boxes and a perch
        W.set(x, g, z1 + 1, "barrel[facing=south]" if x % 2 else "hay_block")
        W.set(x, g + 2, z1 + 2, "spruce_fence")
    fence_ring(W, x1, z2 + 1, 112, -272, g, gates=[(x1, -278, "west")])
    for x in range(x1 + 1, 112):
        for z in range(z2 + 2, -272):
            if (x * 3 + z) % 7 == 0:
                W.set(x, G0, z, "coarse_dirt")
    trough(W, 110, -282, "z", 2)
    L.label(104, g + 8, -288, "Hen House", "yellow")
    L.label(104, g + 7, -288, "eggs for the castle kitchens", "gray")
    R.check("hen run", 104, g, -278)
    R.mob("chicken", 106, g, -278, n=10, spread=4, baby=True)
    R.mob("chicken", 104, g, -289, n=3, spread=2)
    R.mob("villager", 97, g, -278, yaw=90, name="Goodwife Joan", job="farmer", still=True,
          say="Eggs for the kitchens, feathers for the fletcher. Shut the gate behind you!")


def bee_garden(R):
    W, L = R.W, R.L
    for i, (x, z) in enumerate(((86, -290), (91, -284), (86, -278), (91, -272), (86, -268))):
        R.tree(x, g, z, "birch" if i % 2 else "cherry", h=4, r=2.0)
        W.set(x + 1, g + 2, z, "bee_nest[facing=east,honey_level=3]")
    for z in range(-289, -268, 4):
        W.set(89, g, z, "beehive[facing=east,honey_level=2]")
    flowers = ["cornflower", "allium", "oxeye_daisy", "azure_bluet", "dandelion", "lily_of_the_valley"]
    for x in range(84, 94):
        for z in range(-292, -266):
            if W.get(x, g, z) in (None, "minecraft:air") and (x * 5 + z * 3) % 4 == 0:
                W.set(x, g, z, flowers[(x + z) % len(flowers)])
    L.label(89, g + 7, -280, "Bee Garden", "yellow")
    R.mob("bee", 89, g + 1, -280, n=6, spread=3)


# ------------------------------------------------------------------------------------------------ west ward
def sheepfold(R):
    W, L = R.W, R.L
    x1, z1, x2, z2 = -132, -234, -108, -208
    for x in range(x1, x2 + 1):                                     # a dry-stone fold wall, gates in it
        for z in range(z1, z2 + 1):
            if x in (x1, x2) or z in (z1, z2):
                W.set(x, g, z, "mossy_cobblestone_wall" if (x + z) % 3 else "cobblestone_wall")
    for z in (-224, -223, -222):
        W.set(x2, g, z, "oak_fence_gate[facing=east,open=false]")
    trough(W, x1 + 2, z2 - 2, "x", 4)
    for x, z in ((-126, -228), (-116, -214)):
        W.set(x, g, z, "hay_block")
    # Shepherd's hut just south of the fold.
    hx1, hz1, hx2, hz2 = -130, -205, -122, -198
    R.building(hx1, hz1, hx2, hz2, G0, 4, "white_terracotta*3,stripped_oak_log*1", "x", roofb="dark_oak_planks",
               rst="dark_oak_stairs", ceiling="oak_planks")
    R.door(hx2, G0, -201, "east")
    W.set(-129, g, -204, "white_bed[part=head,facing=west]")
    W.set(-128, g, -204, "white_bed[part=foot,facing=west]")
    W.set(-129, g, -199, "loom")
    W.set(-128, g, -199, "barrel[facing=up]")
    W.set(-124, g, -199, "lantern")
    L.label(-120, g + 5, -221, "Sheepfold", "green")
    R.check("sheepfold", -112, g, -221)
    R.mob("sheep", -120, g, -221, n=12, spread=9, baby=True)
    R.mob("wolf", -112, g, -216, name="Shep")
    R.mob("villager", -106, g, -221, yaw=90, name="Shepherd Tom", job="shepherd", still=True,
          say="Two dozen ewes and every one with a name. That one's Bluebell.")


def kennels(R):
    W, L = R.W, R.L
    x1, z1, x2, z2 = -122, -272, -110, -262
    R.building(x1, z1, x2, z2 - 5, G0, 4, "stone_bricks*3,cobblestone*1", "x", roofb="spruce_planks",
               rst="spruce_stairs", floor="coarse_dirt", ceiling="spruce_planks")
    R.opening(-116, G0, z2 - 5, "x", 3, 3)
    fence_ring(W, x1, z2 - 4, x2, z2, g, gates=[(x2, -264, "east")], mat="spruce_fence")
    for x in range(x1 + 1, x2, 3):
        W.set(x, g, z1 + 1, "hay_block")
    W.set(x2 - 2, g, z2 - 1, "water_cauldron[level=3]")
    L.label(-116, g + 7, -267, "Kennels", "gray")
    R.mob("wolf", -116, g, -264, n=4, spread=3, name="Hound")
    R.mob("villager", -107, g, -264, yaw=90, name="Kennelman Hob", job="leatherworker", still=True,
          say="The King's hounds. Don't let the big one see you've a sausage.")


def cow_pasture(R):
    """A large fenced pasture for the dairy herd, with an open milking shed, water and hay."""
    W, L = R.W, R.L
    x1, z1, x2, z2 = -140, -260, -112, -238
    fence_ring(W, x1, z1, x2, z2, g, gates=[(x2, -249, "east"), (x2, -248, "east")])
    sx1, sz1, sx2, sz2 = -139, -259, -131, -253                      # the milking shed: open front, hay rack
    for x in range(sx1, sx2 + 1):
        for z in range(sz1, sz2 + 1):
            W.set(x, G0, z, "cobblestone" if (x + z) % 3 else "coarse_dirt")
            if (x in (sx1, sx2) and z in (sz1, sz2)) or (x in (sx1, sx2) and z == (sz1 + sz2) // 2):
                W.box(x, g, z, x, g + 3, z, "stripped_spruce_log")
    W.gable(sx1, sz1, sx2, sz2, g + 4, "x", "spruce_stairs", "spruce_planks", overhang=1)
    for x in range(sx1 + 1, sx2):
        W.set(x, g, sz1, "hay_block")
        W.set(x, g + 1, sz1, "spruce_trapdoor[facing=south,open=true]")
    W.set(sx2 - 1, g, sz2 - 1, "cauldron")
    W.set(sx2 - 2, g, sz2 - 1, "barrel[facing=up]")
    trough(W, -124, z2 - 1, "x", 4)
    for x, z in ((-120, -254), (-128, -244)):
        W.set(x, g, z, "hay_block")
    L.label(-126, g + 5, -249, "Cow Pasture", "green")
    L.label(-126, g + 4, -249, "milk and butter for the castle", "gray")
    R.check("cow pasture", -118, g, -249)
    R.mob("cow", -126, g, -248, n=10, spread=8, baby=True)
    R.mob("villager", -110, g, -251, yaw=90, name="Milkmaid Bess", job="farmer", still=True,
          say="Ten cows, ten pails, every dawn. The brindled one kicks.")


def physic_garden(R):
    """The Physic (herb) Garden: a hedged square of raised herb beds on gravel paths, quartered by cross
    walks with a basin at the crossing, and the herbalist's still-room."""
    W, L = R.W, R.L
    x1, z1, x2, z2 = -104, -300, -66, -266
    cx, cz = -85, -283
    hedge = "azalea_leaves[persistent=true]"
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            W.set(x, G0, z, "gravel" if (x + z) % 5 else "coarse_dirt")
            for y in range(g, g + 3):
                if W.get(x, y, z) and "beehive" not in (W.get(x, y, z) or ""):
                    W.set(x, y, z, "air")
            if (x in (x1, x2) or z in (z1, z2)) and not (abs(z - cz) <= 1 and x == x2) and not (abs(x - cx) <= 1 and z == z2):
                W.set(x, g, z, hedge)
    herbs = ["allium", "cornflower", "azure_bluet", "oxeye_daisy", "lily_of_the_valley", "poppy", "dandelion",
             "torchflower", "blue_orchid", "red_tulip", "white_tulip", "pink_tulip", "orange_tulip"]
    crops = ["wheat[age=7]", "carrots[age=7]", "potatoes[age=7]", "beetroots[age=3]"]
    k = 0
    for bx in range(x1 + 2, x2 - 3, 5):                             # beds 3 wide, 1-block walks between
        for bz in range(z1 + 2, z2 - 1, 7):
            if abs(bx + 1 - cx) <= 3 or abs(bz + 2 - cz) <= 3 or (bx <= -95 and bz <= -289):
                continue
            k += 1
            for x in range(bx, bx + 3):
                for z in range(bz, bz + 5):
                    edge = x in (bx, bx + 2) or z in (bz, bz + 4)
                    if edge:
                        W.set(x, G0, z, "mud_bricks")
                        W.set(x, g, z, "spruce_trapdoor[facing=north,half=bottom]")
                    elif k % 3 == 0:
                        W.set(x, G0, z, "farmland[moisture=7]")
                        W.set(x, g, z, crops[(x + z + k) % 4])
                    elif k % 3 == 1:
                        W.set(x, G0, z, "grass_block")
                        W.set(x, g, z, herbs[(x * 3 + z + k) % len(herbs)])
                    else:
                        W.set(x, G0, z, "grass_block")
                        W.set(x, g, z, "sweet_berry_bush[age=3]" if (x + z) % 2 else "fern")
    for dx in range(-2, 3):                                         # the basin at the crossing
        for dz in range(-2, 3):
            if max(abs(dx), abs(dz)) == 2:
                W.set(cx + dx, g, cz + dz, "stone_brick_wall")              # a parapet: nobody falls in
            else:
                W.set(cx + dx, G0, cz + dz, "water")
                W.set(cx + dx, G0 - 1, cz + dz, "stone_bricks")
    for x, z in ((x1 + 1, z1 + 1), (x2 - 1, z1 + 1), (x1 + 1, z2 - 1), (x2 - 1, z2 - 1)):
        W.set(x, g, z, "beehive[facing=south,honey_level=2]")
    # The still-room: where the herbs are dried and the physic brewed.
    hx1, hz1, hx2, hz2 = -103, -299, -95, -290
    R.building(hx1, hz1, hx2, hz2, G0, 4, "white_terracotta*3,stripped_oak_log*1", "x", roofb="dark_oak_planks",
               rst="dark_oak_stairs", ceiling="oak_planks")
    R.door(hx2, G0, -295, "east")
    W.set(-102, g, -298, "brewing_stand")
    W.set(-101, g, -298, "cauldron")
    W.set(-100, g, -298, "bookshelf")
    W.set(-99, g, -298, "barrel[facing=up]")
    W.set(-102, g, -291, "crafting_table")
    for x in range(-102, -96):
        W.set(x, g + 3, -294, "iron_chain[axis=x]")
    W.set(-97, g, -291, "lantern")
    L.label(cx, g + 5, cz, "Physic Garden", "green")
    L.label(cx, g + 4, cz, "herbs for the kitchens and the infirmary", "gray")
    R.check("herb garden", cx + 3, g, cz)
    R.check("still-room", -98, g, -295)
    R.mob("villager", -93, g, -295, yaw=90, name="Herbwife Maud", job="cleric", still=True,
          say="Feverfew, rue and sage. Mind the foxglove, it bites back.")
    R.mob("bee", cx, g + 2, cz, n=4, spread=8)
    R.mob("rabbit", -76, g, -272)


# ------------------------------------------------------------------------------------------------ townsfolk
def townsfolk(R):
    """The people of the castle at their work, and the animals that belong in its buildings."""
    m = R.mob
    g1, g2 = G1 + 1, G2 + 1
    # Outer ward.
    for x, z in ((-6, -149), (6, -149)):
        m("iron_golem", x, g, z, yaw=180, still=True)
    m("villager", 4, g, -151, yaw=270, name="Gatewarden", job="weaponsmith", still=True,
      say="Welcome to the Citadel. Up the Great Stair to the Court of Honour, the Keep beyond.")
    for k, x in enumerate(range(20, 50, 8)):                        # the stables
        m("horse" if k % 2 == 0 else "donkey", x, g, -161)
        m("horse" if k % 2 else "mule", x, g, -153)
    m("villager", 30, g, -157, yaw=90, name="Master of Horse", job="leatherworker", still=True,
      say="Finest horses in the realm. The grey's for the tilt, the bay's the Queen's.")
    m("horse", -48, g, -160)
    m("horse", -30, g, -154)
    m("villager", 80, g, -214, yaw=270, name="Smith Wayland", job="armorer", still=True,
      say="Mail for the guard, shoes for the horses, hinges for every door in the place.")
    m("villager", 87, g, -220, yaw=180, name="Swordsmith Brand", job="weaponsmith", still=True)
    m("villager", 84, g, -210, yaw=90, name="Fletcher Ilsa", job="fletcher", still=True)
    m("villager", 80, g, -190, yaw=90, name="Sergeant Hal", job="weaponsmith", still=True,
      say="Barracks. Fifty men-at-arms and not one can make his bed.")
    m("villager", -80, g, -192, yaw=270, name="Baker Hilde", job="farmer", still=True,
      say="Bread for three hundred mouths, every morning before the bell.")
    m("villager", -80, g, -196, yaw=270, name="Brewer Alys", job="cleric", still=True)
    m("villager", -78, g, -242, yaw=270, name="Fisher Ned", job="fisherman", still=True,
      say="Carp for Fridays. The pike's the size of a dog, I swear it.")
    for kind in ("cod", "salmon", "tropical_fish", "salmon"):
        m(kind, -83, G0, -242, spread=2)
    m("parrot", 70, g + 1, -275, n=3, spread=3)
    m("villager", 68, g, -275, yaw=90, name="Falconer Wat", job="leatherworker", still=True)
    # Middle castle.
    for x in (-10, 10):
        m("iron_golem", x, g1, -177, yaw=180, still=True)
    m("villager", -49, g1, -186, yaw=0, name="Master Cook", job="butcher", still=True,
      say="Three spits, two ovens and one cook. Out of my kitchen!")
    m("cat", -46, g1, -184, name="Kitchen Cat")
    m("villager", -49, g1, -228, yaw=180, name="Steward Osric", job="librarian", still=True,
      say="The Great Hall seats four hundred. The King dines on the dais at noon.")
    m("villager", -52, g1, -212, yaw=90, name="Serving Man", job="nitwit", still=True)
    m("villager", 47, g1 + 2, -238, yaw=0, name="Father Bede", job="cleric", still=True,
      say="Peace be with you. The royal tombs lie below the nave.")
    m("villager", 46, g1, -190, yaw=90, name="Brother Cuthbert", job="librarian", still=True)
    m("villager", 4, g1, -205, yaw=180, name="Herald", job="cartographer", still=True,
      say="Hear ye! The Court of Honour. The Keep and the Throne Room lie up the Royal Stair.")
    m("cat", -6, g1, -212)
    m("cat", 8, g1, -222)
    m("allay", 0, g1 + 3, -201, still=True)
    # High castle and the keep.
    for x in (-6, 6):
        m("iron_golem", x, g2, -263, yaw=180, still=True)
    for x in (-10, 10):
        m("iron_golem", x, g2, -309, yaw=0, still=True)
    m("villager", 4, g2, -306, yaw=0, name="Lord Chamberlain", job="librarian", still=True,
      say="You stand before the Throne. Bow, if you please.")
    m("villager", -23, g2, -296, yaw=90, name="Master Armourer", job="armorer", still=True)
    m("villager", 22, g2, -294, yaw=270, name="Master of the Coin", job="cartographer", still=True,
      say="Every coin counted twice. The vault is behind the bars, and stays there.")
    m("villager", -14, 119, -290, yaw=180, name="Royal Librarian", job="librarian", still=True,
      say="Twelve thousand volumes. Quiet, please.")
    m("villager", -20, 119, -274, yaw=0, name="Royal Cartographer", job="cartographer", still=True)
    for x, z in ((10, -292), (18, -292), (14, -288)):
        m("villager", x, 119, z, yaw=180, name="Councillor", job="mason", still=True)
    for x, z in ((-6, -296), (6, -304), (0, -294)):
        m("villager", x, 127, z, yaw=180, name="Courtier", job="nitwit", still=True)
    m("villager", 39, g2, -297, yaw=90, name="Royal Gardener", job="farmer", still=True,
      say="Oranges, in this climate! The Queen insists.")
    m("parrot", 44, g2 + 1, -300, n=2, spread=3)
    m("cat", -46, g2, -298, name="The Queen's Cat")
    # Below.
    m("villager", -49, G0 + 1, -230, yaw=180, name="Cellarer", job="cleric", still=True,
      say="Wine, ale and salt pork for a siege of a year.")
    W = R.W
    W.set(-50, G0 + 1, -203, "copper_chest[facing=south]")       # the golems sort the cellar's stores
    for x in (-49, -48, -47):
        W.set(x, G0 + 1, -203, "chest[facing=south]")
    m("copper_golem", -49, G0 + 1, -208, n=2, spread=2)
    m("villager", 9, G1 + 1, -279, yaw=270, name="Gaoler Grim", job="nitwit", still=True,
      say="Nobody leaves without the King's word. Nobody.")
    for x, z in ((-8, -305), (9, -295)):
        m("villager", x, G1 + 1, z, yaw=90, name="Prisoner", job="nitwit", still=True)
    m("axolotl", 8, G0, -220, n=3, spread=4)
    m("glow_squid", -8, G0, -205, n=2, spread=3)
    m("wandering_trader", 6, U + 1, -150, yaw=270, name="Wandering Merchant", still=True,
      say="Rare goods from beyond the Underway! ...Not for sale today, alas.")
    m("trader_llama", 9, U + 1, -148, still=True)
    m("trader_llama", 9, U + 1, -152, still=True)


# ------------------------------------------------------------------------------------------------ placement check
WATER_KINDS = ("cod", "salmon", "tropical_fish", "axolotl", "glow_squid", "squid", "pufferfish")
TALL = {"iron_golem": 3, "horse": 2, "donkey": 2, "mule": 2, "llama": 2, "trader_llama": 2, "villager": 2,
        "wandering_trader": 2, "goat": 2, "cow": 2, "mooshroom": 2}
FLYING = ("allay", "bee", "parrot")


def settle(W, mobs):
    """Move every mob to the nearest spot it can stand in (floor below, head room above; water for fish).
    Returns the list kept; prints any that found no room."""
    def name(x, y, z):
        st = W.get(x, y, z)
        return st.split("[", 1)[0].split(":", 1)[-1] if st else "air"

    def clear(x, y, z):
        n = name(x, y, z)
        return n in ("air", "short_grass", "tall_grass", "fern", "dandelion", "poppy", "cornflower", "allium",
                     "azure_bluet", "oxeye_daisy", "lily_of_the_valley", "carrots", "wheat", "pink_petals")

    def ok(kind, x, y, z):
        if kind in WATER_KINDS:
            return name(x, y, z) == "water"
        if kind in FLYING:
            return clear(x, y, z) and clear(x, y + 1, z)
        if not W.solid(x, y - 1, z) or name(x, y - 1, z).endswith(("_fence", "_wall", "fence_gate")):
            return False
        return all(clear(x, y + k, z) for k in range(TALL.get(kind, 1)))

    kept, lost = [], []
    for m in mobs:
        if m.get("seated"):
            kept.append(m)                     # sits exactly on its seat
            continue
        x, y, z = int(m["x"] // 1), int(round(m["y"])), int(m["z"] // 1)
        if m["type"] in WATER_KINDS:
            y = int(m["y"] // 1)
        best = None
        for r in range(0, 6):
            for dy in (0, 1, -1, 2, -2):
                for dx in range(-r, r + 1):
                    for dz in range(-r, r + 1):
                        if max(abs(dx), abs(dz)) != r:
                            continue
                        if ok(m["type"], x + dx, y + dy, z + dz):
                            best = (x + dx, y + dy, z + dz)
                            break
                    if best:
                        break
                if best:
                    break
            if best:
                break
        if best is None:
            lost.append(m)
            continue
        m["x"], m["y"], m["z"] = best[0] + 0.5, best[1] + (0.1 if m["type"] in WATER_KINDS else 0), best[2] + 0.5
        kept.append(m)
    print(f"  townsfolk: {len(kept)} placed" + (f", {len(lost)} found no room: " +
          ", ".join(f"{m['type']}@{int(m['x'])},{int(m['y'])},{int(m['z'])}" for m in lost) if lost else ""))
    return kept
