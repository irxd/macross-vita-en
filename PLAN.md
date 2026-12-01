# Plan: Macross Delta Scramble English patch

Status: **v0.2.3, test release** (2026-12-02). The full pipeline works: `tools/build_patch.py` writes
patched update archives with English text and smaller Latin glyphs, for both editions (PCSG00947, PCSG00953). All game text is translated (2,068 strings; common, menu, item,
result, system, mission, skill, story...). Menu, hangar, shop, options, result, HUD and operator textures are English. Eboot strings and the release
pipeline (xdelta, web patcher, README) are done; both editions tested on a real Vita. Next: play-through review.

## Goal

A full English patch for the Vita version (PCSG00947, latest update): menus, help, items, aircraft and pilot data,
story and mission dialogue, and the images and movies that have text. It's delivered the same way as the
Shin Gundam Musou and Battride War patches: a rePatch folder, xdelta patches, a browser web patcher and an
optional English home-screen name.

## Starting point

| Source | What it gives us |
|---|---|
| Official English release | **None.** The game came out only in Japan, on Vita only. Every line needs a new translation. |
| Earlier fan patches | **None found** (searched GameBrew, GBAtemp, Reddit, GitHub, ROMhacking). |
| red-shoulders blog, Nov 2016 (10 posts) | A player's guide made from edited screenshots: menus, characters and story, aircraft, missions, shop items, secrets. **Terminology reference only.** |
| Macross Delta anime and the Macross wiki | Established English spellings of characters, units, places and mecha. |
| Earlier Artdink Macross games (PSP Ultimate/Triangle Frontier, PS3 Macross 30) | Same developer. Their archive formats might be related. Check them only if our formats are hard to crack. |
| `D:\Personal\battride-vita-en`, `D:\Personal\shin-gundam-musou-en` | The pipeline to reuse (see CLAUDE.md). |

Facts from research:
- Developer Artdink, publisher Bandai Namco, release 2016-10-20. The main story covers anime episodes 1-13.
- A **free "second half of the anime" DLC** came out on 2016-11-30: probably DLCPACKAGE000009 ("追加パック"),
  which is only an unlock key for content in the game/update (see Findings).
- Update 1.02 exists (the guide mentions a 100,000-credit one-time bonus for updating).
- Mission structure: 3 Extra tutorials, then the Chaos route, then the Windermere route (after 2 Chaos missions).
  There are 4 custom pilots (Hans Schwalm, Fan Vernalotte, Victor Harmstadt, Dominic Udetto) and Hangar, Shop,
  TP tuning, support units and Armored Packs.
- The player name entry uses the Japanese keyboard. The Vita IME can type Latin letters already, so this probably
  needs no work.

## Findings

- **Dump** (`dump/`): game 1.00 (`app`, NoNpDrm work.bin), update **1.02** (`patch`), 3 DLC (`addcont`, licenses as
  NoNpDrm `.rif` in `dump/license/`), FAGDec ELFs for both versions in `dump/eboot/app|patch/PCSG00947/`.
  All decrypt with `scripts/decrypt_vita.ps1`. The DLC folders copied from the Vita are Hidden+System (the script
  uses `-Force`).
- **DLC = unlock keys only.** Each holds just a 32-byte `keys_XX.dat`: two special-paint VF-31s (Mikumo, Freyja) and
  "追加パック" (the free second-half pack). Their content ships in the game/update, so there's **no DLC text work**.
- **Layout:** `data/pack.idx` + `data.apk` (38 MB), `data_rom.apk` (800 MB), `field.apk` (240 MB);
  `stream/bgm_voice_ja.cpk` + `se.awb` (CRI ADX2 audio, no text). `movie/` is empty: **no movie files**.
  The update has its own `patch/data/pack.idx` + apks (1,710 files, same `data/...` paths, which override the base;
  it also names an unshipped `debug_rom.apk` holding only test files) and `patch/stream/bgm_voice_ja_patch.cpk`.
  **Build from the update's files** wherever it has them.
- **APK format (solved for reading, `tools/apk.py`):** Artdink chunk files (`ENDILTLE` + `tag[8] u64 size` chunks).
  `pack.idx` = PACKHEDR per pack, PACKTOC (dir/file tree, 0x28-byte entries: offset, size, zlib size), PACKFSLS
  (bundles), GENESTRT (names). Files are zlib level 9 (`78 da`). Bundles (`boot`, `resident`, `systext`, `hud`,
  `event2d_ja`, `resident_battle`, …, inside `data.apk`; map packs inside `field.apk`) are PACKFSHD chunk files
  with full paths. Some bundled files duplicate TOC files (patch both); `data/font/*` exists **only** in `resident`.
  The engine is shared with Artdink's **Sword Art Online: Lost Song** (the font config still names `FONT_ID_SAO`,
  `sao_latin.abf`).
