// Optional English game name: edits the Vita's app.db (ur0:shell/db/app.db, the home screen takes the name
// from there) or a param.sfo. Same changes as tools/rename_title.py. No page code here, so it runs the
// same in the browser and in Node (for testing).

const TITLE_IDS = ['PCSG00947', 'PCSG00953'];          // standard edition, Rune Pika Sound Edition
export const EN = 'Macross Delta Scramble';
const EN_SOUND = 'Macross Delta Scramble Rune Pika Sound Edition';
const EN_SHORT = 'Macross Delta\nScramble';             // two lines, like the Japanese short title
// the short title has a line break in param.sfo; also accept it stored with a space instead
const EN_SOUND_SHORT = 'Macross Delta\nScramble Rune Pika SE';
const JA = { 'マクロスΔスクランブル': EN, 'マクロスΔ\nスクランブル': EN_SHORT, 'マクロスΔ スクランブル': EN_SHORT,
  'マクロスΔスクランブル ルンピカ♪サウンドエディション': EN_SOUND, 'マクロスΔスクランブルルンピカSE': EN_SOUND_SHORT };
// _00: Japanese system language
const SFO = { TITLE: EN, TITLE_00: EN, STITLE: EN_SHORT, STITLE_00: EN_SHORT };
const SFO_SOUND = { TITLE: EN_SOUND, TITLE_00: EN_SOUND, STITLE: EN_SOUND_SHORT, STITLE_00: EN_SOUND_SHORT };
const SQLITE = 'SQLite format 3\0';
const SQLJS = 'https://cdnjs.cloudflare.com/ajax/libs/sql.js/1.10.3/';

export class TitleError extends Error {}

const startsWith = (b, s) => [...s].every((c, i) => b[i] === c.charCodeAt(0));

/** What kind of file this is: 'appdb', 'sfo' or null. */
export function titleFileKind(bytes) {
  if (startsWith(bytes, SQLITE)) return 'appdb';
  if (startsWith(bytes, '\0PSF')) return 'sfo';
  return null;
}

/** param.sfo: replace the title strings in place (each sits in a fixed max-length slot). */
export function renameSfo(bytes) {
  const d = new Uint8Array(bytes);
  const v = new DataView(d.buffer);
  const keyTab = v.getUint32(8, true), dataTab = v.getUint32(12, true), n = v.getUint32(16, true);
  const entry = (i) => {
    const e = 20 + 16 * i;
    let end = keyTab + v.getUint16(e, true);
    while (d[end]) end++;
    return { e, key: new TextDecoder().decode(d.subarray(keyTab + v.getUint16(e, true), end)),
      fmt: v.getUint16(e + 2, true), len: v.getUint32(e + 4, true), max: v.getUint32(e + 8, true),
      off: dataTab + v.getUint32(e + 12, true) };
  };
  const tid = [...Array(n).keys()].map(entry).find((x) => x.key === 'TITLE_ID');
  const names = tid && new TextDecoder().decode(d.subarray(tid.off, tid.off + tid.len)).startsWith('PCSG00953') ? SFO_SOUND : SFO;
  let done = 0, changed = false;
  for (let i = 0; i < n; i++) {
    const { e, key, fmt, max, off } = entry(i);
    if (!(key in names)) continue;
    const value = new TextEncoder().encode(names[key] + '\0');
    if (fmt !== 0x204 || value.length > max) throw new TitleError(`param.sfo: unexpected ${key} entry`);
    const slot = new Uint8Array(max);
    slot.set(value);
    changed ||= slot.some((b, k) => b !== d[off + k]);
    d.set(slot, off);
    v.setUint32(e + 4, value.length, true);
    done++;
  }
  if (!done) throw new TitleError('This param.sfo has no title entries.');
  return { bytes: d, changed };
}

let sqlPromise = null;

/** Load sql.js (SQLite as WebAssembly) from cdnjs, only when an app.db is chosen. */
export function loadSqlJs() {
  sqlPromise ??= new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = SQLJS + 'sql-wasm.js';
    s.crossOrigin = 'anonymous';
    s.onload = () => window.initSqlJs({ locateFile: (f) => SQLJS + f }).then(resolve, reject);
    s.onerror = () => reject(new TitleError('Could not load the database library. Check your connection and try again.'));
    document.head.append(s);
  }).catch((e) => { sqlPromise = null; throw e; });
  return sqlPromise;
}

/** English for another Japanese name of the game (the Sound Edition's), or null. */
function other(ja) {
  if (!ja.startsWith('マクロスΔ')) return null;
  if (ja.includes('\n')) return EN_SHORT;
  return ja.includes('ルンピカ') ? EN_SOUND : EN;
}

/** app.db: set the name entries of PCSG00947 / PCSG00953 that still hold the Japanese title or short title. */
export function renameAppDb(SQL, bytes) {
  let db;
  try {
    db = new SQL.Database(bytes);
    const has = db.exec("SELECT count(*) FROM sqlite_master WHERE name IN ('tbl_appinfo', 'tbl_appinfo_icon')");
    if (has[0].values[0][0] !== 2) throw new TitleError('This database is not the Vita\'s app.db.');
    const ids = TITLE_IDS.filter((id) => db.exec('SELECT count(*) FROM tbl_appinfo WHERE titleId = ?', [id])[0].values[0][0]);
    if (!ids.length) throw new TitleError('Macross Delta Scramble (PCSG00947 or PCSG00953) is not in this app.db.');
    // every Japanese name value of the game: the known ones, plus any other starting with マクロスΔ
    const names = new Map(Object.entries(JA));
    for (const id of ids)
      for (const sql of ['SELECT val FROM tbl_appinfo WHERE titleId = ?', 'SELECT title FROM tbl_appinfo_icon WHERE titleId = ?'])
        for (const [v] of db.exec(sql, [id])[0]?.values ?? [])
          if (typeof v === 'string' && !names.has(v) && other(v)) names.set(v, other(v));
    db.run('BEGIN');
    let n = 0;
    for (const id of ids)
      for (const [ja, en] of names) {
        db.run('UPDATE tbl_appinfo SET val = ? WHERE titleId = ? AND val = ?', [en, id, ja]);
        n += db.getRowsModified();
        db.run('UPDATE tbl_appinfo_icon SET title = ? WHERE titleId = ? AND title = ?', [en, id, ja]);
        n += db.getRowsModified();
      }
    db.run('COMMIT');
    const ok = db.exec('PRAGMA integrity_check')[0].values[0][0];
    if (ok !== 'ok') throw new TitleError(`Database check failed: ${ok}`);
    return { bytes: n ? db.export() : bytes, changed: n > 0, entries: n };
  } catch (e) {
    if (e instanceof TitleError) throw e;
    throw new TitleError(`This file could not be read as app.db (${e.message ?? e}).`);
  } finally {
    db?.close();
  }
}
