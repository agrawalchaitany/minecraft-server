# The main island: design brief

The lobby's main island was rebuilt at full scale around real places. It is a great ellipse (720 x 540)
south of the Citadel, cut back where it faces the Citadel's island so a sky gap runs all round; the Sky
Spire, its portal arches and the spawn stay in the middle.

| District | Real reference | What is built |
|---|---|---|
| **York** (west) | the walled city of York | Walls with a wall-walk and four bars (Micklegate, Bootham, Monk, Walmgate with its barbican); the Minster (aisled nave, transepts, crossing tower, west towers, Great East Window, Five Sisters, rose); Micklegate and Stonegate crossing at the market and its cross; Petergate, Goodramgate, Coney Street, Fossgate, Blake Street, Skeldergate, Bishophill, Davygate, Aldwark, Trinity Lane, Toft Green, Tanner Row, Nessgate; the Shambles (jettied houses almost touching overhead); the Ouse with Ouse Bridge, King's Staith and a water gate, falling off the west cliff; Clifford's Tower on its motte; the Guildhall; the Merchant Adventurers' Hall; St Mary's Abbey ruins; Ye Olde Starre Inne |
| **Silverstone** (east) | Silverstone Circuit, 5,891 m | The real outline (open f1-circuits GeoJSON) at 1:6, rotated to fit: 9-wide track, kerbs on the bends, gravel traps and tyre walls, the Wing pit building with team garages and a wing roof, pit lane and wall, start gantry and grid, grandstands (pits straight, Copse, Becketts, Stowe, Club, Luffield), corner boards, race control, motorhomes, helipad |
| **The Giants' Green** (south) | the default Minecraft players | Steve and Alex, 64 high: the 32-pixel player model at 2 blocks a pixel, each face coloured from the skins; Steve leans on a diamond sword |
| **The Winter Market** | Nuremberg and Strasbourg Christmas markets | A snow golem 60 high (pumpkin head carved and lit, stick arms), huts, an ice rink, a decorated tree |
| **Stonehenge** | Stonehenge, about 2500 BC | Full size: 33 m sarsen circle with lintels, the trilithon horseshoe (the Great Trilithon tallest), bluestones, the Altar Stone, the Heel Stone, the henge bank and ditch; ruined as it is now |
| **White Horse Hill** | the Uffington White Horse, about 1000 BC | The chalk figure, 100 long, cut into the north face of a down so it is seen from the plaza |
| **The KitPvP Arena** | the Arena di Verona, AD 30 | At 0.6: two storeys of arches in pink and white stone, the "Ala" fragment, the cavea, gates, vomitoria |

The SkyWars, BedWars and Anarchy islands were moved out beyond the new coast; the Old Well (down to the
Crystal Cave) stays on its green; the airship moors on the new east cliff.

## How it is built

- While generating, the island is kept as a shell (`world.shell_land`: surface layers, cliffs, underside) to save
  memory; `World.tiles` fills the middle with rock as tiles are written, so the placed island is solid. Anything
  dug or built inside stays (the Crystal Cave, the Underway, the Citadel's undercroft and passages).
- `audit_paths` walks the centre line of every path and reports cells that are blocked or no longer path;
  `clear_paths` removes posts and crowns that later passes put on them. Keep the audit at zero real breaks.
- Every district registers checkpoints; `reach.py` checks all of them from the spawn, and a final pass
  fills any pit of three cells or fewer (`fill_small_pits`).
- Lighting: fixtures only where dark (see `minecraft-lighting-design`); the circuit is left unlit.
- People: market traders, the Dean, the Lord Mayor, a waterman, butchers in the Shambles, marshals and
  mechanics at Silverstone, Father Christmas, a lanista at the arena; sheep on Salisbury Plain.

## The Spire Quarter

The land round the central plaza was plain forest with nothing to do for 100 blocks. Without enlarging the island,
it now holds a walking promenade and things to do within about a minute's walk of the spawn
(`src/quarter.py`, run by `Activities.java`). What it draws on:

- **Hypixel's main lobby**: themed zones, a fishing hut, leaderboards, an event pavilion, exploring as a goal.
- **William Whyte's plaza studies**: people gather at edges, seats and food, and around something that gives
  strangers a shared point of interest; seating of about 6-10% of a plaza.
- **The "Power of 10"**: a good place offers ten or more reasons to be there.

| Venue | Where | How it works |
|---|---|---|
| Plaza benches, promenade | rim of the plaza; a ring round it | click a seat to sit, sneak to stand |
| Food Court | beside the spawn, x -34..-13, z 20..44 | stalls, vendors, tables with seats (decorative food) |
| Archery Range | x 34..57, z -25..-13 | bow from a barrel; 10 arrows make a round: gold 10, red 5, blue 3. Only arrows shot from behind the fence count; the bow is taken back at the end of the round or on leaving the range (the fishing rod likewise) |
| Hedge Maze | x -44..-8, z 62..98 | plate at the gate starts the clock, plate at the centre stops it |
| Fishing Pier | Moonlit Lake | rod from a barrel; catches are counted |
| Bounce Park | x 8..32, z -58..-36 | slime pools, launch plates, a diving tower |
| Bandstand | around (-46, 22) | note blocks and a bell anyone can play, seats round it |
| Petting Farm | x 10..34, z 62..92 | gated pens of animals |
| Hall of Champions | x 34..54, z 8..28 | live top-5 boards for archery, maze and fishing |
| Scenic Railway | loop x -70..72, z -66..58, rails at y 73 | station stair off the promenade; step on the plate to ride, sneak to get off |
| Explorer | all of them | each place found shows a title and counts towards finding all 9 |

Scores and explorer progress are saved in `plugins/Network/activities.yml`.