- **Text = 28 GOP tables** `data/gop/text/ja/gop_text_*.gop` (~750 KB). GOP is Artdink's data-table format: chunks
  `GOP GFIN`, `GOP GMET` (schema), `GOP GREC`, `GENESTRT` (UTF-8 strings, referenced by **index**), `GOP GDAT` (rows).
  Text rows are `TEXT_*` id → UTF-8 string, with `\n` breaks and `%1%` placeholders. About **3,740 unique Japanese
  strings**: talk 834, skill 458, mission 425, common 415, multi 414, mail 385, menu 192, talk_main 138, item 99,
  result 95, system 79, adv 59, story 55, … The update changes 8 of them (common, item, menu, mission, result, skill,
  story, worldmap): build from the 1.02 versions. Since strings are referenced by index, the GENESTRT can be rebuilt
  with new strings (to verify in Phase 2).
- **Voice captions:** `gop_text_caption.gop` maps ~3,700 voice ids (`CV_DE_HAY_BTL_00010`…) to text, but almost
  all are a single space: the Japanese game shows **no subtitles for battle/mission voices**. Mission scripts
  (`data/script/*.lua`, **plain UTF-8 Lua source**) call `EQVoice("FRI_ARA", {40010}, …)` and carry the Japanese line
  as a comment (`-- よし、歌が効いてきた！`). Possible stretch goal: English subtitles from those comments, if the
  caption display works when filled (test in Vita3K).
- **Font:** `data/font/multibyte_a.abf` + `multibyte_a_0.gxt` (and `_c`, `hud_latin`, `sao_latin`, `debug_ascii`).
  BFNT, **big-endian** (`ENDIBIGE`), 7,144 glyphs in BFNTCBLK, 32-byte records: u32 codepoint, u16 x, y, w, h,
  x-offset, y-offset, advance, line height. **ASCII is already proportional** (A=17, i=6, space=12, full-width
  space=24), so English should render without font hacks.
- Other formats seen: textures are GXT (`.gxt`, 3,000+), UI layouts `.ark`, 2D portraits `.2dc`, unit placement
  `data/locate/*.csv` (Shift-JIS, no player text), gop data tables `data/gop/*.gop` (also hold names: check for
  display names outside `text/`), sound `.acb/.acf`.

## Phases

### Phase 0: Set-up
- [x] Research, CLAUDE.md, PLAN.md, allow-list `.gitignore`, `scripts/decrypt_vita.ps1` (PCSG00947)
- [x] User: dump of the game, update 1.02, 3 DLC, licenses and FAGDec ELFs in `dump/`

### Phase 1: Get at the data
- [x] Title ID, versions: PCSG00947, app 01.00, update 01.02
- [x] Decrypt the game, update and DLC (`scripts/decrypt_vita.ps1`)
- [x] Read the APK index, files and bundles (`tools/apk.py list|extract|subextract`)
- [x] APK writer (`tools/apkbuild.py`): rebuilds the update's pack.idx, data_rom.apk (changed files appended, missing
      paths added to its tree) and data.apk (rebuilt or added bundles appended, FSLS MD5 updated). Byte-identical
      round trip without changes; all bundles, GOP/ARK files and string tables round-trip exactly
