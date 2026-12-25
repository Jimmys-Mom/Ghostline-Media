# GHOSTLINE Helper service: tells the skin to refresh its home-screen rows after you watch something
# or when the library changes (the rows re-read the library when ghost.recent.stamp changes).
# The genre rows are smart playlists, which Kodi only reads when the skin loads: so the first time movies
# (or TV shows) arrive in an empty library, the skin is reloaded once so those rows fill in straight away.
import json
import time
import xbmc, xbmcgui

H = xbmcgui.Window(10000)


def counts():
    out = []
    for method, key in (('VideoLibrary.GetMovies', 'movies'), ('VideoLibrary.GetTVShows', 'tvshows')):
        try:
            r = json.loads(xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method,
                                                           'params': {'limits': {'start': 0, 'end': 1}}})))
            out.append(int(((r.get('result') or {}).get('limits') or {}).get('total') or 0))
        except Exception:
            out.append(-1)
    return out


class Watcher(xbmc.Monitor):
    def __init__(self):
        super().__init__()
        self.seen = counts()

    def onNotification(self, sender, method, data):
        if method in ('Player.OnStop', 'VideoLibrary.OnUpdate', 'VideoLibrary.OnScanFinished',
                      'VideoLibrary.OnCleanFinished', 'VideoLibrary.OnRemove'):
            H.setProperty('ghost.recent.stamp', str(int(time.time())))
        if method == 'VideoLibrary.OnScanFinished':
            now = counts()
            first = any(old == 0 and new > 0 for old, new in zip(self.seen, now))
            self.seen = now
            if first and not xbmc.Player().isPlaying():
                xbmc.executebuiltin('ReloadSkin()')


mon = Watcher()
H.setProperty('ghost.recent.stamp', str(int(time.time())))
while not mon.abortRequested():
    if mon.waitForAbort(3600):
        break
