# GHOSTLINE boot helper (runs each time the home screen loads; only compares a few small local files).
#  - installs the skin's remote / keyboard keymap (special://userdata/keymaps/ghostline-keys.xml)
#  - unpacks the large animation frame sets that ship zipped inside the skin (once per version)
# It never changes your Kodi settings or library.
import os
import zipfile
import hashlib
import xbmc, xbmcgui, xbmcvfs

H = xbmcgui.Window(10000)


def read(path):
    try:
        f = xbmcvfs.File(path); s = f.read(); f.close(); return s
    except Exception:
        return ''


def install(src, dst):
    new = read(src)
    if not new or new == read(dst):
        return False
    d = dst.rsplit('/', 1)[0] + '/'
    if not xbmcvfs.exists(d):
        xbmcvfs.mkdirs(d)
    f = xbmcvfs.File(dst, 'w'); ok = f.write(new); f.close()
    xbmc.log('GHOSTLINE: installed %s (%s)' % (dst, 'ok' if ok else 'FAILED'), xbmc.LOGINFO)
    return True


if not H.getProperty('ghost.boot.busy'):
    H.setProperty('ghost.boot.busy', '1')
    try:
        changed = install('special://skin/extras/ghostline-keys.xml', 'special://userdata/keymaps/ghostline-keys.xml')
        kh = hashlib.md5(str(read('special://userdata/keymaps/ghostline-keys.xml')).encode('utf-8', 'ignore')).hexdigest()
        if changed or H.getProperty('ghost.keys') != kh:
            xbmc.executebuiltin('Action(reloadkeymaps)')
            H.setProperty('ghost.keys', kh)
    except Exception as e:
        xbmc.log('GHOSTLINE: keymap not installed: %s' % e, xbmc.LOGWARNING)
    media = xbmcvfs.translatePath('special://skin/media/ghost/')
    for zname, marker in (('seq_jack.zip', 'seq_jack_v2.txt'), ('nr_v3.zip', 'seq_v3.txt')):
        try:
            z = xbmcvfs.translatePath('special://skin/extras/' + zname)
            if os.path.exists(z) and not os.path.exists(os.path.join(media, marker)):
                zipfile.ZipFile(z).extractall(media)
                xbmc.log('GHOSTLINE: unpacked %s' % zname, xbmc.LOGINFO)
        except Exception as e:
            xbmc.log('GHOSTLINE: %s not unpacked: %s' % (zname, e), xbmc.LOGWARNING)
    H.clearProperty('ghost.boot.busy')
