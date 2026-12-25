# GHOSTLINE // RECENTLY WATCHED feed for the home screen.
# One tile per title (a show = the episode you watched most recently, or a movie), newest first,
# whether you finished it or stopped halfway. Half-watched items carry their resume point, so the
# skin draws the progress bar; finished ones have none and simply open their info screen.
#   plugin://plugin.video.ghostline/?mode=recent
# Also feeds the clickable CAST row on the info screen (click a person -> their Google page):
#   plugin://plugin.video.ghostline/?mode=cast&type=movie|tvshow|episode&id=<dbid>
# NEW TO GHOSTLINE: the 10 newest titles in the library, movies and shows mixed, newest first
# (a show counts from when its newest episode was added):
#   plugin://plugin.video.ghostline/?mode=new
# COLLECTIONS browser (movie collections you own 2+ films of, oldest first; films inside by release date):
#   plugin://plugin.video.ghostline/?mode=sets
#   plugin://plugin.video.ghostline/?mode=setmovies&id=<setid>
import sys, json
from urllib.parse import parse_qs
import xbmc, xbmcgui, xbmcplugin, xbmcvfs

HANDLE = int(sys.argv[1]) if len(sys.argv) > 1 else -1
LIMIT = 25
CLEARED = 'special://profile/addon_data/plugin.video.ghostline/recent-cleared.txt'


def cleared_at():
    # set by the trash button beside RECENTLY WATCHED: hide anything last played before this moment
    try:
        f = xbmcvfs.File(CLEARED)
        s = f.read().strip()
        f.close()
        return s
    except Exception:
        return ''


def rpc(method, params):
    r = json.loads(xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params})))
    return r.get('result') or {}


def recent():
    sort = {'method': 'lastplayed', 'order': 'descending'}
    eps = rpc('VideoLibrary.GetEpisodes', {
        'properties': ['title', 'showtitle', 'season', 'episode', 'lastplayed', 'resume', 'runtime', 'art', 'file',
                       'tvshowid', 'plot', 'playcount', 'firstaired', 'rating'],
        'sort': sort, 'limits': {'start': 0, 'end': 200}}).get('episodes') or []
    movies = rpc('VideoLibrary.GetMovies', {
        'properties': ['title', 'year', 'lastplayed', 'resume', 'runtime', 'art', 'file', 'plot', 'playcount',
                       'genre', 'rating', 'mpaa'],
        'sort': sort, 'limits': {'start': 0, 'end': 60}}).get('movies') or []
    cut = cleared_at()
    items, seen_shows = [], set()
    for e in eps:
        if not e.get('lastplayed') or e['tvshowid'] in seen_shows:
            continue                      # one tile per show: its most recently watched episode
        seen_shows.add(e['tvshowid'])
        if cut and e['lastplayed'] <= cut:
            continue                      # cleared from the row (history itself untouched)
        items.append(('episode', e))
    for m in movies:
        if m.get('lastplayed') and not (cut and m['lastplayed'] <= cut):
            items.append(('movie', m))
    items.sort(key=lambda kv: kv[1]['lastplayed'], reverse=True)
    return items[:LIMIT]


