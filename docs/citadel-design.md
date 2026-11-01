# The Citadel: design brief

The lobby's castle is a full-size palace-fortress (1 block = 1 m) on its own island north of the Sky Spire,
reached by a stone viaduct. Every element below is taken from a real castle and kept at real-world scale.

## Precedents and what we take from each

| Castle | What it teaches | Used for |
|---|---|---|
| **Malbork** (Poland, Teutonic Order) | Three separate castles in sequence (Lower, Middle, High), each able to hold alone, divided by moats and gates; the Bridge Gate as main entrance; Brick Gothic; the Great Refectory, about 30 x 15 m, its star vault on three slender pillars with palm-like fans of ribs; the Summer Refectory, about 14 x 14 x 10 m, its radial vault on one central pillar, lit by large windows on three walls | The three wards and the order you pass through them; the Knights' Refectory and Summer Refectory |
| **Krak des Chevaliers** (Syria, Hospitallers) | Concentric walls; the inner castle on a steep glacis; a vaulted entrance passage about 137 m long that climbs and turns back on itself under murder holes; a barrel-vaulted chapel about 21.5 x 8.5 m with an apse; a raised esplanade with vaulted storerooms beneath; a reservoir moat | Glacis under the inner walls, the climbing approach, vaulted stores under the terraces |
| **Caernarfon** (Wales, Edward I) | Polygonal towers and banded coloured masonry; the King's Gate, where you would cross two drawbridges, pass five doors and six portcullises and turn a right angle under murder holes and arrow loops; the Eagle Tower with three turrets; wall passages and firing galleries | Octagonal towers and banded walls in the middle castle, gate passages with several portcullises and murder holes, the keep's turrets |
| **Westminster Hall** (London) | The great clear-span hall: about 1,550 m2 of floor (about 73 x 21 m), a hammerbeam roof of oak with carved angels on the hammer beams, thick buttressed walls, a string course and statues in niches, a dais at one end | The Great Hall: 59 x 21 m inside, 22 m to the wall plate, an open hammerbeam roof |
| **Medieval great-hall plan** (standard by about 1300) | Entrance and screens passage at the lower end, three doors off it to buttery, kitchen passage and pantry; the high table on a dais at the upper end, an oriel bay beside it, the solar / great chamber beyond the dais, often upstairs | Plan of the Great Hall, its services and the lord's chambers |
| **Windsor** | Lower and upper wards divided by the Round Tower on its mound; the upper ward a quadrangle of state apartments on three sides; St George's Hall on its north side | A ward closed by ranges of state rooms round a quadrangle |
| **Pierrefonds** (Viollet-le-Duc) | Eight great towers carrying statues of heroes; a courtyard whose main front has basket-handle arcades with a gallery above; a grand staircase; the Salle des Preuses with a ship's-hull timber ceiling | Arcaded gallery round the middle courtyard, statues on the towers, grand stair |
| **Neuschwanstein** | The Palas with the Throne Hall rising through two floors, about 15 m high, Byzantine in blue and gold with an apse; the Singers' Hall taking a whole floor | The Throne Room in the keep: two storeys, apse, gold and lapis |
| **Hohenzollern** | Palace ranges in a U round a courtyard, chapels at the ends, many towers and pinnacles on old casemates; an approach engineered to be hard to assault | The high castle's silhouette, pinnacles, the climbing approach |
| **Sainte-Chapelle** | A chapel that is nearly all glass between slender buttresses, a rose window over the west door, an apse, a tall timber flèche | The Royal Chapel |

## Plan

From the Sky Spire plaza the Royal Avenue runs north to the **Viaduct** (arches, piers with statues and lamps)
and the **Bridge Gate** barbican: twin drum towers, a passage with three portcullises and murder holes.

1. **Lower Castle (outer ward), ground level.** Inside an eight-sided outer curtain about 200 x 175 m with
   round towers at every angle and between them, machicolations and a wall-walk reached by stairs. The working
   castle: tiltyard with stands, stables, smithy, barracks, bakehouse, brewhouse, granary, dovecote, orchard,
   herb garden and fishpond.
2. **Middle Castle, 10 m higher on a rock with a glacis.** Reached by the Great Stair and the Middle Gate
   (octagonal towers, banded masonry, two portcullises). A courtyard with a parterre and fountain, closed by
   ranges: the **Great Hall** with its kitchen, buttery and pantry (west), the **Royal Chapel** and the
   **Knights' Refectory** with the Summer Refectory (east), guardrooms by the gate (south), arcaded galleries.
3. **High Castle, 10 m higher again.** Reached by twin flights rising to the High Gate. The **Great Keep**,
   about 37 m square with four corner turrets and a central spire: entrance hall and grand stair, the
   two-storey **Throne Room**, royal apartments, treasury, library, council chamber, roof terrace.
   Gardens either side of the keep.

## Underground

| Precedent | What it teaches | Used for |
|---|---|---|
| **Undercrofts** (Windsor under St George's Hall; Durham's Norman undercroft below the Great Hall; Norham; Leicester's "John of Gaunt's cellar") | Vaulted cellars of several bays under a hall, the castle's main store of ale and wine, reached from the service end and leading to other cellars | The Undercroft: 19 x 43 m under the Great Hall, rib vault on two rows of piers, casks; a spiral stair up to the buttery |
| **Cisterns** (Château de Miglos, about 30 m3 with waterproof mortar; Santa Maria a Monte, a cistern beside a secret passage) | A sealed underground water store, vaulted, beside the castle's other underground works | The Cistern: a pillared, water-filled hall under the Court of Honour with stone walkways, joined to the undercroft |
| **Dungeons and oubliettes** (Pembroke's oubliette, Warwick's Caesar's Tower with an iron grille over its hatch) | A bottle-shaped pit reached through a hatch in the floor, cells and a guard room low in the keep | The Dungeon under the keep: cells behind bars off a passage, a guard room, an oubliette under an iron grille; a stair turret down from the entrance hall |
| **Sally ports and posterns** (Pevensey's hidden posterns; posterns built underground opening into a ditch or ravine out of sight of the approach; Nottingham's passage of 1330) | A discreet way out for escape or to harass besiegers | The Escape Tunnel: from the dungeon under the high castle and the curtain to a hermit's cell outside the walls on the north cliff |

## The Great Tithe Barn

After **Great Coxwell** (about 46 x 13 m, 15 m to the ridge, aisled, stone walls, timber posts and roof frame,
a porch barn): stone walls with stepped buttresses and slit vents, two rows of aisle posts with braces and
tie beams under an open roof, wagon porches on both sides of a threshing floor, bays of hay and grain bins,
a hay cart, a hoist and a hayloft up a stair.

## Rules for the build

- Real sizes: doors 2-3 m, halls 8-22 m high, stairs 1:1 with three blocks of head room.
- Every room, wall-walk and tower top can be walked to from spawn. The generator checks this with
  `src/reach.py` and the bot walks the main route in game.
- Walls are never flat: plinths, string courses, buttresses, machicolations, recessed windows, banding.