- [x] Repacked archives load in Vita3K: the PACKHEDR hashes are not checked (kept unchanged anyway)
- [x] Vita3K: `scripts/vita3k_install.py [--base --dlc | --original]`, `scripts/vita3k_drive.ps1` (Vita3K at
      `C:\Users\krism\Downloads\Vita\vita3k\Vita3K.exe`; title screen at ~55 s; Circle = `C` confirms, Cross goes
      back; don't press C on name fields in the pilot setup)

### Phase 2: Text formats
- [x] Text container: GOP `gop_text_*.gop`, UTF-8, `\n`, `%1%`/printf placeholders, `#i{RR}` button icons,
      `#C{r,g,b}...#C{}` colour (`tools/gop.py`; strings referenced by index, GENESTRT rebuilt)
- [x] Text copies: TOC (data_rom.apk), the update's `resident` bundle (all 28 tables) and the base game's `systext`
      and `battle_text_gop` bundles; `build_patch.py` writes all of them
- [x] Dump for translating: `python -P -X utf8 tools/build_text.py dump` -> `extracted/text_dump.json` (local)
- [x] Tables `mail`, `talk`, `talk_main`, `multi`, `adv*` are unused SAO: Lost Song leftovers (skipped)
- [x] Non-text GOPs only hold internal labels (debug mission names, SAO sword types)
- [x] Eboot rodata: mostly debug messages and CSV headers; 13 display strings translated (Phase 5b)
- [ ] Event scenes (`data/event2d`, `.ark`): their text (operator screens) seems to be images

### Phase 3: Font and display
- [x] `tools/font.py`: Latin glyphs (ASCII, Latin-1, quotes, ellipsis) of multibyte_a/_c scaled to 80% in place
      in the DXT5 atlas (records: tight rect, y-offset to glyph top, baseline 34), space advance 6. Kana/kanji
      unchanged. Checked in Vita3K: legible, sits on the Japanese baseline
- [x] Word wrap to the Japanese box width (widest Japanese line, measured with the patched font) and `LINES`
      overflow report (`build_text.py stats`). One-line Japanese strings are labels and aren't wrapped
- [x] English renders in Vita3K (top menu dialog, help line, button bar)
- [ ] Glyphs missing from the font: en/em dash, backslash, `~`, `ā` (avoid them)

### Phase 4: Translation (`text/gop/*.json`, sha1 keys; guide and glossary in `text/GLOSSARY.md`)
- [x] Glossary: factions, terms, all characters, mecha, songs
- [x] common (names, aircraft, packs, weapons, songs), menu, menu_vita, item (bios), result, system, system_vita
- [x] mission (names, objectives, briefings), skill, story, battle_vita, caption, worldmap, create_chara: 2,068 strings in total; the rest are test strings and the unused SAO tables
- [ ] Review pass on device
- [ ] Stretch goal, voice subtitles: mission/battle dialogue is voice-only (gop_text_caption maps ~7,500 voice ids
      `CV_<who>_BTL_<n>` to a single space; the Japanese game shows no subtitles). Lua `EQVoice("FRI_ARA", {40010})`
      calls map to `CV_DE_ARA_BTL_40010`, but only 310 calls match caption ids and ~50 have a transcript in their
      comment (`extracted/voice_lines.json`, local). Full subtitles would need the voice clips
      (`stream/bgm_voice_ja.cpk`, CRI) transcribed. First test whether a filled caption is shown at all.

### Phase 5: Images
- [x] Textures are GXT (`tools/gxt.py`, `tools/dxt.py` from Battride); PNG dump in `extracted/png` (local)
- [x] Layouts are `.ark` (`tools/ark.py`; sprite entries are 0x40 or 0x30 bytes, size stored in TXOS)
- [x] English textures (`tools/build_images.py`, `tools/images_ui.py`): topmenu, dialog, dialog_result,
      camp_select, hangar_00, hangar_graph(_00), list_select (both copies), mission, initial_setting/making,
      result/making, result_01, option_menu_00, option_keyconfig_00, shop_00, common_window, event2d ope_demo,
      ope_top, ope_w207, hud_00, title_copyrights. Checked in Vita3K: title, mission, hangar, shop, options, key
      config, HUD, pause; result screens, pilot-setup CONFIRM and operator banners only in preview
- [x] Result popups (`dialog/dialog_result.gxt` = texture 2 of dialog_result.ark: First Clear Bonus, Level Up!,
      stat names, Credits; the button words of that ARK are texture 0 = dialog.gxt). Boot notices used by the eboot:
      `menu/title/ja/boot00.gxt` (anti-piracy, 2048x1024 swizzled U8U8U8) and `boot06.gxt` (auto-save, linear
      U8U8U8); checked in Vita3K, result popups checked on a real Vita (2026-11-21)
- [x] GXT type 0xA0000000 = non-power-of-two swizzle (Morton order padded to pow2); re-encoding keeps lower mips
- [x] Ending credits kept Japanese by choice (user, 2026-11-28). The English version stays opt-in:
      `build_patch.py --credits` (`tools/build_ending.py`, `text/ending_staff.json`, `text/ending_cast.json`): the 10
      textures that ending.ark/ending_limited.ark use (staff_0-2, cast_a-c, music_normal/run0/run1/dlc). Text
      blocks found automatically and redrawn in place (Segoe UI Bold, symbol fallback for the star); names
      romanized given-name first. Some readings are guesses (listed in the agents' notes); fix on report
- [ ] Still Japanese: `result/result.gxt` and
      `event2d/ope29.gxt` (no ARK uses them, probably unused); ope_w207 lower mips
- [ ] Skipped as unused: other `data/menu/title/ja/*` (SAO leftovers; the eboot loads only boot00/01/03/04/06), dummy_text_001, top_menu_dummy, mission_title
- [x] Movies: none (empty `movie/`)

### Phase 5b: Text in the eboot
- [x] In-place rodata replacement + fself (`tools/build_eboot.py`, `text/eboot.json`, ELF from
      `dump/eboot/patch/PCSG00947/eboot.bin.elf`). Code loads string addresses with movw/movt pairs; each of the 13
      strings has one reference: pause menu (Back to Game, Quit Mission), mission terrain names (Space, Air,
      Ground and pairs), set-bonus levels 小/中/大 -> `+`/`++`/`+++` (3-byte slots), empty weapon slot (Not Set)
- [x] Skipped: ~280 debug/assert messages, `<...>` CSV headers, CSV keywords 撤退/残存/フェードイン, fatal error
- [ ] Check on device that the pause menu, terrain and set-bonus strings show where expected

### Phase 6: DLC
- [x] DLC = unlock keys only (`keys_XX.dat`); content is in the game/update. No DLC pipeline needed.

### Phase 7: Release
- [x] `scripts/make_release.py <ver>` (build, xdelta with round-trip check, zips, copy to `docs/patcher/patches/`),
      `scripts/apply_patches.py`, web patcher (`docs/`, inputs: update 1.02 files + optional eboot), README
- [x] English game name "Macross Delta Scramble" (`tools/rename_title.py`, `tools/build_sfo.py`)
- [x] v0.1.0 builds: 4 patches, 5.1 MB; apply_patches output byte-identical to `build/` (never published)
- [x] v0.2.0 (2026-11-29): both editions, 8 patches (12.9 MB); ending credits kept Japanese
- [x] v0.2.1 (2026-12-01): the patches no longer carry unchanged game files. Before, the base-game bundles the
      update lacks (`hud`, `systext`, `battle_text_gop`) were added whole, and 13 untranslated text tables were
      copied into the update TOC: 22 unchanged files (~880 KB) went into the xdelta patches as literal data. Now
      only really changed files are written, and added base bundles hold only their changed files (the rest stays
      in the base game; Vita3K mission: full HUD incl. anti-missile gauge). `tools/check_leaks.py` (run by
      make_release) fails the release if any unchanged game file would be in a patch. 8 patches, 12.6 MB
- [x] v0.2.2 (2026-12-01): the Sound Edition logo strip (ルンピカ♪サウンドエディション in `title/logo.gxt`) is
      kept in Japanese (user's choice, like the main logo): the English strip edit was removed
- [x] v0.2.3 (2026-12-02): the Sound Edition's DLC (8 Extra missions, paid songs) disappeared with the patched
      eboot (Reddit report): the fake-signed SELF had an empty NPDRM info block, and without the content ID the
      system looks for DLC under PCSG00953 instead of PCSG00947 (param.sfo INSTALL_DIR_ADDCONT). build_eboot
      now copies the block, the app version (1.02) and the minimum firmware from the update's official eboot.bin.
      Second cause, found in rePatch's source: rePatch gives a replaced eboot the capabilities in the self_auth.bin
      next to it; without it, DLC in ux0:reAddcont (the 10 special-paint packs of the 953 dump) fails and hides the
      installed DLC too. self_auth.bin (FAGDec) is now part of the output (a no-op patch, 24 bytes): tested on
      hardware, missions and special paints both show
- [ ] Publish: `git add -f docs/patcher/patches`, GitHub repo + Pages (`irxd/macross-vita-en`), release zip
- [x] Hardware test: the rePatch build (data + eboot) boots and runs on a real Vita (2026-11-21)
- [x] Hardware test, Rune Pika Sound Edition (PCSG00953): its rePatch build (data + its own eboot) runs on a real
      Vita; Sound Edition title with the English strip, Custom Sound with the extra songs (2026-11-29)
- [x] Screenshots from a real Vita for the README
- [x] Rune Pika Sound Edition (PCSG00953): base game dump (2026-11-29, now in `dump/[PSV][PCSG00953] ...[V1.02][4DLC]/app`,
      decrypted to `decrypted/app/PCSG00953`): same data as PCSG00947 plus `bgm_premium_edition.acb` (+130 MB
      in bgm_voice_ja.cpk); 246 `data/mtfx` shaders differ by a few bytes (we never touch them)
- [x] The edition is built into the eboot: IsSoundEdition() at 0x8146c4e8 is `mov r0, #0; bx lr` in PCSG00947's
      1.02 ELF; callers pick the title layout (all_limited), premium BGM and ending_limited.ark. Vita3K
      (`vita3k_install.py --title PCSG00953`, PCSG00947's update data as a stand-in): with our eboot the Sound
      Edition shows the standard title; with the flag set to 1 (`build_eboot.py --title PCSG00953`) it shows the
      Sound Edition title with the English strip
- [x] Release: manifest entries carry `titleIds`; the eboot patch is PCSG00947-only, so the Sound Edition gets the
      data files only (patchers skip the eboot). `make_release` also builds `build/rePatch/PCSG00953` (same data,
      flagged eboot) for local tests. Rename tools: exact Sound Edition names (TITLE/STITLE from its param.sfo)
- [x] PCSG00953 update 1.02 (2026-11-29, `dump/[PSV][PCSG00953] ...[V1.02][4DLC]/patch/PCSG00953`, decrypted to
      `decrypted/patch/PCSG00953`): **not byte-identical** to PCSG00947's: 248 `data/mtfx` shaders differ and its
      `adx2` bundle adds `bgm_premium_edition.acb`; everything we translate is the same. So each edition gets its own
      patches (`build_patch.py --title`, make_release per title, patches/PCSG00953/...); patchers pick the edition
      from the files' checksums. Vita3K with its own encrypted 1.02 eboot + our data (`vita3k_install.py --title
      PCSG00953 --base --original-eboot`): Sound Edition title with the English strip, English menus
- [x] Paid DLC "エクストラ追加パック" (DLCPACKAGE000200, in that dump with reAddcont for PCSG00953): audio only
      (`bgm_dlc1.acb` + `dlc/stream/bgm_voice_ja_dlc.cpk`); its song names are in the update's text. Nothing to do
- [x] PCSG00953 eboot (2026-11-29, FAGDec, `dump/eboot/app|patch/PCSG00953/`): a separate build (addresses
      shift; IsSoundEdition() at 0x8146c504 returns 1), and all 13 eboot strings are found by hash. make_release
      adds its eboot patch; Vita3K: Sound Edition title with the English strip

## Glossary (draft; anime romanization)

| Japanese | English |
|---|---|
| マクロスΔ | Macross Delta |
| ハヤテ・インメルマン | Hayate Immelmann |
| フレイア・ヴィオン | Freyja Wion |
| ミラージュ・ファリーナ・ジーナス | Mirage Farina Jenius |
| アラド・メルダース | Arad Mölders |
| チャック・マスタング | Chuck Mustang |
| メッサー・イーレフェルト | Messer Ihlefeld |
| ワルキューレ | Walküre |
| 美雲・ギンヌメール | Mikumo Guynemer |
| カナメ・バッカニア | Kaname Buccaneer |
| マキナ・中島 | Makina Nakajima |
| レイナ・プラウラー | Reina Prowler |
| ケイオス | Chaos |
| デルタ小隊 | Delta Flight |
| ウィンダミア王国 | Kingdom of Windermere |
| 空中騎士団 | Aerial Knights |
| キース・エアロ・ウィンダミア | Keith Aero Windermere |
| ボーグ・コンファールト | Bogue Con-Vaart |
| ロイド・ブレーム | Roid Brehm |
| ハインツ・ネーリッヒ・ウィンダミア | Heinz Nerich Windermere |
| ヴァール | Var (Var Syndrome) |
| ラグナ | Ragna |
| VF-31 ジークフリード | VF-31 Siegfried |
| Sv-262 ドラケンIII | Sv-262 Draken III |
| マクロス・エリシオン | Macross Elysion |
| 歌 / 生体フォールド波 | song / bio-fold waves |

Check each spelling against the anime's official subtitles when a doubt comes up, and record the decisions here.

## Decisions

- Translation is done by Claude. The user tests on hardware and reports overflowing text.
- Same delivery as the earlier projects: rePatch, xdelta, web patcher, sha1-keyed JSON with no Japanese stored.
