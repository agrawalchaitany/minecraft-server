---
name: minecraft-architect
description: >-
  Design and build detailed Minecraft structures in this repo's lobby: castles, keeps, towers,
  houses, taverns, villages, floating islands, interiors and furniture. Use when asked to build,
  redesign, enlarge, detail or furnish anything in the lobby (network/lobby), or to plan a Minecraft
  building, castle, town or island. Translates real architecture (spatial-planning,
  building-programming, building-typology, structural-systems, material-selection, concept-design,
  design-theory skills) into blocks, and covers the Docker designer, renders and deploy steps.
---

# Minecraft architect

Builds are generated in Python (`network/lobby/src/`) into structure tiles plus `layout.json`, which the
Network plugin places in the lobby. Everything runs in Docker; never install tools on the host.

## Companion skills (general, publishable)

- `minecraft-castle-design`: precedents, scale, wards, keep programme, underground, secret ways, roofs that sit.
- `minecraft-structure-generation`: block-state rules, block-name validation, section/top-down/name tools.
- `minecraft-walkability-testing`: reachability and trap check, routes, real-client walks.
- `minecraft-lighting-design`: fixture lighting, falloff, the fill-the-dark pass, street lamps.
- `minecraft-npcs-and-animals`: townsfolk and penned animals from the layout (Npcs.java).

## Workflow: plan, build, look, fix

1. **Brief.** Write the building's purpose and room programme first: which rooms, how big, which
   connect. Use `building-programming` for room lists and adjacency, `building-typology` for the type.
2. **Plan.** Footprint, walls and where people move. Use `spatial-planning`: stairs in a stair hall or
   corner, never through a room's middle; a corridor or hall that reaches every room; floors stacked
   so stairs line up.
3. **Mass and silhouette.** Use `concept-design`: one dominant mass (keep, tower), secondary masses,
   something breaking every roofline (spires, chimneys, flags). Check it reads from spawn and from afar.
4. **Structure and depth.** Use `structural-systems` for believability: thicker walls low down,
   buttresses on tall walls, corbels under overhangs, posts at regular bays. Walls are never flat:
   windows recessed one block, frame logs proud of the infill, string courses between floors.
5. **Materials.** Use `material-selection` and the palettes below: heavy and dark at the base, lighter
   above; weather with cracked and mossy variants; one accent material per building.
6. **Interiors.** Every room gets the furniture its use needs (`reference/furniture.md`). A building is
   done only when you can walk in the door, climb every stair, and each room is usable.
7. **Render and critique.** Render the whole piece, then cut-aways of every floor. Fix what you see
   before deploying. Check functional blocks (stairs, doors, beds) in the generated tiles.
8. **Deploy and test in game.** Back up the lobby, check the backup succeeded, rebuild, then walk it
   with the test bot (stairs climbed, doors passed, portals triggered).

## Research first, build at full scale

Before designing a building, look up real examples (dimensions, plan, how people move through it, what each
room holds) and write the brief with them, as in `docs/citadel-design.md`. Build at real size: a great hall
is 40-70 m long and 15-25 m high, a keep 30-40 m square, curtain walls 15-20 m. Small, generic versions
read as toys.

## Scale (1 block = 1 m)

| Element | Size |
|---|---|
| Room height | 4-5 floor to floor in houses, 6-7 in halls, 8+ in great halls |
| Door | 1 wide x 2 high; grand doors 3-5 wide x 4-6 high with an arch |
| Corridor | 2-3 wide; halls 5+ |
| Stair | 1 rise per 1 run; 1-2 wide; 3 blocks head room above every step |
| House | 9x9 to 11x13 footprint, 1-2 storeys, odd widths so doors centre |
| Castle tower | radius 4-6, 20-28 high; curtain walls 2-3 thick, 12-20 high |
| Keep | 30+ x 25+, 4 storeys of 7 |

## Palettes

