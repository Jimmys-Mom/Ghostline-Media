# GHOSTLINE one-time player tuning (runs when the player controls open; does nothing after the first time per session)
# Gentler remote/keyboard scrubbing: first presses move 10 s, keep tapping and it ramps up (30 s, 1 m, 3 m...),
# and Kodi waits briefly so a burst of presses becomes one smooth jump instead of many stutters.
import json
import xbmc, xbmcgui, xbmcvfs
H = xbmcgui.Window(10000)
if not H.getProperty('ghost.setup.v1'):
    def rpc(m, p):
        return json.loads(xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': m, 'params': p})))
    for k, v in (('videoplayer.seeksteps', [-600, -300, -180, -60, -30, -10, 10, 30, 60, 180, 300, 600]),
                 ('videoplayer.seekdelay', 650)):
        r = rpc('Settings.SetSettingValue', {'setting': k, 'value': v})
        xbmc.log('GHOSTLINE: setting %s -> %s' % (k, r.get('result', r.get('error'))), xbmc.LOGINFO)
    H.setProperty('ghost.setup.v1', '1')

# keep the GHOSTLINE keymap installed on every device (ships inside the skin, copied once per session when it changed)
if not H.getProperty('ghost.keys.v3'):
    try:
        src = 'special://skin/extras/ghostline-keys.xml'
        dst = 'special://userdata/keymaps/ghostline-keys.xml'
        a = xbmcvfs.File(src); new = a.read(); a.close()
        old = ''
        if xbmcvfs.exists(dst):
            b = xbmcvfs.File(dst); old = b.read(); b.close()
        if new and new != old:
            xbmcvfs.mkdirs('special://userdata/keymaps/')
            c = xbmcvfs.File(dst, 'w'); c.write(new); c.close()
            xbmc.executebuiltin('Action(reloadkeymaps)')
            xbmc.log('GHOSTLINE: keymap updated', xbmc.LOGINFO)
    except Exception as e:
        xbmc.log('GHOSTLINE: keymap copy failed %s' % e, xbmc.LOGWARNING)
    H.setProperty('ghost.keys.v3', '1')

# UpNext's "Watch now / Close" pop-up steals the remote's focus from the NEXT EPISODE pill: keep it switched off
if not H.getProperty('ghost.upnext.off'):
    try:
        r = json.loads(xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'Addons.GetAddonDetails',
                                                        'params': {'addonid': 'service.upnext', 'properties': ['enabled']}})))
        if r.get('result', {}).get('addon', {}).get('enabled'):
            xbmc.executeJSONRPC(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'Addons.SetAddonEnabled',
                                            'params': {'addonid': 'service.upnext', 'enabled': False}}))
            xbmc.log('GHOSTLINE: UpNext disabled (GHOSTLINE NEXT EPISODE pill handles it)', xbmc.LOGINFO)
    except Exception as e:
        xbmc.log('GHOSTLINE: could not disable UpNext %s' % e, xbmc.LOGWARNING)
    H.setProperty('ghost.upnext.off', '1')
