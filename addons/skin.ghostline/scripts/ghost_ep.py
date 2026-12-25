# GHOSTLINE: |<  >| on the player controls jump to the previous / next episode of the show.
# Movies (or anything not in the TV library) keep Kodi's normal previous / next behaviour.
# RunScript(special://skin/scripts/ghost_ep.py,next|prev)
import json, sys
import xbmc

def rpc(m, p):
    return json.loads(xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': m, 'params': p}))).get('result') or {}

way = (sys.argv[1] if len(sys.argv) > 1 else 'next').lower()
fallback = 'PlayerControl(Next)' if way == 'next' else 'PlayerControl(Previous)'
try:
    dbid = int(xbmc.getInfoLabel('VideoPlayer.DBID') or 0)
except ValueError:
    dbid = 0
target = None
if dbid and xbmc.getCondVisibility('VideoPlayer.Content(episodes)'):
    cur = rpc('VideoLibrary.GetEpisodeDetails', {'episodeid': dbid, 'properties': ['tvshowid', 'season', 'episode']}).get('episodedetails')
    if cur:
        eps = rpc('VideoLibrary.GetEpisodes', {'tvshowid': cur['tvshowid'], 'properties': ['season', 'episode']}).get('episodes') or []
        key = (cur['season'], cur['episode'])
        eps = [e for e in eps if e['season'] > 0]
        if way == 'next':
            later = [e for e in eps if (e['season'], e['episode']) > key]
            target = min(later, key=lambda e: (e['season'], e['episode'])) if later else None
        else:
            earlier = [e for e in eps if (e['season'], e['episode']) < key]
            target = max(earlier, key=lambda e: (e['season'], e['episode'])) if earlier else None
if target:
    xbmc.log('GHOSTLINE: %s episode -> %s' % (way, target['episodeid']), xbmc.LOGINFO)
    xbmc.executebuiltin('Dialog.Close(videoosd)')
    rpc('Player.Open', {'item': {'episodeid': target['episodeid']}, 'options': {'resume': False}})
elif dbid and xbmc.getCondVisibility('VideoPlayer.Content(episodes)'):
    xbmc.executebuiltin('Notification(GHOSTLINE, %s, 2500)' % ('Last episode - nothing after this one' if way == 'next' else 'This is the first episode'))
else:
    xbmc.executebuiltin(fallback)
