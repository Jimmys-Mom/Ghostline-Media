# GHOSTLINE Sorter - registers each library folder's !Movies / !TV Shows in Kodi automatically,
# so the user never has to add sources or pick "This directory contains" by hand.
#   1. the video database: the folder's content type + scraper (what "Set content" does in Kodi)
#   2. sources.xml: a "GHOSTLINE Movies - <folder>" entry so it also shows up under Videos > Files
# Safe to call on every run: it only adds what is missing and never changes a folder the user set up themselves.
import json
import os
import re
import sqlite3
import time
import xml.etree.ElementTree as ET

import xbmc, xbmcvfs

INT_MAX = 2147483647
DEFAULT_SCRAPERS = {'movies': 'metadata.themoviedb.org.python', 'tvshows': 'metadata.tvshows.themoviedb.org.python'}


def _rpc(method, params=None):
    try:
        req = {'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params or {}}
        return json.loads(xbmc.executeJSONRPC(json.dumps(req))).get('result')
    except Exception:
        return None


def scraper_for(content):
    key = 'scrapers.moviesdefault' if content == 'movies' else 'scrapers.tvshowsdefault'
    res = _rpc('Settings.GetSettingValue', {'setting': key}) or {}
    return res.get('value') or DEFAULT_SCRAPERS[content]


def uses_mysql():
    p = xbmcvfs.translatePath('special://profile/advancedsettings.xml')
    try:
        with open(p, encoding='utf-8', errors='ignore') as f:
            return '<videodatabase' in f.read().lower()
    except Exception:
        return False


def video_db():
    folder = xbmcvfs.translatePath('special://database/')
    best, best_n = None, -1
    try:
        for name in os.listdir(folder):
            m = re.match(r'MyVideos(\d+)\.db$', name)
            if m and int(m.group(1)) > best_n:
                best, best_n = os.path.join(folder, name), int(m.group(1))
    except Exception:
        pass
    return best


def set_content(path, content):
    """Give `path` (ending in a slash) a content type in the video database, unless it already has one."""
    db = video_db()
    if not db or uses_mysql():
        return False
    con = sqlite3.connect(db, timeout=15)
    try:
        cols = [r[1] for r in con.execute('PRAGMA table_info(path)')]
        row = con.execute('SELECT idPath, strContent FROM path WHERE strPath = ?', (path,)).fetchone()
        if row and row[1]:
            return True                          # already set up (maybe by the user) - leave it alone
        values = {'strPath': path, 'strContent': content, 'strScraper': scraper_for(content),
                  'scanRecursive': INT_MAX if content == 'movies' else 0,
                  'useFolderNames': 1 if content == 'movies' else 0,
                  'noUpdate': 0, 'exclude': 0, 'dateAdded': time.strftime('%Y-%m-%d %H:%M:%S')}
        values = {k: v for k, v in values.items() if k in cols}
        if row:
            sets = ', '.join('%s = ?' % k for k in values if k != 'strPath')
            con.execute('UPDATE path SET %s WHERE idPath = ?' % sets,
                        [v for k, v in values.items() if k != 'strPath'] + [row[0]])
        else:
            con.execute('INSERT INTO path (%s) VALUES (%s)' % (', '.join(values), ', '.join('?' * len(values))),
                        list(values.values()))
        con.commit()
        return True
    finally:
        con.close()


def add_source(name, path):
    """Add a video source to sources.xml if no source points there yet."""
    sx = xbmcvfs.translatePath('special://profile/sources.xml')
    try:
        tree = ET.parse(sx)
        root = tree.getroot()
    except Exception:
        root = ET.Element('sources')
        tree = ET.ElementTree(root)
    video = root.find('video')
    if video is None:
        video = ET.SubElement(root, 'video')
        ET.SubElement(video, 'default', {'pathversion': '1'})
    norm = lambda p: (p or '').replace('\\', '/').rstrip('/').lower()
    for src in video.findall('source'):
        if any(norm(p.text) == norm(path) for p in src.findall('path')):
            return False
    s = ET.SubElement(video, 'source')
    ET.SubElement(s, 'name').text = name
    ET.SubElement(s, 'path', {'pathversion': '1'}).text = path
    ET.SubElement(s, 'allowsharing').text = 'true'
    tree.write(sx, encoding='utf-8', xml_declaration=True)
    return True


def ensure(folder, movies_dir, tv_dir):
    """Create the folder's !Movies and !TV Shows and register both in Kodi."""
    label = folder.rstrip('/\\').replace('\\', '/').rsplit('/', 1)[-1] or folder
    for path, content, kind in ((movies_dir, 'movies', 'Movies'), (tv_dir, 'tvshows', 'TV Shows')):
        lp = None if '://' in path else path
        if lp is not None:
            os.makedirs(lp, exist_ok=True)      # straight to disk, so Kodi doesn't cache a stale listing
        elif not xbmcvfs.exists(path):
            xbmcvfs.mkdirs(path)
        set_content(path, content)
        add_source('GHOSTLINE %s - %s' % (kind, label), path)
