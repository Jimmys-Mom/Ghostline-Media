# GHOSTLINE: close the player controls as soon as you stop touching anything (keys, clicks, mouse moves).
# Kodi's idle clock counts whole seconds: PC closes ~1 s after the last input; the TV remote gets 4 s
# so there's time to hop between buttons.
# Stays open while a menu / slider / the food timer / the volume panel is in use.
import xbmc, xbmcgui
H = xbmcgui.Window(10000)
if not H.getProperty('ghost.osdhide.run'):
    H.setProperty('ghost.osdhide.run', '1')
    BUSY = ('Window.IsVisible(sliderdialog) | Window.IsVisible(osdsubtitlesettings) | Window.IsVisible(osdaudiosettings) | '
            'Window.IsVisible(osdvideosettings) | Window.IsVisible(osdcmssettings) | Window.IsVisible(1101) | Window.IsVisible(1110) | '
            'Window.IsVisible(videobookmarks) | Window.IsVisible(playerprocessinfo) | Window.IsVisible(1190) | Window.IsVisible(selectdialog) | '
            'Window.IsVisible(contextmenu) | Window.IsVisible(videoplaylist) | Window.IsVisible(pvrosdchannels) | Window.IsVisible(pvrchannelguide) | '
            'Control.HasFocus(9811) | Control.HasFocus(9812) | Control.HasFocus(9813)')
    WAIT = 4 if xbmc.getCondVisibility('System.Platform.Android') else 1
    mon = xbmc.Monitor()
    try:
        xbmc.sleep(300)
        while not mon.abortRequested() and xbmc.getCondVisibility('Window.IsVisible(videoosd)'):
            if xbmc.getGlobalIdleTime() >= WAIT and not xbmc.getCondVisibility(BUSY):
                xbmc.executebuiltin('Dialog.Close(videoosd)')
                break
            xbmc.sleep(100)
    finally:
        H.clearProperty('ghost.osdhide.run')
