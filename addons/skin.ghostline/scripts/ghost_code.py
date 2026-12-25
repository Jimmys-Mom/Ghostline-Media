# GHOSTLINE // secret code listener on the home screen. Every letter key on Home comes here (and ONLY here),
# so typing can never open a menu or leave the home screen. Type "cyberpunk" -> NEON RUN unlocks in Settings.
import sys, time
import xbmc, xbmcgui
H = xbmcgui.Window(10000)
CODE = 'cyberpunk'
k = (sys.argv[1] if len(sys.argv) > 1 else '').lower()[:1]
now = time.time()
buf = H.getProperty('ghost.code')
if now - float(H.getProperty('ghost.code.t') or 0) > 3:
    buf = ''                                   # a pause of 3 s starts over
buf = (buf + k)[-len(CODE):]
H.setProperty('ghost.code', buf)
H.setProperty('ghost.code.t', '%.3f' % now)
xbmc.log('GHOSTLINE: code buffer %s' % buf, xbmc.LOGINFO)
if buf == CODE:
    H.clearProperty('ghost.code')
    H.setProperty('ghost.egg', '1')
    H.setProperty('ghost.egg.launch', '1')
    xbmcgui.Dialog().notification('// SECRET UNLOCKED', 'NEON RUN is waiting in Settings', xbmcgui.NOTIFICATION_INFO, 2500)
    xbmc.executebuiltin('ActivateWindow(1191)')
