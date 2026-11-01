"""Top-down map of a generated build as a PNG with a labelled coordinate grid, read from its .nbt tiles.

    python topdown.py BUILD X1 Z1 X2 Z2 OUT.png [--ymax 200] [--scale 4] [--grid 20]

Colours: grass/leaves green, water blue, wood brown, paths tan, stone grey, dark roofs dark grey; brighter =
higher. Use it to see where there is free room, whether walls close, and what crowds what.
Needs: pip install nbtlib pillow
"""
from __future__ import annotations

import argparse

from PIL import Image, ImageDraw

from tiles import blocks


def colour(y, st):
    n = st.split("[", 1)[0].split(":", 1)[-1]
    if any(k in n for k in ("grass", "leaves", "moss", "azalea")):
        c = (70, 140, 60)
    elif "water" in n:
        c = (50, 90, 200)
    elif "deepslate" in n or "blackstone" in n:
        c = (55, 55, 60)
    elif any(k in n for k in ("spruce", "oak", "birch", "hay", "log", "planks")):
        c = (150, 105, 60)
    elif any(k in n for k in ("path", "gravel", "coarse", "sand")):
        c = (170, 150, 110)
    elif "quartz" in n or "calcite" in n or "diorite" in n:
        c = (225, 220, 210)
    else:
        c = (130, 130, 130)
    k = 0.6 + (y - 60) / 80
    return tuple(max(0, min(255, int(v * k))) for v in c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("build")
    ap.add_argument("x1", type=int)
    ap.add_argument("z1", type=int)
    ap.add_argument("x2", type=int)
    ap.add_argument("z2", type=int)
    ap.add_argument("out")
    ap.add_argument("--ymin", type=int, default=-64)
    ap.add_argument("--ymax", type=int, default=320)
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--grid", type=int, default=20)
    a = ap.parse_args()
    top = {}
    for x, y, z, st in blocks(a.build, (a.x1, a.ymin, a.z1, a.x2, a.ymax, a.z2)):
        n = st.split("[", 1)[0].split(":", 1)[-1]
        if n in ("air", "cave_air", "structure_void", "light"):
            continue
        if (x, z) not in top or y > top[(x, z)][0]:
            top[(x, z)] = (y, st)
    S = a.scale
    im = Image.new("RGB", ((a.x2 - a.x1 + 1) * S, (a.z2 - a.z1 + 1) * S), (20, 20, 30))
    d = ImageDraw.Draw(im)
    for (x, z), (y, st) in top.items():
        px, pz = (x - a.x1) * S, (z - a.z1) * S
        d.rectangle([px, pz, px + S - 1, pz + S - 1], fill=colour(y, st))
    for gx in range(a.x1 - a.x1 % a.grid, a.x2 + 1, a.grid):
        d.line([((gx - a.x1) * S, 0), ((gx - a.x1) * S, im.height)], fill=(255, 0, 0))
        d.text(((gx - a.x1) * S + 2, 2), str(gx), fill=(255, 255, 0))
    for gz in range(a.z1 - a.z1 % a.grid, a.z2 + 1, a.grid):
        d.line([(0, (gz - a.z1) * S), (im.width, (gz - a.z1) * S)], fill=(255, 0, 0))
        d.text((2, (gz - a.z1) * S + 2), str(gz), fill=(255, 255, 0))
    im.save(a.out)
    print(f"wrote {a.out} ({im.width}x{im.height})")


if __name__ == "__main__":
    main()
