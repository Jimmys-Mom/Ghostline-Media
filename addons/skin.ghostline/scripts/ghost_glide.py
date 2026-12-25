# GHOSTLINE: red chevron glide. Click = the row starts rolling slowly and keeps speeding up until you stop it:
# click the arrow again, or move the mouse off it (onto the cards, the title line, etc.).
# Smoothness: Kodi rows move a whole card per step, so every step is fired BEFORE the previous card has finished
# sliding (the row's scrolltime is 360 ms) - exactly why fast mouse-wheel spinning looks fluid. No card ever
# comes to rest mid-glide, so the motion is one continuous roll instead of card-stop-card-stop.
# args: <list id> <+1|-1> <arrow button id>
import sys, time, xbmc, xbmcgui
H = xbmcgui.Window(10000)
rid, d, bid = sys.argv[1], int(sys.argv[2]), sys.argv[3]
mine = '%s:%d' % (bid, d)
if H.getProperty('ghost.glide') == mine:          # second click on the same arrow = stop
    H.clearProperty('ghost.glide')
else:
    H.setProperty('ghost.glide', mine)            # takes over from any other running glide
    mon = xbmc.Monitor()
    gap = 0.23                                    # ~4 cards/s to start (still overlapping the 360 ms slide)...
    nxt = time.monotonic()
    while (H.getProperty('ghost.glide') == mine and xbmc.getCondVisibility('Control.HasFocus(%s)' % bid)
           and not mon.abortRequested()):
        xbmc.executebuiltin('Control.Move(%s,%d)' % (rid, d))
        nxt += gap                                 # fixed timeline: no drift/jitter from how long a step took
        if mon.waitForAbort(max(0.0, nxt - time.monotonic())):
            break
        gap = max(0.1, gap * 0.93)                 # ...ramping smoothly up to 10 cards/s
    if H.getProperty('ghost.glide') == mine:
        H.clearProperty('ghost.glide')
