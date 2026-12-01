# Macross Delta Scramble (PS Vita): English Patch

A fan English translation patch for **マクロスΔスクランブル** (*Macross Δ Scramble* / *Macross Delta Scramble*,
PS Vita, Japan only, `PCSG00947`, Artdink / Bandai Namco, 2016). The **Rune Pika Sound Edition**
(`PCSG00953`) is supported too; see [Rune Pika Sound Edition](#rune-pika-sound-edition-pcsg00953).

There is no official English release of this game, so everything is a new translation. Names follow the
established English romanization of the *Macross Delta* anime (Hayate Immelmann, Freyja Wion, Walküre, Delta
Flight, Aerial Knights, VF-31 Siegfried, ...).

> **Status: v0.2.3, test release.** The game text and the menu, HUD and operator-screen images are translated,
> for both the standard edition and the Rune Pika Sound Edition. Some lines may overflow their box.
>
> **The patch requires update 1.02.** Patch it in your browser with the
> [web patcher](https://irxd.github.io/macross-vita-en/) or download the patch files from the
> [Releases](https://github.com/irxd/macross-vita-en/releases) page. See [Install](#install).

<p align="center"><img src="docs/screenshots/01-top-menu.png" width="420" alt="Top menu in English, on a PS Vita"> <img src="docs/screenshots/05-enemies-appeared.png" width="420" alt="Mission with English HUD and operator banner, on a PS Vita"></p>

More screenshots: [Screenshots](#screenshots).

## What's translated

- **Text:** menus, help lines, options, hangar, shop, items and pilot bios, aircraft, packs, weapons and songs,
  skills and set bonuses, mission titles, briefings and objectives, mission dialogue, story summaries, results
  and system messages.
- **Font:** the game's own font, with smaller Latin letters so English fits.
- **Game program (optional, needs FAGDec):** the in-mission pause menu, mission terrain names and set-bonus levels.
- **Images:** top menu, dialogs, side select, hangar (stats, skills, weapons, set bonuses), mission list, shop,
  options and button config, results, HUD wingman orders, operator banners and the title copyrights.
- **Not translated:** the ending credits (kept in Japanese), voices (Japanese audio; battle voices have no subtitles in the original game either) and
  the game's name on the home screen (optional fix below).

## Install

You patch files from **your own copy** of the game. No game data is included.

### What you need

- **The game:** PCSG00947 with the **1.02 update** installed (`ux0:patch/PCSG00947/` exists). The patch is made
  for the 1.02 files and doesn't work without the update.
- **On the Vita:** HENkaku/Ensō, the **rePatch** plugin and **VitaShell**. Recommended: **FAGDec**, for the
  game program (the pause menu and a few labels are built into it).
- **On the PC:** Chrome or Edge for the [web patcher](https://irxd.github.io/macross-vita-en/), or Python for the
  [manual install](#manual-install).

DLC needs nothing: the three DLC only unlock content that is already in the game and update.

#### Rune Pika Sound Edition (PCSG00953)

The Sound Edition is the same game with 30 extra songs and its own title screen, and it needs its own 1.02 update
too. Follow the steps below with `PCSG00953` in place of `PCSG00947` in every path. Both patchers recognize the
Sound Edition's update files and write them to `ux0:rePatch/PCSG00953/` (the web patcher's **Edition** shows it).

The FAGDec step works the same way with `ux0:patch/PCSG00953/eboot.bin`. Each edition's game program has its
edition built in, so never copy the standard edition's `eboot.bin` into `ux0:rePatch/PCSG00953/` (or the other
way round): the game would turn into the other edition.

The paid "Extra Add-on Pack" DLC (15 more songs) is audio only; its song names are translated by the patch.

### Real PS Vita

**1. Copy the decrypted update files to your PC (VitaShell, over FTP)**

1. In VitaShell go to `ux0:patch/PCSG00947/` (the update), press △ and choose **Open decrypted**.
2. Press SELECT to start FTP, and copy the folder `patch/data` from there to a PC folder. Only three files in it
   are needed: `pack.idx`, `data.apk` and `data_rom.apk` (about 125 MB together; you can skip `field.apk`).

USB mode gives the still-encrypted files, so use FTP (or copy the files to another place on the Vita with
VitaShell first, then over USB). The game folder `ux0:app/PCSG00947/` is not needed.

**Recommended: the game program (eboot) with FAGDec.** The pause menu during missions, the terrain names in
mission info and the set-bonus levels are built into the game program, not the data files. Without this step they
stay Japanese; everything else is still patched.

1. Open FAGDec, select the game and press ✕.
2. Select the **update** eboot, `ux0:patch/PCSG00947/eboot.bin`, and press ✕.
3. Copy the `eboot.bin.elf` and `self_auth.bin` it made (in `ux0:FAGDec/patch/PCSG00947/`) to your PC.
   rePatch needs `self_auth.bin` next to the patched eboot: without it, DLC in `ux0:reAddcont` doesn't load.

**2. Patch**

1. Open the **[web patcher](https://irxd.github.io/macross-vita-en/)** in Chrome or Edge.
2. Choose the folder with the update files under **Update 1.02 files**. If you made `eboot.bin.elf`, choose it
   and `self_auth.bin` (select both) under **Game program (eboot)**.
3. Press **Patch**. You get a `rePatch` folder (or a zip with it). Nothing is uploaded.

**3. Copy to the Vita**

Copy the `rePatch` folder to `ux0:` so the files end up in `ux0:rePatch/PCSG00947/patch/data/` (and
`ux0:rePatch/PCSG00947/eboot.bin` and `self_auth.bin` if you patched the eboot). Start the game. Your files in `ux0:app` and
`ux0:patch` are not changed.

**4. Optional: English game name on the home screen**

1. Don't install or delete apps on the Vita until you've finished these steps.
2. With VitaShell, copy `ur0:shell/db/app.db` to your PC. Keep this file as a backup.
3. In the web patcher, choose it under **Optional: English game name**. It saves a new `app.db`.
4. Copy the new `app.db` to `ur0:shell/db/app.db`, replacing it, and restart the Vita.

(Without the web patcher: `python tools/rename_title.py app.db`, from the release zip.)

### Manual install

1. Download `macross-delta-scramble-en-<version>.zip` from
   [Releases](https://github.com/irxd/macross-vita-en/releases) and unzip it.
2. Install [Python](https://www.python.org/downloads/) 3.8 or newer.
3. In the unzipped folder, run (with your own paths from step 1 above):

   ```
   python tools\apply_patches.py "C:\path\to\update" "C:\path\to\eboot.bin.elf" --out out
   ```

   The update path can be the decrypted `ux0:patch/PCSG00947` folder, its `patch/data` folder, or any folder
   holding the three files. Leave out the `eboot.bin.elf` path if you don't have it; keep `self_auth.bin` next to
   it (it's copied next to the patched `eboot.bin`).

   It finds each file by its name and checksum, patches it, and writes `out\rePatch\PCSG00947\...`
   (Sound Edition: add `--title PCSG00953` for `out\rePatch\PCSG00953\...`).
   No other tools are needed (the xdelta patches are applied by the script itself; `xdelta3 -d` works too).
4. Copy `out\rePatch` to `ux0:` on the Vita.

### Updating to a new patch version

Patch your **original** files again and replace the files in `ux0:rePatch/PCSG00947/` (or `PCSG00953`).

### Removing the patch

Delete `ux0:rePatch/PCSG00947/` (or `PCSG00953`). If you changed `app.db`, copy your backup back to `ur0:shell/db/app.db` and
restart the Vita.

## Known issues

- First test release, tested on a real PS Vita but not played through. Some lines may overflow their text box;
  please report them with a screenshot.
- Without the FAGDec `eboot.bin.elf`, the pause menu and a few labels stay Japanese.
- Made for and tested on a real PS Vita. Playing on an emulator such as Vita3K is untested (it may well work).
- DLC disappearing with the patched eboot (Rune Pika Sound Edition, fixed in 0.2.3): make sure
  `ux0:rePatch/<title ID>/` has `self_auth.bin` next to `eboot.bin`. Without it, DLC in `ux0:reAddcont` fails and
  hides the installed DLC too.

## Screenshots

All taken on a real PS Vita.

<table>
<tr><td><img src="docs/screenshots/01-top-menu.png" alt="Top menu"><br><sub>Top menu</sub></td><td><img src="docs/screenshots/09-mission-select.png" alt="Mission select"><br><sub>Mission select</sub></td><td><img src="docs/screenshots/03-hangar-skills.png" alt="Hangar, pilot skills"><br><sub>Hangar, pilot skills</sub></td></tr>
<tr><td><img src="docs/screenshots/02-story-intro.png" alt="Story intro"><br><sub>Story intro</sub></td><td><img src="docs/screenshots/04-briefing.png" alt="Briefing"><br><sub>Briefing</sub></td><td><img src="docs/screenshots/05-enemies-appeared.png" alt="Operator banner"><br><sub>Operator banner</sub></td></tr>
<tr><td><img src="docs/screenshots/08-battle.png" alt="Battle HUD"><br><sub>Battle HUD</sub></td><td><img src="docs/screenshots/06-operator-banner.png" alt="Allies spotted"><br><sub>Allies spotted</sub></td><td><img src="docs/screenshots/07-hud-warning.png" alt="Warning"><br><sub>Warning</sub></td></tr>
</table>

---

# For developers

## No game data here

The repository holds only tools, scripts and translations. `.gitignore` is an allow-list, and `dump/`,
`decrypted/`, `extracted/`, `build/` and `release/` stay local. Translation files (`text/gop/*.json`,
`text/eboot.json`) contain no Japanese game text: each key is the first 10 hex digits of the SHA-1 of the Japanese
line, each value is the English. The release contains only xdelta patches.

## Formats

Details are in [PLAN.md](PLAN.md) ("Findings"). In short (Artdink engine, shared with *Sword Art Online: Lost
Song*):

- **Archives:** `data/pack.idx` indexes `data.apk`, `data_rom.apk` and `field.apk` (Artdink `ENDILTLE` chunk files:
  PACKHEDR, PACKTOC file tree, PACKFSLS bundles, GENESTRT names; files are zlib). Update 1.02 has its own set in
  `patch/data/` that overrides the game's files by path, so the patch is built on the update's set.
  `tools/apk.py` reads it, `tools/apkbuild.py` writes it (changed files and bundles are appended, so the patched
  archives keep the original data and the patches stay small).
- **Text:** 28 GOP tables `data/gop/text/ja/gop_text_*.gop` (UTF-8 strings in GENESTRT, referenced by index),
  `tools/gop.py`, `tools/build_text.py`. The tables are written to every place the game reads them from (the
  update's TOC, its `resident` bundle and two base-game bundles). Codes such as `#i{RR}` (button icons),
  `#C{r,g,b}` (colour) and `%d` / `%1%` are kept.
- **Font:** big-endian BFNT (`multibyte_a.abf` + GXT atlas) with proportional ASCII; `tools/font.py` scales the
  Latin glyphs down in place.
- **Images:** GXT textures (`tools/gxt.py`, `tools/dxt.py`), UI layouts `.ark` (`tools/ark.py`); English images are
  built by `tools/build_images.py`.
- **Eboot:** a few strings in the ARM rodata, replaced in place by `tools/build_eboot.py` (`text/eboot.json`), written
  as a fake-signed SELF (`tools/fself.py`) for `ux0:rePatch/PCSG00947/eboot.bin`.
- No movies; the DLC are unlock keys only.

## Building

See [CLAUDE.md](CLAUDE.md) for the local data layout and [PLAN.md](PLAN.md) for the status.

```
python -P -X utf8 tools/build_patch.py    # text, font, images -> build/rePatch/PCSG00947/patch/data/
python -P tools/build_eboot.py            # eboot strings (text/eboot.json) -> build/rePatch/PCSG00947/eboot.bin
python -P scripts/make_release.py 0.2.3   # both, then xdelta patches -> release/ and docs/patcher/patches/
```

`make_release.py` needs `xdelta3`, the decrypted game and update (`scripts/decrypt_vita.ps1`) and FAGDec's 1.02
`eboot.bin.elf` + `self_auth.bin` in `dump/eboot/patch/PCSG00947/`. It makes one patch per changed file against the
1.02 original, checks that each patch recreates the file exactly, and writes `manifest.json` (source path, size,
SHA-1 → target path, size, SHA-1) for the web patcher and `apply_patches.py`. It also writes a
`-rePatch-LOCAL-ONLY.zip` of the patched files for your own testing: it contains game data, so never publish it.

The web patcher (`docs/`) runs entirely in the browser: `patcher/vcdiff.js` applies the xdelta (VCDIFF) patches,
`patcher/zip.js` writes the zip, `patcher/title.js` edits `app.db` / `param.sfo`. To publish it, commit
`docs/patcher/patches/` from a release build (it is git-ignored, so `git add -f`) and serve `docs/` with GitHub
Pages.

## Layout

```
tools/      format tools and builders (apk, apkbuild, gop, build_text, font, gxt, dxt, ark, build_images,
            build_patch, build_eboot, fself, build_sfo, rename_title)
scripts/    decrypt_vita.ps1, vita3k_install.py / vita3k_drive.ps1 (quick checks during development only), make_release.py,
            apply_patches.py (player tool, shipped in the release zip)
text/       gop/<table>.json and eboot.json (sha1 key -> English), GLOSSARY.md (translation guide and names)
docs/       web patcher (GitHub Pages)
```

## Credits

- Translation and tools: this project
- Names: the official English romanization of the *Macross Delta* anime
- Tools used: VitaShell, rePatch, FAGDec, psvpfsparser, Vita3K (development checks), xdelta3, capstone, Pillow
- Release pipeline and web patcher adapted from the author's
  [Battride War Genesis](https://github.com/irxd/battride-vita-en) and
  [Shin Gundam Musou](https://github.com/irxd/shin-gundam-musou-en) English patches

This is an unofficial fan project and is not affiliated with Bandai Namco, Artdink, Big West or Satelight.

## License

The code in this repository (tools and scripts) is released under the [MIT License](LICENSE).

The license does not cover the game or anything taken from it. *Macross Delta Scramble*, including its text,
graphics and code, belongs to its owners (©2015 ビックウエスト, Bandai Namco Entertainment, Artdink). The release
patches are meant only for use with a copy of the game you own.
