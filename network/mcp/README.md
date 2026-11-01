# Minecraft MCP: let Claude see the live lobby

[minecraft-mcp](https://github.com/InventivetalentDev/minecraft-mcp) (MIT), built from reviewed commit `acce09d`.
Two parts, each with an MCP server that Claude Code runs in Docker:

| Part | Runs in | Gives Claude |
|---|---|---|
| Paper plugin (`MinecraftMcp.jar`) | the **lobby** container | console commands, server logs, online players and their positions, plugins, server API calls |
| Fabric client mod | the headless **camera** client in Docker (`network/camera`) | screenshots of what the camera sees, camera control, player state, chat |

## Security

Neither part has authentication, so both only listen on localhost:

- The plugin listens on `127.0.0.1:25580` inside the lobby container (`server-config/config.yml`; 25575 is RCON).
  The MCP server joins the lobby's network namespace, so nothing else can reach it and no port is published.
  Reflection is limited to the Bukkit, Paper, Adventure and Minecraft packages and `java.util`.
- The client mod listens on `127.0.0.1:25576` inside the camera container. The MCP server joins the
  camera's network namespace the same way.

## Build and install

```bash
docker build -t local/minecraft-mcp network/mcp
# Copy the jars out (git-ignored)
docker run --rm -v "$PWD/network/mcp/dist:/out" --entrypoint sh local/minecraft-mcp -c 'cp -r /dist/server /dist/client /out/'

# Server plugin, lobby only
cd network
docker compose exec -T lobby mkdir -p /data/plugins/MinecraftMcp
docker compose cp mcp/dist/server/MinecraftMcp.jar lobby:/data/plugins/MinecraftMcp.jar
docker compose cp mcp/server-config/config.yml lobby:/data/plugins/MinecraftMcp/config.yml
docker compose exec -T lobby chown -R 1000:1000 /data/plugins/MinecraftMcp /data/plugins/MinecraftMcp.jar
make restart S=lobby

# Claude Code (run from the repo root)
claude mcp add minecraft-paper --scope local -- docker run -i --rm --network container:mc-network-lobby-1 -e PAPER_WS_URL=ws://127.0.0.1:25580 local/minecraft-mcp paper
claude mcp add minecraft-fabric --scope local -- docker run -i --rm --network container:mc-network-camera-1 -e FABRIC_WS_URL=ws://127.0.0.1:25576 local/minecraft-mcp fabric
```

### Camera: a headless client in Docker (screenshots)

This machine has no Minecraft to play with, so the client mod runs in `network/camera`: Minecraft 26.1.2
with Fabric and the mod, on a virtual display (Xvfb) with software OpenGL. It downloads the game from Mojang
into the `camera-data` volume on first start (about 1 GB) and joins the network as `CAMERA_NAME`
(default `Tester1204`; a 26.1.2 client joins our 26.3 servers through ViaBackwards). Docker on Apple
silicon runs ARM64 Linux, so the image adds LWJGL's official ARM64 natives, checked against Maven Central.

```bash
docker build -t local/mc-camera network/camera          # after local/minecraft-mcp
cd network && docker compose --profile camera up -d camera
# First time: register the account; afterwards log in after each (re)start
python3 network/mcp/call.py fabric '{"name":"send_chat_message","arguments":{"message":"/login <password>"}}'
docker compose stop camera                              # when done (it uses ~2-3 GB of RAM)
```

`network/mcp/call.py` calls the MCP tools from a shell, so screenshots work without restarting Claude Code:

```bash
docker compose -f network/compose.yaml exec -T lobby rcon-cli "gamemode spectator Tester1204"
docker compose -f network/compose.yaml exec -T lobby rcon-cli "tp Tester1204 0.5 72 -50 180 0"
python3 network/mcp/call.py fabric --shot shot.png '{"name":"take_screenshot","arguments":{}}'
```

`network/mcp/drive.py routes.json shots/` walks the camera along routes exported by the island generator
(`island.py routes "courtyard;throne dais;..."`), pressing its movement keys through the mod's reflection
tools, so the walk uses the real game's physics.

The camera is disconnected whenever the lobby restarts; `docker compose restart camera` and log in again.

## Known limits

- `run_console_command` runs commands but returns "(no output)" on Paper 26.x; read results from
  `get_server_logs` or use the other tools.
- MCP tools load when Claude Code starts: restart it after adding the servers.
