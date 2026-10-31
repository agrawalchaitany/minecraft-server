"""Renders the whole lobby layout from the structure files, placed the way the Network plugin places them
(keep BUILDS in sync with Hub.java). The island is drawn as a simple grass disk, without trees."""
import math
import sys
from pathlib import Path

from mcstructure_mcp.assets import Assets
from mcstructure_mcp.render import Renderer
from mcstructure_mcp.shapes import turn_state
from mcstructure_mcp.structure import DATA_VERSIONS, Structure

S = Path("/lobby/structures")
R = 80
BUILDS = [
    ("plaza", -15, -15, 0), ("castle", -27, -68, 0),
    ("house_a", 27, -15, 0), ("house_b", 42, -15, 0), ("stall_red", 57, -6, 0),
    ("tavern", 43, 19, 180), ("house_b", 58, 19, 180), ("stall_blue", 65, 10, 180),
    ("house_b", -39, -15, 0), ("house_a", -54, -15, 0), ("stall_blue", -61, -6, 0),
    ("tavern", -27, 19, 180), ("house_a", -46, 19, 180), ("stall_red", -61, 10, 180),
]
CW = {"north": "east", "east": "south", "south": "west", "west": "north"}
HALF = {"north": "south", "south": "north", "east": "west", "west": "east"}


def rotate(state, deg):
    table = {0: {}, 90: CW, 180: HALF, 270: {v: k for k, v in CW.items()}}[deg]
    return turn_state(state, table) if table else state


def transform(x, z, deg):
    return {0: (x, z), 90: (-z, x), 180: (-x, -z), 270: (z, -x)}[deg]


def portals(n):
    out = []
    for i in range(n):
        a = math.radians(-20 + 220 * i / (n - 1)) if n > 1 else math.pi / 2
        cx, cz = 23 * math.cos(a), 23 * math.sin(a)
        if abs(cx) > abs(cz):
            ux, uz = int(math.copysign(1, cx)), 0
        else:
            ux, uz = 0, int(math.copysign(1, cz))
        x, z = round(cx), round(cz)
        if uz == 1:
            out.append(("portal", x - 4, z - 2, 0))
        elif uz == -1:
            out.append(("portal", x + 4, z + 2, 180))
        elif ux == 1:
            out.append(("portal", x - 2, z + 4, 270))
        else:
            out.append(("portal", x + 2, z - 4, 90))
    return out


span = 2 * R + 1
world = Structure(size=(span, 56, span), data_version=DATA_VERSIONS["1.21.10"])
for x in range(-R, R + 1):
    for z in range(-R, R + 1):
        if math.hypot(x, z) <= R - 2:
            on_street = 1 <= z <= 3 and 14 <= abs(x) <= 66 or abs(x) <= 1 and 14 < z <= 32
            world.set(x + R, 0, z + R, "minecraft:dirt_path" if on_street else "minecraft:grass_block")
for name, ox, oz, deg in BUILDS + portals(int(sys.argv[1]) if len(sys.argv) > 1 else 6):
    st = Structure.load(S / f"{name}.nbt")
    for (x, y, z), state in st.blocks.items():
        if state == "minecraft:structure_void":
            continue
        dx, dz = transform(x, z, deg)
        wx, wz = ox + dx + R, oz + dz + R
        if world.inside(wx, y, wz):
            world.set(wx, y, wz, rotate(state, deg))
img = Renderer(Assets()).iso(world, scale=6, yaw=0)
img.save("/lobby/renders/lobby-overview.png")
print("overview", img.size)
