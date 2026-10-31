# Minecraft MCP: let Claude see the live lobby

[minecraft-mcp](https://github.com/InventivetalentDev/minecraft-mcp) (MIT), built from reviewed commit `acce09d`.
Two parts, each with an MCP server that Claude Code runs in Docker:

| Part | Runs in | Gives Claude |
|---|---|---|
| Paper plugin (`MinecraftMcp.jar`) | the **lobby** container | console commands, server logs, online players and their positions, plugins, server API calls |
| Fabric client mod | **your** Minecraft client (26.1.2) | screenshots of what your game shows, camera control, player state, chat |

## Security

Neither part has authentication, so both only listen on localhost:

- The plugin listens on `127.0.0.1:25580` inside the lobby container (`server-config/config.yml`; 25575 is RCON).
  The MCP server joins the lobby's network namespace, so nothing else can reach it and no port is published.
  Reflection is limited to the Bukkit, Paper, Adventure and Minecraft packages and `java.util`.
- The client mod listens on `127.0.0.1:25576` on your computer. The MCP server reaches it through
  `host.docker.internal`.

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
claude mcp add minecraft-fabric --scope local -- docker run -i --rm -e FABRIC_WS_URL=ws://host.docker.internal:25576 local/minecraft-mcp fabric
```

### Client mod (screenshots)

1. In your launcher, create a **Minecraft 26.1.2** profile with **Fabric Loader** (Prism/MultiMC: add an
   instance for 26.1.2 and pick Fabric; the official launcher: run the Fabric installer from fabricmc.net).
2. Copy both files from `network/mcp/dist/client/` (`minecraft-mcp-fabric.jar` and `fabric-api.jar`) into
   that profile's `mods` folder.
3. Start it and join the server. A 26.1.2 client can join our 26.3 servers through ViaBackwards.

Claude can take screenshots while that game is open. Close the game to cut the connection.

## Known limits

- `run_console_command` runs commands but returns "(no output)" on Paper 26.x; read results from
  `get_server_logs` or use the other tools.
- MCP tools load when Claude Code starts: restart it after adding the servers.
