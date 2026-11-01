"""Silverstone, at 1:6: the real circuit outline (data/silverstone.geojson, from the open f1-circuits set,
5,891 m) scaled, rotated and placed on the east of the main island.

    the track       9 wide (asphalt), kerbs where it bends hard, gravel traps and tarmac run-off outside the
                    corners, tyre walls behind the gravel
    the Wing        the pit and paddock building on the start/finish (Hamilton) straight: garages opening onto
                    the pit lane, the pit wall, media floors and a wing-shaped roof
    start/finish    a chequered line, grid boxes, a start gantry with lights
    grandstands     at the start, Copse, Becketts, Stowe, Club and Luffield, roofed
    corners         each named on a board: Abbey, Farm, Village, The Loop, Aintree, Brooklands, Luffield,
                    Woodcote, Copse, Maggotts, Becketts, Chapel, Stowe, Vale, Club
    paddock         motorhomes behind the Wing, race control tower, a helipad
Everything is laid out in the track's own frame (s along the lap, d across it) and mapped to the world.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

Y = 64
SCALE, ROT, CX, CZ = 6.0, 351, 206, 112          # chosen to fit the island best (see the design doc)
HALF = 4.5                                        # half the track width
FLAT = (113, -82, 305, 284, 12, Y)                # the flat the terrain gives the circuit: x1, z1, x2, z2, blend, y

# Approximate distance (m) from the line of each named corner on the real lap, to find it on the outline.
CORNERS = [("Abbey", 300), ("Farm", 520), ("Village", 760), ("The Loop", 900), ("Aintree", 1050),
           ("Brooklands", 1720), ("Luffield", 1950), ("Woodcote", 2200), ("Copse", 2620), ("Maggotts", 3000),
           ("Becketts", 3170), ("Chapel", 3380), ("Stowe", 4420), ("Vale", 4800), ("Club", 5060)]


def _outline():
    src = Path(__file__).resolve().parent.parent / "data" / "silverstone.geojson"
    c = json.load(open(src))["features"][0]["geometry"]["coordinates"]
    lat0 = sum(p[1] for p in c) / len(c)
    lon0 = sum(p[0] for p in c) / len(c)
    a = math.radians(ROT)
    out = []
    for lon, lat in c:
        x = (lon - lon0) * math.cos(math.radians(lat0)) * 111320 / SCALE
        z = -(lat - lat0) * 110540 / SCALE
        out.append((x * math.cos(a) - z * math.sin(a) + CX, x * math.sin(a) + z * math.cos(a) + CZ))
    if math.dist(out[0], out[-1]) < 0.5:
        out.pop()
    return out


def samples(step=0.5):
    """The centreline as (s, x, z, tx, tz, k): distance along the lap, position, unit tangent, curvature
    (signed, per block; + bends left), resampled evenly and smoothed."""
    pts = _outline()
    n = len(pts)
    # Smooth the survey points a little (Chaikin) so corners are round, not faceted.
    for _ in range(3):
        sm = []
        for i in range(n):
            (ax, az), (bx, bz) = pts[i], pts[(i + 1) % n]
            sm += [(0.75 * ax + 0.25 * bx, 0.75 * az + 0.25 * bz), (0.25 * ax + 0.75 * bx, 0.25 * az + 0.75 * bz)]
        # keep the start point where it was
        pts, n = sm, len(sm)
    seg = [math.dist(pts[i], pts[(i + 1) % n]) for i in range(n)]
    total = sum(seg)
    out, s, i, acc = [], 0.0, 0, 0.0
    while s < total:
        while acc + seg[i] < s:
            acc += seg[i]
            i = (i + 1) % n
        t = (s - acc) / seg[i] if seg[i] else 0
        (ax, az), (bx, bz) = pts[i], pts[(i + 1) % n]
        out.append([s, ax + (bx - ax) * t, az + (bz - az) * t])
        s += step
    m = len(out)
    res = []
    for j in range(m):
        p0, p1, p2 = out[(j - 4) % m], out[j], out[(j + 4) % m]
        tx, tz = p2[1] - p0[1], p2[2] - p0[2]
        ln = math.hypot(tx, tz) or 1
        tx, tz = tx / ln, tz / ln
        a1 = math.atan2(p1[2] - p0[2], p1[1] - p0[1])
        a2 = math.atan2(p2[2] - p1[2], p2[1] - p1[1])
        da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
        k = da / (4 * step)
        res.append((p1[0], p1[1], p1[2], tx, tz, k))
    # smooth the curvature
    ks = [r[5] for r in res]
    w = 12
    sk = [sum(ks[(j + o) % m] for o in range(-w, w + 1)) / (2 * w + 1) for j in range(m)]
    return [(r[0], r[1], r[2], r[3], r[4], sk[j]) for j, r in enumerate(res)], total


def build(I):
    W = I.W
    smp, total = samples()
    m = len(smp)
    print(f"  circuit: lap {total:.0f} blocks ({total * SCALE / 1000:.2f} km at 1:{SCALE:.0f})")

    def at(j, d):
        s, x, z, tx, tz, k = smp[j % m]
        return x - tz * d, z + tx * d          # d > 0: the left of the direction of travel

    # Nearest centreline sample for every cell near the track.
    best = {}
    for j, (s, x, z, tx, tz, k) in enumerate(smp):
        for d10 in range(-150, 151, 5):
            d = d10 / 10
            px, pz = x - tz * d, z + tx * d
            c = (round(px), round(pz))
            dd = abs(d)
            if c not in best or dd < best[c][0]:
                best[c] = (dd, j, d)
    asphalt = W.mix("gray_concrete*6,light_gray_concrete*1,black_concrete*1")
    runoff = W.mix("light_gray_concrete*3,gray_concrete*1")
    gravel = W.mix("gravel*5,coarse_dirt*1")
    for (x, z), (dd, j, d) in best.items():
        if (x, z) not in I.TOPS:
            continue
        k = smp[j][5]
        tight = abs(k) > 1 / 28
        outside = (k > 0 and d < 0) or (k < 0 and d > 0)
        g = I.ground(x, z)
        if dd <= HALF:
            st = asphalt
        elif dd <= HALF + 1.2 and abs(k) > 1 / 45:
            st = "red_concrete" if int(smp[j][0] / 2) % 2 else "white_concrete"
        elif dd <= 13 and outside and tight:
            st = gravel
        elif dd <= 9 and abs(k) > 1 / 60:
            st = runoff
        else:
            continue
        W.set(x, g, z, st)
        for y in range(g + 1, g + 5):
            if W.get(x, y, z) is not None:
                W.set(x, y, z, "air")
        I.claim_circle(x, z, 0.8)
    # Tyre walls behind the gravel traps.
    for (x, z), (dd, j, d) in best.items():
        k = smp[j][5]
        outside = (k > 0 and d < 0) or (k < 0 and d > 0)
        if 13.4 <= dd <= 14.6 and outside and abs(k) > 1 / 28 and (x, z) in I.TOPS:
            g = I.ground(x, z)
            W.set(x, g + 1, z, "black_concrete" if (x + z) % 3 else "red_concrete")      # one tyre high: step over it

    # ------------------------------------------------------------ the start/finish line and the grid
    def paint(j, d, st, dy=0):
        x, z = at(j, d)
        x, z = round(x), round(z)
        if (x, z) in I.TOPS:
            W.set(x, I.ground(x, z) + dy, z, st)
        return x, z

    per = int(1 / 0.5)                                    # samples per block
    for jj in range(-2 * per, 2 * per):
        for d10 in range(-45, 46, 5):
            paint(jj, d10 / 10, "black_concrete" if (jj // per + int(d10 / 10 + 10)) % 2 else "white_concrete")
    for slot in range(10):                                # grid boxes, staggered
        j = -(8 + slot * 6) * per
        dd = 2.5 if slot % 2 else -2.5
        for dk in range(-1, 2):
            paint(j, dd + dk, "white_concrete")
    # The start gantry: two pylons and a beam with five lights.
    gx = []
    for side in (-1, 1):
        x, z = at(-per * 3, side * 7)
        x, z = round(x), round(z)
        g = I.ground(x, z)
        W.box(x, g + 1, z, x, g + 8, z, "iron_block")
        gx.append((x, z, g))
    (ax, az, ag), (bx, bz, bg) = gx
    nn = max(abs(bx - ax), abs(bz - az))
    for i in range(nn + 1):
        x, z = round(ax + (bx - ax) * i / nn), round(az + (bz - az) * i / nn)
        W.set(x, Y + 9, z, "black_concrete")
        if i in (nn // 2 - 4, nn // 2 - 2, nn // 2, nn // 2 + 2, nn // 2 + 4):
            W.set(x, Y + 8, z, "redstone_lamp")            # five lights, out: "lights out and away we go"
    x, z = at(0, 0)
    I.label(round(x), Y + 13, round(z), "SILVERSTONE", "white")
    I.label(round(x), Y + 12, round(z), "1:6 - the real circuit, 5.9 km, at the lobby's scale", "gray")
    I.CHECKS.append(("silverstone start line", round(x), Y + 1, round(z)))

    # ------------------------------------------------------------ where the Wing can stand
    # The Wing, pit lane and paddock must keep clear of every other part of the lap. Mark the cells near
    # any part of the track that is not the start/finish straight itself, then try sides, shifts along the
    # straight and depths until every cell of the complex is clear.
    own = set(j % m for j in range(-110 * per, 80 * per))
    near_other = set()
    for j, (s_, x, z, tx, tz, k) in enumerate(smp):
        if j in own or j % 2:
            continue
        for d10 in range(-200, 201, 10):
            d = d10 / 10
            near_other.add((round(x - tz * d), round(z + tx * d)))

    def complex_cells(wing, shift, depth):
        cells = []
        for jj in range((-74 + shift) * per, (49 + shift) * per, per // 2 or 1):
            for d10 in range(int((HALF + 1) * 10), int((depth + 14) * 10), 10):
                x, z = at(jj, wing * d10 / 10)
                cells.append((round(x), round(z)))
        return cells

    choice = None
    for depth in (34, 30, 26, 22):
        for shift in (0, -6, 6, -12, 12, -20, 20, -30, 30):
            for wing in (1, -1):
                cells = complex_cells(wing, shift, depth)
                if all(c not in near_other and c in I.TOPS for c in cells):
                    choice = (wing, shift, depth)
                    break
            if choice:
                break
        if choice:
            break
    if choice is None:
        choice = (1, 0, 22)
        print("  circuit: no fully clear site for the Wing; using the smallest")
    wing, shift, depth = choice
    print(f"  circuit: the Wing on side {wing}, shifted {shift}, {depth} deep")
    stands = -wing

    def frame_box(j1, j2, d1, d2, y1, y2, st, hollow=False):
        """Fill a box in the track frame: samples j1..j2 along, d1..d2 across (d grows away from the track
        on the given side), heights y1..y2 absolute."""
        p = W.P(st) if isinstance(st, str) else st
        d1, d2 = min(d1, d2), max(d1, d2)
        for jj in range(j1, j2 + 1):
            for d10 in range(int(d1 * 2), int(d2 * 2) + 1):
                d = d10 / 2
                x, z = at(jj, d)
                x, z = round(x), round(z)
                for y in range(y1, y2 + 1):
                    edge = jj in (j1, j2) or d10 in (int(d1 * 2), int(d2 * 2)) or y in (y1, y2)
                    if not hollow or edge:
                        W.set(x, y, z, p)
                    else:
                        W.set(x, y, z, "air")
                I.claim_circle(x, z, 0.8)

    # Pit lane and pit wall.
    PL1, PL2 = (-70 + shift) * per, (45 + shift) * per
    s1 = wing * (HALF + 2.5)
    frame_box(PL1, PL2, min(s1, wing * 13), max(s1, wing * 13), Y, Y, "gray_concrete")
    for jj in range(PL1, PL2 + 1):
        paint(jj, wing * (HALF + 1.5), "white_concrete", dy=1)
        paint(jj, wing * (HALF + 1.5), "white_concrete", dy=2)
        if (jj // per) % 12 == 0:
            for dy in range(3, 6):
                paint(jj, wing * (HALF + 1.5), "iron_bars", dy=dy)
            paint(jj, wing * (HALF + 1.5), "smooth_stone_slab[type=bottom]", dy=6)
    for jj in range(PL1, PL2 + 1, 2 * per):
        paint(jj, wing * 12.5, "yellow_concrete")        # the pit-lane line
    # The Wing: garages on the ground floor, two media floors, a wing-shaped roof.
    WJ1, WJ2 = (-64 + shift) * per, (38 + shift) * per
    d0, d1 = wing * 14, wing * depth
    lo, hi = min(d0, d1), max(d0, d1)
    frame_box(WJ1, WJ2, lo, hi, Y, Y + 18, "white_concrete", hollow=True)
    for y in (Y + 6, Y + 12):                                  # floors
        frame_box(WJ1 + 1, WJ2 - 1, lo + 0.5, hi - 0.5, y, y, "smooth_quartz")
    # Garage doors along the pit lane, team colours inside; glass on the upper floors.
    teams = ["red", "orange", "lime", "light_blue", "blue", "purple", "magenta", "yellow", "cyan", "white"]
    gw = (WJ2 - WJ1) // len(teams)
    for i, c in enumerate(teams):
        a, b = WJ1 + i * gw + per, WJ1 + (i + 1) * gw - per
        frame_box(a, b, d0, d0, Y + 1, Y + 4, "air")
        frame_box(a, b, d0 + wing * 1, d0 + wing * 6, Y, Y, f"{c}_concrete")
        frame_box(a, a, d0 + wing * 1, d0 + wing * 9, Y + 1, Y + 5, "white_concrete")    # garages 9 deep; a corridor behind
        x, z = at((a + b) // 2, d0 + wing * 4)
        x, z = round(x), round(z)
        W.set(x, Y + 1, z, "anvil[facing=north]")
        W.set(x + 1, Y + 1, z, "smithing_table")
        W.set(x - 1, Y + 1, z, "barrel[facing=up]")
        I.mob("villager", x, Y + 1, z + 1, name=f"Mechanic", job="toolsmith", still=True)
    frame_box(WJ1, WJ2, d0, d0, Y + 7, Y + 11, "light_blue_stained_glass")
    frame_box(WJ1, WJ2, d0, d0, Y + 13, Y + 17, "light_blue_stained_glass")
    frame_box(WJ1, WJ2, d1, d1, Y + 7, Y + 11, "light_blue_stained_glass")
    # A way up: a ladder shaft in the corridor behind the garages, through both media floors.
    for jl in ((WJ1 + WJ2) // 2, WJ1 + 6 * per, WJ2 - 6 * per):
        lx, lz = at(jl, wing * 28)
        lx, lz = round(lx), round(lz)
        for y in range(Y + 1, Y + 14):
            W.set(lx + 1, y, lz, "white_concrete")
            W.set(lx, y, lz, "ladder[facing=west]")
        for y in range(Y + 1, Y + 14):
            for c in ((lx - 1, lz), (lx, lz - 1), (lx, lz + 1)):
                if y in (Y + 6, Y + 12):
                    continue
    # The roof: a shallow wing, thickest at the leading edge over the pit lane.
    for jj in range(WJ1 - 2 * per, WJ2 + 2 * per + 1):
        for d10 in range(int(lo * 2) - 6, int(hi * 2) + 7):
            d = d10 / 2
            u = (abs(d) - 12) / 24
            hgt = Y + 19 + int(3 * math.sin(math.pi * max(0, min(1, u))))
            x, z = at(jj, d)
            W.set(round(x), hgt, round(z), "smooth_quartz" if d10 % 6 else "light_gray_concrete")
    x, z = at((WJ1 + WJ2) // 2, wing * 24)
    I.label(round(x), Y + 25, round(z), "The Wing", "aqua")
    I.label(round(x), Y + 24, round(z), "pits and paddock", "gray")
    I.CHECKS.append(("the wing media floor", round(x), Y + 7, round(z)))

    def clear_of_track(x, z, margin=13.0):
        return best.get((x, z), (99,))[0] >= margin

    # ------------------------------------------------------------ grandstands
    def grandstand(jc, length, side, name, off=9):
        j1, j2 = jc - length * per // 2, jc + length * per // 2
        for row in range(7):
            d = side * (HALF + off + row)
            for jj in range(j1, j2 + 1):
                x, z = at(jj, d)
                x, z = round(x), round(z)
                if (x, z) not in I.TOPS or not clear_of_track(x, z, HALF + off - 0.5):
                    continue
                g = I.ground(x, z)
                for y in range(g + 1, g + 1 + row):
                    W.set(x, y, z, "white_concrete")
                # seats face the track: the stair's back (facing) points away from it
                ox, oz = at(jj, d + side)[0] - at(jj, d)[0], at(jj, d + side)[1] - at(jj, d)[1]
                face = ("east" if ox > 0 else "west") if abs(ox) >= abs(oz) else ("south" if oz > 0 else "north")
                W.set(x, g + 1 + row, z, f"{'blue' if (jj // per) % 3 else 'white'}_concrete" if row == 6 else
                      f"{'quartz' if row % 2 else 'smooth_quartz'}_stairs[facing={face}]")
                for y in range(g + 2 + row, g + 5 + row):
                    W.set(x, y, z, "air")
                I.claim_circle(x, z, 0.8)
        # fill any one-block holes the curve left between seat columns (they would be pits)
        cells = {}
        for jj in range(j1, j2 + 1):
            for row in range(7):
                x, z = at(jj, side * (HALF + off + row))
                cells[(round(x), round(z))] = row
        xs = [c[0] for c in cells]
        zs = [c[1] for c in cells]
        for x in range(min(xs), max(xs) + 1):
            for z in range(min(zs), max(zs) + 1):
                if (x, z) in cells or (x, z) not in I.TOPS or not clear_of_track(x, z, HALF + off - 0.5):
                    continue
                nb = [cells.get(c) for c in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1))]
                if (nb[0] is not None and nb[1] is not None) or (nb[2] is not None and nb[3] is not None):
                    h = min(r for r in nb if r is not None)
                    g = I.ground(x, z)
                    for y in range(g + 1, g + 2 + h):
                        W.set(x, y, z, "white_concrete")
        # roof on posts at the back
        for jj in range(j1, j2 + 1):
            for row in range(-1, 8):
                x, z = at(jj, side * (HALF + off + row))
                if clear_of_track(round(x), round(z), HALF + off - 1.5):
                    W.set(round(x), Y + 14, round(z), "light_gray_concrete" if row % 3 else "blue_concrete")
            if (jj // per) % 8 == 0:
                x, z = at(jj, side * (HALF + off + 7))
                if clear_of_track(round(x), round(z), HALF + off):
                    W.box(round(x), Y + 7, round(z), round(x), Y + 13, round(z), "iron_block")
        # steps up at both ends
        for end in (j1 - per, j2 + per):
            for row in range(7):
                x, z = at(end, side * (HALF + off + row))
                x, z = round(x), round(z)
                if not clear_of_track(x, z, HALF + off - 0.5):
                    continue
                g = I.ground(x, z)
                for y in range(g + 1, g + 1 + row):
                    W.set(x, y, z, "white_concrete")
                for y in range(g + 1 + row, g + 4 + row):
                    W.set(x, y, z, "air")
        x, z = at(jc, side * (HALF + off + 3))
        I.label(round(x), Y + 16, round(z), f"{name} Grandstand", "white")
        if clear_of_track(round(x), round(z), HALF + off):
            I.CHECKS.append((f"{name} grandstand", round(x), I.ground(round(x), round(z)) + 1 + 3, round(z)))

    def find(dist_m):
        target = dist_m / SCALE
        cand = [j for j in range(m) if abs(smp[j][0] - target) < 260 / SCALE]
        if not cand:
            return int(target / 0.5) % m
        return max(cand, key=lambda j: abs(smp[j][5]))

    grandstand(-10 * per, 40, stands, "International Pits Straight")
    corner_j = {}
    for name, dist in CORNERS:
        j = find(dist)
        corner_j[name] = j
        k = smp[j][5]
        side = -1 if k > 0 else 1                     # the board stands on the outside of the bend
        x, z = at(j, side * 17)
        x, z = round(x), round(z)
        if (x, z) in I.TOPS and clear_of_track(x, z, 15):
            g = I.ground(x, z)
            W.box(x, g + 1, z, x, g + 3, z, "andesite_wall")
            W.set(x, g + 4, z, "white_concrete")
            I.label(x, g + 6, z, name, "yellow")
    for name in ("Copse", "Becketts", "Stowe", "Club", "Luffield"):
        # on the straightest 30 blocks within 70 before the corner, on the corner's outside
        j0 = corner_j[name]
        k = smp[j0][5]
        side = -1 if k > 0 else 1
        best_j = min(range(j0 - 70 * per, j0 - 10 * per, per),
                     key=lambda jj: sum(abs(smp[(jj + o) % m][5]) for o in range(-15 * per, 15 * per + 1, per)))
        grandstand(best_j % m, 30, side, name, off=11)

    # ------------------------------------------------------------ paddock: race control, motorhomes, helipad
    def clear_area(cx, cz, r):
        return all((cx + dx, cz + dz) not in near_other and clear_of_track(cx + dx, cz + dz, HALF + 3)
                   and (cx + dx, cz + dz) in I.TOPS for dx in range(-r, r + 1) for dz in range(-r, r + 1))

    x, z = at(WJ1 - 10 * per, wing * 24)
    x, z = round(x), round(z)
    g = I.ground(x, z)
    rc = clear_area(x, z, 5)
    for y in (range(g + 1, g + 22) if rc else ()):
        W.disk(x, y, z, 3.6, "white_concrete" if y < g + 17 else "light_blue_stained_glass", ring=1.0)
    if rc:
        race_control(W, I, x, z, g)
    colours = ["red", "orange", "lime", "light_blue", "blue", "purple", "magenta", "yellow"]
    for i, c in enumerate(colours):
        jj = WJ1 + i * 12 * per + 4 * per
        cx_, cz_ = at(jj + 4 * per, wing * (depth + 8))
        if not clear_area(round(cx_), round(cz_), 6):
            continue
        frame_box(jj, jj + 9 * per, wing * (depth + 6), wing * (depth + 10), Y + 1, Y + 4, f"{c}_concrete", hollow=True)
        frame_box(jj + 2 * per, jj + 7 * per, wing * (depth + 6), wing * (depth + 6), Y + 2, Y + 3, "light_blue_stained_glass")
    x, z = at(WJ2 + 14 * per, wing * (depth + 6))
    x, z = round(x), round(z)
    g = I.ground(x, z)
    if clear_area(x, z, 8):
        helipad(W, I, x, z, g)
    for k in range(6):
        jj = PL1 + k * 18 * per
        mx, mz = at(jj, stands * (HALF + 7))
        I.mob("villager", round(mx), Y + 1, round(mz), name="Marshal", job="fletcher", still=True)
    I.claim_box(FLAT[0], FLAT[1], FLAT[2], FLAT[3])           # no trees on the run-off or in the infield
    return at, wing


def race_control(W, I, x, z, g):
    W.disk(x, g + 22, z, 4.4, "smooth_quartz")
    W.disk(x, g + 17, z, 2.6, "smooth_quartz")
    for y in range(g + 1, g + 18):                            # up through a hole in the top floor
        W.set(x, y, z, "ladder[facing=north]")
        W.set(x, y, z + 1, "white_concrete")
    for y in (g + 1, g + 2):
        W.set(x, y, z - 3, "air")
    I.label(x, g + 25, z, "Race Control", "red")
    I.mob("villager", x + 1, g + 18, z, name="Clerk of the Course", job="cartographer", still=True,
          say="Green flag! Keep it clean through Maggotts and Becketts.")


def helipad(W, I, x, z, g):
    W.disk(x, g, z, 7, "light_gray_concrete")
    for dz in range(-3, 4):
        W.set(x - 2, g, z + dz, "white_concrete")
        W.set(x + 2, g, z + dz, "white_concrete")
    W.set(x - 1, g, z, "white_concrete")
    W.set(x, g, z, "white_concrete")
    W.set(x + 1, g, z, "white_concrete")
    I.label(x, g + 3, z, "Helipad", "gray")

