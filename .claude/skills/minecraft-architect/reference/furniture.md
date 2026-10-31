# Furniture recipes by room

Beds, tables, sofas, wardrobes, bookcases, desks, kitchens, fireplaces, chandeliers, rugs, bunks and
staircases are `Furnisher` methods in `network/lobby/src/furniture.py`; use them rather than placing
blocks by hand. The rest (pews, altars, treasury, forge, bar) are built in `castle.py` and `island.py`.

| Room | Must have | Nice to have |
|---|---|---|
| Entrance | door with porch slab, lantern | flower pots, doormat carpet |
| Living / dining | table (fence + pressure plate or lantern) with stair chairs, rug | fireplace, sofa, bookshelf |
| Kitchen | smoker or furnace, water cauldron (sink), crafting table, barrels | trapdoor shelves above, cake, hanging lantern |
| Bedroom | bed(s), wardrobe (stacked barrels + open trapdoors), chest | desk (lectern + stair chair + candle), rug |
| Royal bedchamber | double four-poster bed (gold posts, fences, wool canopy) | fireplace, sofa, wardrobes, plants |
| Great / throne hall | throne on a stepped dais, carpet runner with border, pillars, chandeliers | banquet tables with cloth and candles, tapestries, fireplaces |
| Library | bookcases floor to ceiling, reading desks | enchanting table ringed by bookshelves (gap for entry), chandeliers |
| Treasury | iron door, iron bars, chests | gold, emerald, diamond and raw gold blocks |
| Armory / forge | anvil, grindstone, smithing table, blast furnace | lava cauldron, chains, targets |
| Chapel | pews (stairs), altar, stained glass | candles, bell tower |
| Barracks | bunks (bed, slab, bed), lockers | long table, fireplace |
| Tavern | bar counter, kegs (barrels), brewing stands, stools, tables | fireplace, hanging sign, guest beds upstairs |
| Stables | stall fences, hay, water cauldrons | lean-to roof |

## Fireplaces and chimneys

The fireplace sits against a wall and opens into the room; the chimney column must continue from the
fireplace up through every floor and two blocks above the roof ridge, topped with a lit campfire.

## Stairs between floors

Run them along a wall, cut the floor above the stair run so there are 3 blocks of head room over every
step, and put a fence banister round the hole on the upper floor. Line runs up so each floor's stairs
start where the last one ended.
