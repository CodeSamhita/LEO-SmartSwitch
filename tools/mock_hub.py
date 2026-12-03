"""Mock LEO hub for previewing the web app without hardware.

Serves INDEX_HTML straight from LEO_Hub.ino, plus a fake /api/state and /api/cmd
(relay and all-on/off commands change the fake state). /mocklog lists commands received.

Usage: python -I tools/mock_hub.py LEO_Hub/LEO_Hub.ino 8765
"""
import sys, re, json, ast, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

ino = open(sys.argv[1], encoding="utf-8").read()
start = ino.index("static const char INDEX_HTML[] PROGMEM =")
body = ino[start:ino.index(";\n", ino.index('"', start))]
parts = re.findall(r'"((?:[^"\\]|\\.)*)"', body)
HTML = "".join(ast.literal_eval('"' + p + '"') for p in parts).encode("utf-8")
# never jump to the real hub at leohub.local while testing (the page does that when the real hub is reachable)
HTML = HTML.replace(b"http://leohub.local/api/ping", b"http://127.0.0.1:9/api/ping")
FW = re.search(r'#define HUB_FW\s+"([^"]+)"', ino).group(1)

SW = "aa:bb:cc:00:00:01"
names = ["LED Bulb", "LEB Tube", "Toilet led &fan", "Spare"]
state = {
  "hub": {"name": "LEO Home Hub", "fw": FW, "room": "bright", "wifi": True, "ip": "192.168.1.115", "ap": "",
          "passwordSet": False, "pairing": 0, "lock": {"active": False, "manual": False, "sched": False, "from": "23:00", "to": "06:00"},
          "global": {"priceDay": 616, "priceNight": 616, "quietFrom": 22, "quietTo": 7, "dayFrom": 7, "dayTo": 18},
          "emer": {"mode": 0, "color": "#ff0000", "hub": True, "macs": []},
          "tz": "IST-5:30", "power": 0, "powerHigh": False, "alertWatts": 0, "alertOffline": True},
  "devices": [
    {"mac": SW, "type": "switch", "name": "Smart Switch", "fw": "2.12.0-sw", "online": True, "rssi": -87, "uptime": 9120, "secure": True, "seenAgo": 100,
     "relays": [{"name": n, "watts": w, "on": False, "used": i < 3, "onSecs": 0} for i, (n, w) in enumerate(zip(names, [9, 20, 30, 0]))]},
    {"mac": "aa:bb:cc:00:00:02", "type": "tank", "name": "Water tank", "fw": "1.13.1-tank", "online": True, "rssi": -75, "uptime": 12540, "secure": True, "seenAgo": 100,
     "tank": {"level": 61, "dist": 48.5, "leds": 8, "sensorOk": True, "stateTxt": "Normal", "ldr": 390}}]}
log = []
auto = {"sched": [], "rooms": [], "away": {}, "eco": {}, "alerts": {}}
now = int(time.time())
# fake usage: hourly seconds ON per relay for 7 days, daily for 62 days
relayhist = {"step": 3600, "end": now // 3600 * 3600, "r": [[(1800 if (h % 24) in (19, 20, 21) else 0) * (r < 3) for h in range(168)] for r in range(4)]}
relayday = {"step": 86400, "end": now // 86400 * 86400, "r": [[(0 if d < 50 else 5400 + 600 * r) * (r < 3) for d in range(62)] for r in range(4)]}

def power():
    sw = state["devices"][0]
    w = sum(r["watts"] for r in sw["relays"] if r["on"])
    h = state["hub"]; h["power"] = w; h["powerHigh"] = bool(h["alertWatts"]) and w > h["alertWatts"]

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, data, ct="application/json"):
        self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/": return self.send(200, HTML, "text/html; charset=utf-8")
        if p == "/api/state": return self.send(200, json.dumps(state).encode())
        if p == "/mocklog": return self.send(200, json.dumps(log).encode())
        if p == "/api/auto": return self.send(200, json.dumps(auto).encode())
        if p == "/api/relayhist": return self.send(200, json.dumps(relayhist).encode())
        if p == "/api/relayday": return self.send(200, json.dumps(relayday).encode())
        if p == "/api/history": return self.send(200, json.dumps({"step": 300, "end": now // 300 * 300, "v": [600 + (i % 50) for i in range(288)]}).encode())
        if p == "/api/hub": return self.send(200, json.dumps({"name": "LEO Home Hub", "ssid": "HomeWiFi", "apPass": "x" * 10, "fw": FW}).encode())
        if p == "/api/activity": return self.send(200, b'{"total":0,"items":[]}')
        if p == "/api/wifiscan":
            if "start" in self.path: return self.send(200, b'{"running":true}')
            return self.send(200, json.dumps({"nets": [{"ssid": "HomeWiFi", "rssi": -48, "open": False, "ch": 6}, {"ssid": "Neighbour", "rssi": -77, "open": False, "ch": 1}, {"ssid": "Cafe", "rssi": -85, "open": True, "ch": 11}]}).encode())
        if p == "/api/export": return self.send(200, json.dumps({"leo": "hub-backup", "v": 1, "hub": {"name": "LEO Home Hub", "tz": state["hub"]["tz"]}, "auto": auto}).encode())
        self.send(404, b"{}")
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0); j = json.loads(self.rfile.read(n) or b"{}")
        log.append({"path": self.path, **j})
        if self.path == "/api/cmd":
            d = next((x for x in state["devices"] if x["mac"] == j.get("mac")), None)
            if d and j.get("cmd") == 2:
                for r in d["relays"]: r["on"] = bool(j.get("val")) and r["used"]
            if d and j.get("cmd") == 1: d["relays"][j["idx"]]["on"] = bool(j.get("val"))
        if self.path == "/api/group":
            for ref in j.get("relays", []):
                mac, i = ref.split("/"); d = next((x for x in state["devices"] if x["mac"] == mac), None)
                if d: d["relays"][int(i)]["on"] = bool(j.get("val"))
        if self.path == "/api/auto":
            for k in ("sched", "rooms", "away", "eco", "alerts"):
                if k in j: auto[k] = j[k]
            al = auto.get("alerts") or {}; state["hub"]["alertWatts"] = al.get("watts", 0); state["hub"]["alertOffline"] = al.get("offline", True)
        if self.path == "/api/global" and "tz" in j: state["hub"]["tz"] = j["tz"]
        power()
        self.send(200, b'{"ok":true}')

ThreadingHTTPServer(("127.0.0.1", int(sys.argv[2])), H).serve_forever()
