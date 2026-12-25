# GHOSTLINE scrubbing for Left / Right while watching (controls closed) - Netflix / ExoPlayer style:
#   * a lone press (or taps spaced out)  -> exactly 10 s per press
#   * rapid taps or holding the button   -> the jump speeds up the longer you keep going
#        first second ~40 s per second of input, then 80, 160, 300, up to 10 min per second
#   * nothing is seeked while you're scrubbing: the TIME SHIFT panel shows where you'll land,
#     and ONE seek happens ~0.5 s after you let go (no decoder thrash on the TV)
# Each key press only stamps a property; a single worker (started by the first press) does the maths,
# so fast key-repeat on the TV remote can't race itself.
# RunScript(special://skin/scripts/ghost_seek.py,L|R)
import sys, time
import xbmc, xbmcgui

H = xbmcgui.Window(10000)
P = 'ghost.seek.'
STREAK = 0.45        # presses closer than this belong to one scrub
RELEASE = 0.5        # seek this long after the last press
SPEED = ((1.0, 40.0), (2.0, 80.0), (3.0, 160.0), (4.5, 300.0), (99999.0, 600.0))   # (held for < s, video-seconds per second)


def _step():
    # skip / rewind jump chosen on the GHOSTLINE SETTINGS screen (10 s default)
    try:
        import json, xbmcvfs
        f = xbmcvfs.File('special://profile/addon_data/plugin.video.ghostline/prefs.json'); s = f.read(); f.close()
        return int(json.loads(s or '{}').get('seekstep', 10))
    except Exception:
        return 10
STEP = _step()

def fmt(s):
    s = int(round(abs(s)))
    h, m, sec = s // 3600, (s // 60) % 60, s % 60
    return ('%d:%02d:%02d' % (h, m, sec)) if h else ('%02d:%02d' % (m, sec))

def speed(held):
    for lim, v in SPEED:
        if held < lim:
            return v
    return SPEED[-1][1]

d = (sys.argv[1] if len(sys.argv) > 1 else 'R').upper()
now = time.time()
H.setProperty(P + 'ev', '%s:%.4f' % (d, now))              # write-only stamp: no read-modify-write races
if H.getProperty(P + 'worker') and now - float(H.getProperty(P + 'beat') or 0) < 1.5:
    sys.exit()                                                # a worker is already on it

# ---- worker (exactly one: if two presses start at the same instant, the last claim wins, the other bows out) ----
me = '%.6f' % now
H.setProperty(P + 'worker', me); H.setProperty(P + 'beat', '%.3f' % now)
xbmc.sleep(60)
if H.getProperty(P + 'worker') != me:
    sys.exit()
player = xbmc.Player()
mon = xbmc.Monitor()
try:
    base = player.getTime(); total_len = player.getTotalTime()
except Exception:
    H.clearProperty(P + 'worker'); sys.exit()
offset = 0.0
seen = None; last_t = None; streak_t = None
try:
    while not mon.abortRequested():
        t_now = time.time()
        H.setProperty(P + 'beat', '%.3f' % t_now)
        ev = H.getProperty(P + 'ev')
        if ev and ev != seen:
            seen = ev
            side, ts = ev.split(':'); ts = float(ts)
            if last_t is None or ts - last_t > STREAK:
                inc = float(STEP)                                   # a fresh, deliberate press: fine 10 s
                streak_t = ts
            else:
                gap = min(ts - last_t, 0.3)
                inc = max(4.0, speed(ts - streak_t) * gap)  # same speed whether you hold or hammer the button
            offset += inc if side == 'R' else -inc
            offset = max(-base, min(offset, max(0.0, total_len - 2 - base)))
            last_t = ts
            H.setProperty(P + 'off', ('+' if offset >= 0 else '-') + fmt(offset))
            H.setProperty(P + 'neg', '1' if offset < 0 else '')
            H.setProperty(P + 'to', fmt(base + offset))
            H.setProperty(P + 'active', '1')
        if last_t is not None and t_now - last_t > RELEASE:
            try:
                player.seekTime(base + offset)
            except Exception:
                pass
            xbmc.log('GHOSTLINE: scrub %+.0f s -> %s' % (offset, fmt(base + offset)), xbmc.LOGINFO)
            break
        if last_t is None and t_now - now > 2:
            break
        xbmc.sleep(30)
finally:
    if H.getProperty(P + 'worker') == me:
        H.clearProperty(P + 'worker')
xbmc.sleep(900)                                              # keep the TIME SHIFT read-out up a moment after landing
if not H.getProperty(P + 'worker'):
    for k in ('active', 'off', 'neg', 'to'):
        H.clearProperty(P + k)
