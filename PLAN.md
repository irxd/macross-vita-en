# Plan: Macross Delta Scramble English patch

Status: **Phase 0, set-up** (2026-11-21). Research done and repo created. No game files are here yet. Next: the
user provides the dump, then Phase 1.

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
- A **free "second half of the anime" DLC** came out on 2016-11-30. It's unclear whether it ships as an update or
  as add-on content (addcont). Check the dump, since this decides whether a DLC pipeline is needed.
- There is at least one update: the guide mentions a 100,000-credit one-time bonus for updating.
- Mission structure: 3 Extra tutorials, then the Chaos route, then the Windermere route (after 2 Chaos missions).
  There are 4 custom pilots (Hans Schwalm, Fan Vernalotte, Victor Harmstadt, Dominic Udetto) and Hangar, Shop,
  TP tuning, support units and Armored Packs.
- The player name entry uses the Japanese keyboard. The Vita IME can type Latin letters already, so this probably
  needs no work.

## Phases

### Phase 0: Set-up
- [x] Research, CLAUDE.md, PLAN.md, allow-list `.gitignore`, `scripts/decrypt_vita.ps1` (PCSG00947)
- [ ] User: dump the game, the update and any DLC with NoNpDrm, putting them in `dump/app|patch|addcont/PCSG00947/`
- [ ] User: FAGDec `eboot.bin.elf` + `self_auth.bin` for each game version into `eboot/<version>/`

### Phase 1: Get at the data
- [ ] Confirm the title ID, version numbers and region from `param.sfo` (app and patch)
- [ ] Decrypt the game, update and DLC (`scripts/decrypt_vita.ps1`) and list the files the update replaces (build from
      the newest version of each file)
- [ ] Find the archive formats (check for CRI CPK/AFS2/USM first, since Artdink often uses CRIWARE, then custom
      containers). Write `tools/<format>.py` with byte-identical round-trip tests
- [ ] Repacked archive loads in Vita3K (`scripts/vita3k_install.py` from Battride)
- [ ] Load the eboot ELF (pyelftools/capstone) and find the file-loading and text-drawing code

### Phase 2: Text formats
- [ ] Find every text container: encoding (UTF-8, Shift-JIS or UTF-16), control codes (colour, button icons,
      name variables, `%d`/`%s`), line breaks
- [ ] Full string dump (`extracted/string_dump.txt`, local) with counts by category (UI, mission, story, items)
- [ ] Text kept in the eboot rodata (as in Battride): list it and plan in-place replacement

### Phase 3: Font and display
- [ ] Find out whether the font has proportional ASCII. If it doesn't, patch the font metrics, or add eboot hooks as in
      Shin Gundam Musou (`build_font.py`)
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

### Phase 5: Images and movies
- [ ] Find the texture format (GXT or Artdink's own), decode and encode it (reuse `gxt.py`/`dxt.py` if it's GXT)
- [ ] Boot notice, title screen, YES/NO, menu headers, mission cut-ins, HUD labels, result screens
- [ ] Movies: find any burned-in subtitles and the movie format (USM or MP4), and re-render them as in Battride if needed

### Phase 5b: Text in the eboot
- [ ] In-place rodata replacement + fself (`build_eboot.py`, `fself.py` from Battride)

### Phase 6: DLC
- [ ] Depends on Phase 1. If the DLC is addcont, reuse the Shin Gundam Musou approach (`decrypt_dlc.py`, and an
      eboot redirect if reAddcont fails on hardware)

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
