# Lobby network

The [`network/`](../network) folder runs several servers behind one address, the way large public servers do. Players join, log in, land in a lobby, and choose a game from a menu. Each game is its own container, so you can **switch games on and off** to save memory when nobody is playing them.

```mermaid
flowchart LR
    P([Players]) -->|":25565"| X[proxy<br/>Velocity + VeloAuth]
    X --> L[limbo<br/>login room]
    X --> H[lobby<br/>game menu]
    X --> S[survival]
    X --> B[bedwars]
    X --> W[skywars]
    X --> K[kitpvp]
    X --> R[racing]
    X --> A[anarchy]
```

| Server | Always on | What it is |
|---|---|---|
| `proxy` | yes | [Velocity](https://papermc.io/software/velocity). The only published port. Logs players in and moves them between servers. |
| `limbo` | yes | A tiny Paper server where players wait until they log in. They can't move, chat, or see each other there. |
| `lobby` | yes | A floating hub (void world, 46-block border). Each game has a coloured pad with a live *Online* / *Switched off* label: step on it to play. Every player also gets a compass (**Game Menu**). |
| `survival`, `bedwars`, `skywars`, `kitpvp`, `racing`, `anarchy` | no | Game servers. Each has its own world, `servers/<id>/plugins.txt`, and backups. |

The single-server setup in the repository root is unchanged and separate. The network uses its own images, volumes, and `.env`.

## Start

```bash
cd network
cp .env.example .env       # set EULA=true
make up                    # proxy, limbo and lobby; the first start takes a few minutes
make on GAME=survival      # switch a game on
```

Join `localhost` (or your machine's address) in Minecraft.

## Switching games on and off

| Command | Effect |
|---|---|
| `make games` | Shows each game as `ON`, `starting...`, or `off` |
| `make on GAME=bedwars` | Starts the game and its backups, and waits until it is ready. The menu shows it as Online within 3 seconds. |
| `make off GAME=bedwars` | Sends everyone in that game back to the lobby, saves the world, and stops the container. Its world and settings are kept for next time. |

Players who click a game that is switched off get a message instead of an error. If a game server crashes, its players are moved to the lobby.

## The lobby

The lobby is built on first start, floating in an empty world, laid out the way big public servers arrange theirs: themed areas around a central spawn, game portals close to where you arrive, a landmark to explore, and a parkour course with a leaderboard.

| Area | What's there |
|---|---|
| **Spawn plaza** | A round stone plaza with a fountain in the middle and lamp posts. You arrive facing the castle. |
| **Game portals** | One stone archway per game in a ring around the plaza, each with a glowing coloured portal and a live *Online* / *Switched off* label. Walk through it to play. The compass menu does the same. |
| **Castle** (north) | Curtain walls with battlements, four corner towers with spires and flags, a gatehouse, and a keep with a throne hall and a tall central tower. |
| **Villages** (east and west) | Streets of houses in four styles, market stalls by the plaza, lamp posts. |
| **Parkour** (south) | About 25 jumps rising round a loop: gold plate to start, 3 emerald checkpoints, a gold finish. A timer shows on screen; falling off puts you back on your last checkpoint. Best times are saved and the top 5 are shown by the start. |
| **Countryside** | Trees, flowers and the island's edge, with a world border so nobody wanders off. Fall into the void and you are back at spawn. |

The castle, houses, tavern, plaza and fountain, portal arch and market stalls are detailed builds stored as structure files in [`network/lobby/structures`](../network/lobby), designed and rendered with an MCP tool running in Docker; see [network/lobby/README.md](../network/lobby/README.md) to change them.

Portals are laid out again on every start, so adding or removing a game in `games.yml` moves them automatically. Ops can decorate in creative mode; that is kept across restarts. To rebuild the lobby from scratch, stop it and delete `plugins/Network/hub-built-v3` from its data.

## Kart racing

The racing server runs a built-in game, not a third-party plugin, so it works with no setup:

- On first start it builds an ice track (an oval with red and white kerbs and a chequered start arch) in an empty world.
- Players wait on the grass infield. When anyone is there, the next race starts after 15 seconds; everyone present is put in a boat on the grid.
- Lights count down 3, 2, 1, GO. The action bar shows lap, position and time. A lap only counts after driving all the way round, and anyone who falls off is put back on the track.
- The first finisher wins, results are posted, and the next race starts by itself. Alone, it is a time trial.

Laps per race: `KART_LAPS` in `.env` (default 3). Ops can use `/race start`, `/race stop`, and `/race rebuild`.

## BedWars, SkyWars and KitPvP

These run on the built-in `Arcade` plugin (`ARCADE_GAME` in `compose.yaml` picks the game). Each builds its map in an empty world on start, so there is nothing to set up. Round games wait in a glass room above the map until enough players are there, count down for 20 seconds, and reset the map after every round.

| Game | How it plays |
|---|---|
| **BedWars** | 2–16 players in up to 4 teams (Red, Blue, Green, Yellow), each on its own island with a bed, an iron and gold generator, and a shop villager (hit or right-click it). Diamonds spawn in the middle. While your bed stands you respawn after 5 seconds; break the others' beds, then get the final kills. Wool, end stone, swords, armour (kept on death), bows, golden apples and ender pearls are in the shop. Sudden death at 15 minutes destroys all beds. |
| **SkyWars** | 2–8 players, each in a glass cage above their own island. Cages open after 5 seconds. Island chests have a weapon, armour and blocks; the centre chests have diamond gear. Chests are refilled every round. Last one alive wins. |
| **KitPvP** | Always on, no rounds. Pick a kit on the safe platform (Warrior, Archer, Tank, Scout) and you drop into the arena. A kill heals you fully and gives a golden apple. Kills, deaths and best streaks are saved; `/stats`, `/top`, and a leaderboard above spawn. |

Ops: `/game start` (start now, even without enough players), `/game stop`, `/game rebuild`.

## Logins: cracked and premium players

The proxy runs in offline mode with [VeloAuth](https://modrinth.com/plugin/veloauth):

- **Premium (paid) accounts** are verified with Mojang and log in automatically. Their usernames are reserved, so nobody else can take them.
- **Cracked players** type `/register <password> <password>` once, then `/login <password>` each time they join. Passwords are stored as bcrypt hashes in the proxy's data volume.

For premium accounts only, set `PROXY_ONLINE_MODE=true` in `.env` and `make restart S=proxy`.

Each server only accepts logins forwarded by the proxy, checked with `PROXY_SECRET` (`make up` generates it). The game servers publish no ports, so they can't be reached from outside directly.

## Commands

`S=` is `proxy`, `limbo`, `lobby`, or a game id.

| Command | |
|---|---|
| `make up` / `make down` | Start the always-on servers / stop everything (worlds are saved) |
| `make status` / `make logs S=lobby` | Container health / logs (leave out `S` for all) |
| `make console S=survival` / `make cmd S=survival C="op Steve"` | Server console. `make console S=proxy` attaches to Velocity's console (detach with Ctrl-P Ctrl-Q). |
| `make restart S=lobby` | Restart one server |
| `make backup S=survival` / `make backups` / `make restore S=survival FILE=…` | Backups are kept per server in `backups/<id>/` |
| `make plugins S=bedwars` / `make update-plugins S=bedwars` | Show or apply `servers/bedwars/plugins.txt` (`proxy/plugins.txt` for `S=proxy`) |
| `make update` | Rebuild with the newest Paper and Velocity, then restart what is running |

Make yourself an operator: `make cmd S=lobby C="op YourName"`. Do this on each server you want to manage. Ops can build in the lobby after `/gamemode creative`.

## Memory

Each container gets a fixed amount of memory (`PROXY_RAM`, `LOBBY_RAM`, `SURVIVAL_RAM`, … in `.env`), and the Java heap is sized to fit it. The always-on part needs about **3.3 GB**. Each game adds 2–2.5 GB. On Docker Desktop, give Docker enough memory for everything you switch on at once (**Settings → Resources → Memory**). With the default 8 GB, run one or two games at a time.

## Players on other Minecraft versions

Every server runs the same Minecraft version (`MC_VERSION`). ViaVersion and ViaBackwards on each server let players join from other versions. Clients older than 1.13 may not work through the proxy's modern forwarding.

## Changing the games

The game id must be the same in three places:

1. **`games.yml`**: the menu entry (name, icon, slot, description). The proxy also reads this list.
2. **`compose.yaml`**: copy an existing game's two services (`<id>` and `<id>-backup`), rename them, set the profile to `<id>`, and add an `<id>-data` volume.
3. **`servers/<id>/plugins.txt`**: the plugins for that server.

Then `make restart S=proxy` and `make restart S=lobby`. To only change the menu text or icons, edit `games.yml` and `make restart S=lobby`.

## Game plugins

Every game is ready to play without setup. The plugins below are installed on first start.

| Server | Plugins |
|---|---|
| bedwars, skywars, kitpvp | none needed: the built-in [Arcade](#bedwars-skywars-and-kitpvp) games |
| racing | none needed: the built-in [kart racing](#kart-racing) game |
| survival | [HuskHomes](https://modrinth.com/plugin/huskhomes) (`/home`, `/sethome`, `/spawn`, `/tpa`, `/back`, `/warp`, `/rtp`), [LuckPerms](https://modrinth.com/plugin/luckperms), [GriefPrevention](https://modrinth.com/plugin/griefprevention), WorldEdit. EssentialsX and CoreProtect are listed but commented out until they support the newest Minecraft. |
| anarchy | none (on purpose) |

Every server also has ViaVersion and ViaBackwards. Swap or add plugins in `servers/<id>/plugins.txt`; the [plugin manager](plugins.md) picks versions that work on your Minecraft and Java.

## How it fits together

- **Images.** `local/paper-network` is the same Paper image as the single server, built once and shared by every Paper server. `local/velocity-proxy` holds Velocity, downloaded from PaperMC and checksum-verified.
- **Roles.** The built-in `Network` plugin reads `NETWORK_ROLE`. As `lobby` it builds the hub, runs the menu and pads, and protects the lobby (no damage, hunger, building, or item drops for non-ops). As `limbo` it freezes and hides waiting players. As `game` it adds `/lobby` and `/hub`. The built-in `KartRacing` plugin is installed when `KART_RACING=true`, and `Arcade` when `ARCADE_GAME` is set.
- **Status.** The lobby pings each game server directly every 3 seconds; that is how the menu knows what is on.
- **Forwarding.** With `PROXY_SECRET` set, each Paper server turns on Velocity modern forwarding, runs in offline mode behind the proxy, and skips the single-server username rules and player-data migration. The proxy's login plugin handles both.
