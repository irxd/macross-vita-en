# Translation guide and glossary

Translations live in `text/gop/<table>.json`: `{"<sha1(Japanese)[:10]>": "English", ...}`. The source dump with the
Japanese and the `TEXT_*` ids for context is `extracted/text_dump.json` (local, from
`python -P -X utf8 tools/build_text.py dump`). **Never put Japanese game text in the repo.**

## Which tables

Translate: `common`, `menu`, `menu_vita`, `item`, `skill`, `mission`, `mission_vita`, `result`, `system`,
`system_vita`, `story`, `battle`, `battle_vita`, `common_vita`, `create_chara`, `worldmap`, `caption`, `log`, `sq`.

Skip (unused leftovers from Sword Art Online: Lost Song, which shares the engine, or test text): `mail`, `talk`,
`talk_main`, `talk_sub`, `multi`, `adv`, `adv_main`, `adv_sub`. Inside the tables we translate, skip lines that
are obviously SAO leftovers or developer test strings (ダミー, テスト, 仮, 1234567890 rulers): leave them out of the
JSON.

## Format rules

- Keep every code exactly: button icons `#i{RR}` `#i{L1}` …, colour `#C{255,255,0}` … `#C{}`, printf `%s` `%d`
  `%3d`, numbered `%1%`. In a string that has printf codes (`%d`, `%s`) a literal percent sign is written `%%`
  (keep it as the source has it); elsewhere it's a plain `%`.
- `\n` is a hard line break. The build word-wraps each line to the width of the Japanese box, so you may write a
  long English sentence as one line. Keep the Japanese breaks only where they're structure (blank lines, lists,
  a title line, stat tables, "label\nvalue"). One-line Japanese strings are labels: they don't wrap, so keep the
  English about as wide as the Japanese (one Japanese character is about two English letters).
- The font has no en/em dash, backslash or `~`: use `-`, `...` or `…`, and `～` only if the source has it.
  It does have ü ö é ’ “ ” … ★ ☆ ♪ ∀ Θ × →.
- Full-width digits and letters (`１２３`, `ＶＲ`) become normal ASCII.
- `【…】` brackets in tutorial text become plain emphasis (keep the colour codes around them).
- Style: natural, concise game English (US spelling), menu help in the imperative/descriptive form
  ("Play a mission.", "Change your sortie squad."). Dialogue keeps each character's voice: Hayate casual, Mirage
  formal, Freyja cheerful with her Windermere twang (light touch: "Gori-gori!" stays as her catchphrase
  `ゴリゴリ`), Keith and the Aerial Knights stiff and knightly.

## Names

### Factions, places, terms

| Japanese | English |
|---|---|
| ケイオス | Chaos |
| デルタ小隊 | Delta Flight |
| ケイオスサイド / ウィンダミアサイド / エクストラサイド | Chaos Side / Windermere Side / Extra Side |
| ウィンダミア王国 / ウィンダミア軍 | Kingdom of Windermere / Windermere Army |
| 空中騎士団 | Aerial Knights |
| 近衛隊 | Royal Guard |
| 新統合軍 / 統合軍 | New U.N. Spacy / U.N. Spacy |
| アル・シャハル / アルシャハル軍 | Al Shahal / Al Shahal Army |
| ラグナ | Ragna |
| ヴォルドール | Voldor |
| ランドール | Randall |
| ワルキューレ | Walküre |
| ヴァール / ヴァールシンドローム | Var / Var Syndrome |
| 生体フォールド波 | bio-fold waves |
| 歌 | song |
| 星の歌 | Song of the Stars |
| 風の歌い手 | Wind Singer |
| ルン | Rune |
| プロトカルチャー | Protoculture |
| 遺跡 | ruins |
| マクロス・エリシオン | Macross Elysion |
| アイテール | Aether |
| グァンタナモ級宇宙空母 | Guantanamo-class space carrier |
| 遺跡戦艦 | Ruins Battleship |
| バルキリー | Valkyrie |
| ファイター / ガウォーク / バトロイド | Fighter / GERWALK / Battroid |
| ピンポイントバリア | pinpoint barrier |
| 反応弾 | reaction warhead |
| ガンポッド | gunpod |
| ゴースト | Ghost |
| ハンガー | Hangar |
| 出撃 | Sortie |
| 編成 / 部隊 | squad / formation |
| 僚機 | wingman |
| チューン / チューンレベル / デチューン | Tune / Tune Level / Detune |
| 設計図 | Blueprint |
| スキルボード | Skill Board |
| サポート / サポートスキル | Support / Support Skill |
| 親密度 (普通 / 友好 / 親密) | Affinity (Normal / Friendly / Close) |
| パイロット | pilot |
| 機体 | aircraft (unit when generic) |
| 兵装 | weapon |
| 射撃 / 格闘 / 機動 / 防御 / 集中 | Shooting / Melee / Mobility / Defense / Focus |
| スペシャルアタック | Special Attack |
| クレジット (C) | credits (C) |
| ミッション / サブミッション | Mission / Sub-mission |
| クロニクル / フリー | Chronicle / Free |
| 地形属性 (宇宙・空中・地上) | terrain (space / air / ground) |
| 陣営 | side |
| 決戦仕様 | Final Battle Spec |
| 〜機 (e.g. ハヤテ機) | "(Hayate)" in full names: "VF-31J Siegfried (Hayate)"; short names "VF-31J Hayate" |
| 30周年記念カラー / (30ｔｈ) | 30th Anniversary Colors / (30th) |
| 〜カラー | "… Colors" |

