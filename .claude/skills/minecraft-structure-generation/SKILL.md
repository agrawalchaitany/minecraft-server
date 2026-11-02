---
name: minecraft-structure-generation
description: Generate large Minecraft builds from code (Python) into structure (.nbt) files or tiles and place them on a server, without the silent failures that waste hours. Covers a block-dictionary world model, splitting big builds into structure tiles with a layout file, block-state rules (stairs, doors, beds, panes, fences, walls, leaves, lanterns, water), validating block names against the real server version (unknown names silently become air), connecting fences/walls/panes, memory limits, and inspection tools that print side sections, top-down maps and block-name audits straight from the .nbt files. Use this whenever someone writes or debugs code that generates Minecraft structures, schematics, .nbt/.mcstructure files, procedural castles/cities/islands, or asks why blocks are missing, floating, unconnected or wrong after placing a generated build.
---

# Generating Minecraft structures from code

Code-generated builds fail quietly: a misspelt block becomes air, a stair faces the wrong way, a fence stands
alone, a later routine overwrites an earlier one. None of these raise errors. The cure is a simple model, a
fixed set of rules for block states, and tools that let you *look* at the generated blocks before the game does.

## 1. Model the world as a block dictionary

Keep one mutable map `{(x, y, z): "minecraft:name[prop=value,...]"}` in absolute coordinates, with helpers
`set`, `get`, `box`, `solid`, `disk`, `cone`, `gable`. Anything not in the map is air (fine for a void/sky
world; for a normal world, write explicit air where you clear). Advantages: later routines can read what is
there (`if not W.solid(x, y, z): fill`), and checks (reachability, lighting, NPC placement) run on the same data.

Order matters: the last `set` wins. Build big masses first (terrain, walls), rooms next, details and fixtures
last, and run whole-world passes (connections, lighting, checks) at the very end. When something "disappears",
look for a later routine writing air over it (e.g. a passage carve, a garden clearing, a roof).

## 2. Tile big builds

Structure files have size limits and huge ones are slow. Split the bounding box into tiles (e.g. 56 x 180 x 56),
write each non-empty tile as an .nbt, and a `layout.json` listing `{file, x, y, z}` origins plus anything the
server needs (spawn, labels, portals, NPCs). Have the server plugin clear the bounding box and place the tiles
whenever a version number changes. Keep the bounding box generous: widening it later (to add land) means
every tile moves.

Watch memory: millions of Python dict entries take gigabytes. Run generation with nothing else heavy
running (a game client, a server) or give the container more memory; an OOM kill (exit 137) leaves half-written tiles.

## 3. Block-state rules that bite

- **Validate every block name against the server version you run.** Unknown names do not error, they become
  air. Real cases: `polished_andesite_wall` does not exist (use `andesite_wall`); `chain` was renamed
  `iron_chain` in recent versions. A lamp post on an invisible post loses its torch too. Use
  `scripts/block_names.py` to list every name in your tiles, then test each on the server:
  `execute if block 0 0 0 minecraft:<name>` answers "Unknown block type" for bad ones.
- **Stairs**: `facing` is the high back side; a flight climbing north uses `facing=north`. `half=top` for
  upside-down eaves and corbels.
- **Doors**: two blocks, `half=lower|upper`, same `facing` and `hinge`. A door `facing=north` opens from the south.
- **Beds**: `part=foot|head`, both `facing` the head.
- **Fences, walls, panes, iron bars** do not connect when placed from a structure. Run a final pass that sets
  `north/south/east/west` (and `up` for walls) from the neighbours (sturdy faces, same family). Without it,
  railings look like rows of posts.
- **Leaves** need `persistent=true`; **lanterns** under a ceiling need `hanging=true`; **wall torches**
  need `facing` away from the wall.
- **Gravity blocks** (sand, gravel, concrete powder, anvils) stay floating in a structure until anything
  updates them, then fall. A gravel path laid over a hollow floor, or a hollow statue with concrete powder in
  its skin, caves in the first time a player walks by. Run a last pass that puts a solid block under every
  gravity block that has air beneath it.
- **Shells are for the generator's memory, not the world**: keep a big island as a shell (surface, cliffs,
  underside) while generating, but fill the middle with rock as tiles are written. A hollow island looks
  blasted to anyone who looks underground, and sky can show through it.
- **Audit paths**: record every path you draw and, after all passes, walk its centre line reporting anything
  blocked or overwritten. Later venues, lamp passes and posts cut paths silently; a reachability check will not
  notice, because players can walk round on the grass.
- **Water** placed in a structure stays put until updated; contain it, and give every pool a way out (a rim
  more than 1.25 above the water floor is a trap).
- **Redstone**: a redstone lamp is lit only while powered; in a structure, give it a power source that is
  part of the build (a redstone torch beneath it in the post, or a redstone block). Daylight detectors need
  sky light updates and are unreliable in pasted builds.
- **Coordinates**: keep `(x, y, z)` order everywhere; a swapped tuple can put things outside the world
  silently. Check functional blocks by reading them back from the tiles.

## 4. Look before you place

Renders are good for the whole; for "why is this wrong", print exactly what the tiles contain:

- `scripts/section.py`: a side section along a line (stairs as arrows, doors, trapdoors, lights). Use it for
  stair head room, roofs sitting on walls, hidden hatches, passages under buildings.
- `scripts/topdown.py`: a top-down PNG with a coordinate grid: where there is free room, what is crowded,
  whether a curtain wall closes.
- `scripts/block_names.py`: every block name used (for validation) with counts.

All three read tiles via a `layout.json` (`{"tiles": [{"file", "x", "y", "z"}]}`) or a single .nbt; they need
`pip install nbtlib pillow`.

## 5. Then look in the game

Screenshots from a client (even a headless one) catch what code can't: a roof floating above a belfry with
an air gap, a turret roof buried in a hall roof, a porch that reads as a separate box. Photograph every
landmark from outside and from above after each change, and clear the camera's hands (no item that opens a
menu on right-click) before scripted tours.

## 6. Deploy safely

Back up the world, check the backup succeeded, bump the placement version, restart, wait for the plugin's
"placed" log line, then test. Never leave a half-placed build: if placement fails, roll back.
