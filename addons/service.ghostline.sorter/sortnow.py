# GHOSTLINE Sorter: "Sort all folders now" / "Preview" buttons in the add-on settings.
import os
import sys
import xbmc, xbmcaddon, xbmcgui, xbmcvfs

sys.path.insert(0, os.path.join(xbmcvfs.translatePath(xbmcaddon.Addon('service.ghostline.sorter').getAddonInfo('path')),
                                'resources', 'lib'))
import engine  # noqa: E402

arg = sys.argv[1] if len(sys.argv) > 1 else ''
if arg == 'scan':                 # the skin's "Scan for new media" button: sort quietly, then update the library
    engine.run()
    xbmc.executebuiltin('UpdateLibrary(video)')
else:
    engine.run(preview=(arg == 'preview'), interactive=True)
