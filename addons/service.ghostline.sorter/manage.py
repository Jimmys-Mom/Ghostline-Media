# GHOSTLINE Sorter: "Manage library folders" - add or remove as many folders as you like, any names.
import os
import sys
import xbmcaddon, xbmcgui, xbmcvfs

sys.path.insert(0, os.path.join(xbmcvfs.translatePath(xbmcaddon.Addon('service.ghostline.sorter').getAddonInfo('path')),
                                'resources', 'lib'))
import engine  # noqa: E402
import kodisetup  # noqa: E402

TITLE = 'GHOSTLINE Sorter - library folders'
dlg = xbmcgui.Dialog()


def add_folder(folders):
    new = dlg.browse(0, 'Pick a folder that has (or will get) your movies and shows', 'files')
    if not new:
        return
    problem = engine.folder_problem(new, folders)
    if problem:
        dlg.ok(TITLE, problem)
        return
    move = engine.setting('mode') == '1'
    if not move and not engine.can_hardlink(new):
        dlg.ok(TITLE, 'This folder is on a drive that can\'t make hard links (a network share or phone storage).[CR]'
                      'Add the folder on the computer that has the drive instead, or switch the sorting mode to '
                      '"Move" in the settings.')
        return
    folders.append(new)
    engine.save_folders(folders)
    engine.kodisetup.ensure(new, *engine.sorted_dirs(new))
    note = ('[CR][CR]Your video library is on a MySQL server, so set "!Movies" to Movies and "!TV Shows" to '
            'TV shows yourself once (Videos > Files).' if kodisetup.uses_mysql() else '')
    movies, tv = engine.sorted_dirs(new)
    if dlg.yesno(TITLE, 'Added. GHOSTLINE keeps your sorted library inside this folder:[CR]%s[CR]%s%s[CR][CR]'
                        'Sort it now?' % (movies, tv, note)):
        engine.mark_confirmed()
        engine.run(interactive=True, only=new)


while True:
    folders = engine.load_folders()
    items = ['[B]+ Add a folder[/B]'] + folders
    pick = dlg.select(TITLE, items)
    if pick < 0:
        break
    if pick == 0:
        add_folder(folders)
        continue
    folder = folders[pick - 1]
    act = dlg.select(folder, ['Preview this folder', 'Sort this folder now', 'Remove from the list'])
    if act == 0:
        engine.run(preview=True, only=folder)
    elif act == 1:
        engine.run(interactive=True, only=folder)
    elif act == 2 and dlg.yesno(TITLE, 'Stop sorting this folder?[CR]%s[CR][CR]Nothing is deleted: your files and its '
                                       '!Movies / !TV Shows stay as they are.' % folder):
        folders.remove(folder)
        engine.save_folders(folders)
        engine.forget_folder(folder)
