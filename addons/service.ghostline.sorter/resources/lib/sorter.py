# GHOSTLINE Sorter - works out where a video belongs and files it there.
# The name parsing is plain Python (no Kodi imports) so it can be tested on any computer:
#     python -m resources.lib.sorter "The.Office.US.S02E05.720p.mkv"
import re

VIDEO = ('.mkv', '.mp4', '.m4v', '.avi', '.mov', '.wmv', '.mpg', '.mpeg', '.ts', '.m2ts', '.webm', '.flv', '.divx', '.ogm')
SUBS = ('.srt', '.ass', '.ssa', '.sub', '.idx', '.vtt', '.smi')
PARTIAL = ('.part', '.!qb', '.!ut', '.crdownload', '.tmp', '.partial', '.download', '.aria2')
SKIP_WORDS = ('sample', 'trailer', 'featurette', 'extras', 'behind the scenes', 'deleted scenes', 'bonus')

# release-name junk that ends a title
JUNK = re.compile(
    r'\b(2160p|1080p|1080i|720p|576p|480p|4k|uhd|hdr|hdr10|dv|dolby ?vision|bluray|blu-ray|bdrip|brrip|web-?dl|webrip|web|'
    r'hdtv|dvdrip|dvd|remux|x264|x265|h\.?264|h\.?265|hevc|avc|av1|xvid|aac|ac3|eac3|dts|ddp?5\.?1|atmos|truehd|'
    r'proper|repack|extended|unrated|remastered|imax|internal|limited|multi|10bit|8bit|yts|yify|rarbg|amzn|nf|hulu|atvp|dsnp|hmax)\b',
    re.I)
EP = re.compile(r'(?<![a-z0-9])s(\d{1,2})[ ._-]*e(\d{1,3})(?:-?e(\d{1,3}))?(?![0-9])', re.I)
EP_X = re.compile(r'(?<![0-9])(\d{1,2})x(\d{2,3})(?![0-9])', re.I)
SEASON_ONLY = re.compile(r'(?<![a-z0-9])(?:s|season[ ._-]?)(\d{1,2})(?![0-9])', re.I)
EP_ONLY = re.compile(r'(?<![a-z0-9])(?:e|ep|episode[ ._-]?)(\d{1,3})(?![0-9])', re.I)
ABSOLUTE = re.compile(r'(?:\s-\s*|[ ._](?:ep|episode)[ ._]?)(\d{1,4})\s*$', re.I)
YEAR = re.compile(r'(?<![0-9])(19[2-9]\d|20[0-4]\d)(?![0-9])')
BAD_CHARS = re.compile(r'[<>:"/\\|?*]')


def ext_of(name):
    i = name.rfind('.')
    return name[i:].lower() if i > 0 else ''


def stem_of(name):
    i = name.rfind('.')
    return name[:i] if i > 0 else name


def tidy(text):
    """'The.Office.US.(2005)' -> 'The Office US'"""
    t = re.sub(r'\[[^\]]*\]|\{[^}]*\}', ' ', text)             # [YTS.MX], {tags}
    t = re.sub(r'^www\.\S+\s*-\s*', ' ', t, flags=re.I)         # "www.site.org - Name"
    t = re.sub(r'[._]+', ' ', t)
    t = re.sub(r'\(\s*\)', ' ', t)
    t = re.sub(r'\s+-\s*$', '', t)
    t = re.sub(r'\s+', ' ', t).strip(' -([')
    return BAD_CHARS.sub('', t).strip()


def cut_junk(text):
    m = JUNK.search(text)
    return text[:m.start()] if m else text


def title_case(t):
    if t.isupper() or t.islower():
        small = {'a', 'an', 'the', 'and', 'of', 'in', 'on', 'to', 'for', 'at', 'by', 'or', 'x'}
        words = t.lower().split()
        return ' '.join(w if (i and w in small) else w[:1].upper() + w[1:] for i, w in enumerate(words))
    return t


