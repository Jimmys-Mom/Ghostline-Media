# GHOSTLINE: open a web link. PC -> your default browser. TV -> the YouTube app (trailers) / any browser app.
#   RunScript(special://skin/scripts/ghost_web.py,trailer,<youtube url or empty>,<title>,<show title>,<year>)
#   RunScript(special://skin/scripts/ghost_web.py,google,<name>)
# Trailers: Kodi's own (scraped) trailer link wins. Without one, YouTube's results are scored and the best
# MAIN trailer is opened directly: official trailer, right title/year, verified + known studio/trailer channels,
# normal trailer length, HD/4K, most views. Teasers, 2nd trailers, clips, TV spots, reactions, fan-made = penalised.
import sys, os, re, json, math
from urllib.parse import quote_plus
from urllib.request import Request, urlopen
import xbmc

KNOWN = ('warner bros', 'sony pictures', 'universal pictures', 'paramount', '20th century', 'disney', 'pixar', 'marvel',
         'netflix', 'a24', 'lionsgate', 'prime video', 'amazon mgm', 'mgm', 'hbo', 'max', 'apple tv', 'focus features',
         'searchlight', 'neon', 'crunchyroll', 'toho', 'aniplex', 'viz media', 'funimation', 'dreamworks', 'legendary',
         'rotten tomatoes trailers', 'movieclips trailers', 'fandango', 'kinocheck', 'ign', 'imdb', 'hulu', 'peacock',
         'fx networks', 'amc', 'bbc', 'starz', 'showtime', 'adult swim', 'cartoon network', 'nickelodeon', 'blumhouse')
BAD = ('clip', 'scene', 'review', 'reaction', 'reacts', 'explained', 'breakdown', 'fan made', 'fanmade', 'fan-made',
       'concept', 'parody', 'honest trailer', 'recap', 'behind the scenes', 'featurette', 'interview', 'tv spot',
       'spot', 'music video', 'soundtrack', 'ending', 'easter egg', 'analysis', 'ai ', 'lego', 'trailer reaction',
       'first look', 'bloopers', 'deleted', 'reupload', 'mashup', 'edit', 'opening', 'credits')


def clean(a):
    return (a or '').strip().strip('"').strip()


def words(s):
    return [w for w in re.sub(r'[^a-z0-9 ]+', ' ', (s or '').lower()).split() if w not in ('the', 'a', 'an', 'of', 'and')]


def to_int(s):
    d = re.sub(r'[^0-9]', '', s or '')
    return int(d) if d else 0


def secs(s):
    p = [to_int(x) for x in (s or '').split(':')] if s else []
    return sum(v * 60 ** i for i, v in enumerate(reversed(p))) if p else 0


def videos(node, out):
    if isinstance(node, dict):
        if 'videoRenderer' in node and isinstance(node['videoRenderer'], dict):
            out.append(node['videoRenderer'])
        for v in node.values():
            videos(v, out)
    elif isinstance(node, list):
        for v in node:
            videos(v, out)
    return out


def text(o):
    if not isinstance(o, dict):
        return ''
    return o.get('simpleText') or ''.join(r.get('text', '') for r in o.get('runs', []))


def best_trailer(name, year):
    q = '%s %s official trailer' % (name, year or '')
    req = Request('https://www.youtube.com/results?search_query=' + quote_plus(q.strip()),
                  headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36',
                           'Accept-Language': 'en-US,en;q=0.9', 'Cookie': 'CONSENT=YES+1'})
    html = urlopen(req, timeout=8).read().decode('utf-8', 'ignore')
    m = re.search(r'var ytInitialData\s*=\s*(\{.*?\});\s*</script>', html, re.S) or re.search(r'ytInitialData"\]\s*=\s*(\{.*?\});', html, re.S)
    if not m:
        return None
    want = words(name)
    best, best_score = None, -1e9
    for v in videos(json.loads(m.group(1)), [])[:25]:
        vid = v.get('videoId')
        title = text(v.get('title')).lower()
        chan = text(v.get('ownerText') or v.get('longBylineText')).lower()
        if not vid or not title:
            continue
        tw = set(words(title))
        sc = 0.0
        if want and not all(w in tw for w in want):
            sc -= 60                                   # wrong movie
        if 'official trailer' in title or 'official main trailer' in title:
            sc += 30
        elif 'trailer' in title:
            sc += 12
        if 'teaser' in title:
            sc -= 18
        if re.search(r'(trailer\s*(#|no\.?\s*)?[2-9]\b|\b(2nd|3rd|second|third)\s+trailer|final trailer)', title):
            sc -= 8
        if any(b in title for b in BAD):
            sc -= 45
        if year:
            if year in title:
                sc += 6
            elif re.search(r'\b(19|20)\d\d\b', title):
                sc -= 10                               # another year = probably another movie / remake
        badges = json.dumps(v.get('ownerBadges') or [])
        if 'VERIFIED' in badges:
            sc += 15
        if any(k in chan for k in KNOWN):
            sc += 22
        vb = json.dumps(v.get('badges') or []).lower()
        if '4k' in vb or '"hd"' in vb:
            sc += 4
        views = to_int(text(v.get('viewCountText')))
        sc += 6 * math.log10(views + 10)
        length = secs(text(v.get('lengthText')))
        if 60 <= length <= 240:
            sc += 10
        elif length > 420 or (0 < length < 40):
            sc -= 30
        if sc > best_score:
            best, best_score = vid, sc
    xbmc.log('[GHOSTLINE] trailer pick for %r: %s (score %.1f)' % (q, best, best_score), xbmc.LOGINFO)
    return ('https://www.youtube.com/watch?v=' + best) if best and best_score > 0 else None


def open_url(url):
    if xbmc.getCondVisibility('System.Platform.Android'):
        app = 'com.google.android.youtube.tv' if 'youtube.com' in url else ''
        xbmc.executebuiltin('StartAndroidActivity(%s,android.intent.action.VIEW,,%s)' % (app, url))
    elif xbmc.getCondVisibility('System.Platform.Windows'):
        os.startfile(url)
    else:
        import webbrowser
        webbrowser.open(url)
    xbmc.log('[GHOSTLINE] opened %s' % url, xbmc.LOGINFO)


args = [clean(a) for a in sys.argv[1:]]
kind = args[0] if args else ''
rest = args[1:]
url = ''
if kind == 'trailer':
    given = rest[0] if rest else ''
    title = rest[1] if len(rest) > 1 else ''
    show = rest[2] if len(rest) > 2 else ''
    year = rest[3] if len(rest) > 3 else ''
    if given.startswith('http'):
        url = given
    else:
        name = show or title
        xbmc.executebuiltin('ActivateWindow(busydialognocancel)')
        try:
            url = best_trailer(name, '' if show else year)
        except Exception as e:
            xbmc.log('[GHOSTLINE] trailer lookup failed: %s' % e, xbmc.LOGWARNING)
        finally:
            xbmc.executebuiltin('Dialog.Close(busydialognocancel)')
        if not url:   # last resort: the results page
            url = 'https://www.youtube.com/results?search_query=' + quote_plus('%s %s official trailer' % (name, '' if show else year))
elif kind == 'google':
    url = 'https://www.google.com/search?q=' + quote_plus(' '.join(rest))

if url:
    open_url(url)
