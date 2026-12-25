# GHOSTLINE fine volume: 256 nodes (0.390625 % each). Rapid presses accelerate (1 -> 2 -> 4 -> 8 nodes).
# RunScript(special://skin/scripts/ghost_vol.py,1|-1)
import json, sys, time
import xbmc, xbmcgui
STEP = 100.0 / 256
H = xbmcgui.Window(10000)
try:
    d = 1 if int(sys.argv[1]) > 0 else -1
except Exception:
    d = 1
now = time.time()
try:
    last = float(H.getProperty('ghost.vol.t') or 0); streak = int(H.getProperty('ghost.vol.streak') or 0)
except Exception:
    last, streak = 0, 0
streak = streak + 1 if now - last < 0.35 and H.getProperty('ghost.vol.dir') == str(d) else 0
mult = 1 if streak < 4 else 2 if streak < 10 else 4 if streak < 20 else 8
H.setProperty('ghost.vol.t', '%.3f' % now); H.setProperty('ghost.vol.streak', str(streak)); H.setProperty('ghost.vol.dir', str(d))
r = json.loads(xbmc.executeJSONRPC('{"jsonrpc":"2.0","id":1,"method":"Application.GetProperties","params":{"properties":["volume","muted"]}}')).get('result', {})
kodi = float(r.get('volume', 50))
try:
    mine = float(H.getProperty('ghost.vol'))
except Exception:
    mine = -99
cur = mine if abs(mine - kodi) <= 1.0 else kodi      # changed elsewhere (mouse, remote): resync
node = max(0, min(256, int(round(cur / STEP)) + d * mult))
v = node * STEP
if r.get('muted') and d > 0:
    xbmc.executebuiltin('Mute')
xbmc.executebuiltin('SetVolume(%.6f)' % v)
H.setProperty('ghost.vol', '%.6f' % v)
H.setProperty('ghost.vol.node', str(node))
