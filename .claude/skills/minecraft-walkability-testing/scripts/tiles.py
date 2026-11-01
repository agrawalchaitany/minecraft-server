"""Shared loader: iterate the blocks of a tiled build, in absolute coordinates.

A build is either a layout.json ({"tiles": [{"file": "name", "x": .., "y": .., "z": ..}]}, files next to it as
name.nbt) or a single .nbt (placed at 0, 0, 0). Needs: pip install nbtlib
"""
from __future__ import annotations

import json
import os

import nbtlib


def state_string(p) -> str:
    name = str(p["Name"])
    props = p.get("Properties")
    if props:
        return name + "[" + ",".join(f"{k}={v}" for k, v in sorted(props.items())) + "]"
    return name


def tiles(path):
    if path.endswith(".json"):
        base = os.path.dirname(os.path.abspath(path))
        for t in json.load(open(path))["tiles"]:
            yield os.path.join(base, t["file"] + ".nbt"), (int(t["x"]), int(t["y"]), int(t["z"]))
    else:
        yield path, (0, 0, 0)


def blocks(path, box=None):
    """Yield (x, y, z, state) for every stored block; box = (x1, y1, z1, x2, y2, z2) limits it (inclusive)."""
    for f, (ox, oy, oz) in tiles(path):
        n = nbtlib.load(f)
        sx, sy, sz = (int(v) for v in n["size"])
        if box and (ox > box[3] or ox + sx <= box[0] or oy > box[4] or oy + sy <= box[1]
                    or oz > box[5] or oz + sz <= box[2]):
            continue
        pal = [state_string(p) for p in n["palette"]]
        for b in n["blocks"]:
            x, y, z = (int(v) for v in b["pos"])
            x, y, z = x + ox, y + oy, z + oz
            if box and not (box[0] <= x <= box[3] and box[1] <= y <= box[4] and box[2] <= z <= box[5]):
                continue
            yield x, y, z, pal[int(b["state"])]
