# minecraft-mcp (https://github.com/InventivetalentDev/minecraft-mcp, MIT), built from a reviewed commit.
# One image: the Paper plugin jar, the Fabric client mod jar (+ Fabric API), and the two Node MCP servers.
#
#   docker build -t local/minecraft-mcp network/mcp
#   docker run -i --rm --network container:mc-network-lobby-1 -e PAPER_WS_URL=ws://127.0.0.1:25580 local/minecraft-mcp paper
#   docker run -i --rm -e FABRIC_WS_URL=ws://host.docker.internal:25576 local/minecraft-mcp fabric
ARG MCP_COMMIT=acce09d8561e5973c465c6dd7e99965b59fd995e

FROM alpine/git:2.47.2 AS src
ARG MCP_COMMIT
RUN git clone --quiet https://github.com/InventivetalentDev/minecraft-mcp /src \
 && git -C /src checkout --quiet "$MCP_COMMIT"

# Paper plugin (Java 21). Our servers run Paper 26.x; the plugin uses only the Bukkit API (api-version 1.21).
FROM gradle:8.8-jdk21 AS paper
COPY --from=src /src/minecraft/paper-plugin /build
WORKDIR /build
RUN gradle --no-daemon -q shadowJar && cp build/libs/minecraft-mcp-paper-*.jar /build/MinecraftMcp.jar

# Fabric client mod for Minecraft 26.1.2 (Java 25).
FROM gradle:9.4.0-jdk25 AS fabric
COPY --from=src /src/minecraft/fabric-mod /build
WORKDIR /build
RUN gradle --no-daemon -q build && cp build/libs/minecraft-mcp-fabric-0.1.0.jar /build/minecraft-mcp-fabric.jar
# Fabric API, which the mod needs, verified against Modrinth's SHA-512.
ARG FABRIC_API=0.155.3+26.1.2
RUN set -e; \
    meta="$(curl -fsSL "https://api.modrinth.com/v2/project/fabric-api/version/$(printf %s "$FABRIC_API" | sed 's/+/%2B/')")"; \
    url="$(printf %s "$meta" | sed -n 's/.*"url":"\([^"]*fabric-api[^"]*\.jar\)".*/\1/p' | head -n1)"; \
    sha="$(printf %s "$meta" | sed -n 's/.*"sha512":"\([0-9a-f]*\)".*/\1/p' | head -n1)"; \
    curl -fsSL -o /build/fabric-api.jar "$url"; \
    echo "$sha  /build/fabric-api.jar" | sha512sum -c -

FROM node:22-slim
COPY --from=src /src /app
WORKDIR /app
RUN npm install --no-audit --no-fund --loglevel=error
COPY --from=paper /build/MinecraftMcp.jar /dist/server/MinecraftMcp.jar
COPY --from=fabric /build/minecraft-mcp-fabric.jar /dist/client/minecraft-mcp-fabric.jar
COPY --from=fabric /build/fabric-api.jar /dist/client/fabric-api.jar
RUN printf '#!/bin/sh\ncase "$1" in\n  paper|fabric) exec node --import tsx/esm /app/packages/mcp-server-$1/src/index.ts ;;\n  *) echo "usage: paper | fabric" >&2; exit 2 ;;\nesac\n' > /usr/local/bin/mcp && chmod +x /usr/local/bin/mcp
USER node
ENTRYPOINT ["mcp"]
