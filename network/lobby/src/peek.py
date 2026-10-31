"""Debug views: python peek.py <piece> layer <y> [x1 z1 x2 z2] | cut <y> <view>"""
import sys
from pathlib import Path
from mcstructure_mcp.assets import Assets
from mcstructure_mcp.render import Renderer
from mcstructure_mcp.structure import Structure
s = Structure.load(Path("/lobby/structures") / f"{sys.argv[1]}.nbt")
if sys.argv[2] == "layer":
    y = int(sys.argv[3])
    if len(sys.argv) > 4:
        x1, z1, x2, z2 = map(int, sys.argv[4:8])
        s = s.crop(((x1, 0, z1), (x2, s.size[1] - 1, z2)))
    img = Renderer(Assets()).layer(s, y, cell=14)
else:
    yaw = {"se": 0, "sw": 90, "nw": 180, "ne": 270}[sys.argv[4]]
    img = Renderer(Assets()).iso(s, scale=10, cut_y=int(sys.argv[3]), yaw=yaw)
out = Path("/lobby/renders") / f"{sys.argv[1]}-{'-'.join(sys.argv[2:4])}.png"
img.save(out)
print(out, img.size)
