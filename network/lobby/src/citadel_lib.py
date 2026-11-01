"""Building blocks for the Citadel: walls along polygons, round and octagonal towers with spiral stairs,
gate passages with portcullises and murder holes, glacis, gothic windows, rib vaults, square grand stairs,
statues and lamps. Everything works in world coordinates on a World (see world.py)."""
from __future__ import annotations

import math

from mcstructure_mcp.walkable import is_open

STONE = "stone_bricks*8,cracked_stone_bricks*2,mossy_stone_bricks*2,andesite*1,tuff_bricks*1"
BASE = "cobblestone*3,mossy_cobblestone*2,stone*2,andesite*2,tuff*1"
TOP = "stone_bricks*8,mossy_stone_bricks*3,cracked_stone_bricks*1"
FINE = "polished_andesite*3,stone_bricks*2,chiseled_stone_bricks*1"
BAND = "deepslate_bricks*3,polished_deepslate*1"         # Caernarfon-style dark bands
LIGHT = "calcite*3,smooth_quartz*2,quartz_bricks*1"
ROOF, RSTAIRS = "deepslate_tiles", "deepslate_tile_stairs"
GLASS = ["red", "orange", "yellow", "lime", "light_blue", "blue", "purple", "magenta"]
RING = [(-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1)]
RING_FACE = ["north", "north", "east", "east", "south", "south", "west", "west"]
DIRS = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
OPP = {"north": "south", "south": "north", "east": "west", "west": "east"}


def face_of(dx, dz):
    if abs(dx) >= abs(dz):
        return "east" if dx > 0 else "west"
    return "south" if dz > 0 else "north"


