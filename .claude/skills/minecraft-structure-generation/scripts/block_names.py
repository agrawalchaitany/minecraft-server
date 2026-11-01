"""List every block name used in a generated build, with counts, so each can be validated on the server.

    python block_names.py BUILD [--names-only]

Then check each name against the server version you actually run (unknown names silently become air):
    for n in $(python block_names.py island/layout.json --names-only); do
      rcon-cli "execute if block 0 0 0 $n" | grep -q Unknown && echo "BAD $n"
    done
Needs: pip install nbtlib
"""
from __future__ import annotations

import sys
from collections import Counter

import nbtlib

from tiles import tiles


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    counts = Counter()
    for f, _ in tiles(sys.argv[1]):
        n = nbtlib.load(f)
        pal = [str(p["Name"]) for p in n["palette"]]
        for b in n["blocks"]:
            counts[pal[int(b["state"])]] += 1
    if "--names-only" in sys.argv:
        print("\n".join(sorted(counts)))
    else:
        for name, c in counts.most_common():
            print(f"{c:9d}  {name}")


if __name__ == "__main__":
    main()
