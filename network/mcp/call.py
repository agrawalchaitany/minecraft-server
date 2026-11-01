"""Call minecraft-mcp tools from a shell (useful before Claude Code has loaded the MCP servers).

    python3 network/mcp/call.py fabric '{"name":"send_chat_message","arguments":{"message":"hi"}}' ...
    python3 network/mcp/call.py fabric --shot out.png '{"name":"take_screenshot","arguments":{}}'

Each call is a tools/call; image results are saved to --shot (numbered if several).
"""
import os
import base64, json, subprocess, sys, threading, time, uuid

target = sys.argv[1]
args = sys.argv[2:]
shot = None
if args and args[0] == "--shot":
    shot, args = args[1], args[2:]
net = {"paper": ("container:mc-network-lobby-1", "PAPER_WS_URL=ws://127.0.0.1:25580"),
       "fabric": ("container:mc-network-camera-1", "FABRIC_WS_URL=ws://127.0.0.1:25576")}[target]
name = f"mcp-call-{uuid.uuid4().hex[:8]}"
p = subprocess.Popen(["docker", "run", "-i", "--rm", "--name", name, "--network", net[0], "-e", net[1],
                      "local/minecraft-mcp", target], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     stderr=subprocess.DEVNULL, text=True)
results = {}
def reader():
    for line in p.stdout:
        try:
            m = json.loads(line)
        except Exception:
            continue
        if "id" in m:
            results[m["id"]] = m
threading.Thread(target=reader, daemon=True).start()
def send(obj):
    p.stdin.write(json.dumps(obj) + "\n"); p.stdin.flush()
send({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "call", "version": "1"}}})
send({"jsonrpc": "2.0", "method": "notifications/initialized"})
time.sleep(4)                                   # let it connect to the game
n = 0
for i, a in enumerate(args, start=1):
    if a.startswith("sleep:"):
        time.sleep(float(a[6:])); continue
    send({"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": json.loads(a)})
    for _ in range(600):
        if i in results: break
        time.sleep(0.1)
    r = results.get(i, {})
    for c in (r.get("result") or {}).get("content", []):
        if c.get("type") == "image" and shot:
            out = shot if n == 0 else shot.replace(".png", f"-{n}.png")
            open(out, "wb").write(base64.b64decode(c["data"])); n += 1
            print(f"[{i}] image -> {out}")
        elif c.get("type") == "text":
            print(f"[{i}]", c["text"] if os.environ.get("FULL") else c["text"][:600])
    if not r:
        print(f"[{i}] no reply")
subprocess.run(["docker", "stop", name], capture_output=True)
