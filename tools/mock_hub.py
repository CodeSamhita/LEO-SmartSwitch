"""Mock LEO hub for previewing the web app without hardware.

Serves INDEX_HTML straight from LEO_Hub.ino, plus a fake /api/state and /api/cmd
(relay and all-on/off commands change the fake state). /mocklog lists commands received.

Usage: python -I tools/mock_hub.py LEO_Hub/LEO_Hub.ino 8765
"""
import sys, re, json, ast
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

ino = open(sys.argv[1], encoding="utf-8").read()
start = ino.index("static const char INDEX_HTML[] PROGMEM =")
body = ino[start:ino.index(";\n", ino.index('"', start))]
parts = re.findall(r'"((?:[^"\\]|\\.)*)"', body)
HTML = "".join(ast.literal_eval('"' + p + '"') for p in parts).encode("utf-8")
FW = re.search(r'#define HUB_FW\s+"([^"]+)"', ino).group(1)

SW = "aa:bb:cc:00:00:01"
names = ["LED Bulb", "LEB Tube", "Toilet led &fan", "Spare"]
state = {
  "hub": {"name": "LEO Home Hub", "fw": FW, "room": "bright", "wifi": True, "ip": "192.168.1.115", "ap": "",
          "passwordSet": False, "pairing": 0, "lock": {"active": False, "manual": False, "sched": False, "from": "23:00", "to": "06:00"},
          "global": {"priceDay": 616, "priceNight": 616}, "emer": {"mode": 0, "color": "#ff0000", "hub": True, "macs": []}},
  "devices": [
    {"mac": SW, "type": "switch", "name": "Smart Switch", "fw": "2.12.0-sw", "online": True, "rssi": -87, "uptime": 9120, "secure": True, "seenAgo": 100,
     "relays": [{"name": n, "watts": w, "on": False, "used": i < 3, "onSecs": 0} for i, (n, w) in enumerate(zip(names, [9, 20, 30, 0]))]},
    {"mac": "aa:bb:cc:00:00:02", "type": "tank", "name": "Water tank", "fw": "1.13.1-tank", "online": True, "rssi": -75, "uptime": 12540, "secure": True, "seenAgo": 100,
     "tank": {"level": 61, "dist": 48.5, "leds": 8, "sensorOk": True, "stateTxt": "Normal", "ldr": 390}}]}
log = []

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, data, ct="application/json"):
        self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/": return self.send(200, HTML, "text/html; charset=utf-8")
        if p == "/api/state": return self.send(200, json.dumps(state).encode())
        if p == "/mocklog": return self.send(200, json.dumps(log).encode())
        self.send(404, b"{}")
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0); j = json.loads(self.rfile.read(n) or b"{}")
        if self.path == "/api/cmd":
            log.append(j)
            d = next((x for x in state["devices"] if x["mac"] == j.get("mac")), None)
            if d and j.get("cmd") == 2:
                for r in d["relays"]: r["on"] = bool(j.get("val")) and r["used"]
            if d and j.get("cmd") == 1: d["relays"][j["idx"]]["on"] = bool(j.get("val"))
        self.send(200, b'{"ok":true}')

ThreadingHTTPServer(("127.0.0.1", int(sys.argv[2])), H).serve_forever()