### Characters

| Japanese | English | | Japanese | English |
|---|---|---|---|---|
| ハヤテ・インメルマン | Hayate Immelmann | | 一条輝 | Hikaru Ichijyo |
| ミラージュ・ファリーナ・ジーナス | Mirage Farina Jenius | | リン・ミンメイ | Lynn Minmay |
| アラド・メルダース | Arad Mölders | | ロイ・フォッカー | Roy Focker |
| チャック・マスタング | Chuck Mustang | | マクシミリアン・ジーナス (マックス) | Maximilian Jenius (Max) |
| メッサー・イーレフェルト | Messer Ihlefeld | | ミリア・ファリーナ・ジーナス | Milia Fallyna Jenius |
| アーネスト・ジョンソン | Ernest Johnson | | 柿崎速雄 | Hayao Kakizaki |
| フレイア・ヴィオン | Freyja Wion | | 工藤シン | Shin Kudo |
| 美雲・ギンヌメール | Mikumo Guynemer | | サラ・ノーム | Sara Nome |
| カナメ・バッカニア | Kaname Buccaneer | | イサム・ダイソン | Isamu Dyson |
| マキナ・中島 | Makina Nakajima | | ガルド・ゴア・ボーマン | Guld Goa Bowman |
| レイナ・プラウラー | Reina Prowler | | ミュン・ファン・ローン | Myung Fang Lone |
| キース・エアロ・ウィンダミア | Keith Aero Windermere | | シャロン・アップル | Sharon Apple |
| ロイド・ブレーム | Roid Brehm | | 熱気バサラ | Basara Nekki |
| テオ・ユッシラ | Theo Jussila | | ミレーヌ・ジーナス | Mylene Jenius |
| ザオ・ユッシラ | Xao Jussila | | ガムリン・木崎 | Gamlin Kizaki |
| ボーグ・コンファールト | Bogue Con-Vaart | | 早乙女アルト | Alto Saotome |
| ヘルマン・クロース | Herman Kroos | | シェリル・ノーム | Sheryl Nome |
| カシム・エーベルハルト | Qasim Eberhard | | ランカ・リー | Ranka Lee |
| ハインツ・ネーリッヒ・ウィンダミア | Heinz Nerich Windermere | | ミハエル・ブラン (ミシェル) | Michael Blanc (Michel) |
| グラミア・ネーリッヒ・ウィンダミア | Gramia Nerich Windermere | | クラン・クラン | Klan Klang |
| アルベルト・ララサーバル | Alberto Larasabal | | オズマ・リー | Ozma Lee |
| レオ / ミーヤ | Leo / Miya | | リオン・榊 | Leon Sakaki |
| ハンス・シュヴァルム | Hans Schwalm | | ミーナ・フォルテ | Mina Forte |
| ファン・ヴェルナロッテ | Fan Vernalotte | | アイシャ・ブランシェット | Aisha Blanchett |
| ヴィクトル・ハルムスタッド | Viktor Harmstadt | | オペレーター / 艦長 | Operator / Captain |
| ドミニク・ウーデット | Dominic Udet | | 一般兵 / 統合軍兵士 | Soldier / U.N. Spacy Soldier |

### Mecha

