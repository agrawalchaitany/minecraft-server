# Research: how MineBerry's lobbies work (mc.mineberry.org, 2026-11-01)

Notes from walking the hub and the Survival #1 spawn with a real client. The aim is to learn what makes them
work so we can build **our own original lobbies** with the same strengths. Their builds are their team's work:
we take ideas, layout principles and features, not their blocks.

## Joining flow

1. Connect to `mc.mineberry.org` -> an auth/limbo server: chat says `Log in to your account. /login [password]`
   (offline-mode accounts, AuthMe-style; a wrong password gets "Incorrect password", no kick on the first try).
2. After `/login` the proxy **transfers** the client to the hub (a separate backend, different IP).
   Our network already does the same: limbo + `/login` + proxy hand-off.
3. Spawn: (0.5, 100, 0.5), facing south toward a short flight of steps, adventure mode.

## The hub (main lobby)

**Style.** A compact, dark medieval-fantasy village at dusk: half-timbered houses with dark oak frames and
cream plaster, deepslate and blackstone cobbles, mossy stone walls, giant twisted dead trees with blue-grey
"branches", pumpkin and hay clutter, candles on posts. Everything is tightly packed: the playable plaza is
only about 40 x 50 blocks; buildings form the walls (you can't wander off into empty land).

**Layout.**
- Spawn on a small raised stone platform at the south end; steps down north into the plaza.
- A giant floating **"MINE BERRY" wordmark** built from gold/brown blocks above the north end, framed
  between two buildings, visible from spawn.
- Under it a **welcome hologram** (stacked text lines): server name, "Welcome, <player>", "Select a game
  using our compass or the NPCs ahead", "Thanks for playing...".
- The plaza: game NPCs standing on **barrel pedestals** in a semicircle, each with a three-line hologram:
  `<Game>` (game colour) / `<N> currently playing` / `Click to connect`. NPCs wear skins themed to the game
  and have a coloured **glowing outline** (green Survival, pink OP Survival, dark for Anarchy...).
- Front row (centre): Survival, Anarchy, OP Survival. Side rows: BuildBattle, MurderMystery, SkyWars, etc.
- A "SERVER LINKS - join our socials, type /links" hologram beside spawn.
- Paths: a central dirt/coarse-dirt avenue with wooden plank edging, cobble side paths, grass verges.

**HUD and items.**
- Sidebar scoreboard "MineBerry": Twitter, Discord, Telegram, store URL (static, branding).
- Hotbar: **compass** (slot 1, opens Server Selector), **diamond** (slot 3: store/cosmetics), **slime ball**
  (slot 9: probably player visibility/hub settings).
- Periodic chat broadcast: "Vote for us daily to get amazing rewards! /vote".

**Server Selector (compass GUI, 5 rows).**
Row 2: Survival (diamond pickaxe), Anarchy (diamond sword), OP Survival (iron pickaxe), OP Factions (TNT).
Row 4: BedWars (bed), SkyWars (ender pearl), Murder Mystery (bow), KitPvP (leather tunic), Practice
(fishing rod), BuildBattle (chicken leg). Clicking Survival opens a second GUI "Choose Server: Survival"
with Survival #1..#6 (one pickaxe each) and a back arrow. Clicking a server transfers you.

## Survival #1 spawn lobby

**Style.** Different theme from the hub: an **autumn/Halloween village in a dark spruce forest**: big spruce
trees, orange and brown wool/terracotta "pumpkin" houses, hay bales, carved pumpkins along the roads, a
spooky gate arch with hanging black "bat" shapes over the main road, purple-roofed stalls.

**Layout.** Spawn (0.5, 90, 0.5) on a stone plaza; a main dirt road runs north-south with plank edging;
the plaza is ringed by NPC stations, each a small stone booth or stall with a hologram:
- **Survival Server** info board at spawn: world borders (30,000 x 30,000 in each dimension), PvP enabled,
  griefing not allowed, server version.
- **Tutorial** NPC ("The survival world can be quite confusing... type /guide or click this NPC").
- **PvP Tournaments** NPC, **Coin Market** NPC, **Quests** board with Farmer, Alchemist and Armorer quest NPCs.
- Further along: crates (Vote Crate), a shop area, and at the end of the road a **random-teleport portal**
  into the wild (walking into it sent us to about x 7949, z 607). `/wild` does the same.
- Sidebar: rank, ping, money, coins, VoteParty progress (16/250), played time, "Wild TP: /wild",
  "Perk Store: /buy".
- On first join: a boxed welcome message (Discord, store, website, /guide, /buy, /help) and "Received kit:
  start" (starter kit: tools, sword, bow, food, arrows).

## What makes these lobbies work (to copy as principles)

1. **Small and dense, not big and empty.** Every block of the hub is decorated; buildings are the edge.
   Our main island is huge on purpose (exploration), but the *arrival* area should be this dense.
2. **One clear focal point from spawn**: a giant wordmark + welcome hologram, then NPCs straight ahead.
3. **Game NPCs as the menu**: themed skin, glow outline in the game's colour, pedestal, live player count.
4. **Two ways to choose**: walk to an NPC or open the compass GUI; nested GUI for multi-instance games.
5. **A distinct theme per server** (fantasy village hub, autumn forest survival spawn).
6. **The survival spawn is a services hub**: info board, tutorial, quests, market, tournaments, crates,
   and a portal out to the wild.
7. **Persistent branding**: sidebar with socials/store, periodic vote broadcasts, first-join welcome + kit.

## What we would need to build our own version

| Feature | Have it? | How |
|---|---|---|
| Limbo + /login + proxy transfer | yes | existing network |
| Compass server selector | partly | add a nested GUI (game -> instances) in the Network plugin |
| Game NPCs with live player counts, click to connect | partly (portals, mannequins) | mannequins + hologram text + glow team colour; count from the proxy |
| Giant floating wordmark | no | block-letter generator (our own name, our own font) |
| Sidebar scoreboard with links | no | scoreboard in the Network plugin |
| Survival spawn lobby with tutorial/quests/market/crates/RTP portal | no | a new themed spawn build + RTP on portal entry |
| First-join welcome + starter kit | no | survival-side plugin config |

## Second visit: the Survival lobby is its own world (2026-11-01)

`/spawn` on Survival #1 puts you in a separate dimension, **`minecraft:lobby`**, at (0.5, 90, 0.5), not in the
survival overworld; joining as a returning player puts you back where you were in the overworld.

Surveyed layout (hologram anchors from the entity list):
- spawn square, floor 89; the **Survival Server** info board south in a stone archway (world borders 30,000
  in all three dimensions, PvP enabled, griefing not allowed, server version 26.1.2)
- **PvP Tournaments** NPC (-6.5, 90, 0.5) and **Coin Market** NPC (7.5, 90, 0.5), each "Click to open this NPC"
- **Tutorial** NPC + board (-4.5, 90, -4.5): "The survival world can be quite confusing at first... /guide"
- lower town 3 blocks down (floor 86): **Quests** board (-10.8, 87, -11.5), **Farmer** (-24.5, -10.5),
  **Alchemist** (-16.5, -10.5), **Armorer** (-15.5, -19.5), each "Quest NPC"
- **crates** in a row east at x 17..33, z -6 (Vote, and four more); "Get keys with /vote, left click to
  view, right click to open"
- **Donator Perks** NPC with item frames (9.5, 87, -23)
- **Start Your Adventure** NPC and the wild portal (-15.5, 87, -33.5), north-west
- a stone gatehouse with a portcullis to the south (0.5, 87, 35.5)
- always dusk; spruce forest, red- and purple-roofed half-timbered houses, pumpkins, hay

## Third visit: the survival lobby surveyed as a floor plan (2026-11-02)

`network/lobby/data/survival1-plan.json`: top surface height and block for every second column in
x, z -56..56 of the lobby world (read from the client's loaded chunks; the server moves idle players to an
AFK server after a few minutes, so the survey nudges the player). What it showed:
- ground at 86, the spawn platform at 89 (a raised cross round 0,0), streets of packed mud and mud brick
- the **jump-in pit** at x -26..-18, z -38..-30: a dark oak framed hole, barrier floor at y 77; its board
  reads "Jump down to get randomly teleported to wilderness in survival world / You can also type /wild"
- a **public mine** ("Mine has been reset, new level - Normal. Teleport - /warp mine")
- the mineshaft head (ladders, stone) south-east of the spawn, about (15, 17)
- giant trees with canopies at 95-110 (green wool and lime terracotta), red and dark oak roofs, lakes south
- crates along the east street at x 17.5..33.5: Limited Breeze and Mega (keys from /buy), Vote (/vote)
