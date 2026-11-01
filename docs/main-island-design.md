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

- The island is a shell (`world.shell_land`): surface layers, cliffs and underside, solid only where
  something is dug in (the Crystal Cave, the Underway). The Citadel's island is solid down to y 48 for its
  undercroft, cistern, crypt, dungeon and passages.
- Every district registers checkpoints; `reach.py` checks all of them from the spawn, and a final pass
  fills any pit of three cells or fewer (`fill_small_pits`).
- Lighting: fixtures only where dark (see `minecraft-lighting-design`); the circuit is left unlit.
- People: market traders, the Dean, the Lord Mayor, a waterman, butchers in the Shambles, marshals and
  mechanics at Silverstone, Father Christmas, a lanista at the arena; sheep on Salisbury Plain.