| Japanese | English |
|---|---|
| VF-31 ジークフリード / VF-31A カイロス | VF-31 Siegfried / VF-31A Kairos |
| VF-31J改 | VF-31J Kai |
| Sv-262 ドラケンIII / リル・ドラケン | Sv-262 Draken III / Lil' Draken |
| VF-0A フェニックス | VF-0A Phoenix |
| VF-1 バルキリー | VF-1 Valkyrie |
| YF-19 エクスカリバー / VF-19改 ファイヤーバルキリー | YF-19 Excalibur / VF-19 Kai Fire Valkyrie |
| YF-21 シュトゥルムフォーゲル / VF-22S シュトゥルムフォーゲルII | YF-21 Sturmvogel / VF-22S Sturmvogel II |
| VF-25 メサイア | VF-25 Messiah |
| YF-29 デュランダル | YF-29 Durandal |
| YF-30 クロノス | YF-30 Chronos |
| VF-171 ナイトメアプラス (EX) | VF-171 Nightmare Plus (EX) |
| シャイアンII | Cheyenne II |
| リガード / 一〇四式 / 一〇六式 | Regult / Type 104 / Type 106 |
| スーパー・グラージ | Super Glaug |
| クァドラン・レア | Queadluun-Rea |
| スーパーパック / ストライクパック / アーマードパック / ファストパック | Super Pack / Strike Pack / Armored Pack / Fast Pack |
| ゴーストブースター | Ghost Booster |
| ステルスフリゲート / ステルスクルーザー / ガンシップ | Stealth Frigate / Stealth Cruiser / Gunship |

### Songs (romanized official titles; English words kept as written)

| Japanese | English |
|---|---|
| 一度だけの恋なら | Ichido Dake no Koi Nara |
| ルンがピカッと光ったら | Rune ga Pikatto Hikattara |
| ジリティック∀BEGINNER | Jiritic ∀ BEGINNER |
| 絶対零度Θノヴァティック | Zettai Reido Θ Novatic |
| 不確定性☆COSMIC MOVEMENT | Fukakuteisei ☆ COSMIC MOVEMENT |
| いけないボーダーライン | Ikenai Borderline |
| 恋！ハレイション THE WAR | Koi! Halation THE WAR |
| 僕らの戦場 | Bokura no Senjou |
| 破滅の純情 | Hametsu no Junjou |
| ワルキューレがとまらない | Walküre ga Tomaranai |
| オーラ・サーラ～光る風 | Aurora Sara ～Hikaru Kaze |
| ザルド・ヴァーサ! ～決意の風～ | Zaldo Vasa! ～Ketsui no Kaze～ |
| 星間飛行 / ライオン / 射手座☆午後九時Don't be late | Seikan Hikou / Lion / Sagittarius ☆ 9 P.M. Don't be late |
| トライアングラー / ユニバーサル・バニー / インフィニティ | Triangler / Universal Bunny / Infinity |
| 愛・おぼえていますか / 私の彼はパイロット / 天使の絵の具 | Ai Oboete Imasu ka / Watashi no Kare wa Pilot / Tenshi no Enogu |
| 突撃ラブハート / プラネット・ダンス / ...だけど ベイビー!! | Totsugeki Love Heart / Planet Dance / ...Dakedo Baby!! |
| 私の歌を聴けぇ！！ / 俺の歌を聴けぇ！！ | Listen to My Song! / Listen to My Song!! (Basara) |

Other music titles: romanize, keep any English words as they are.

### Battle and story terms (from the mission/skill/story pass)

| Japanese | English |
|---|---|
| ヨロケ / ダウン (耐久力) | stagger / knockdown (resistance) |
| 主兵装 / 副兵装1・2 / 特殊兵装 / 格闘兵装 / 歌兵装 | main weapon / sub weapon 1, 2 / special weapon / melee weapon / song weapon (short: Main Wpn, Sub Wpn 1, Special Wpn, Melee Wpn) |
| 旋回 / レーダー | Turning / Radar |
| ブーストゲージの上昇 / SPゲージ | boost gauge buildup / SP gauge |
| 獲得チューンポイント / 経験値 | Tune Points (TP) / EXP |
| 得意技 / キャラ特性 / 魂 | Signature Move / Traits / Soul |
| 楽曲 | Song |
| アンノウン / 所属不明機 | the Unknown / unidentified craft |
| 制風域・制風圏 | wind domain ("our skies" in titles) |
| レディＭ / 宰相 / 聖騎士長 / 白騎士 / 死神 | Lady M / Prime Minister / Holy Knight Commander / White Knight / the Reaper |
| シグル＝バレンス / アルブヘイム | Sigur Valens / Alfheim |
| リスタニア / エーベル / アンセムⅢ / イオニデス | Ristania / Ebel / Anthem III / Ionides |
| バジュラ戦役 / 銀河の妖精 / 超時空シンデレラ | Vajra War / Galactic Fairy / Super Dimension Cinderella |
| アイランド船 / 移民船 / 暗礁宙域 | Island ship / colony ship / asteroid field |
| ワクチンライブ / 戦術ライブ / 戦術音楽ユニット | vaccine live / tactical live / tactical sound unit |
| ヴァール兵 / ヴァール化した兵士 | Var soldiers / Var-afflicted soldiers |
| Mission titles 「漢字 カタカナ」 (防衛 リスタニア) | "Word: Name" (Defense: Ristania) |

Name style in aircraft names: "VF-31J Siegfried (Hayate)" (full), "VF-31J Hayate" (short).
