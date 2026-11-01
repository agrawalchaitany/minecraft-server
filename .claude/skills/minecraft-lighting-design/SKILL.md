---
name: minecraft-lighting-design
description: Light Minecraft builds the way real buildings are lit, so they read well at night without looking like a grid of glowing blocks. Covers designed lighting for great rooms (chandeliers, crowns, candelabra, wall lights), fixture choice by place (hanging lanterns on chains under high ceilings, wall torches/sconces in low passages, lamp posts beside paths, lanterns at doors), block-light falloff math to decide where light is actually needed, an automatic "fill the dark spots with fixtures" pass for generated builds, and redstone street lamps that stay lit. Use this whenever someone asks to light a castle, town, lobby, interior, path or underground area in Minecraft, says it's too dark at night or that mobs spawn, or complains there are lights everywhere, even if they only say "make it look good at night".
---

# Lighting a Minecraft build

Two failures to avoid: dark rooms (and mob spawns), and the opposite, where sea lanterns and froglights are
set into every floor, lawn and ceiling until the place looks like a runway. Real buildings are lit by
**fixtures** that have a reason to be where they are. Light where people go, with things that would be there.

## 1. How block light behaves

A source gives its level (sea lantern, lantern, glowstone, shroomlight, froglight 15; torch 14; soul lantern
10; candles 3 per candle) and loses 1 per block of taxicab distance, vertical included. Hostile mobs spawn at
block light 0, so in survival worlds every walkable spot needs light >= 1; for a comfortable, readable
interior aim for about 9-11 on the floor. A chandelier 12 blocks above a throne-room floor delivers ~3 there:
tall rooms need light at several heights (chandeliers lowered on chains, wall lights at 3 heights, candelabra
standards on the floor).

## 2. Design the great rooms by hand

For the important rooms, place the lighting as part of the design and exclude those rooms from any automatic
pass:
- **Throne room / great hall**: a large crown chandelier on chains over the axis, lesser chandeliers in each
  bay, wall lights at three heights between the windows, candelabra (end rods on pedestals) along the aisle.
- **Chapel**: chandeliers down the nave, candles on the altar, light through stained glass.
- **Vaulted cellars**: lanterns hung from the vault crowns on chains, not lights set into the vault.
- **Libraries**: lanterns on the desks and shelves, a chandelier over the reading table.

## 3. Fill the dark spots with fixtures (automatic pass)

For a large generated build, run a pass at the very end (after everything is built, before export):

```
sources = every light block in the build (level by type)
for each place a player can stand (from the reachability search), skipping designed rooms:
    if estimate(place) >= target: continue
    ceiling = first block above the place
    if ceiling is a solid full block (not stairs/slab: those are roof overhangs) and is >= 5 above:
        hang a lantern on an iron chain from it, lantern at least 3 above the floor   (clear of heads)
    elif there is a ceiling (a low room or passage):
        a wall torch on the nearest wall at head height
    elif outdoors and the floor is a path/paving (lawns stay dark at night, like real grounds):
        a lamp post (post + lantern) on the verge 1-3 blocks beside the path, never within 2 of a door/gate
    add the new fixture to sources, so the next places count it (fixtures end up a bay apart, not everywhere)
estimate = max over nearby sources of (level - |dx| - |dz| - max(0, |dy - 1| - 2))
```

Leave out places that have their own lighting or where posts would be in the way: race tracks, arena
floors and seating (light an arena with braziers round the rim instead), designed halls.

Targets that worked: 9 indoors, ~5 beside paths outdoors. Report how many of each fixture you added; if
the numbers run into the thousands for lawns or the exterior, the rules are too eager.

`references/lighting_reference.py` is a working implementation of this pass for a dict-of-blocks world.

## 4. Street lamps

- A **redstone lamp** must be powered to glow. In a pasted structure, power it from inside the post: post,
  **redstone torch**, redstone lamp, cap slab. It glows day and night (simple and reliable).
- Day/night switching with an inverted **daylight detector** works only with sky light updates; in pasted
  builds and void worlds it often stays off. Test it at night before relying on it.
- A plain **lantern on a wall post** is the most robust street light.
- Use a real post block: `andesite_wall`, `cobblestone_wall`, fences. (`polished_andesite_wall` doesn't
  exist and turns into air, dropping the lamp.)

## 5. Check it at night

Set the time to midnight and screenshot the courtyard, roads, gates, the throne room and the passages
below. Look for black corners and for clutter (chains everywhere, posts in front of doors, lanterns
hanging off eaves).
