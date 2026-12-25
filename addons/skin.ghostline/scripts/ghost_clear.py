# GHOSTLINE // trash button beside RECENTLY WATCHED.
# Empties that row on THIS device only. Nothing in the library changes: watched marks, play counts
# and resume spots (the red progress bar / RESUME button) all stay exactly as they were.
# Anything you play after clearing shows up in the row again as normal.
import time
import xbmc, xbmcgui, xbmcvfs

DATA = 'special://profile/addon_data/plugin.video.ghostline/'

if xbmcgui.Dialog().yesno('CLEAR RECENTLY WATCHED',
                          'Empty the Recently Watched row on this screen?[CR][CR]'
                          '[COLOR FF00ECFF]Watched marks and resume spots stay put.[/COLOR]',
                          nolabel='CANCEL', yeslabel='CLEAR'):
    if not xbmcvfs.exists(DATA):
        xbmcvfs.mkdirs(DATA)
    f = xbmcvfs.File(DATA + 'recent-cleared.txt', 'w')
    f.write(time.strftime('%Y-%m-%d %H:%M:%S'))      # same local-time format Kodi uses for "last played"
    f.close()
    xbmcgui.Window(10000).setProperty('ghost.recent.stamp', str(time.time()))   # makes the row reload (now empty)
    xbmc.sleep(150)
    xbmc.executebuiltin('SetFocus(5103)')
