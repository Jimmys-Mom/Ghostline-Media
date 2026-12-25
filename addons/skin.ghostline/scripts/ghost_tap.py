# GHOSTLINE YouTube-style taps on the video.
#   single click                  = hide the controls (same as before)
#   double click in the LEFT third  = -10 s, RIGHT third = +10 s; every further double click while the netrunner
#   is up adds another 10 s. The MIDDLE third never scrubs (single click there still hides the controls).
#   The netrunner holds in the corner with the running total, then darts off.
# RunScript(special://skin/scripts/ghost_tap.py,L|R|M|D)   (D = mouse double-click event from the keymap)
import sys, time
import xbmc, xbmcgui
H = xbmcgui.Window(10000)
P = 'ghost.tap.'
STAY = 1.1          # seconds the netrunner waits after your last double click
PAIR = 0.5          # max gap between the two clicks of a double click


def _step():
    # skip / rewind jump chosen on the GHOSTLINE SETTINGS screen (10 s default)
    try:
        import json, xbmcvfs
        f = xbmcvfs.File('special://profile/addon_data/plugin.video.ghostline/prefs.json'); s = f.read(); f.close()
        return int(json.loads(s or '{}').get('seekstep', 10))
    except Exception:
        return 10
STEP = _step()
arg = (sys.argv[1] if len(sys.argv) > 1 else 'R').upper()
now = time.time()
prev = H.getProperty(P + 't')
pa, pt = (prev.split('@') + ['0'])[:2] if '@' in prev else ('', '0')
if arg == pa and now - float(pt) < 0.06:   # the very same event reported twice: ignore the echo only
    sys.exit()
H.setProperty(P + 't', '%s@%.4f' % (arg, now))
active = H.getProperty(P + 'side')
odd = H.getProperty(P + 'odd')            # "side:time" of a click still waiting for its partner
odd_side, odd_t = (odd.split(':') + ['0'])[:2] if odd else ('', '0')
if odd and now - float(odd_t) > PAIR + 0.3:
    odd, odd_side = '', ''
if arg == 'D':
    # Kodi's double-click event: belongs to the first click's zone; if that click was missed, use the zone under the mouse
    if odd_side:
        side = odd_side
    elif xbmc.getCondVisibility('Control.HasFocus(9901)'):
        side = 'L'
    elif xbmc.getCondVisibility('Control.HasFocus(9902)'):
        side = 'R'
    else:
        side = 'M'
else:
    side = arg
if side == 'M' and arg in ('D', 'M') and odd_side == 'M':
    H.clearProperty(P + 'odd')               # double click in the middle third: does nothing
    sys.exit()
if side == 'M' and arg == 'D':
    sys.exit()

paired = side in ('L', 'R') and ((arg == 'D') or (odd_side == side and now - float(odd_t) < PAIR))
if not paired:
    # first click of a possible double: wait for its partner
    mark = '%s:%.4f' % (side, now)
    H.setProperty(P + 'odd', mark)
    xbmc.sleep(int(PAIR * 1000))
    if H.getProperty(P + 'odd') == mark:   # nobody paired it: a plain single click
        H.clearProperty(P + 'odd')
        if not H.getProperty(P + 'side'):  # (ignored while the netrunner is showing a jump)
            xbmc.executebuiltin('Dialog.Close(VideoOSD)')
    sys.exit()

# a double click
H.clearProperty(P + 'odd')
stamp = '%.4f' % now
H.setProperty(P + 'stamp', stamp)
total = int(H.getProperty(P + 'total') or 0) if active == side else 0
total += STEP
H.setProperty(P + 'total', str(total))
p = xbmc.Player()
if p.isPlayingVideo():
    try:
        if total == STEP or not H.getProperty(P + 'base'):
            H.setProperty(P + 'base', '%.3f' % p.getTime())
        base = float(H.getProperty(P + 'base'))
        t = base + (total if side == 'R' else -total)
        p.seekTime(max(0.0, min(t, p.getTotalTime() - 2)))
    except Exception:
        pass
H.setProperty('ghost.tap.hold', stamp)        # keeps the centre TIME SHIFT panel away
H.setProperty(P + 'label', ('+%ds' if side == 'R' else '-%ds') % total)
H.clearProperty(P + 'exit')
H.setProperty(P + 'side', side)
xbmc.sleep(int(STAY * 1000))
if H.getProperty(P + 'stamp') != stamp:
    sys.exit()                                 # another double click came in: that one takes over
H.setProperty(P + 'exit', side)                # dart off the same edge
xbmc.sleep(260)
if H.getProperty(P + 'stamp') == stamp:
    for k in ('side', 'exit', 'label', 'base', 'total'):
        H.clearProperty(P + k)
xbmc.sleep(1000)                               # outlast Kodi's own "just seeked" window
if H.getProperty('ghost.tap.hold') == stamp:
    H.clearProperty('ghost.tap.hold')
