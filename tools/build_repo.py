#!/usr/bin/env python3
"""GHOSTLINE public repo - same as tools/build.ps1, for Mac / Linux / anyone with Python 3.

    python3 tools/build_repo.py

Builds repo/<id>/<id>-<version>.zip, repo/addons.xml, repo/addons.xml.md5 and repository.ghostline.zip
from the folders in addons/, filling in github_user / repo_name from repo.cfg.
"""
import hashlib
import os
import re
import shutil
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'__pycache__', '.git', '.idea', '.vscode'}
SKIP_FILES = ('.pyc', '.pyo', 'Thumbs.db', 'desktop.ini', '.DS_Store')


def config():
    cfg = {}
    with open(os.path.join(ROOT, 'repo.cfg'), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'^\s*([a-z_]+)\s*=\s*(.*?)\s*$', line)
            if m:
                cfg[m.group(1)] = m.group(2)
    return cfg


def main():
    cfg = config()
    user, name = cfg.get('github_user', 'GITHUB_USER'), cfg.get('repo_name', 'REPO_NAME')
    if user == 'GITHUB_USER':
        print('WARNING: repo.cfg still has the placeholder GitHub user.')
    fill = lambda t: t.replace('GITHUB_USER', user).replace('REPO_NAME', name)

    out = os.path.join(ROOT, 'repo')
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    parts = []
    addons_dir = os.path.join(ROOT, 'addons')
    for folder in sorted(os.listdir(addons_dir)):
        src = os.path.join(addons_dir, folder)
        ax_path = os.path.join(src, 'addon.xml')
        if not os.path.isfile(ax_path) or '.old-' in folder:
            continue
        with open(ax_path, encoding='utf-8') as f:
            ax = fill(f.read())
        aid = re.search(r'<addon[^>]*\bid="([^"]+)"', ax).group(1)
        ver = re.search(r'<addon[^>]*\bversion="([^"]+)"', ax).group(1)
        if aid != folder:
            sys.exit('Folder %s must be named after its add-on id (%s)' % (folder, aid))
        dest = os.path.join(out, aid)
        os.makedirs(dest)
        zpath = os.path.join(dest, '%s-%s.zip' % (aid, ver))
        print('Packing %s %s ...' % (aid, ver))
        with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
            for d, dirs, files in os.walk(src):
                dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
                for fn in sorted(files):
                    if fn.endswith(SKIP_FILES):
                        continue
                    full = os.path.join(d, fn)
                    rel = os.path.relpath(full, src).replace(os.sep, '/')
                    if rel == 'addon.xml':
                        z.writestr('%s/%s' % (aid, rel), ax.encode('utf-8'))
                    else:
                        z.write(full, '%s/%s' % (aid, rel))
        for asset in ('icon.png', 'fanart.jpg', 'resources/icon.png', 'resources/fanart.jpg'):
            a = os.path.join(src, asset)
            if os.path.isfile(a):
                os.makedirs(os.path.dirname(os.path.join(dest, asset)), exist_ok=True)
                shutil.copy(a, os.path.join(dest, asset))
        parts.append(re.sub(r'^\s*<\?xml[^>]*\?>\s*', '', ax).strip())
        if aid == 'repository.ghostline':
            shutil.copy(zpath, os.path.join(ROOT, 'repository.ghostline.zip'))
            repo_zip = os.path.basename(zpath)

    xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<addons>\n' + '\n\n'.join(parts) + '\n</addons>\n'
    with open(os.path.join(out, 'addons.xml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(xml)
    md5 = hashlib.md5(xml.encode('utf-8')).hexdigest()
    with open(os.path.join(out, 'addons.xml.md5'), 'w', encoding='utf-8') as f:
        f.write(md5)
    with open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8') as f:
        f.write('<!DOCTYPE html><html><head><meta charset="utf-8"><title>GHOSTLINE//MEDIA</title></head><body>'
                '<h1>GHOSTLINE//MEDIA</h1><p>Install in Kodi: Add-ons &gt; Install from zip file, then pick this file:</p>'
                '<p><a href="repository.ghostline.zip">repository.ghostline.zip</a></p>'
                '<p><a href="repo/repository.ghostline/%s">%s</a></p></body></html>' % (repo_zip, repo_zip))
    print('\nBuilt repo/addons.xml (md5 %s) and repository.ghostline.zip' % md5)


if __name__ == '__main__':
    main()