class Lib:
    def __init__(self, W, F, label, checks):
        self.W, self.F, self.label, self.checks = W, F, label, checks
        self.stone, self.base, self.top, self.fine = W.mix(STONE), W.mix(BASE), W.mix(TOP), W.mix(FINE)
        self.band = W.mix(BAND)

    def check(self, name, x, y, z):
        self.checks.append((name, x, y, z))

    # ------------------------------------------------------------------ masonry
    def wall_block(self, y, y0, y1, banded=False):
        """Heavy rubble low down, ashlar above, a weathered top; optional dark bands every 5 courses."""
        if banded and (y - y0) % 5 == 4 and y < y1 - 1:
            return self.band
        return self.base if y < y0 + 3 else self.top if y > y1 - 3 else self.stone

    # ------------------------------------------------------------------ polygon curtain wall
    def curtain(self, pts, y0, h, thick=4, banded=False, foot=None, slits=True):
        """A wall whose outer face follows the closed polygon pts; walk on top at y0+h+1 (feet), a solid
        crenellated parapet on the outside, corbelled machicolations below it, a lantern every 8."""
        W = self.W
        n = len(pts)
        xs = [p[0] for p in pts]
        zs = [p[1] for p in pts]
        top_y = y0 + h
        foot = y0 - 8 if foot is None else foot

        def seg_d(px, pz, a, b):
            (ax, az), (bx, bz) = a, b
            vx, vz = bx - ax, bz - az
            L2 = vx * vx + vz * vz
            t = max(0.0, min(1.0, ((px - ax) * vx + (pz - az) * vz) / L2))
            return math.hypot(px - (ax + t * vx), pz - (az + t * vz))

        def inside(px, pz):
            c = False
            for i in range(n):
                (ax, az), (bx, bz) = pts[i], pts[(i + 1) % n]
                if (az > pz) != (bz > pz) and px < (bx - ax) * (pz - az) / (bz - az) + ax:
                    c = not c
            return c

        cells = {}
        for x in range(min(xs) - 2, max(xs) + 3):
            for z in range(min(zs) - 2, max(zs) + 3):
                d = min(seg_d(x + 0.5, z + 0.5, pts[i], pts[(i + 1) % n]) for i in range(n))
                ins = inside(x + 0.5, z + 0.5)
                if ins and d < thick:
                    cells[(x, z)] = d
                elif not ins and d < 1.0:
                    cells[(x, z)] = -d                   # just outside: machicolation corbels
        for (x, z), d in cells.items():
            if d < 0:
                W.set(x, top_y - 1, z, f"stone_brick_stairs[facing={self._outward(x, z, pts, inside)},half=top]")
                W.set(x, top_y, z, "stone_brick_slab[type=top]")
                continue
            for y in range(foot, top_y + 1):
                W.set(x, y, z, self.wall_block(y, y0, top_y, banded))
            if d < 1.0:                                # parapet: a wall course and merlons
                W.set(x, top_y + 1, z, "stone_brick_wall")
                if (x + z) % 3 == 0:
                    W.set(x, top_y + 1, z, self.top)
                    W.set(x, top_y + 2, z, self.top)
                    W.set(x, top_y + 3, z, "stone_brick_slab[type=bottom]")
            elif d >= thick - 1:                       # a low parapet on the inner edge of the walk
                W.set(x, top_y + 1, z, "stone_brick_wall")
                if (x + z) % 8 == 0:
                    W.set(x, top_y + 2, z, "lantern")
        # Machicolation slabs extend the walk outward; put the parapet on them so the walk stays safe.
        for (x, z), d in cells.items():
            if d < 0:
                W.set(x, top_y + 1, z, "stone_brick_wall")
        return inside

    def _outward(self, x, z, pts, inside):
        for f, (dx, dz) in DIRS.items():
            if inside(x + dx + 0.5, z + dz + 0.5):
                return f                                  # stair's high back against the wall
        return "north"

    # ------------------------------------------------------------------ rectangular wall
    def rect_wall(self, x1, z1, x2, z2, y0, h, thick=4, banded=False, foot=None, sides="nsew"):
        """A rectangle of walls (outer faces x1..x2, z1..z2) with a parapet on the outside of each side."""
        W = self.W
        top_y = y0 + h
        foot = y0 - 8 if foot is None else foot
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                ds = []
                if "w" in sides:
                    ds.append(("w", x - x1))
                if "e" in sides:
                    ds.append(("e", x2 - x))
                if "n" in sides:
                    ds.append(("n", z - z1))
                if "s" in sides:
                    ds.append(("s", z2 - z))
                ds = [(s, d) for s, d in ds if d < thick]
                if not ds:
                    continue
                d = min(d for _, d in ds)
                for y in range(foot, top_y + 1):
                    W.set(x, y, z, self.wall_block(y, y0, top_y, banded))
                if d == 0:
                    W.set(x, top_y + 1, z, "stone_brick_wall")
                    if (x + z) % 3 == 0:
                        W.set(x, top_y + 1, z, self.top)
                        W.set(x, top_y + 2, z, self.top)
                        W.set(x, top_y + 3, z, "stone_brick_slab[type=bottom]")
                    s = [s for s, dd in ds if dd == 0][0]
                    ox, oz = {"w": (-1, 0), "e": (1, 0), "n": (0, -1), "s": (0, 1)}[s]
                    if W.get(x + ox, top_y - 1, z + oz) is None or not W.solid(x + ox, top_y - 1, z + oz):
                        W.set(x + ox, top_y - 1, z + oz, f"stone_brick_stairs[facing={face_of(-ox, -oz)},half=top]")
                elif d == thick - 1:                   # a low parapet on the inner edge of the walk
                    W.set(x, top_y + 1, z, "stone_brick_wall")
                    if (x + z) % 8 == 0:
                        W.set(x, top_y + 2, z, "lantern")

    # ------------------------------------------------------------------ glacis (sloping talus)
    def glacis(self, x1, z1, x2, z2, side, y_top, y_bottom, step=2, skip=None):
        """A sloping masonry skirt outside a wall face: falls `step` per block from y_top to y_bottom."""
        W = self.W
        ox, oz = {"n": (0, -1), "s": (0, 1), "w": (-1, 0), "e": (1, 0)}[side]
        k = 1
        while y_top - step * k > y_bottom - step:
            h = y_top - step * k
            for x in range(x1, x2 + 1):
                for z in range(z1, z2 + 1):
                    cx, cz = x + ox * k, z + oz * k
                    if skip and skip(cx, cz):
                        continue
                    for y in range(y_bottom - 4, max(h, y_bottom) + 1):
                        if not W.solid(cx, y, cz):
                            W.set(cx, y, cz, self.base if y < h - 1 else self.stone)
                    if h + 1 > y_bottom:
                        W.set(cx, h + 1, cz, f"stone_brick_stairs[facing={face_of(-ox, -oz)}]")
            k += 1

    # ------------------------------------------------------------------ stairs
    def spiral(self, nx, nz, y0, y1, wood="stone_brick", newel="polished_andesite"):
        W = self.W
        for i in range(y1 - y0 + 1):
            dx, dz = RING[i % 8]
            y = y0 + i
            W.set(nx + dx, y, nz + dz, f"{wood}_stairs[facing={RING_FACE[i % 8]}]")
            for hh in (1, 2, 3):
                if y + hh <= y1 + 3 and "stairs" not in (W.get(nx + dx, y + hh, nz + dz) or ""):
                    W.set(nx + dx, y + hh, nz + dz, "air")
        for y in range(y0, y1 + 1):
            W.set(nx, y, nz, newel)

    def flight(self, x1, z1, x2, z2, y0, direction, steps, mat="stone_brick", fill=None, rail="stone_brick_wall",
               rails=True):
        """A straight flight `steps` long climbing towards direction from y0+1, over the rectangle x1..x2, z1..z2
        (its across-width); filled underneath; balustrades on both sides."""
        W = self.W
        dx, dz = DIRS[direction]
        fill = fill or self.stone
        across = [(x, z) for x in range(x1, x2 + 1) for z in range(z1, z2 + 1)]
        for i in range(steps):
            y = y0 + 1 + i
            for (ax, az) in across:
                x, z = ax + dx * i, az + dz * i
                for yy in range(y0 - 6, y):
                    if not W.solid(x, yy, z):
                        W.set(x, yy, z, fill)
                W.set(x, y, z, f"{mat}_stairs[facing={direction}]")
                for yy in range(y + 1, y + 4):
                    W.set(x, yy, z, "air")
            if rails:
                lx, lz = (-dz, dx)
                xs = [a[0] for a in across]
                zs = [a[1] for a in across]
                for side in (-1, 1):
                    if dx == 0:
                        rx = (min(xs) - 1) if side < 0 else (max(xs) + 1)
                        rz = z1 + dz * i
                    else:
                        rz = (min(zs) - 1) if side < 0 else (max(zs) + 1)
                        rx = x1 + dx * i
                    for yy in range(y0 - 6, y + 1):
                        if not W.solid(rx, yy, rz):
                            W.set(rx, yy, rz, fill)
                    W.set(rx, y + 1, rz, rail)

    def square_stair(self, x1, z1, size, band, y0, y1, tread="quartz", landing="smooth_quartz",
                     under="polished_andesite", rise_per_side=4, rail="polished_andesite"):
        """A grand square stair round an open well: a band `band` wide along the four sides of a size x size
        hall (x1..x1+size-1, z1..z1+size-1), landings in the corners, rise_per_side steps along each side.
        Starts at the south-west corner at floor y0 and climbs north, east, south, west... until y1.
        The innermost row of the band carries a rail. Returns {corner: [heights of its landings]}."""
        W = self.W
        x2, z2 = x1 + size - 1, z1 + size - 1
        corners = {"sw": (x1, z2 - band + 1), "nw": (x1, z1), "ne": (x2 - band + 1, z1), "se": (x2 - band + 1, z2 - band + 1)}
        order = [("sw", "north"), ("nw", "east"), ("ne", "south"), ("se", "west")]
        side_len = size - 2 * band
        landings = {c: [] for c in corners}
        y = y0
        k = 0
        filled = set()
        while y <= y1:
            corner, direction = order[k % 4]
            cx, cz = corners[corner]
            for x in range(cx, cx + band):
                for z in range(cz, cz + band):
                    W.set(x, y, z, landing)
                    filled.add((x, y, z))
                    for yy in range(y + 1, y + 4):
                        if (x, yy, z) not in filled:
                            W.set(x, yy, z, "air")
            landings[corner].append(y)
            if y >= y1:
                break
            dx, dz = DIRS[direction]
            # the side between this corner and the next
            if direction == "north":
                cells = [(x, z) for x in range(x1, x1 + band) for z in range(z1 + band, z2 - band + 1)]
                key = lambda c: -c[1]
            elif direction == "east":
                cells = [(x, z) for x in range(x1 + band, x2 - band + 1) for z in range(z1, z1 + band)]
                key = lambda c: c[0]
            elif direction == "south":
                cells = [(x, z) for x in range(x2 - band + 1, x2 + 1) for z in range(z1 + band, z2 - band + 1)]
                key = lambda c: c[1]
            else:
                cells = [(x, z) for x in range(x1 + band, x2 - band + 1) for z in range(z2 - band + 1, z2 + 1)]
                key = lambda c: -c[0]
            ranks = sorted({key(c) for c in cells})
            for x, z in cells:
                r = ranks.index(key((x, z)))
                step = min(r + 1, rise_per_side)
                yy0 = y + step
                if r < rise_per_side:
                    W.set(x, yy0, z, f"{tread}_stairs[facing={direction}]")
                else:
                    W.set(x, yy0, z, landing)
                filled.add((x, yy0, z))
                if (x, yy0 - 1, z) not in filled and yy0 - 1 > y0:
                    W.set(x, yy0 - 1, z, under)
                for yy in range(yy0 + 1, yy0 + 4):
                    if (x, yy, z) not in filled:
                        W.set(x, yy, z, "air")
            # rail along the well side of this side
            for x, z in cells:
                inner = (direction == "north" and x == x1 + band - 1) or (direction == "east" and z == z1 + band - 1) \
                    or (direction == "south" and x == x2 - band + 1) or (direction == "west" and z == z2 - band + 1)
                if inner:
                    r = ranks.index(key((x, z)))
                    yy0 = y + min(r + 1, rise_per_side)
                    W.set(x, yy0 + 1, z, rail)
            y += rise_per_side
            k += 1
        return landings

    # ------------------------------------------------------------------ towers
    def tower(self, cx, cz, r, y0, h, flag="red", walks=(), door=None, shape="round", banded=False,
              roof="cone", foot=None, floors_extra=(), name=None):
        """A tower whose ground floor is at y0: spiral stair from y0+1 to a roofed lookout at y0+h, floors at
        the walk levels (absolute heights) with doorways onto any wall that meets them, a door (dx, dz)."""
        W = self.W
        t = y0 + h
        ri = int(round(r))
        foot = y0 - 10 if foot is None else foot

        def inside(dx, dz, rr):
            if shape == "oct":
                return max(abs(dx), abs(dz), (abs(dx) + abs(dz)) / 1.414) <= rr + 0.3
            return math.hypot(dx, dz) <= rr + 0.3

        n = ri + 3
        for y in range(foot, t + 4):
            for dx in range(-n, n + 1):
                for dz in range(-n, n + 1):
                    if inside(dx, dz, r):
                        if not inside(dx, dz, r - 1.3):
                            W.set(cx + dx, y, cz + dz, self.wall_block(y, y0, t, banded) if y <= t else "air")
                        else:
                            W.set(cx + dx, y, cz + dz, "air" if y > y0 else "stone_bricks")
        floors = sorted(set(list(walks) + list(floors_extra) +
                            [f for f in range(y0 + 7, t - 3, 7) if all(abs(f - l) >= 4 for l in list(walks) + list(floors_extra))]))
        for fy in floors:
            for dx in range(-n, n + 1):
                for dz in range(-n, n + 1):
                    if inside(dx, dz, r - 1.3):
                        W.set(cx + dx, fy, cz + dz, "polished_andesite" if (dx + dz) % 2 else "stone_bricks")
        # windows first, so doorways cut through them
        for y in range(y0 + 4, t - 1, 7):
            for ox, oz in ((ri, 0), (-ri, 0), (0, ri), (0, -ri)):
                if W.solid(cx + ox, y, cz + oz) and W.solid(cx + ox, y + 1, cz + oz):
                    pane = "glass_pane[north=true,south=true]" if ox else "glass_pane[east=true,west=true]"
                    W.set(cx + ox, y, cz + oz, pane)
                    W.set(cx + ox, y + 1, cz + oz, pane)
        # Doorways onto every wall-walk that meets the tower, whatever angle the wall comes in at: open
        # the tower wall wherever a walk surface (solid at w, open above) touches it from outside.
        for w in walks:
            cut = set()
            for dx in range(-n, n + 1):
                for dz in range(-n, n + 1):
                    if not inside(dx, dz, r) or inside(dx, dz, r - 1.3):
                        continue
                    for ox, oz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ax, az = dx + ox, dz + oz
                        if inside(ax, az, r):
                            continue
                        if W.solid(cx + ax, w, cz + az) and is_open(W.get(cx + ax, w + 1, cz + az)):
                            k = 0
                            while inside(dx - ox * k, dz - oz * k, r) and not inside(dx - ox * k, dz - oz * k, r - 1.3) and k < 4:
                                cut.add((dx - ox * k, dz - oz * k))
                                k += 1
            for dx, dz in cut:
                W.set(cx + dx, w, cz + dz, "stone_bricks")
                W.set(cx + dx, w + 1, cz + dz, "air")
                W.set(cx + dx, w + 2, cz + dz, "air")
        if door:
            dx, dz = door
            for k in range(ri - 2, ri + 2):
                for yy in (y0 + 1, y0 + 2, y0 + 3):
                    W.set(cx + dx * k, yy, cz + dz * k, "air")
                W.set(cx + dx * k, y0, cz + dz * k, "polished_andesite")
            W.set(cx + dx * ri, y0 + 4, cz + dz * ri, "chiseled_stone_bricks")
        if r >= 5 and floors:
            g = floors[0]
            W.set(cx - 2, g + 1, cz + 2, "white_bed[part=foot,facing=south]")
            W.set(cx - 2, g + 1, cz + 3, "white_bed[part=head,facing=south]")
            W.set(cx + 3, g + 1, cz - 2, "barrel[facing=up]")
            W.set(cx + 3, g + 1, cz + 2, "barrel[facing=up]")
            W.set(cx - 3, g + 1, cz - 2, "crafting_table")
        # Lookout: the tower wall carries straight on for three courses above the top floor, glazed on four
        # sides, and the roof sits on it (nothing floats). A projecting cornice on corbels marks the floor.
        for dx in range(-n, n + 1):
            for dz in range(-n, n + 1):
                if inside(dx, dz, r + 1):
                    if not inside(dx, dz, r):
                        W.set(cx + dx, t, cz + dz, "stone_bricks")                  # cornice
                        W.set(cx + dx, t - 1, cz + dz, f"stone_brick_stairs[facing={face_of(-dx, -dz)},half=top]")
                    elif inside(dx, dz, r - 1.3):
                        W.set(cx + dx, t, cz + dz, "polished_andesite")             # lookout floor
                    else:
                        W.set(cx + dx, t, cz + dz, "stone_bricks")
                        a = math.degrees(math.atan2(dz, dx)) % 90
                        for yy in range(t + 1, t + 4):
                            glazed = (a < 18 or a > 72) and yy < t + 3
                            W.set(cx + dx, yy, cz + dz, "glass_pane" if glazed else self.top)
        self.spiral(cx, cz, y0 + 1, t)
        W.set(cx, t + 1, cz, "lantern")
        W.set(cx, t + 2, cz, "air")
        W.set(cx, t + 3, cz, "iron_chain")
        if roof == "cone":
            tip = W.cone(cx, t + 4, cz, r + 0.6, ROOF, RSTAIRS, step=0.4, top=None)
        else:                                            # pyramid for octagonal towers
            tip = t + 4
            rr = r + 1
            while rr > 0.5:
                for dx in range(-n, n + 1):
                    for dz in range(-n, n + 1):
                        if inside(dx, dz, rr):
                            W.set(cx + dx, tip, cz + dz, ROOF)
                rr -= 0.6
                tip += 1
        W.box(cx, tip + 1, cz, cx, tip + 4, cz, "oak_fence")
        W.box(cx + 1, tip + 3, cz, cx + 3, tip + 4, cz, f"{flag}_wool")
        W.set(cx, tip + 5, cz, "gold_block")
        tag = name or f"tower ({cx}, {cz})"
        self.check(f"{tag} lookout", cx + 2, t + 1, cz)
        if floors:
            self.check(f"{tag} first floor", cx + 2, floors[0] + 1, cz)

    # ------------------------------------------------------------------ gates
    def gate_passage(self, x1, x2, z1, z2, y0, h, portcullis=(), murder=(), axis="z"):
        """Carve a passage (floor at y0) through masonry with a pointed vault, portcullises (iron bars hanging
        from the vault, raised to leave head room) and murder holes in the vault."""
        W = self.W
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                across = x if axis == "z" else z
                lo, hi = (x1, x2) if axis == "z" else (z1, z2)
                edge = min(across - lo, hi - across)
                top = y0 + h - max(0, 2 - edge)
                W.set(x, y0, z, "polished_andesite" if (x + z) % 2 else "stone_bricks")
                for y in range(y0 + 1, top + 1):
                    W.set(x, y, z, "air")
                W.set(x, top + 1, z, "chiseled_stone_bricks" if edge == 0 else "stone_bricks")
        for p in portcullis:
            for a in range(x1 if axis == "z" else z1, (x2 if axis == "z" else z2) + 1):
                x, z = (a, p) if axis == "z" else (p, a)
                for y in (y0 + h - 1, y0 + h):
                    if not W.solid(x, y, z):
                        W.set(x, y, z, "iron_bars")
        for m in murder:
            for a in range((x1 if axis == "z" else z1) + 1, (x2 if axis == "z" else z2)):
                x, z = (a, m) if axis == "z" else (m, a)
                if a % 2 == 0:
                    for y in range(y0 + h + 1, y0 + h + 3):
                        W.set(x, y, z, "air")

    # ------------------------------------------------------------------ windows
    def lancet(self, x, z, y0, height, along, width=1, glass=None, recess=True):
        """A tall pointed window in a wall; `along` is the wall's axis ('x' or 'z'); width cells wide."""
        W = self.W
        pane = glass or ("glass_pane[east=true,west=true]" if along == "x" else "glass_pane[north=true,south=true]")
        for k in range(width):
            xx, zz = (x + k, z) if along == "x" else (x, z + k)
            for y in range(y0, y0 + height):
                W.set(xx, y, zz, pane)
        cx, cz = (x + (width - 1) / 2, z) if along == "x" else (x, z + (width - 1) / 2)
        top = y0 + height
        if width >= 2:
            for k in range(width):
                xx, zz = (x + k, z) if along == "x" else (x, z + k)
                W.set(xx, top, zz, pane if 0 < k < width - 1 else "stone_bricks")
            top += 1
        xx, zz = (int(cx), z) if along == "x" else (x, int(cz))
        W.set(xx, top, zz, "chiseled_stone_bricks")
        W.set(xx if along == "z" else x, y0 - 1, zz if along == "x" else z, "polished_andesite")

    def rose(self, x, y, z, r, along):
        W = self.W
        for a in range(-r, r + 1):
            for b in range(-r, r + 1):
                d = math.hypot(a, b)
                if d <= r + 0.2:
                    xx, zz = (x + a, z) if along == "x" else (x, z + a)
                    if d > r - 0.8:
                        st = "gold_block"
                    elif d < 1.2:
                        st = "yellow_stained_glass"
                    elif abs(a) == abs(b) or a == 0 or b == 0:
                        st = "white_stained_glass"
                    else:
                        st = f"{GLASS[int(d * 1.7 + math.atan2(b, a) * 1.3) % len(GLASS)]}_stained_glass"
                    W.set(xx, y + b, zz, st)

    # ------------------------------------------------------------------ vaults
    def palm_vault(self, x1, z1, x2, z2, spring, crown, pillars, mat="smooth_quartz", rib="calcite"):
        """A rib vault over a room x1..x2, z1..z2 (interior): the ceiling rises from the walls and from each
        pillar top (spring) to the crown in cones, ribs radiating from the pillars like palm fronds."""
        W = self.W
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                dw = min(x - x1, x2 - x, z - z1, z2 - z) + 1
                dp = min([math.hypot(x - px, z - pz) for px, pz in pillars] + [99])
                d = min(dw, dp)
                s = spring + int(round(min(d * 0.9, crown - spring)))
                is_rib = any((x - px == 0 or z - pz == 0 or abs(x - px) == abs(z - pz)) and math.hypot(x - px, z - pz) == dp
                             for px, pz in pillars) and dp <= dw
                for y in range(s, crown + 2):
                    W.set(x, y, z, rib if (is_rib and y == s) else mat)
        for px, pz in pillars:
            W.set(px, spring - 1, pz, "chiseled_quartz_block")

    # ------------------------------------------------------------------ ornaments
    def statue(self, x, y, z, facing="south", metal="iron_block", trim="gold_block"):
        """A knight on a pedestal, about 9 tall, facing `facing`."""
        W = self.W
        fx, fz = DIRS[facing]
        lx, lz = -fz, fx
        W.box(x - 1, y, z - 1, x + 1, y + 1, z + 1, "chiseled_stone_bricks")
        W.box(x - 1, y + 2, z - 1, x + 1, y + 2, z + 1, "polished_andesite")
        s = y + 3
        for k in (-1, 1):
            W.box(x + lx * k, s, z + lz * k, x + lx * k, s + 2, z + lz * k, "polished_andesite")
        for k in (-1, 0, 1):
            W.box(x + lx * k, s + 3, z + lz * k, x + lx * k, s + 5, z + lz * k, metal)
        W.set(x + fx, s + 4, z + fz, trim)
        for k in (-2, 2):
            W.box(x + lx * k, s + 3, z + lz * k, x + lx * k, s + 4, z + lz * k, "polished_andesite")
        W.set(x, s + 6, z, metal)
        W.set(x, s + 7, z, "lightning_rod")
        for yy in range(s, s + 4):
            W.set(x + fx, yy, z + fz, "iron_bars" if yy < s + 3 else trim)

    def lamp(self, x, y, z, h=4, post="andesite_wall"):
        """A street lamp: a redstone lamp kept lit by a redstone torch in the post under it, capped."""
        W = self.W
        W.box(x, y, z, x, y + h - 4, z, post)
        W.set(x, y + h - 3, z, "redstone_torch[lit=true]")
        W.set(x, y + h - 2, z, "redstone_lamp[lit=true]")
        W.set(x, y + h - 1, z, "stone_brick_slab[type=bottom]")

    def banner(self, x, y, z, colours):
        for i, c in enumerate(colours):
            self.W.set(x, y - i, z, f"{c}_wool")

    def flagpole(self, x, y, z, colour, h=6):
        W = self.W
        W.box(x, y, z, x, y + h, z, "oak_fence")
        W.box(x + 1, y + h - 2, z, x + 3, y + h - 1, z, f"{colour}_wool")
        W.set(x, y + h + 1, z, "gold_block")
