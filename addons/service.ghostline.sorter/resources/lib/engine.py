# GHOSTLINE Sorter - Kodi side: library folders, planning, hard-linking, library scan.
#
# How it works: the user adds any number of "library folders" (their download / media folders, any names).
# Inside EACH folder the sorter keeps two sorted views, exactly like a hand-made !Movies / !TV Shows setup:
#     <folder>\!Movies\Title (Year)\Title (Year).mkv
#     <folder>\!TV Shows\Show\Season 01\Show - S01E01.mkv
# Those are HARD LINKS to the original files in the same folder: no extra disk space, the originals stay
# exactly where they are (torrents keep seeding), and nothing is ever written to another folder or drive.
# No copies and no shortcuts are ever made. If a drive can't do hard links (network shares, most Android
# storage) the file is left alone, unless the user switched the mode to "Move".
import json
import os
import time
import xbmc, xbmcaddon, xbmcgui, xbmcvfs

from sorter import VIDEO, SUBS, PARTIAL, parse, destination, ext_of, stem_of
import kodisetup

ADDON_ID = 'service.ghostline.sorter'
DATA = 'special://profile/addon_data/%s/' % ADDON_ID
LOG = DATA + 'sorter-log.txt'
FOLDERS = DATA + 'folders.json'
CONFIRMED = DATA + 'first-sort-confirmed.txt'
LINKED = DATA + 'linked.json'          # files already sorted once: {original: sorted copy}
MOVIES_DIR = '!Movies'
TV_DIR = '!TV Shows'
SETTLE_SECONDS = 180          # a file must be untouched this long (not still downloading / copying)
MAX_DEPTH = 6


def addon():
    return xbmcaddon.Addon(ADDON_ID)


def setting(key):
    return addon().getSetting(key)


# ---------------------------------------------------------------- paths

def as_dir(p):
    p = (p or '').strip()
    if not p:
        return ''
    sep = '\\' if ('\\' in p and '://' not in p) else '/'
    return p if p.endswith(('/', '\\')) else p + sep


def join(folder, name):
    sep = '\\' if ('\\' in folder and '://' not in folder) else '/'
    return folder + name if folder.endswith(('/', '\\')) else folder + sep + name


def native(path, like):
    """Use the same slash style as the root folder (Windows paths keep backslashes)."""
    return path.replace('/', '\\') if ('\\' in like and '://' not in like) else path


def local(path):
    """Real file-system path, or None for network paths (smb://, nfs://...) where hard links can't be made."""
    if path.startswith('special://'):
        return xbmcvfs.translatePath(path)
    return None if '://' in path else path


def norm(p):
    return as_dir(p).replace('\\', '/').lower()


def sorted_dirs(folder):
    f = as_dir(folder)
    return native(as_dir(join(f, MOVIES_DIR)), f), native(as_dir(join(f, TV_DIR)), f)


# ---------------------------------------------------------------- the folder list

def load_folders():
    try:
        if xbmcvfs.exists(FOLDERS):
            f = xbmcvfs.File(FOLDERS); data = f.read(); f.close()
            return [p for p in json.loads(data or '[]') if p]
    except Exception as e:
        xbmc.log('GHOSTLINE Sorter: folder list unreadable: %s' % e, xbmc.LOGWARNING)
    return []


def save_folders(folders):
    if not xbmcvfs.exists(DATA):
        xbmcvfs.mkdirs(DATA)
    f = xbmcvfs.File(FOLDERS, 'w'); f.write(json.dumps(folders, indent=1)); f.close()


def load_linked():
    try:
        if xbmcvfs.exists(LINKED):
            f = xbmcvfs.File(LINKED); data = f.read(); f.close()
            return json.loads(data or '{}')
    except Exception:
        pass
    return {}


def save_linked(linked):
    if not xbmcvfs.exists(DATA):
        xbmcvfs.mkdirs(DATA)
    f = xbmcvfs.File(LINKED, 'w'); f.write(json.dumps(linked)); f.close()


def forget_folder(folder):
    """Stop remembering what was sorted from this folder (when it's removed from the list)."""
    n = norm(folder)
    linked = load_linked()
    keep = {k: v for k, v in linked.items() if not norm(k).startswith(n)}
    if len(keep) != len(linked):
        save_linked(keep)


