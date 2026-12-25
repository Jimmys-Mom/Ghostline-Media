# GHOSTLINE Sorter service: while "Sort new files automatically" is on, it sorts right after Kodi starts
# (so anything downloaded while Kodi was closed shows up straight away), then checks every few minutes.
# Does nothing until at least one library folder has been added (Manage library folders).
import json
import os
import sys
import xbmc, xbmcaddon, xbmcvfs

sys.path.insert(0, os.path.join(xbmcvfs.translatePath(xbmcaddon.Addon('service.ghostline.sorter').getAddonInfo('path')),
                                'resources', 'lib'))
import engine  # noqa: E402

STARTUP_DELAY = 3             # seconds after Kodi starts (just enough for the home screen to come up)
STARTUP_SET = engine.DATA + 'library-startup-set.txt'


def update_library_on_startup_once():
    """Turn on Kodi's own 'Update library on startup' the first time a folder is in use, so titles sorted
    while Kodi was closed are scanned in when it opens. Done only once: if the user turns it off later,
    it stays off."""
    if xbmcvfs.exists(STARTUP_SET) or not engine.load_folders():
        return
    try:
        xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'Settings.SetSettingValue',
                                        'params': {'setting': 'videolibrary.updateonstartup', 'value': True}}))
        if not xbmcvfs.exists(engine.DATA):
            xbmcvfs.mkdirs(engine.DATA)
        f = xbmcvfs.File(STARTUP_SET, 'w'); f.write('yes'); f.close()
    except Exception as e:
        xbmc.log('GHOSTLINE Sorter: could not set update-on-startup: %s' % e, xbmc.LOGWARNING)


def interval():
    try:
        return max(2, int(float(engine.setting('interval') or 10))) * 60
    except ValueError:
        return 600


mon = xbmc.Monitor()
first = True
waited = 0.0
if not mon.waitForAbort(STARTUP_DELAY):
    while not mon.abortRequested():
        if engine.setting('enabled') == 'true':
            update_library_on_startup_once()
            due = first or waited >= interval()
            if due and not xbmc.Player().isPlayingVideo():     # never sorts while something is playing
                first = False
                waited = 0.0
                try:
                    engine.run()
                except Exception as e:
                    xbmc.log('GHOSTLINE Sorter: %s' % e, xbmc.LOGERROR)
        if mon.waitForAbort(30):
            break
        waited += 30
