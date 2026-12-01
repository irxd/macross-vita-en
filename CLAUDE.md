# Macross Delta Scramble (PS Vita): English patch

Fan translation patch for マクロスΔスクランブル (Macross Δ Scramble / Macross Delta Scramble), PS Vita, Japan only.
Developer: **Artdink**. Publisher: Bandai Namco. Released 2016-10-20. Title ID **PCSG00947** (from fan databases;
confirm it against the dump's `param.sfo`).

The roadmap and current status are in [PLAN.md](PLAN.md). Update it when a phase or finding changes.

## Template projects

The user has finished two Vita patches. Reuse their **structure and release pipeline**, not their format tools:

- `D:\Personal\battride-vita-en` (Kamen Rider Battride War Sousei, PCSG00675) is the closest model: a **new
  translation** with no official English to port, just like this game. Copy from it: `scripts/decrypt_vita.ps1`
  (already here), `scripts/vita3k_install.py`, `scripts/vita3k_drive.ps1`, `scripts/make_release.py`,
  `scripts/apply_patches.py`, `tools/fself.py`, `tools/unfself.py`, `tools/build_sfo.py`, `tools/rename_title.py`,
  `tools/gxt.py`, `tools/dxt.py`, `tools/build_eboot.py` (in-place rodata strings), `tools/build_movies.py`
  (subtitles burned over movies), and the web patcher in `docs/`.
- `D:\Personal\shin-gundam-musou-en` (PCSG00278) has the eboot hook approach (keystone, proportional font, word
  wrap, text scale) in `tools/build_font.py` and `tools/re/`, and the DLC handling (`tools/decrypt_dlc.py`,
  DLC redirect in the eboot).

Their format tools (FPK2/STA for Eighting, LINKDATA/G1T for Koei Tecmo) do **not** apply. Artdink's formats are
new work. Only copy a tool when a phase needs it, and change the title ID, names and paths.

## Hard rules

- **Never commit game data.** `.gitignore` is an allow-list. Add new source paths to it explicitly. `dump/`,
  `decrypted/`, `extracted/`, `eboot/`, `build/` and `release/` stay local.
- Translation files store **no Japanese game text**: key = first 10 hex digits of sha1(Japanese UTF-8),
  value = English (same as both earlier projects).
- Commit often with semantic messages: `feat(scope): …`, `fix: …`, `docs: …`, `chore: …`, `refactor: …`.
  Expected scopes: `text`, `archive`, `font`, `eboot`, `images`, `movies`, `dlc`, `release`, `web`.
- Run Python with `python -P` (no script-dir imports, but user site-packages with
  capstone/keystone/unicorn/pyelftools/Pillow stay available; `-I` hides them).
  Put throwaway scripts in the scratchpad, not in the repo.

## Rune Pika Sound Edition (PCSG00953)

Same content as PCSG00947 (text, images, fonts), but not the same bytes: its game and update
(`dump/[PSV][PCSG00953] ...[V1.02][4DLC]/`, decrypted to `decrypted/app|patch/PCSG00953`) differ in compiled shaders
(`data/mtfx`) and add `bgm_premium_edition.acb` and its audio. So each edition is built on its own files
(`build_patch.py --title PCSG00953`) and gets its own patches (make_release per title, manifest `titleIds`). The
**edition is built into the eboot**: IsSoundEdition() (0x8146c4e8 in the 1.02 ELF) returns 0 in PCSG00947's. It picks the
`all_limited` title layout (Sound Edition strip in `title/logo.gxt`, kept in Japanese by choice), the premium songs
and `ending_limited.ark`. So each edition's eboot patch starts from its own FAGDec ELF
(`dump/eboot/patch/PCSG00953/`, a separate build: IsSoundEdition() at 0x8146c504 returns 1; the strings are found
by hash). `build_eboot.py --title PCSG00953` checks the flag (and sets it if given PCSG00947's ELF). Vita3K:
`vita3k_install.py --title PCSG00953 --base [--original-eboot]`.

DLC with the patched eboot (fixed in 0.2.3): rePatch gives a replaced eboot the capabilities of the `self_auth.bin`
next to it (rePatch-reDux0 `ksceSblAuthMgrAuthHeaderForKernel` hook), so `self_auth.bin` (FAGDec) is shipped next to
`eboot.bin` (no-op patch, origin `eboot`). The fself also keeps the official SELF's NPDRM info (content ID), app
version and minimum firmware (`fself.official_info`): the Sound Edition's DLC sits under PCSG00947.

## Local data (not in git)

```
dump/app/PCSG00947/        game 1.00, encrypted (NoNpDrm, with sce_sys/package/work.bin)
dump/patch/PCSG00947/      update 1.02, encrypted (uses the game's key)
dump/addcont/PCSG00947/    3 DLC (unlock keys only), licenses in dump/license/PCSG00947/<DLC>/*.rif
dump/eboot/app|patch/PCSG00947/   FAGDec eboot.bin.elf + self_auth.bin for 1.00 and 1.02 (same for PCSG00953)
decrypted/app|patch|addcont/...   output of scripts/decrypt_vita.ps1 (psvpfsparser)
extracted/app|patch/       files from the TOC (tools/apk.py extract), extracted/*_sub/<bundle>/ bundles
```

Decrypt: `powershell -ExecutionPolicy Bypass -File scripts\decrypt_vita.ps1 -Parser "D:\Personal\release_win64_7\psvpfsparser.exe"`
(needs internet: F00D key service cma.henkaku.xyz).

`eboot.bin` stays an encrypted SELF after decryption. Its ELF comes from FAGDec on the Vita (`eboot.bin.elf`), or
from Vita3K's ELF dumping.

## What we know about the formats

Details are in PLAN.md "Findings". In short: Artdink engine (shared with SAO: Lost Song). Data is in
`data/pack.idx` + `data.apk`/`data_rom.apk`/`field.apk`; update 1.02 has its own set in `patch/data/` that
overrides by path (**build from 1.02**). `tools/apk.py` reads the TOC and the PACKFSHD bundles inside `data.apk`
(`resident` holds the font). Text is in GOP tables `data/gop/text/ja/gop_text_*.gop` (UTF-8 in GENESTRT,
referenced by index). Mission scripts are plain Lua. Font is big-endian BFNT with proportional ASCII. No movies.
DLC are unlock keys only.

## Build and test

```
python -P -X utf8 tools/build_text.py dump      # source strings -> extracted/text_dump.json (local)
python -P -X utf8 tools/build_text.py stats     # translated/missing per table, LINES = box overflow
python -P -X utf8 tools/build_images.py --preview <dir>     # texture edits as PNG
python -P -X utf8 tools/build_patch.py          # -> build/rePatch/PCSG00947/patch/data/{pack.idx,data.apk,data_rom.apk}
python -P -X utf8 tools/build_eboot.py          # text/eboot.json -> build/rePatch/PCSG00947/eboot.bin (fself)
python -P -X utf8 scripts/make_release.py 0.2.3  # all builds + xdelta patches -> release/, docs/patcher/patches/
python -P scripts/vita3k_install.py             # copy the build into Vita3K (--base --dlc first time, --original undo)
powershell -ExecutionPolicy Bypass -File scripts\vita3k_drive.ps1 -Exe C:\Users\krism\Downloads\Vita\vita3k\Vita3K.exe -Out <prefix> -Steps "w58 k:C w8 ..."
```

Pipeline: `apkbuild.write_update()` appends changed files to the update's data_rom.apk (adding missing paths to
its tree), rebuilds/adds every data.apk bundle that holds a changed file, and regenerates pack.idx. Text:
`build_text.py` (GENESTRT strings by sha1, word wrap to the Japanese box width with the patched font). Font:
`font.py` (Latin glyphs at 80%). Images: `build_images.py` + `images_ui.py` (ARK sprite boxes via `ark.py`,
`imagetext.py` rendering, touched DXT blocks re-encoded). Eboot: `build_eboot.py` replaces rodata strings in
place in `dump/eboot/patch/PCSG00947/eboot.bin.elf` (not `eboot/` as in Battride) and wraps it with `fself.py`.
`release/*-rePatch-LOCAL-ONLY.zip` holds game data: never publish it. The xdelta patches must not carry unchanged
game files either: build_patch writes only files whose bytes really change, base-game bundles are added with only
their changed files, and `tools/check_leaks.py` (run by make_release) fails the release otherwise.

## Translation

- No official English release of this game exists (Macross games stayed Japan-only for years because of overseas
  licensing). Every line is a new translation, done by Claude. The user tests on hardware and reports overflow.
- Names follow the anime's established English romanization (see text/GLOSSARY.md, which also has the format rules): Hayate Immelmann,
  Freyja Wion, Mirage Farina Jenius, Walküre, Delta Flight, Chaos, Windermere, Aerial Knights, VF-31 Siegfried,
  Sv-262 Draken III, and so on. Keep text/GLOSSARY.md up to date when a name is decided.
- The red-shoulders blog's 2016 player guide (screenshot translations of the menus, missions, shop, aircraft) is
  a reference for terms, not a source of text.

## Environment notes

- Windows. Bash tool is Git Bash (no `strings`; use Python). Python 3.13.
- Printing Japanese: use `python -P -X utf8`.
- Bash heredocs mangle backslashes in Python code (`'\\'` breaks); use `chr(92)`/pathlib or a script file.
- `xdelta3.exe` is in `D:\Personal\shin-gundam-musou-en\tools\bin\`. psvpfsparser is in `D:\Personal\release_win64_7\`.
