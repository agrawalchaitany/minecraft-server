# Lobby builds

The detailed lobby pieces (castle, houses, tavern, plaza and fountain, portal arch, market stalls) are structure
files in `structures/`. The lobby's Network plugin places them on the island when the lobby is first built
(positions are in `plugins/network/src/Hub.java`, `BUILDS`).

They are designed with [minecraft-structure-mcp](https://github.com/WebitroHQ/minecraft-structure-mcp), run in
Docker so nothing is installed on your machine. The image also holds the official Minecraft client jar, which the
renderer needs for textures. It's downloaded from Mojang during the build, so keep the image local and don't push it.

```bash
docker build -t local/lobby-designer network/lobby

# Rebuild the pieces from the scripts in src/, and render them to renders/ (git-ignored)
docker run --rm -v "$PWD/network/lobby:/lobby" --entrypoint python local/lobby-designer /lobby/src/castle.py se
docker run --rm -v "$PWD/network/lobby:/lobby" --entrypoint python local/lobby-designer /lobby/src/pieces.py preview
docker run --rm -v "$PWD/network/lobby:/lobby" --entrypoint python local/lobby-designer /lobby/src/overview.py

# Let Claude Code design with it directly (MCP tools: build, render, save)
claude mcp add minecraft-structure --scope local -- docker run -i --rm -v "$PWD/network/lobby/structures:/work" local/lobby-designer
```

To put changed pieces in the game, rebuild the lobby: stop it, delete `plugins/Network/hub-built-v3` from its
data, and start it again (`make restart S=lobby` after deleting the file with `docker compose run`).
