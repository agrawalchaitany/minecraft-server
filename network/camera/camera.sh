#!/usr/bin/env bash
# Starts the virtual display and the game, joined to the server as CAMERA_NAME.
set -euo pipefail
mkdir -p /mc/mods
cp -f /opt/mods/*.jar /mc/mods/
# Quiet, light settings: no sound, short view distance, low frame rate, never pause.
if [ ! -f /mc/options.txt ]; then
  cat > /mc/options.txt <<OPT
renderDistance:8
simulationDistance:5
maxFps:15
graphicsMode:0
soundCategory_master:0.0
pauseOnLostFocus:false
onboardAccessibility:false
skipMultiplayerWarning:true
joinedFirstServer:true
tutorialStep:none
narrator:0
fov:0.5
guiScale:2
OPT
fi
# A restarted container keeps the old display's lock files; clear them, then wait for the display.
rm -f /tmp/.X99-lock /tmp/.X11-unix/X99
Xvfb :99 -screen 0 1280x720x24 -nolisten tcp &
export DISPLAY=:99
for _ in $(seq 1 50); do [ -e /tmp/.X11-unix/X99 ] && break; sleep 0.2; done
exec portablemc --main-dir /mc --work-dir /mc start "fabric:${MC_VERSION:-26.1.2}" \
  --jvm "$(command -v java)" "--jvm-args=-Xmx${CAMERA_HEAP:-2G}" --resolution 1280x720 $(for f in /opt/natives/*.so; do printf -- '--include-bin=%s ' "$f"; done) \
  -u "${CAMERA_NAME:-Tester1204}" -s "${SERVER_HOST:-proxy}" -p "${SERVER_PORT:-25565}"
