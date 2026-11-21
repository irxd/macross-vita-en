# Plan: Macross Delta Scramble English patch

Status: **Phase 1, data access** (2026-11-21). The dump is decrypted, `tools/apk.py` reads every archive and bundle,
and the text, font and script formats are identified (see Findings). Next: the APK/GOP writers with round-trip tests,
then a test string in Vita3K.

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
- [ ] APK writer: rebuild the update's pack.idx + apks (or append changed files) and the `data.apk` bundles, with
      byte-identical round-trip tests
- [ ] Repacked archive loads in Vita3K (`scripts/vita3k_install.py` from Battride)
- [ ] Load the eboot ELF (pyelftools/capstone): does the loader check the PACKHEDR hashes?

### Phase 2: Text formats
- [x] Text container found: GOP `gop_text_*.gop`, UTF-8, `\n`, `%1%` placeholders
- [ ] `tools/gop.py`: GOP reader/writer (rebuild GENESTRT, round-trip test), map rows to `TEXT_*` ids
- [ ] Find control codes (colour, button icons) and the display names stored in non-text GOPs (pilots, aircraft)
- [ ] Full string dump (`extracted/string_dump.txt`, local) with counts by category
- [ ] Text in the eboot rodata (as in Battride): list it and plan in-place replacement
- [ ] Event scenes (`data/event2d`, `.ark`): where does their text come from?

### Phase 3: Font and display
- [x] Font has proportional ASCII (BFNT records, see Findings)
- [ ] Find the box widths and add word wrap and overflow reports (`LINES`/`WIDE`, as in Battride `build_text.py`)
- [ ] English test strings render in Vita3K

### Phase 4: Translation (`text/**/*.json`, sha1 keys)
- [ ] Glossary first (below): characters, units, mecha, weapons, places, game terms
- [ ] Menus, options, hangar, shop, tuning, pilot stats, help and tutorials
- [ ] Aircraft, weapons, pilots, support units and item descriptions
- [ ] Mission briefings, mission dialogue and battle chatter
- [ ] Story scenes, Chaos and Windermere routes, and the second-half DLC content
- [ ] Song titles (Walküre songs: use the official romanized/English titles)
- [ ] Review pass on device

### Phase 5: Images
- [ ] Textures are GXT: reuse `gxt.py`/`dxt.py` from Battride; layouts are `.ark` (find sprite rectangles)
- [ ] Boot notice, title screen, YES/NO, menu headers, mission cut-ins (`cutin`), HUD labels, result screens,
      `event2d_ja` bundle images
- [x] Movies: none (empty `movie/`)

### Phase 5b: Text in the eboot
- [ ] In-place rodata replacement + fself (`build_eboot.py`, `fself.py` from Battride)

### Phase 6: DLC
- [x] DLC = unlock keys only (`keys_XX.dat`); content is in the game/update. No DLC pipeline needed.

### Phase 7: Release
- [ ] `scripts/make_release.py`, `scripts/apply_patches.py`, web patcher (`docs/`), README with install steps
- [ ] Optional English game name (`tools/rename_title.py`, `tools/build_sfo.py`)
- [ ] Screenshots from a real Vita, and a hardware test of the install steps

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
