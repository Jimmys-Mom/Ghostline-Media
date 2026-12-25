# GHOSTLINE//MEDIA

**A neon, cyberpunk-style home screen for Kodi that sorts your movies and TV shows for you.**

![GHOSTLINE](addons/repository.ghostline/fanart.jpg)

Point GHOSTLINE at the folders where your videos are. It works out what's a movie and what's a TV show, files everything neatly, and fills your home screen with posters, genre rows, "new" and "continue watching". You don't need to rename anything or set up any other app.

---

## What you get

- **The GHOSTLINE skin:** a home screen with rows for New, Recently Watched, Collections and genres (Action, Comedy, Sci-Fi…), plus a MOVIES | TV switch and a touch-friendly player.
- **The GHOSTLINE Sorter:** reads messy download names like `Movie.Name.2019.1080p.BluRay.x265-GROUP` and sorts them into a clean library automatically.
- **Automatic updates** through the GHOSTLINE repository.

It works with **Kodi 21 "Omega"** on Windows, Mac, Linux, Android and Android TV boxes (such as Fire TV and Shield). Get Kodi free from [kodi.tv/download](https://kodi.tv/download).

---

## Install (about 2 minutes)

1. Download **[repository.ghostline.zip](https://github.com/Jimmys-Mom/Ghostline-Media/raw/main/repository.ghostline.zip)** and save it somewhere easy to find. On a TV box with no browser, see *Installing on a TV box* below.
2. Open Kodi and go to **Settings (the gear) → System → Add-ons**. Switch on **Unknown sources** and say **Yes** to the warning. Kodi asks this for any add-on that doesn't come from its own store.
3. Go back to **Settings → Add-ons → Install from zip file** and pick `repository.ghostline.zip`.
4. Choose **Install from repository → GHOSTLINE Repository → Look and feel → Skin → GHOSTLINE//MEDIA → Install**.
5. Say **Yes** when Kodi asks to switch to the new skin.

The Sorter and the helper add-on install themselves along with the skin.

### Installing on a TV box (Fire TV, Shield, Android TV)

There's no need to download anything on another device:

1. Switch on **Unknown sources** (step 2 above).
2. Go to **Settings → File manager → Add source → <None>** and type `https://jimmys-mom.github.io/Ghostline-Media/`. Name it `ghostline` and press **OK**.
3. Go to **Settings → Add-ons → Install from zip file → ghostline → repository.ghostline.zip**, then carry on from step 4.

---

## Add your movies and shows

1. Go to **Settings → Add-ons → My add-ons → Services → GHOSTLINE Sorter → Configure**.
2. Choose **Manage library folders → + Add a folder**.
3. Pick the folder your videos are in, such as your Downloads folder or a folder on an external drive. You can add as many folders as you like, and their names don't matter.
4. Say **Yes** to "Sort it now?"

After a minute or two, your posters appear on the home screen. From then on, GHOSTLINE checks for new videos every 10 minutes while Kodi is open, and right away each time Kodi starts, so anything downloaded while Kodi was closed shows up as soon as you open it.

### What it does to your folder

Inside each folder you add, GHOSTLINE creates two new folders:

```
Downloads\
   Superbad.2007.1080p.BluRay.x264-GROUP\Superbad.2007.1080p.BluRay.x264-GROUP.mkv   <- your file, untouched
   Adventure.Time.S01.1080p\Adventure.Time.S01E01.mkv                                <- your file, untouched
   !Movies\Superbad (2007)\Superbad (2007).mkv
   !TV Shows\Adventure Time\Season 01\Adventure Time - S01E01.mkv
```

The files in `!Movies` and `!TV Shows` aren't copies. They're **hard links**: the same file showing up in two places at once.

- They take up **no extra disk space**.
- Your original files **are never moved, renamed or deleted**, so downloads keep seeding.
- Nothing is written anywhere except inside the folder you picked.

---

## Using a TV with a server or shared folder

Hard links can only be made by the computer the drive is plugged into. A TV box (Fire TV, Shield, Android TV) reaches your server's folders over the network, so the Sorter on the TV can't link them. Pick one of these setups:

### Option 1: Sort on the server, watch on the TV (recommended)

**On the server or PC that has the drives:**
1. Install Kodi and GHOSTLINE there (see *Install* above).
2. Go to **GHOSTLINE Sorter → Configure → Manage library folders → + Add a folder** and add your download folder(s).

The server now keeps `!Movies` and `!TV Shows` up to date by itself. It uses hard links, so there's no extra space and your originals stay untouched. Leave Kodi running on the server so it keeps sorting, and remember to share the download folder on your network.

**On the TV, once:**
1. Install GHOSTLINE on the TV too.
2. Go to **Settings → Media → Library → Videos… → Add videos… → Browse → Add network location…**, choose **Windows network (SMB)**, and enter your server's name or address, the share, and your login. Then pick the **`!Movies`** folder inside your download folder, set **This directory contains** to **Movies**, and click **OK**.
3. Do the same for **`!TV Shows`**, set to **TV shows**.
4. On the TV, open **GHOSTLINE Sorter → Configure** and turn **off** "Sort new files automatically". The server does the sorting.

New downloads show up on the TV after the server has sorted them. Press **Scan now** in GHOSTLINE's settings on the TV to pull them in straight away.

### Option 2: Sort from the TV in Move mode

If nothing on the server can run Kodi (for example a NAS box like Synology), the TV can do the sorting by moving files:

1. On the TV, go to **GHOSTLINE Sorter → Configure** and set **How to sort** to **Move the original files**.
2. Choose **Manage library folders → + Add a folder → Add network location…** and add the shared download folder.

Files are moved into `!Movies` / `!TV Shows` inside that same shared folder, so it still uses no extra space. They're no longer in their original place, though, so downloads stop seeding. Use Option 1 if that matters to you.

---

## Questions

**Will this fill up my drive?**
No. The sorted folders use no extra space, as explained above.

**Can it delete or break my files?**
No. It only adds links. If you delete something from `!Movies` or `!TV Shows`, your original file is still there. Deleting the original keeps the copy in `!Movies` playable, and the space is only freed once both are gone.

**How do I remove a movie or show from Kodi?**
Delete its folder in `!Movies` or `!TV Shows`, then go to GHOSTLINE's settings and choose **Clean library → Clean now**. GHOSTLINE remembers what you removed and won't add it back. Your original file stays on the drive, so delete that too if you want the space back.

**What do "Scan for new media" and "Clean library" do?**
- **Scan now** sorts any new videos right away instead of waiting the 10 minutes, then updates the library.
- **Clean now** removes titles whose files are gone. As long as either the original or the copy in `!Movies` / `!TV Shows` still exists, the title keeps playing and stays in the library.

**A video didn't show up. Why?**
Open the Sorter and choose **Preview**. Every file it skipped is listed with the reason. The usual reasons are:
- **A movie has no year in its name.** Add one, for example `Movie Name (2019).mkv`.
- **An episode has no season and episode number.** Add one in the form `S01E05`. This includes anime numbered like `Show - 023`, which needs renaming to `S01E23`.
- **The file is still downloading,** or it's a sample or trailer.

**It says "this drive can't make hard links".**
Hard links only work on drives plugged into the device running Kodi. They don't work on network shares (another computer's folder), and they don't work on most phone storage. See *Using a TV with a server or shared folder* above, or:
- Add the folder on the computer that has the drive.
- Go to **How to sort** and choose **Move the original files**. Your files are then moved into `!Movies` / `!TV Shows` in the same folder, which still uses no extra space.

**A show or movie got the wrong poster.**
In Kodi, open its information, choose **Refresh**, and pick the right title.

**How do I stop it?**
In the Sorter settings, turn off **Sort new files automatically**. To stop sorting one folder, open **Manage library folders**, pick it, and choose **Remove from the list**. Nothing gets deleted either way.

**Does it come with streaming add-ons?**
No. GHOSTLINE contains no streaming add-ons and links to none. It plays the videos you already have.

---

## Credits

GHOSTLINE//MEDIA is built on **Estuary**, Kodi's default skin, by phil65 and Ichabod Fletchman (Team Kodi). The code is licensed **GPL-2.0-or-later** (see `LICENSE`), and the artwork is **CC BY-SA 4.0**. Fonts and other parts are listed in `NOTICE.md`.

Kodi® is a trademark of the XBMC Foundation. This project isn't affiliated with Team Kodi.

---

## For developers

- `addons/` holds the add-ons: the skin, the Helper, the Sorter and the repository add-on.
- `repo/` holds the zips Kodi downloads, plus `addons.xml` and its `.md5`.
- `repository.ghostline.zip` is what people install first.
- `index.html` is the download page on GitHub Pages.

**To publish an update:**
1. Raise `version="…"` in that add-on's `addon.xml`.
2. Run `python tools/build_repo.py` (Python 3, any system). This rebuilds `repo/`, `repository.ghostline.zip` and `index.html`.
3. Commit and push (GitHub Desktop: **Commit to main → Push origin**).

Kodi picks up higher version numbers automatically. The download address comes from **`repo.cfg`** (GitHub user `Jimmys-Mom`, repository `Ghostline-Media`). GitHub Pages must be on: **Settings → Pages → Deploy from a branch → main → / (root)**.