| Style | Base | Walls | Trim / frame | Roof | Accent |
|---|---|---|---|---|---|
| Medieval stone | cobblestone, mossy cobblestone, andesite | stone bricks with cracked/mossy mix, tuff bricks | polished andesite, chiseled stone bricks | deepslate tiles | gold, wool banners |
| Timber village | cobblestone, stone | white terracotta, calcite, planks | stripped logs, dark oak | spruce or dark oak stairs, bricks | flower pots, lanterns |
| Royal interior | polished diorite/andesite checker | quartz, smooth quartz | gold blocks, chiseled quartz | — | emerald, diamond, red carpet |
| Sky / crystal | polished deepslate | smooth quartz, calcite | dark prismarine bands | glass crown | amethyst, sea lantern, end rod |
| Desert / Roman | smooth sandstone | sandstone, cut sandstone | sandstone walls | mud brick stairs | red wool banners |
| Ruin / nether | blackstone, netherrack | cracked polished blackstone bricks | basalt | none | soul campfire, magma |

## Block-state rules that bite

- **Stairs `facing`** is the high back side. A chair faces away from its back: to face a table to the
  north the stair is `facing=south`. A staircase climbing north uses `facing=north`.
- **Beds** are two blocks: `part=foot` and `part=head`, both `facing` towards the head.
- **Doors** are two blocks: `half=lower` and `half=upper`, same `facing` and `hinge`.
- **Glass panes** placed by a structure don't connect: give `east=true,west=true` in a north/south wall
  and `north=true,south=true` in an east/west wall.
- **Ladders** `facing` points away from the block they hang on.
- **Leaves** must be `persistent=true` or they decay.
- **Lanterns** under a ceiling need `hanging=true` and a block above.
- **Water** placed in a structure only flows once the game updates it; contain it with banks one block
  higher, and expect open edges to pour off the island.
- **Coordinates:** keep `x, y, z` in that order everywhere. A swapped tuple once put every staircase
  outside the world without an error; check functional blocks in the generated tiles.

## Tools

```bash
# Generate the island (all zones) and render: island, castle (exterior + keep floors), town (houses)
docker run --rm -v "$PWD/network/lobby:/lobby" --entrypoint python local/lobby-designer /lobby/src/island.py render castle town
```

- Renders land in `network/lobby/renders/` (git-ignored); open the PNGs to look at them. The renderer
  doesn't draw water and shows panes as posts.
- `src/world.py`: `World` (set, box, walls, disk, cone, gable roof, tiles). `src/furniture.py`:
  `Furnisher` (beds, tables, sofas, wardrobes, bookcases, desks, kitchens, fireplaces, chandeliers,
  rugs, staircases). `src/castle.py`: the castle. `src/island.py`: terrain, zones, houses, layout.
- To check blocks without the game, load the tiles with `Structure.load` and look up world coordinates
  (each tile's origin is in `layout.json`).
- The `minecraft-structure` MCP server (same image) can build and render single pieces interactively.
- Deploy: bump `HUB_VERSION` in `plugins/network/src/NetworkPlugin.java`, `docker compose build lobby`,
  back up (`docker compose exec -T lobby entrypoint backup-now`, check it succeeded), then
  `docker compose up -d --no-build --force-recreate --wait lobby`.
- **Reachability.** Generating the island runs `src/reach.py` from spawn: register every room, walk and tower
  top with `check(name, x, feet_y, z)` (towers register themselves) and fix every UNREACHABLE line. It moves
  like a player (half-block steps, 1-block jumps, drops, ladders, water, doors) with no diagonal corner hops.
- **Walk it for real.** `island.py routes "a;b;c"` writes `routes.json`; `network/mcp/drive.py` steers the
  camera client along them with its movement keys (no teleport), opening doors, a screenshot per stop.
- **Look in game** with the headless camera client (`network/camera`, see `network/mcp/README.md`): put it
  in spectator, `tp` it to each room and take screenshots with `network/mcp/call.py`. Renders miss lighting
  and walking problems; dark rooms, blocked doorways and cramped paths show up here.
- Lobby players hold the menu compass: right-clicking an interactable block (door, chest, bell) uses the
  block, so doors work.
- Bridges: build them with `bridge()` in `island.py` (a continuous deck, half-slab steps, railings two high).
  A line of single blocks drawn diagonally only touches at corners and players fall through.
- The Citadel lives in `src/citadel*.py`: `citadel_lib.py` has walls along polygons, towers (spiral stairs,
  doorways onto any wall that meets them), gates, glacis, lancets, rose windows, palm vaults, a grand square
  stair and statues.
- Never `forceload remove` areas in the lobby: the plugin force-loads the chunks that hold labels.
