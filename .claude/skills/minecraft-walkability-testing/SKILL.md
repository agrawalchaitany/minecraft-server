---
name: minecraft-walkability-testing
description: Prove that players can actually walk everywhere in a Minecraft build, and can't get stuck. A reachability checker simulates player movement over the build's blocks (steps, stairs, 1.25-block jumps with head room, drops, ladders, swimming, doors, gates, hatches), reports unreachable rooms and "traps" (places you can enter but not leave, such as fountains, pits, sunken pools and ledges), and plans walking routes; then a real client walks those routes with its movement keys (no teleporting). Use this whenever someone builds or generates a map, castle, lobby, parkour-free hub, dungeon or adventure area and asks whether everything is reachable, says players can't get somewhere, get stuck in water or fall off bridges, or wants an automated walk-through test, even if they just say "check it works" or "test the castle".
---

# Testing that a build can be walked

"Looks fine in a render" and "a player can walk there" are different claims. Players get stuck in fountains,
can't climb a 1.5-block rim, bump their heads on low stair ceilings, fall through gaps between bridge blocks
that only touch at corners, and never find a room whose only door was overwritten. Check all of that with
code before a player finds it, and then confirm it with a real client.

## 1. The reachability check

`scripts/reach.py` does a breadth-first search from the spawn over "places to stand": a column (x, z) and a
feet height t where the player's 1.8-block body fits. Moves, as a player really moves:

| Move | Rule |
|---|---|
| walk | to a neighbour (no diagonals) within +-0.6 in height, body clear in both cells |
| stairs | up to +1.0 onto a stair block without jumping |
| jump | up to +1.25 if there is head room to rise in the cell you leave (t2 + 1.8) |
| drop | down up to 12 onto something |
| climb / swim | ladders, scaffolding, vines up and down; water: swim *up through* it, never stand on its surface |
| doors, gates, hatches | pass (players open them); fences and walls are 1.5 tall (can't be jumped) |

Collision heights come from the block state (slabs, top/bottom trapdoors, beds, chests, carpets, lanterns
none). Mark the trapdoor kind you use as openable hatches in `HATCHES`.

Run it with your checkpoints, one for every room, roof, tower top, and feature:

```bash
python scripts/reach.py layout.json --start 0,68,37 --checks checks.json
```

It prints each `UNREACHABLE` checkpoint with the closest reachable place (usually pointing straight at the
blocking wall or missing step), and every `TRAP` cluster. Treat both as build bugs. Typical fixes:
- a fountain or pool: make the rim a wall (can't fall in) or flush with a step out (can climb out);
- an island/bridge end that lands 2+ blocks below the next surface: level the ends, add steps;
- a drop from a wall-walk onto a roof you can't leave: parapet it;
- a 1-wide walkway over water: make it 3 wide with balustrades.

Keep the checkpoints in the generator (each room registers its own) so the check runs on every build.

## 2. Plan walking routes

`--routes "a;b;c" --out routes.json` writes legs of cells for a real client to follow. Routes are cheapest by
*effort*, not distance: jumps and big drops cost extra, so routes keep to paths and stairs the way people
walk. Pass `--avoid` cells the walker must never touch: portal pads (they send you to another server) and a
**one-block margin round every parkour step** (brushing a start plate starts the course and the plugin keeps
returning the player to it).

## 3. Walk them with a real client

A real client with real physics is the only proof. `scripts/drive_reference.py` is a working walker (adapt
its `Client` to however you control a client):

- Log in at spawn (logging in is the only allowed reset; never teleport mid-test, it proves nothing).
- **Empty the walker's hands** first (`/clear`): lobby items such as a compass open a menu when the walker
  right-clicks a door, which blocks the screen and the click.
- Each tick: find the next route cell, look at it, hold forward; **sneak on steps and stairs** for
  precision (but not when you mean to drop); jump when the next cell is higher.
- Open closed doors within reach a few cells ahead, and **re-read the door's state** afterwards; never
  assume a click landed (a click from the stair below hits the wall, not the door).
- Detect a stall (no progress for N seconds) and fail the leg with position and a screenshot. Scale the
  leg timeout with its length.
- Screenshot every stop.

## 4. Read failures like a player

When a leg fails, look at the screenshot and the position before changing code:
- standing still facing a villager: an NPC placed in a passage (move NPCs beside passages);
- facing a closed door: door handling or a door that opens the wrong way;
- a parkour timer on screen: the route brushed a parkour plate (widen the avoid margin);
- in water at the edge: a walkway too narrow or a rim too high;
- under a low ceiling: head room on a stair;
- standing below the floor it should be on: a floor that caved in (gravel or sand over a hollow), so check
  the blocks in game, not just in the generated files.

Report results honestly: "3/4 stops reached on foot" plus why the fourth failed.
