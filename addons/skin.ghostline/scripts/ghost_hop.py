# GHOSTLINE: hover-to-switch rows (zones above/below the current row and the left rail nodes).
# One row per hover: the target node lights up first (warning), the switch only happens if you're still
# hovering after a short pause, then a short cooldown. A 4th arg 'now' (rail click) skips the pause.
# Rows that aren't next to the current one don't exist on screen, so the row is set first, then focused.
# args: <target list id> <hovered button id> [now]   |   home  (close pop-ups + go to the home screen)
import sys, xbmc, xbmcgui
H = xbmcgui.Window(10000)
if len(sys.argv) > 1 and sys.argv[1] == 'home':       # HOLD BACK: close every pop-up first (Kodi refuses to change
    xbmc.executebuiltin('Dialog.Close(all,true)', True)  # screens while one is open - that was the error chime), then go home
    xbmc.executebuiltin('ActivateWindow(Home)')
    sys.exit()
DWELL, COOL = 0.32, 0.38
target, src = sys.argv[1], sys.argv[2]
now = len(sys.argv) > 3 and sys.argv[3] == 'now'
mon = xbmc.Monitor()
def held(s):
    return xbmc.getCondVisibility('Control.HasFocus(%s)' % s)
def go(t, s):
    H.setProperty('ghost.row', t)                          # makes the target row (and its neighbours) appear
    for _ in range(20):                                    # wait until Kodi has shown it, then focus it
        if xbmc.getCondVisibility('Control.IsVisible(%s)' % t): break
        if mon.waitForAbort(0.02): return
    xbmc.executebuiltin('SetFocus(%s)' % t, True)
    if 9300 <= int(s) < 9400:                              # rail: keep the mouse 'on' the rail so the names stay up
        xbmc.executebuiltin('SetFocus(%s)' % s)
if now:
    H.clearProperty('ghost.hop.pend'); go(target, src)
elif H.getProperty('ghost.hop.busy'):
    H.setProperty('ghost.hop.pend', '%s|%s' % (target, src))
else:
    H.setProperty('ghost.hop.busy', '1')
    try:
        while True:
            t, ok = 0.0, True
            while t < DWELL:                                     # warning phase: node is lit, nothing moves yet
                if mon.waitForAbort(0.03): ok = False; break
                t += 0.03
                if not held(src): ok = False; break
            if ok:
                go(target, src)
                if mon.waitForAbort(COOL): break
            p = H.getProperty('ghost.hop.pend'); H.clearProperty('ghost.hop.pend')
            if p and held(p.split('|')[1]):
                target, src = p.split('|'); continue
            break
    finally:
        H.clearProperty('ghost.hop.busy')