def listitem(kind, d):
    label = d['title'] if kind == 'movie' else d.get('showtitle') or d['title']
    li = xbmcgui.ListItem(label, offscreen=True)
    li.setArt(d.get('art') or {})
    resume = d.get('resume') or {}
    pos, total = float(resume.get('position') or 0), float(resume.get('total') or d.get('runtime') or 0)
    try:
        tag = li.getVideoInfoTag()
        tag.setMediaType(kind)
        tag.setDbId(d['episodeid'] if kind == 'episode' else d['movieid'])
        tag.setTitle(d['title'])
        tag.setPlot(d.get('plot') or '')
        tag.setPlaycount(int(d.get('playcount') or 0))
        tag.setLastPlayed(d.get('lastplayed') or '')
        if d.get('runtime'):
            tag.setDuration(int(d['runtime']))
        if d.get('rating'):
            tag.setRating(float(d['rating']))
        if kind == 'episode':
            tag.setTvShowTitle(d.get('showtitle') or '')
            tag.setSeason(int(d.get('season') or 0))
            tag.setEpisode(int(d.get('episode') or 0))
            if d.get('firstaired'):
                tag.setFirstAired(d['firstaired'])
        else:
            if d.get('year'):
                tag.setYear(int(d['year']))
            if d.get('genre'):
                tag.setGenres(d['genre'])
            if d.get('mpaa'):
                tag.setMpaa(d['mpaa'])
        if pos > 0 and total > 0:
            tag.setResumePoint(pos, total)       # half-watched -> progress bar; finished -> no bar
    except AttributeError:                         # older Kodi
        info = {'mediatype': kind, 'title': d['title'], 'plot': d.get('plot') or '', 'playcount': d.get('playcount') or 0,
                'dbid': d['episodeid'] if kind == 'episode' else d['movieid']}
        if kind == 'episode':
            info.update({'tvshowtitle': d.get('showtitle') or '', 'season': d.get('season'), 'episode': d.get('episode')})
        li.setInfo('video', info)
        if pos > 0 and total > 0:
            li.setProperty('ResumeTime', str(pos)); li.setProperty('TotalTime', str(total))
    if kind == 'episode':
        li.setProperty('ghost.tvshowid', str(d['tvshowid']))   # for the SEASONS pill on the info screen
    li.setProperty('IsPlayable', 'true')
    return li


def cast_rows(kind, dbid):
    method, key, prop = {'movie': ('VideoLibrary.GetMovieDetails', 'movieid', 'moviedetails'),
                         'tvshow': ('VideoLibrary.GetTVShowDetails', 'tvshowid', 'tvshowdetails'),
                         'episode': ('VideoLibrary.GetEpisodeDetails', 'episodeid', 'episodedetails')}.get(kind, (None, None, None))
    if not method or not dbid.isdigit():
        return []
    cast = (rpc(method, {key: int(dbid), 'properties': ['cast']}).get(prop) or {}).get('cast') or []
    rows = []
    for c in sorted(cast, key=lambda c: c.get('order', 999))[:30]:
        li = xbmcgui.ListItem(c.get('name') or '', c.get('role') or '', offscreen=True)
        t = c.get('thumbnail') or ''
        if t:
            li.setArt({'thumb': t, 'icon': t})
        li.setProperty('IsPlayable', 'false')
        rows.append(('plugin://plugin.video.ghostline/?mode=none', li, False))
    return rows


MOVIE_PROPS = ['title', 'year', 'premiered', 'lastplayed', 'resume', 'runtime', 'art', 'file', 'plot', 'playcount',
               'genre', 'rating', 'mpaa']


def set_movies(setid):
    d = rpc('VideoLibrary.GetMovieSetDetails', {'setid': setid, 'movies': {'properties': MOVIE_PROPS}}).get('setdetails') or {}
    films = d.get('movies') or []
    films.sort(key=lambda m: (m.get('premiered') or '9999', m.get('year') or 9999))
    return d, films


def sets_rows():
    rows = []
    for st in rpc('VideoLibrary.GetMovieSets', {'properties': ['title', 'art']}).get('sets') or []:
        d, films = set_movies(st['setid'])
        if len(films) < 2:
            continue
        name = (st.get('title') or '').replace(' Collection', '').strip()
        art = dict(st.get('art') or {})
        first = films[0].get('art') or {}
        for k in ('poster', 'fanart', 'thumb'):
            if not art.get(k) and first.get(k):
                art[k] = first[k]                         # no collection artwork: use the first film's
        years = [f.get('year') for f in films if f.get('year')]
        span = ('%d' % years[0]) if len(set(years)) == 1 else ('%d \u2013 %d' % (years[0], years[-1])) if years else ''
        li = xbmcgui.ListItem(name, '%d FILMS  \u00b7  %s' % (len(films), span), offscreen=True)
        li.setArt(art)
        li.setProperty('setid', str(st['setid']))
        li.setProperty('films', str(len(films)))
        li.setProperty('IsPlayable', 'false')
        rows.append((films[0].get('premiered') or '9999', ('plugin://plugin.video.ghostline/?mode=none', li, False)))
    rows.sort(key=lambda r: r[0])
    return [r[1] for r in rows]


