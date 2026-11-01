---
name: minecraft-npcs-and-animals
description: Bring a Minecraft build to life with townsfolk and animals that stay where they belong on a Paper/Spigot server. Villagers standing at their work with names and click-greetings (smith, cook, priest, librarian, herald, gaoler...), iron golem guards, copper golems sorting chests, and livestock kept in gated stalls, pens, pastures and coops, plus fish, axolotls, bees, cats and hounds. Covers spawning from a layout file without duplicates on restart (non-persistent entities respawned per chunk load), invulnerability and no trading in a lobby, checking every spawn spot against the blocks, fencing animals properly, and keeping NPCs out of passages. Use this whenever someone wants NPCs, villagers, citizens, guards, animals, a farm, livestock, stables or "life" in a Minecraft lobby, castle, village or hub, or complains that animals wander off, NPCs duplicate after restarts, or a mob blocks a doorway.
---

# Townsfolk and animals

A castle or lobby without people and animals feels like a stage set. The hard parts are not spawning them,
but keeping them: not duplicating them on every restart, not letting horses wander off across the island,
not spawning a cow inside a wall, not parking a villager in the only passage.

## 1. Describe them as data

Keep a list next to the build, one entry per creature:

```json
{"type": "villager", "x": 80.5, "y": 67, "z": -213.5, "yaw": 270,
 "name": "Smith Wayland", "profession": "armorer", "still": true,
 "greeting": "Mail for the guard, shoes for the horses."}
```

`type` is the vanilla entity id (villager, iron_golem, copper_golem, cow, mooshroom, pig, sheep, goat,
chicken, horse, donkey, mule, llama, wolf, cat, fox, rabbit, frog, bee, parrot, allay, axolotl, cod, salmon,
tropical_fish, glow_squid, wandering_trader...). `still` means no AI (people at their posts); animals keep
their AI and roam inside their enclosure. `references/townsfolk.py` has a `mob()` helper (herds scattered
deterministically, every third a baby) and `settle()` (section 3).

## 2. People look like players, not villagers

Players expect townsfolk to look like players. On 1.21.9+ spawn people as **mannequins**
(`org.bukkit.entity.Mannequin`): player-shaped, immovable, with a name and a description line under it.
Give each a skin with a profile skin patch pointing at one of the nine built-in skins, no download or
skin server needed:

```java
mq.setProfile(ResolvableProfile.resolvableProfile()
    .skinPatch(p -> p.body(Key.key("minecraft", "entity/player/" + (slim ? "slim/" : "wide/") + skin))
                     .model(slim ? SkinModel.SLIM : SkinModel.CLASSIC))
    .build());   // skin: steve, alex, ari, efe, kai, makena, noor, sunny, zuri
```

Pick the skin from a hash of the name (stable across restarts), and show the role through what they wear
and hold: dyed leather tabards, iron for guards, a mace for the smith, a rod for the fisherman, a book for
the priest, an orange flag for marshals. Leave the profile's name empty so the server never looks it up.

### Seated crowds

Stands and arenas look dead empty without spectators. Minecraft has no sitting pose to set, but anything
riding sits: spawn each spectator on an **invisible marker armour stand** placed in the seat (stair block
y + 0.5, a hair lower), rotated to face the action, and add the mannequin as its passenger. Give crowds no
name tags and no description line (hundreds of floating names is clutter), vary their clothes from a hash
of the seat, and hand a few of them flags or snacks. One seat in ten to twenty-five filled reads as a good
crowd without hundreds of entities.

## 3. Spawn them so they never duplicate

`assets/Npcs.java` is a drop-in Paper listener:

- Spawned entities are **not persistent** (`setPersistent(false)`): they are never saved, so a restart can't
  leave old copies behind. Each one is spawned when **its chunk loads** and again whenever it's gone; old
  tagged leftovers in a loading chunk are removed.
- Tagged (`lobby_npc`), **invulnerable**, damage and targeting cancelled; `setRemoveWhenFarAway(false)`.
- `still` -> `setAI(false)` for animals; people are mannequins (no AI, immovable).
- Clicking a villager cancels trading and shows its greeting in chat.
- Names show above villagers only (visible name tags on every cow are clutter).
- Unknown types are logged and skipped (entity ids differ between versions; check `copper_golem` etc. exist
  on your version).

In a peaceful lobby only these creatures exist; nothing else spawns.

## 4. Check every spot against the blocks

Before writing the list, run `settle()` over the finished build: each creature needs a solid floor that
isn't a fence or wall, clear head room for its height (golems 3, horses and villagers 2), or water for fish.
If its spot fails, it moves to the nearest good spot within 5 blocks; otherwise it is dropped and reported.
This catches herds spilling into walls, fish placed above the water line and villagers inside counters.
Keep the search radius small so an animal can't be "settled" onto the wrong side of its fence.

## 5. Enclose animals properly

Animals with AI wander everywhere you let them:
- **Stables**: one stall per horse, with rails and a **fence gate** on the front (a fence-post divider
  alone lets them walk out the front).
- **Byre**: a central aisle, gated stalls each side, hay and water at the back.
- **Pastures and paddocks**: a closed fence with gates; a milking shed, trough, hay.
- **Coop**: a hen house with nest boxes and a fenced run. Chickens lay eggs on their own.
- **Tiltyards, arenas**: gates instead of open gaps at the ends.
- **Fish and axolotls** in contained water; **bees** next to hives and nests; **cats** can roam (courtyards,
  kitchens, barns: mousers); **wolves** in kennels or by a shepherd.
- **Copper golems** need a copper chest and some chests nearby to sort between, with nothing solid on top of
  the chests (a chest under a block can't open).

Gates are passable for players, so reachability checks should treat them like doors.

## 6. Keep people out of the way

A villager with no AI is a 0.6-wide immovable post. Stand people **beside** passages, counters and
doorways, never in a 3-wide corridor, at the mouth of a stair, or on a route. Iron golems (1.4 wide) go at
the sides of gates, outside the passage. After placing them, walk the main routes again (see
`minecraft-walkability-testing`); "stuck facing a villager" is a common failure.

## 7. Give them roles that explain the place

Match people to buildings so the castle explains itself: a gatewarden at the gate ("Up the Great Stair to
the Court of Honour..."), a herald by the fountain, a cook in the kitchen, a priest at the altar, a
librarian among the shelves, a gaoler beside the cells, a reeve in the farmyard, a milkmaid at the pasture,
a hermit at the secret exit. A one-line greeting each turns them into a guided tour.
