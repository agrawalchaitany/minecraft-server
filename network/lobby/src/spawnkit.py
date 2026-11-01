"""Shared pieces for the small themed lobbies (town.py: the Town hub; harvest.py: the Survival #1 spawn).

They reuse island.py's building helpers (house, market_stall, lamp, label, mob...) by pointing that module at a
fresh, small World before building, and export the same tiles + layout.json the Network plugin reads.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, "/lobby/src")
from world import World, fbm, rnd  # noqa: E402

# The network's name, shown on the wordmark and the boards. Change it here (or NETWORK_NAME in the env).
NAME = os.environ.get("NETWORK_NAME", "EMBERVALE").upper()

FONT = {  # 5 x 7 block letters
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10011", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    " ": ["000", "000", "000", "000", "000", "000", "000"],
}


def wordmark(W, text, cx, y0, z, scale=2, face="gold_block", edge="yellow_concrete", back="black_concrete"):
    """Giant block letters in the x-y plane at depth z, readable from the south (+z). Each letter pixel is
    scale x scale; a darker edge and a back layer one block behind give the letters depth."""
    rows = len(FONT["A"])
    widths = [len(FONT.get(ch, FONT[" "])[0]) for ch in text]
    total = (sum(widths) + len(text) - 1) * scale
    x = cx - total // 2
    cells = set()
    for ch, w in zip(text, widths):
        g = FONT.get(ch, FONT[" "])
        for r in range(rows):
            for c in range(w):
                if g[r][c] == "1":
                    for dx in range(scale):
                        for dy in range(scale):
                            cells.add((x + c * scale + dx, y0 + (rows - 1 - r) * scale + dy))
        x += (w + 1) * scale
    # Gold faces; a dark shadow one block behind and offset down-right gives the letters depth and an outline.
    for (px, py) in cells:
        for ox, oy in ((1, -1), (1, 0), (0, -1)):
            if (px + ox, py + oy) not in cells:
                W.set(px + ox, py + oy, z, back)
        W.set(px, py, z - 1, back)
    for (px, py) in cells:
        W.set(px, py, z, face if (px + py) % 7 else edge)
    return total


def export(W, out: Path, layout: dict):
    """Write tiles + layout.json; layout["version"] is a hash of the blocks, so the plugin rebuilds exactly
    when the build changes."""
    from world import connect_all
    print(f"  connected {connect_all(W)} fences, walls, panes and bars")
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("tile_*.nbt"):
        f.unlink()
    tiles = []
    h = hashlib.sha1()
    for tx, tz, t in W.tiles(56):
        name = f"tile_{tx // 56}_{tz // 56}"
        t.save(out / f"{name}.nbt")
        h.update((out / f"{name}.nbt").read_bytes())
        tiles.append({"file": name, "x": W.x0 + tx, "y": W.y0, "z": W.z0 + tz})
    layout["tiles"] = tiles
    layout["bounds"] = {"x1": W.x0, "y1": W.y0, "z1": W.z0, "x2": W.x0 + W.s.size[0] - 1,
                        "y2": W.y0 + W.s.size[1] - 1, "z2": W.z0 + W.s.size[2] - 1}
    h.update(json.dumps({k: v for k, v in layout.items() if k != "tiles"}, sort_keys=True).encode())
    layout["version"] = h.hexdigest()[:12]
    (out / "layout.json").write_text(json.dumps(layout, indent=1))
    print(f"wrote {len(tiles)} tiles and layout.json to {out} (version {layout['version']}, {len(W.s.blocks)} blocks)")


def use(island_mod, W, ground_y):
    """Point island.py's helpers at a fresh World and empty state."""
    I = island_mod
    I.W = W
    I.TOPS.clear()
    I.claims.clear()
    I.CLAIM_GRID.clear()
    I.labels.clear()
    I.layout.clear()
    I.layout.update({"labels": I.labels, "mobs": []})
    I.CHECKS.clear()
    I.Y = ground_y


def floating_land(I, cx, cz, rx, rz, top, depth=34, seed=5, grass="grass_block", wobble=0.06):
    """A floating island whose top is flat at `top` (an ellipse with a wavy coast), as a shell."""
    from world import shell_land
    W = I.W
    under = W.mix(I.UNDER_1)
    under2 = W.mix(I.UNDER_2)
    dirt = W.mix("dirt*6,coarse_dirt*1,rooted_dirt*1")
    cols = {}
    for x in range(cx - rx - 4, cx + rx + 5):
        for z in range(cz - rz - 4, cz + rz + 5):
            t = math.atan2((z - cz) / rz, (x - cx) / rx)
            e = math.hypot((x - cx) / rx, (z - cz) / rz) * (1 + wobble * math.sin(5 * t + seed) + 0.03 * fbm(x, z, 9, seed))
            if e > 1:
                continue
            d = int(depth * (1 - e * e) ** 0.6 + 3 + 3 * fbm(x, z, 7, seed + 1))
            cols[(x, z)] = (top, top - d)
            I.TOPS[(x, z)] = top

    def block_at(x, y, z, t, b):
        k = t - y
        return grass if k == 0 else dirt if k <= 3 else under if k <= 12 else under2

    shell_land(W, cols, block_at)
    for (x, z), (t, b) in cols.items():
        if rnd(x, z, seed + 9) < 0.004 and math.hypot((x - cx) / rx, (z - cz) / rz) < 0.8:
            I.spire_down(x, b, z, 2 + int(rnd(x, z, 3) * 2), 6 + int(rnd(x, z, 4) * 10))
    return cols


def dead_tree(W, x, gy, z, h=16, seed=0, wood="pale_oak_log", moss=True):
    """A giant twisted dead tree: a leaning trunk that splits into crooked branches, pale moss hanging."""
    tx, tz = float(x), float(z)
    lean = (rnd(x, z, seed) - 0.5) * 0.5, (rnd(z, x, seed) - 0.5) * 0.5
    for y in range(gy + 1, gy + h):
        r = 1.6 if y < gy + 4 else 1.0 if y < gy + h * 0.6 else 0.6
        W.disk(round(tx), y, round(tz), r, wood)
        tx += lean[0]
        tz += lean[1]
    for b in range(5):
        a = rnd(x, b, seed + 3) * 2 * math.pi
        bx, by, bz = tx, gy + h * (0.55 + 0.1 * b), tz
        for k in range(6 + int(rnd(b, x, seed) * 6)):
            bx += math.cos(a) * 1.1
            bz += math.sin(a) * 1.1
            by += 0.45 if k % 3 else -0.2
            a += (rnd(k, b, seed + 5) - 0.5) * 0.9
            W.set(round(bx), round(by), round(bz), wood.replace("_log", "_wood") if "log" in wood else wood)
            if moss and rnd(k, b, seed + 7) < 0.4:
                n = 1 + int(rnd(b, k, 9) * 3)
                for d in range(1, n + 1):
                    if W.get(round(bx), round(by) - d, round(bz)) not in (None, "minecraft:air"):
                        break
                    W.set(round(bx), round(by) - d, round(bz), f"pale_hanging_moss[tip={'true' if d == n else 'false'}]")
