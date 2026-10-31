# Lobby designer: runs minecraft-structure-mcp (https://github.com/WebitroHQ/minecraft-structure-mcp) in Docker so
# Claude can build lobby pieces as structure .nbt files and look at renders of them. Nothing is installed on the host.
#
#   docker build -t local/lobby-designer network/lobby
#   claude mcp add minecraft-structure -- docker run -i --rm -v "$PWD/network/lobby/structures:/work" local/lobby-designer
#
# The Minecraft client jar (for block models and textures) is downloaded from Mojang into this image only.
# Keep the image local: do not push it anywhere, the jar is Mojang's.
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends git curl jq ca-certificates \
 && rm -rf /var/lib/apt/lists/*

# The exact commit that was reviewed.
ARG MCS_COMMIT=cfcbc0a7a12201572705438a6caa28e7c01bc506
RUN git clone --quiet https://github.com/WebitroHQ/minecraft-structure-mcp /opt/mcs \
 && git -C /opt/mcs checkout --quiet "$MCS_COMMIT" \
 && pip install --no-cache-dir /opt/mcs

# Official client jar, verified against the SHA-1 in Mojang's version manifest.
ARG MC_VERSION=26.3
RUN set -e; \
    meta_url="$(curl -fsSL https://piston-meta.mojang.com/mc/game/version_manifest_v2.json \
      | jq -r --arg v "$MC_VERSION" '.versions[] | select(.id == $v) | .url')"; \
    test -n "$meta_url" || { echo "Minecraft $MC_VERSION not found in Mojang's manifest" >&2; exit 1; }; \
    curl -fsSL "$meta_url" > /tmp/version.json; \
    url="$(jq -r .downloads.client.url /tmp/version.json)"; sha="$(jq -r .downloads.client.sha1 /tmp/version.json)"; \
    mkdir -p /opt/mc && curl -fsSL -o /opt/mc/client.jar "$url"; \
    echo "$sha  /opt/mc/client.jar" | sha1sum -c -; rm /tmp/version.json

RUN useradd --create-home --uid 1000 designer
USER designer
ENV MC_CLIENT_JAR=/opt/mc/client.jar \
    MCSTRUCT_WORKSPACE=/work \
    PYTHONUNBUFFERED=1
WORKDIR /work
ENTRYPOINT ["python", "-m", "mcstructure_mcp.server"]
