"""Debug helper: build the island in memory (no files written) and probe places. Not used by the build."""
import sys
sys.argv = ["island.py", "noreach"]
src = open("/lobby/src/island.py").read().rsplit("\nmain()", 1)[0]
g = {"__name__": "island_dbg", "__file__": "/lobby/src/island.py"}
sys.path.insert(0, "/lobby/src")
exec(compile(src, "island.py", "exec"), g)
W = g["W"]
# Build without writing tiles: run main's steps up to paths by calling main with OUT redirected.
import tempfile, pathlib
g["OUT"] = pathlib.Path(tempfile.mkdtemp())
g["main"]()
import reach
r = reach.Reach(W)
r.search((0, 68, 37))
TR = r.traps((0, 68, 37), show=0)
STUCK = set((a, b, t) for c in TR for (a, t, b) in c)
def col(x, z, y0, y1):
    return " ".join(f"{y}:{(W.get(x, y, z) or '-').replace('minecraft:', '')[:18]}" for y in range(y0, y1))
exec(sys.stdin.read(), {**g, "g": g, "r": r, "col": col, "W": W, "reach": reach, "STUCK": STUCK})
