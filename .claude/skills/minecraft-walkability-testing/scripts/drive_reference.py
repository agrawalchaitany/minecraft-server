# REFERENCE IMPLEMENTATION, from the project this skill was extracted from. The walking logic (route
# following, door opening, sneaking on steps, stall detection, per-stop screenshots) is general; the Client
# class talks to a Fabric client through a "minecraft-mcp" bridge in Docker, which you will need to replace
# with however you control your client (any API that can read the player position, look at a point, hold
# movement keys and right-click a block will do).
"""Walk the camera client (a real Minecraft client in network/camera) along routes from the island generator,
with its own movement keys: no teleporting. Real game physics, so it proves the routes can be walked.

    docker run ... island.py routes "courtyard;great hall dais;..."     # writes network/lobby/routes.json
    python3 network/mcp/drive.py network/lobby/routes.json shots/        # walks them, a screenshot per stop

The player must already be standing at the routes' start (spawn), in adventure or survival mode.
"""
import base64
import json
import math
import subprocess
import sys
import threading
import time
import os
import uuid

TRACE = bool(os.environ.get("TRACE"))


class Client:
    def __init__(self):
        self.name = f"mcp-drive-{uuid.uuid4().hex[:8]}"
        self.p = subprocess.Popen(["docker", "run", "-i", "--rm", "--name", self.name, "--network",
                                   "container:mc-network-camera-1", "-e", "FABRIC_WS_URL=ws://127.0.0.1:25576",
                                   "local/minecraft-mcp", "fabric"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True)
        self.res, self.n = {}, 0
        threading.Thread(target=self._read, daemon=True).start()
        self._send({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
            "protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "drive", "version": "1"}}})
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        time.sleep(4)

    def _read(self):
        for line in self.p.stdout:
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if "id" in m:
                self.res[m["id"]] = m

    def _send(self, o):
        self.p.stdin.write(json.dumps(o) + "\n")
        self.p.stdin.flush()

    def call(self, name, **args):
        self.n += 1
        i = self.n
        self._send({"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": name, "arguments": args}})
        for _ in range(300):
            if i in self.res:
                break
            time.sleep(0.01)
        r = self.res.pop(i, {})
        return (r.get("result") or {}).get("content", [])

    def text(self, name, **args):
        c = self.call(name, **args)
        return c[0].get("text", "") if c else ""

    def close(self):
        subprocess.run(["docker", "stop", self.name], capture_output=True)


def main():
    routes = json.load(open(sys.argv[1]))
    shots = sys.argv[2] if len(sys.argv) > 2 else None
    c = Client()
    c.call("client_reflect_invoke", class_name="net.minecraft.client.Minecraft", method_name="getInstance", assign_to="mc")
    c.call("client_reflect_get_field", class_name="net.minecraft.client.Minecraft", field_name="options", target="$mc", assign_to="opts")
    for key, var in (("keyUp", "kup"), ("keyShift", "ksh"), ("keyJump", "kjp")):
        c.call("client_reflect_get_field", class_name="net.minecraft.client.Options", field_name=key, target="$opts", assign_to=var)

    def press(var, down):
        c.call("client_reflect_invoke", class_name="net.minecraft.client.KeyMapping", method_name="setDown", target="$" + var,
               args=[{"type": "boolean", "value": bool(down)}])

    def state():
        s = json.loads(c.text("get_player_state"))
        return s["x"], s["y"], s["z"]

    doors = {}

    clicked = {}

    def door_closed(x, y, z):
        """Is there a closed (wooden) door here? Doors are looked up again every time, since a click may not
        have landed; other blocks are remembered."""
        k = (x, y, z)
        if k in doors and not doors[k]:
            return False
        try:
            b = json.loads(c.text("get_block_at", x=x, y=y, z=z))
        except ValueError:
            b = {}
        name = str(b.get("block", b.get("type", "")))
        props = b.get("properties", b.get("state", {})) or {}
        doors[k] = "door" in name and "trapdoor" not in name and "iron" not in name
        return doors[k] and str(props.get("open", "")).lower() != "true"

    results = []
    try:
        for leg in routes["legs"]:
            nodes = leg["nodes"]
            name = leg["name"]
            idx, t0 = 0, time.time()
            last_progress, last_pos = time.time(), state()
            ok = False
            while time.time() - t0 < 60 + 1.2 * len(nodes):
                x, y, z = state()
                # advance past nodes we have reached
                while idx < len(nodes) - 1:
                    nx, ny, nz = nodes[idx]
                    if math.hypot(x - (nx + 0.5), z - (nz + 0.5)) < 0.55 and abs(y - ny) < 1.3:
                        idx += 1
                    else:
                        break
                # re-find our place if we drifted (closest of the next few nodes)
                best = min(range(idx, min(idx + 6, len(nodes))),
                           key=lambda j: math.hypot(x - nodes[j][0] - 0.5, z - nodes[j][2] - 0.5) + 3 * abs(y - nodes[j][1]))
                if best > idx:
                    idx = best
                tx, ty, tz = nodes[idx]
                if idx == len(nodes) - 1 and math.hypot(x - tx - 0.5, z - tz - 0.5) < 0.7 and abs(y - ty) < 1.3:
                    ok = True
                    break
                # open a closed door just ahead
                for j in range(idx, min(idx + 3, len(nodes))):
                    dx_, dy_, dz_ = nodes[j]
                    if math.hypot(x - dx_ - 0.5, z - dz_ - 0.5) > 3 or abs(y - dy_) > 2:
                        continue                                    # only doors within reach
                    if time.time() - clicked.get((dx_, dy_, dz_), 0) > 1.5 and door_closed(dx_, dy_, dz_):
                        c.call("player_interact", x=dx_, y=dy_, z=dz_)
                        clicked[(dx_, dy_, dz_)] = time.time()
                        time.sleep(0.3)
                # straight and level for a few nodes: walk; otherwise sneak for precision
                ahead = nodes[max(0, idx - 1):idx + 3]
                level = all(abs(n[1] - ahead[0][1]) < 0.01 for n in ahead) and abs(y - ty) < 0.6
                drop = ty < y - 0.6
                press("ksh", not level and not drop)                # sneak on stairs and steps, for precision
                c.call("player_look_at", target_x=tx + 0.5, target_y=ty + 1.62, target_z=tz + 0.5)
                press("kup", True)
                if ty - y > 0.6:
                    c.call("player_jump")
                if TRACE and int((time.time() - t0) * 2) % 6 == 0:
                    print(f"    t={time.time() - t0:5.1f} at {x:6.1f} {y:5.1f} {z:7.1f} step {idx}/{len(nodes)} -> {nodes[idx]}", flush=True)
                moved = math.dist((x, y, z), last_pos)
                if moved > 0.25:
                    last_progress, last_pos = time.time(), (x, y, z)
                elif time.time() - last_progress > 1.5:
                    if int(time.time() - last_progress) % 4 == 2:
                        print(f"    stuck at {x:.1f} {y:.1f} {z:.1f}, heading for step {idx} {nodes[idx]}", flush=True)
                    c.call("player_jump")
                    if time.time() - last_progress > 12:
                        break
                time.sleep(0.05)
            press("kup", False)
            press("ksh", False)
            x, y, z = state()
            took = time.time() - t0
            print(f"{'OK  ' if ok else 'FAIL'} {name:34s} at {x:7.1f} {y:6.1f} {z:7.1f}  ({len(nodes)} steps, {took:.0f}s)", flush=True)
            results.append(ok)
            if shots:
                img = [i for i in c.call("take_screenshot") if i.get("type") == "image"]
                if img:
                    fn = f"{shots}/walk-{len(results):02d}-{name.replace(' ', '_').replace(',', '').replace('(', '').replace(')', '')}.png"
                    open(fn, "wb").write(base64.b64decode(img[0]["data"]))
            if not ok:
                break
    finally:
        press("kup", False)
        press("ksh", False)
        c.close()
    print(f"{sum(results)}/{len(routes['legs'])} stops reached on foot")


if __name__ == "__main__":
    main()
