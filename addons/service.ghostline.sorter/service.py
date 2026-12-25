# GHOSTLINE Sorter service: while "Sort new files automatically" is on, checks every library folder every few minutes.
# Does nothing until at least one library folder has been added (Manage library folders).
import os
import sys
import xbmc, xbmcaddon, xbmcvfs

sys.path.insert(0, os.path.join(xbmcvfs.translatePath(xbmcaddon.Addon('service.ghostline.sorter').getAddonInfo('path')),
                                'resources', 'lib'))
import engine  # noqa: E402

mon = xbmc.Monitor()
next_run = 0.0
waited = 0.0
while not mon.abortRequested():
    if mon.waitForAbort(30):
        break
    waited += 30
    if engine.setting('enabled') != 'true':
        continue
    try:
        every = max(2, int(float(engine.setting('interval') or 10))) * 60
    except ValueError:
        every = 600
    if waited < every or xbmc.Player().isPlayingVideo():
        continue                                   # never sorts while something is playing
    waited = 0.0
    try:
        engine.run()
    except Exception as e:
        xbmc.log('GHOSTLINE Sorter: %s' % e, xbmc.LOGERROR)