def parse(name, parent=''):
    """What is this file?  Returns one of
         {'kind': 'episode', 'show': str, 'year': str|None, 'season': int, 'episode': int, 'episode2': int|None}
         {'kind': 'movie', 'title': str, 'year': str}
         {'kind': 'unknown', 'why': str}
    `parent` is the folder the file sits in (helps with season packs: "Show.S02/E05.mkv")."""
    stem = stem_of(name)
    low = (stem + ' ' + parent).lower()
    if any(w in low.replace('.', ' ').replace('_', ' ') for w in SKIP_WORDS):
        return {'kind': 'unknown', 'why': 'looks like a sample or bonus clip'}

    for text, ctx in ((stem, ''), (parent + ' ' + stem, parent)):
        m = EP.search(text) or EP_X.search(text)
        if m:
            season, ep = int(m.group(1)), int(m.group(2))
            ep2 = int(m.group(3)) if m.re is EP and m.group(3) else None
            show_part = text[:m.start()]
            if not tidy(cut_junk(show_part)) and ctx:
                show_part = re.split(EP.pattern + '|' + SEASON_ONLY.pattern, ctx, flags=re.I)[0]
            return _episode(show_part, season, ep, ep2)

    # season pack: folder "Show.Name.S02.1080p", file "05 - Title.mkv" / "E05.mkv"
    sm = SEASON_ONLY.search(parent)
    em = EP_ONLY.search(stem) or re.match(r'^\s*(\d{1,3})(?![0-9])', stem)
    if sm and em:
        return _episode(parent[:sm.start()], int(sm.group(1)), int(em.group(1)), None)

    if ABSOLUTE.search(tidy(stem)):
        return {'kind': 'unknown', 'why': 'episode number without a season (e.g. anime "Show - 023") - rename it to S01E23'}

    for text in (stem, parent):
        body = cut_junk(text)
        # the LAST year with a title in front of it is the release year ("Blade Runner 2049 2017", "2001 A Space Odyssey 1968")
        years = [y for y in YEAR.finditer(body) if tidy(body[:y.start()])]
        if years:
            ym = years[-1]
            title = title_case(tidy(body[:ym.start()]))
            return {'kind': 'movie', 'title': title, 'year': ym.group(1)}
    return {'kind': 'unknown', 'why': 'no year in the name (movies) and no S01E01 (episodes)'}


def _episode(show_part, season, ep, ep2):
    show = tidy(cut_junk(show_part))
    year = None
    ym = YEAR.search(show)
    if ym and tidy(show[:ym.start()]):
        year = ym.group(1)
        show = tidy(show[:ym.start()])
    if not show:
        return {'kind': 'unknown', 'why': 'episode number found but no show name'}
    return {'kind': 'episode', 'show': title_case(show), 'year': year, 'season': season, 'episode': ep, 'episode2': ep2}


def destination(info, ext, movies_root, tv_root):
    """Folder and file name for a parsed video (roots end with '/')."""
    if info['kind'] == 'movie':
        folder = '%s%s (%s)/' % (movies_root, info['title'], info['year'])
        return folder, '%s (%s)%s' % (info['title'], info['year'], ext)
    # No year on TV folders: release names often carry the wrong one (e.g. a 2008 pilot for a 2010 show) and
    # Kodi's TV scraper then finds nothing at all, while the plain show name matches reliably.
    show = info['show']
    folder = '%s%s/Season %02d/' % (tv_root, show, info['season'])
    tag = 'S%02dE%02d' % (info['season'], info['episode'])
    if info.get('episode2'):
        tag += 'E%02d' % info['episode2']
    return folder, '%s - %s%s' % (show, tag, ext)


if __name__ == '__main__':
    import sys
    for n in sys.argv[1:] or ['The.Office.US.S02E05.720p.mkv', 'Superbad.2007.2160p.BluRay.mkv']:
        parent, _, base = n.replace('\\', '/').rpartition('/')
        info = parse(base, parent.rsplit('/', 1)[-1])
        print(n, '->', info, destination(info, ext_of(base), 'Movies/', 'TV Shows/') if info['kind'] != 'unknown' else '')
