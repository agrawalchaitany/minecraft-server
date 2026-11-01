"""Print a vertical section through a generated build, read straight from its .nbt tiles.

    python section.py BUILD x FIXED A1 A2 Y1 Y2    # plane x = FIXED, columns run along z from A1 to A2
    python section.py BUILD z FIXED A1 A2 Y1 Y2    # plane z = FIXED, columns run along x from A1 to A2

BUILD is a layout.json or a single .nbt. Legend:
    .  air          #  solid       ^ v > <  stairs (facing north / south / east / west)
    D  door         =  trapdoor    *  light (lantern, torch, lamp, sea lantern...)   |  chain
    ~  water        F  fence, wall, bars, pane

Example: is there head room over every step of a stair climbing north at x = 0?
    python section.py island/layout.json x 0 -250 -280 60 90
"""
from __future__ import annotations

import sys

from tiles import blocks

LIGHTS = ("lantern", "torch", "sea_lantern", "glowstone", "shroomlight", "froglight", "redstone_lamp", "end_rod")


def ch(s):
    if s is None:
        return "."
    n = s.split("[", 1)[0].split(":", 1)[-1]
    if n in ("air", "cave_air", "structure_void"):
        return "."
    if n.endswith("_stairs"):
        f = s.split("facing=")[1].split(",")[0].rstrip("]") if "facing=" in s else ""
        return {"north": "^", "south": "v", "east": ">", "west": "<"}.get(f, "S")
    if n.endswith("trapdoor"):
        return "="
    if n.endswith("door"):
        return "D"
    if any(k in n for k in LIGHTS):
        return "*"
    if "chain" in n:
        return "|"
    if n in ("water", "bubble_column"):
        return "~"
    if n.endswith(("_fence", "_wall", "iron_bars", "_pane", "fence_gate")):
        return "F"
    return "#"


def main():
    if len(sys.argv) != 8:
        print(__doc__)
        sys.exit(1)
    build, axis = sys.argv[1], sys.argv[2]
    fixed, a1, a2, y1, y2 = map(int, sys.argv[3:])
    lo, hi = min(a1, a2), max(a1, a2)
    box = (fixed, y1, lo, fixed, y2, hi) if axis == "x" else (lo, y1, fixed, hi, y2, fixed)
    grid = {}
    for x, y, z, st in blocks(build, box):
        grid[(z if axis == "x" else x, y)] = st
    step = 1 if a2 >= a1 else -1
    cols = list(range(a1, a2 + step, step))
    print(f"section {axis} = {fixed}; columns {'z' if axis == 'x' else 'x'} {a1} -> {a2}")
    print("      " + "".join(str(abs(a) % 10) for a in cols))
    for y in range(y2, y1 - 1, -1):
        print(f"{y:5} " + "".join(ch(grid.get((a, y))) for a in cols))


if __name__ == "__main__":
    main()