def folder_problem(new, folders):
    """Why this folder can't be added ('' if it can)."""
    n = norm(new)
    if not new:
        return 'No folder was chosen.'
    if '/!movies/' in n or '/!tv shows/' in n:
        return 'That is one of GHOSTLINE\'s sorted folders - pick the folder above it.'
    for f in folders:
        o = norm(f)
        if o == n:
            return 'That folder is already in the list.'
        if n.startswith(o) or o.startswith(n):
            return 'That folder is inside another folder in the list (or the other way round):[CR]' + f
    if not exists(as_dir(new)):
        return 'That folder can\'t be reached right now.'
    return ''


def can_hardlink(folder):
    """True if this folder's drive supports hard links (tested with a tiny temporary file)."""
    base = local(as_dir(folder))
    if not base or not hasattr(os, 'link'):
        return False
    a = os.path.join(base, '.ghostline-linktest')
    b = a + '2'
    try:
        with open(a, 'w') as f:
            f.write('x')
        os.link(a, b)
        return os.path.exists(b)
    except Exception:
        return False
    finally:
        for p in (b, a):
            try:
                os.remove(p)
            except Exception:
                pass


# ---------------------------------------------------------------- log

def write_log(lines):
    try:
        if not xbmcvfs.exists(DATA):
            xbmcvfs.mkdirs(DATA)
        old = ''
        if xbmcvfs.exists(LOG):
            f = xbmcvfs.File(LOG); old = f.read(); f.close()
        old = old[-200000:]                     # keep the log small
        stamp = time.strftime('%Y-%m-%d %H:%M:%S')
        f = xbmcvfs.File(LOG, 'w')
        f.write(old + ''.join('%s  %s\n' % (stamp, l) for l in lines))
        f.close()
    except Exception as e:
        xbmc.log('GHOSTLINE Sorter: log failed: %s' % e, xbmc.LOGWARNING)


# ---------------------------------------------------------------- planning

def stat(path):
    lp = local(path)
    if lp is not None:
        try:
            st = os.stat(lp)
            return st.st_size, st.st_mtime
        except Exception:
            return 0, 0
    try:
        st = xbmcvfs.Stat(path)
        return st.st_size(), st.st_mtime()
    except Exception:
        return 0, 0


def exists(path):
    lp = local(path)
    return os.path.exists(lp) if lp is not None else xbmcvfs.exists(path)


def listdir(folder):
    """(dirs, files). Local folders are read straight from the disk: going through Kodi's file layer would
    leave Kodi with a cached listing that hides folders created a moment later (the library scan then
    reports '!Movies does not exist')."""
    lp = local(folder)
    if lp is not None:
        dirs, files = [], []
        with os.scandir(lp) as it:
            for e in it:
                try:
                    (dirs if e.is_dir() else files).append(e.name)
                except OSError:
                    pass
        return sorted(dirs), sorted(files)
    return xbmcvfs.listdir(folder)


def walk(folder, depth=0):
    """(folder, file name, sibling file names) for every file under folder, skipping the sorted views."""
    try:
        dirs, files = listdir(folder)
    except Exception:
        return
    for name in files:
        yield folder, name, files
    if depth < MAX_DEPTH:
        for d in dirs:
            if d.startswith('.') or (depth == 0 and d.lower() in (MOVIES_DIR.lower(), TV_DIR.lower())):
                continue
            for item in walk(as_dir(join(folder, d)), depth + 1):
                yield item


def inode(path):
    lp = local(path)
    if lp is None:
        return None
    try:
        st = os.stat(lp)
        return (st.st_dev, st.st_ino) if st.st_ino else None
    except Exception:
        return None


def linked_inodes(*dirs):
    """Identity of every file already in the sorted folders, so a library someone sorted by hand (with other
    names) never gets a second copy of each title."""
    seen = set()
    for d in dirs:
        lp = local(d)
        if lp is None or not os.path.isdir(lp):
            continue
        for root, _, files in os.walk(lp):
            for f in files:
                if ext_of(f) in VIDEO:
                    try:
                        st = os.stat(os.path.join(root, f))
                        if st.st_ino:
                            seen.add((st.st_dev, st.st_ino))
                    except Exception:
                        pass
    return seen


