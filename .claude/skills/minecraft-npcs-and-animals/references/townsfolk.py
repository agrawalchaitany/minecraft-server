"""Generator side of the townsfolk system (reference implementation).

    mobs = []
    mob(mobs, "villager", 80, 67, -214, yaw=270, name="Smith Wayland", job="armorer", still=True,
        say="Mail for the guard, shoes for the horses.")
    mob(mobs, "cow", -126, 67, -248, n=10, spread=8, baby=True)          # a herd inside a fenced pasture
    layout["mobs"] = settle(W, mobs)                                       # after the build is complete

settle(W, mobs) needs W.get(x, y, z) -> "minecraft:name[props]" or None and W.solid(x, y, z) -> bool.
"""
from __future__ import annotations

def mob(mobs, kind, x, y, z, yaw=0, name=None, job=None, still=False, baby=False, say=None, n=1, spread=0):
    """Add a villager, golem or animal to the list (x, z block; y feet). n > 1 scatters a herd over
    +-spread blocks (deterministically, so rebuilds don't move them); every third of a herd is a baby."""
    import random
    rng = random.Random(x * 73856093 ^ z * 19349663)
    for i in range(n):
        ox = rng.randint(-spread, spread) if spread else 0
        oz = rng.randint(-spread, spread) if spread else 0
        m = {"type": kind, "x": x + ox + 0.5, "y": y, "z": z + oz + 0.5, "yaw": yaw}
        for k, v in (("name", name), ("profession", job), ("greeting", say)):
            if v:
                m[k] = v
        if still:
            m["still"] = True
        if baby and i % 3 == 2:
            m["baby"] = True
        mobs.append(m)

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