def newest(n=10):
    movies = rpc('VideoLibrary.GetMovies', {'properties': MOVIE_PROPS + ['dateadded'],
                 'sort': {'method': 'dateadded', 'order': 'descending'}, 'limits': {'start': 0, 'end': n}}).get('movies') or []
    eps = rpc('VideoLibrary.GetEpisodes', {'properties': ['tvshowid', 'dateadded'],
              'sort': {'method': 'dateadded', 'order': 'descending'}, 'limits': {'start': 0, 'end': 400}}).get('episodes') or []
    shows = {}
    for e in eps:
        if e['tvshowid'] not in shows:
            shows[e['tvshowid']] = e.get('dateadded') or ''
        if len(shows) >= n:
            break
    items = [(m.get('dateadded') or '', 'movie', m) for m in movies]
    for sid, when in shows.items():
        d = rpc('VideoLibrary.GetTVShowDetails', {'tvshowid': sid, 'properties': ['title', 'year', 'art', 'plot', 'genre', 'rating',
                'mpaa', 'episode', 'watchedepisodes', 'season', 'file']}).get('tvshowdetails')
        if d:
            items.append((when, 'tvshow', d))
    items.sort(key=lambda t: t[0], reverse=True)
    rows = []
    for when, kind, d in items[:n]:
        if kind == 'movie':
            li = listitem('movie', d)
            rows.append((d['file'], li, False))
        else:
            li = xbmcgui.ListItem(d['title'], offscreen=True)
            li.setArt(d.get('art') or {})
            try:
                tag = li.getVideoInfoTag()
                tag.setMediaType('tvshow'); tag.setDbId(d['tvshowid']); tag.setTitle(d['title']); tag.setPlot(d.get('plot') or '')
                if d.get('year'):
                    tag.setYear(int(d['year']))
                if d.get('genre'):
                    tag.setGenres(d['genre'])
                if d.get('rating'):
                    tag.setRating(float(d['rating']))
                if d.get('mpaa'):
                    tag.setMpaa(d['mpaa'])
            except AttributeError:
                li.setInfo('video', {'mediatype': 'tvshow', 'title': d['title'], 'plot': d.get('plot') or '', 'dbid': d['tvshowid']})
            li.setProperty('TotalEpisodes', str(d.get('episode') or 0))
            li.setProperty('WatchedEpisodes', str(d.get('watchedepisodes') or 0))
            li.setProperty('TotalSeasons', str(d.get('season') or 0))
            rows.append(('videodb://tvshows/titles/%d/' % d['tvshowid'], li, True))
    return rows


ARGS = {k: v[0] for k, v in parse_qs((sys.argv[2] if len(sys.argv) > 2 else '').lstrip('?')).items()}
MODE = ARGS.get('mode', 'recent')

if HANDLE >= 0:
    if MODE == 'cast':
        rows = cast_rows(ARGS.get('type', ''), ARGS.get('id', ''))
    elif MODE == 'none':
        rows = []
    elif MODE == 'new':
        rows = newest(10)
    elif MODE == 'sets':
        rows = sets_rows()
    elif MODE == 'setmovies':
        sid = ARGS.get('id', '')
        films = set_movies(int(sid))[1] if sid.isdigit() else []
        rows = []
        for i, m in enumerate(films):
            li = listitem('movie', m)
            li.setLabel2('%s%s' % ('FILM %d  \u00b7  ' % (i + 1), m.get('year') or ''))
            rows.append((m['file'], li, False))
    else:
        rows = [(d['file'], listitem(kind, d), False) for kind, d in recent()]
    xbmcplugin.addDirectoryItems(HANDLE, rows, len(rows))
    xbmcplugin.setContent(HANDLE, 'actors' if MODE == 'cast' else 'sets' if MODE == 'sets' else 'movies' if MODE == 'setmovies' else 'videos')
    xbmcplugin.endOfDirectory(HANDLE, succeeded=True, cacheToDisc=False)