def plan(folder, min_mb, linked=None):
    """Jobs {src, folder, name, subs, kind} and things left alone [(path, why)] for one library folder.
    Files that are already sorted are neither (they're simply done)."""
    folder = as_dir(folder)
    movies, tv = sorted_dirs(folder)
    jobs, skipped = [], []
    now = time.time()
    present = linked_inodes(movies, tv)   # files already in !Movies / !TV Shows under ANY name (e.g. sorted by hand)
    for where, name, siblings in walk(folder):
        ext = ext_of(name)
        if ext not in VIDEO:
            continue
        src = join(where, name)
        stem_low = stem_of(name).lower()
        if any((name + p) in siblings for p in PARTIAL) or (
                as_dir(where) != folder and any(s.lower().endswith(PARTIAL) for s in siblings)) or (
                any(s.lower().endswith(PARTIAL) and s.lower().startswith(stem_low) for s in siblings)):
            skipped.append((src, 'still downloading')); continue   # (in a release folder: any part file = whole folder)
        size, mtime = stat(src)
        parent = where.rstrip('/\\').replace('\\', '/').rsplit('/', 1)[-1]
        info = parse(name, parent if as_dir(where) != folder else '')
        if info['kind'] == 'unknown':
            if size and size < min_mb * 1024 * 1024:
                continue                          # small unknown clips (samples, extras): ignore quietly
            skipped.append((src, info['why'])); continue
        root = movies if info['kind'] == 'movie' else tv
        dfolder, dname = destination(info, ext, root if info['kind'] == 'movie' else '',
                                     root if info['kind'] == 'episode' else '')
        dfolder = native(dfolder, root)
        dst = join(dfolder, dname)
        if exists(dst):
            if stat(dst)[0] != size:
                skipped.append((src, 'a different file is already sorted as ' + dst))
            continue                              # same size: already sorted
        if linked and src in linked:
            continue                              # sorted before and the user deleted it from !Movies / !TV Shows
        if present and inode(src) in present:
            continue                              # this very file is already in the sorted library under another name
        if size and size < min_mb * 1024 * 1024:
            skipped.append((src, 'smaller than %d MB (sample?)' % min_mb)); continue
        if mtime and now - mtime < SETTLE_SECONDS:
            skipped.append((src, 'changed in the last few minutes - will try again')); continue
        # subtitles that belong to this video: same name, or the only subtitles next to the only video in its folder
        stem = stem_of(name).lower()
        only_video = len([v for v in siblings if ext_of(v) in VIDEO]) == 1 and as_dir(where) != folder
        subs = []
        for s in siblings:
            if ext_of(s) in SUBS and (s.lower().startswith(stem) or only_video):
                tail = s[len(stem_of(name)):] if s.lower().startswith(stem) else s[s.rfind('.'):]
                subs.append((join(where, s), stem_of(dname) + (tail if tail.startswith('.') else '.' + tail.lstrip('.'))))
        jobs.append({'src': src, 'folder': dfolder, 'name': dname, 'subs': subs, 'kind': info['kind']})
    return jobs, skipped


# ---------------------------------------------------------------- doing it
def kodi_refresh(folder):
    """Make Kodi forget any listing of this folder it has cached (e.g. from the folder picker): Kodi checks
    that cache before scanning and would otherwise report '!Movies does not exist'. Deleting a file through
    Kodi's own file layer clears the cached listing of the folder it was in."""
    movies, tv = sorted_dirs(folder)
    for d in (as_dir(folder), movies, tv):
        tmp = join(d, '.ghostline-refresh')
        try:
            f = xbmcvfs.File(tmp, 'w'); f.write('x'); f.close()
            xbmcvfs.delete(tmp)
        except Exception:
            pass
    for _ in range(2):            # a one-time cached listing is used up by the first read, the second is fresh
        try:
            xbmcvfs.listdir(as_dir(folder))
        except Exception:
            pass



def mkdirs(path):
    lp = local(path)
    if lp is not None:
        os.makedirs(lp, exist_ok=True)
        return
    if not xbmcvfs.exists(path):
        xbmcvfs.mkdirs(path)


def place(src, dst, move):
    """Hard link (default) or move src to dst inside the same library folder. Never copies."""
    if move:
        ls, ld = local(src), local(dst)
        if ls is not None and ld is not None:
            try:
                os.rename(ls, ld)
                return True
            except Exception:
                return False
        return bool(xbmcvfs.rename(src, dst))
    ls, ld = local(src), local(dst)
    if ls is None or ld is None or not hasattr(os, 'link'):
        return False
    try:
        os.link(ls, ld)
        return True
    except Exception as e:
        xbmc.log('GHOSTLINE Sorter: hard link failed for %s: %s' % (src, e), xbmc.LOGWARNING)
        return False


