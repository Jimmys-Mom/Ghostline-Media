# GHOSTLINE: remote UP/DOWN past rows with nothing in them (Kodi can't put focus in an empty row).
# args: down|up, where you are now ("rowid:controlid"), then the rows to try in order, each "rowid" or "rowid:pillid" (a genre row's MOVIES|TV switch).
# The first row that has titles gets focus; an empty genre row stops on its switch so you can flip it to TV / MOVIES.
import sys, xbmc, xbmcgui
H = xbmcgui.Window(10000)
mon = xbmc.Monitor()
if not H.getProperty('ghost.step.busy'):
    H.setProperty('ghost.step.busy', '1')
    try:
        orow, _s, octl = sys.argv[2].partition(':')
        for item in sys.argv[3:]:
            rid, _s, pill = item.partition(':')
            H.setProperty('ghost.row', rid)                # shows that row (rows only exist near the current one)
            has = False
            for _ in range(25):                            # up to ~0.5 s for its titles to load
                if xbmc.getCondVisibility('Integer.IsGreater(Container(%s).NumItems,0)' % rid):
                    has = True
                    break
                if xbmc.getCondVisibility('!Container(%s).IsUpdating' % rid) and _ > 6:
                    break
                if mon.waitForAbort(0.02):
                    break
            if has:
                xbmc.executebuiltin('SetFocus(%s)' % rid)
                break
            if pill:
                for _ in range(15):
                    if xbmc.getCondVisibility('Control.IsVisible(%s)' % pill):
                        break
                    mon.waitForAbort(0.02)
                xbmc.executebuiltin('SetFocus(%s)' % pill)
                break
        else:
            if sys.argv[1] == 'up':
                xbmc.executebuiltin('SetFocus(9000)')     # nothing above with titles: top menu
            else:                                         # nothing below with titles: stay where you were
                H.setProperty('ghost.row', orow)
                mon.waitForAbort(0.05)
                xbmc.executebuiltin('SetFocus(%s)' % (octl or orow))
    finally:
        H.clearProperty('ghost.step.busy')