def confirm_first(jobs):
    if setting('confirm') != 'true' or xbmcvfs.exists(CONFIRMED):
        return True
    sample = '[CR]'.join('%s  ->  %s' % (j['src'].replace('\\', '/').rsplit('/', 1)[-1], j['name']) for j in jobs[:4])
    if not xbmcgui.Dialog().yesno('GHOSTLINE Sorter - first sort',
                                  'Sort %d video(s) into !Movies and !TV Shows?[CR][CR]%s%s' %
                                  (len(jobs), sample, '[CR]...' if len(jobs) > 4 else '')):
        return False
    mark_confirmed()
    return True


def mark_confirmed():
    if not xbmcvfs.exists(DATA):
        xbmcvfs.mkdirs(DATA)
    f = xbmcvfs.File(CONFIRMED, 'w'); f.write('yes'); f.close()


def min_size():
    try:
        return int(float(setting('minsize') or 40))
    except ValueError:
        return 40


def run(preview=False, interactive=False, only=None):
    folders = [only] if only else load_folders()
    if not folders:
        if interactive:
            xbmcgui.Dialog().ok('GHOSTLINE Sorter', 'Add a library folder first:[CR]GHOSTLINE Sorter settings > '
                                                   'Manage library folders > Add a folder.')
        return 0
    move = setting('mode') == '1'
    min_mb = min_size()
    work, left, unreachable = [], [], []
    linked = load_linked()
    for f in folders:
        if not exists(as_dir(f)):
            unreachable.append(f); continue
        jobs, skipped = plan(f, min_mb, linked)
        if not move and jobs and not can_hardlink(f):
            skipped = [(j['src'], 'this drive can\'t make hard links - switch the mode to "Move" to sort it')
                       for j in jobs] + skipped
            jobs = []
        work += [(f, j) for j in jobs]
        left += skipped

    if preview:
        verb = 'MOVE' if move else 'LINK'
        lines = ['%s  %s\n   -> %s' % (verb, j['src'], join(j['folder'], j['name'])) for _, j in work]
        lines += ['LEAVE %s\n   (%s)' % s for s in left]
        lines += ['CAN\'T REACH %s' % f for f in unreachable]
        xbmcgui.Dialog().textviewer('GHOSTLINE Sorter - preview (nothing was changed)',
                                    '\n'.join(lines) or 'Everything is already sorted.')
        return 0

    for f in folders:                    # keep the sorted views registered in Kodi (cheap, safe to repeat)
        if f not in unreachable:
            try:
                kodisetup.ensure(f, *sorted_dirs(f))
            except Exception as e:
                xbmc.log('GHOSTLINE Sorter: source setup failed for %s: %s' % (f, e), xbmc.LOGWARNING)

    for f in folders:
        if f not in unreachable:
            kodi_refresh(f)
    if not work:
        if interactive and setting('scan') == 'true':
            xbmc.executebuiltin('UpdateLibrary(video)')   # make sure everything already sorted is in the library
        if interactive:
            xbmcgui.Dialog().ok('GHOSTLINE Sorter', 'Everything is already sorted.' +
                                ('[CR]%d file(s) were left alone - use Preview to see why.' % len(left) if left else ''))
        return 0
    if not confirm_first([j for _, j in work]):
        addon().setSetting('enabled', 'false')
        xbmcgui.Dialog().notification('GHOSTLINE Sorter', 'Turned off - nothing was changed', time=4000)
        return 0

    done, log = 0, []
    for f, j in work:
        mkdirs(j['folder'])
        dst = join(j['folder'], j['name'])
        if place(j['src'], dst, move):
            done += 1
            if not move:
                linked[j['src']] = dst
            log.append('%s %s -> %s' % ('MOVED ' if move else 'LINKED', j['src'], dst))
            for s_src, s_name in j['subs']:
                s_dst = join(j['folder'], s_name)
                if not exists(s_dst) and place(s_src, s_dst, move):
                    log.append('   + subtitles %s' % s_name)
        else:
            log.append('FAILED %s -> %s (left where it was)' % (j['src'], dst))
    log += ['LEFT   %s (%s)' % s for s in left]
    write_log(log)
    if done and not move:
        save_linked(linked)
    if done:
        for f in set(f for f, _ in work):
            kodi_refresh(f)
        if setting('scan') == 'true':
            xbmc.executebuiltin('UpdateLibrary(video)')
        xbmcgui.Dialog().notification('GHOSTLINE Sorter', 'Sorted %d new video(s)' % done, time=5000)
    elif interactive:
        xbmcgui.Dialog().ok('GHOSTLINE Sorter', 'Nothing could be sorted - see the log in the add-on\'s data folder.')
    return done
