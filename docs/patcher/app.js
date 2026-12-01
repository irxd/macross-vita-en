// Page code for the web patcher: folder picking, status, progress and saving. Logic lives in core.js.
import { identify, candidates, patchFile, PatchError, EDITIONS, DEFAULT_TITLE_ID, titleIdOf, targetPath } from './core.js';
import { makeZip, crc32 } from './zip.js';
import { titleFileKind, renameSfo, renameAppDb, loadSqlJs, TitleError, EN } from './title.js';

const $ = (s) => document.querySelector(s);
// found: patch name -> { file, entry }; bad: source path -> message (right path and size, wrong content)
// titleId: the edition's rePatch folder (both editions share the update data, so the same patch fits)
const state = { manifest: null, found: new Map(), bad: new Map(), checking: 0, busy: false, done: false,
  titleId: DEFAULT_TITLE_ID, titleIdPicked: false };
const canPickFolder = 'showDirectoryPicker' in window;
const mb = (n) => (n < 10485760 ? (n / 1048576).toFixed(1) : Math.round(n / 1048576)) + ' MB';
// the manifest entries for the chosen edition (PCSG00947's eboot doesn't fit the Sound Edition: its edition flag is
// built into the program)
const files = () => state.manifest.files.filter((e) => (e.titleIds ?? [state.titleId]).includes(state.titleId));
const entries = (origin) => files().filter((e) => e.source.origin === origin);
const foundOf = (origin) => entries(origin).filter((e) => state.found.has(e.patch)).length;
// the eboot (FAGDec's eboot.bin.elf) is optional: without it only the text built into the program stays Japanese
const missing = () => files().filter((e) => e.source.origin !== 'eboot' && !state.found.has(e.patch));

async function init() {
  try {
    const r = await fetch('patcher/patches/manifest.json', { cache: 'no-cache' });
    if (!r.ok) throw new Error(r.status);
    state.manifest = await r.json();
    $('#patch-version').textContent = 'v' + state.manifest.version;
  } catch {
    showError('Could not load the patch files. Reload the page to try again.');
    return;
  }
  $('[data-slot="patch"]').addEventListener('click', () => $('#dir-patch').click());
  $('[data-slot="eboot"]').addEventListener('click', () => $('#file-eboot').click());
  for (const id of ['#dir-patch', '#file-eboot'])
    $(id).addEventListener('change', (e) => { addFiles(e.target.files); e.target.value = ''; });
  $('#title-pick').addEventListener('click', () => $('#title-file').click());
  $('#title-file').addEventListener('change', (e) => { if (e.target.files[0]) renameTitle(e.target.files[0]); e.target.value = ''; });
  const drop = $('#drop');
  drop.addEventListener('dragover', (e) => { e.preventDefault(); drop.classList.add('over'); });
  drop.addEventListener('dragleave', (e) => { if (!drop.contains(e.relatedTarget)) drop.classList.remove('over'); });
  drop.addEventListener('drop', async (e) => {
    e.preventDefault();
    drop.classList.remove('over');
    addFiles(await droppedFiles(e.dataTransfer));
  });
  $('#patch').addEventListener('click', run);
  $('#zip').addEventListener('change', render);
  $('#edition').addEventListener('change', (e) => { state.titleId = e.target.value; state.titleIdPicked = true; render(); });
  if (!canPickFolder) {                          // Firefox / Safari: zip only
    $('#zip').checked = true;
    $('#zip').disabled = true;
  }
  render();
}

// files of dropped folders, with their path inside the dropped folder (relPath)
async function droppedFiles(dt) {
  const roots = [...dt.items].map((i) => i.webkitGetAsEntry?.()).filter(Boolean);
  if (!roots.length) return [...dt.files];
  const out = [];
  const walk = async (en) => {
    if (en.isFile) {
      const f = await new Promise((ok, no) => en.file(ok, no));
      f.relPath = en.fullPath.replace(/^\//, '');
      out.push(f);
    } else if (en.isDirectory) {
      const reader = en.createReader();
      for (;;) {
        const batch = await new Promise((ok, no) => reader.readEntries(ok, no));
        if (!batch.length) break;
        for (const c of batch) await walk(c);
      }
    }
  };
  for (const en of roots) await walk(en);
  return out;
}

async function addFiles(list) {
  if (state.busy) return;
  hideError();
  state.done = false;
  if (/\.(db|sfo)$/i.test(list[0]?.name ?? '') && list.length === 1 && !list[0].webkitRelativePath) {
    renameTitle(list[0]);                         // a dropped app.db / param.sfo
    return;
  }
  // only files with a path and size we need are hashed, so picking the whole game folder stays quick
  const todo = [...list].filter((f) => candidates(f, state.manifest).length);
  if (!todo.length) {
    showError('No files of this patch in that folder. Choose the decrypted update folder (ux0:patch/PCSG00947 or PCSG00953, or its patch/data folder).');
    return;
  }
  const tid = !state.titleIdPicked && todo.map(titleIdOf).find(Boolean);   // the folder name tells the edition
  if (tid) state.titleId = tid;
  state.checking += todo.length;
  render();
  for (const file of todo) {
    const id = await identify(file, state.manifest);
    state.checking--;
    if (id?.ok) {
      // each edition has its own update files, so a matching file tells the edition
      if (!state.titleIdPicked && id.entry.titleIds?.length === 1) state.titleId = id.entry.titleIds[0];
      state.found.set(id.entry.patch, { file, entry: id.entry });
      state.bad.delete(id.entry.source.path);
    } else if (id && !state.found.has(id.entry.patch)) {
      state.bad.set(id.entry.source.path, id.message);
    }
    render();
  }
}

function render() {
  for (const origin of ['patch', 'eboot']) {
    const el = $(`[data-slot="${origin}"]`), n = foundOf(origin), total = entries(origin).length;
    el.hidden = origin === 'eboot' && !total;
    el.classList.toggle('ok', total > 0 && n === total);
    el.disabled = state.busy;
    el.querySelector('small').textContent = !total ? 'Not needed for this version'
      : origin === 'eboot' ? ebootNote(el)
      : n ? `${n} of ${total} files found` : el.dataset.hint;
    el.querySelector('.meta').textContent = n === total && total ? 'Done' : origin === 'eboot' ? 'Choose file' : 'Choose folder';
  }
  const all = files().filter((e) => e.source.origin !== 'eboot').length + foundOf('eboot');
  const have = jobsFor().length;
  const miss = missing();
  const zip = $('#zip').checked;
  const outSize = files().reduce((n, e) => n + e.target.size, 0);
  $('#zip-note').textContent = !canPickFolder ? 'Saving to a folder needs Chrome or Edge'
    : !zip ? 'Off: save straight into a folder you pick' : `On: one ~${mb(outSize)} zip to unzip yourself`;
  $('#zip').disabled = state.busy || !canPickFolder;
  $('#unzip-hint').hidden = !zip;
  $('#edition').value = state.titleId;
  $('#edition').disabled = state.busy;
  $('#edition-note').textContent = EDITIONS[state.titleId] +
    (entries('eboot').length || !state.manifest.files.some((e) => e.source.origin === 'eboot') ? '' : ' (data files only in this version)');
  $('#done-tid').textContent = state.titleId;
  const showMissing = have > 0 && miss.length > 0 && !state.checking;
  $('#missing').hidden = !showMissing && !state.bad.size;
  const lines = [...state.bad].slice(0, 4).map(([p, m]) => `${p}: ${m}`);
  if (showMissing) lines.push(`${miss.length} file${miss.length > 1 ? 's' : ''} still missing, e.g. ${miss[0].source.path} ` +
    `(update 1.02 folder)`);
  $('#missing-list').textContent = lines.join('\n');

  $('#patch').disabled = state.busy || state.checking > 0 || miss.length > 0;
  if (!state.busy && !state.done) {
    if (state.checking) setStatus('Checking files…', `${state.checking} to go`);
    else if (!have) setStatus('Choose your files', 'Decrypted update 1.02 files');
    else if (miss.length) setStatus(`${have} of ${all} files found`, 'Add the missing update files');
    else setStatus('Ready to patch', zip ? 'Creates a zip with the rePatch folder' : 'You\'ll pick where to save it');
  }
}

// FAGDec's eboot.bin.elf and self_auth.bin: rePatch needs self_auth.bin next to the patched eboot.bin (without it,
// DLC in ux0:reAddcont fails and hides the installed DLC)
function ebootNote(el) {
  const name = (e) => e.source.path.split('/').at(-1);
  const have = entries('eboot').filter((e) => state.found.has(e.patch)).map(name);
  const need = entries('eboot').filter((e) => !state.found.has(e.patch)).map(name);
  if (!have.length) return el.dataset.hint;
  return have.join(' and ') + ' found' + (need.length ? `: also choose ${need.join(' and ')} (same FAGDec folder)` : '');
}

/** Found files whose patch fits the chosen edition. */
function jobsFor() {
  const ok = new Set(files().map((e) => e.patch));
  return [...state.found.values()].filter((j) => ok.has(j.entry.patch));
}

function setStatus(title, sub) { $('#status').textContent = title; $('#status-sub').textContent = sub; }
function setBar(f) { $('#bar').hidden = f == null; $('#bar i').style.width = `${Math.round((f ?? 0) * 100)}%`; }

async function run() {
  hideError();
  const mode = $('#zip').checked ? 'zip' : 'folder';
  const jobs = jobsFor();
  const total = jobs.reduce((n, j) => n + j.entry.target.size, 0);
  let doneBefore = 0;
  state.busy = true; state.done = false;
  $('#done').hidden = true;
  render();
  try {
    let root = null;
    if (mode === 'folder') {
      setStatus('Pick a folder', 'The rePatch folder is created inside it');
      root = await window.showDirectoryPicker({ id: 'mds-repatch', mode: 'readwrite' });
    }
    setBar(0);
    const zipEntries = [];
    for (const job of jobs) {
      const { entry } = job;
      const patch = new Uint8Array(await (await fetch('patcher/patches/' + entry.patch)).arrayBuffer());
      const out = targetPath(entry, state.titleId);
      const sink = mode === 'folder' ? await folderSink(root, out) : zipSink(out, zipEntries);
      await patchFile(job.file, entry, patch, sink, (n) => {
        const f = (doneBefore + n) / total;
        setBar(f);
        setStatus(`Patching… ${Math.floor(f * 100)}%`, entry.source.path.split('/').at(-1));
      });
      doneBefore += entry.target.size;
    }
    if (mode === 'zip') {
      setStatus('Preparing the zip…', 'Almost done');
      const blob = makeZip(zipEntries);
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `rePatch-${state.titleId}-english-v${state.manifest.version}.zip`;
      document.body.append(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 60_000);
      setStatus('Done', 'Your browser is saving the zip');
    } else {
      setStatus('Done', `Saved into "${root.name}"`);
    }
    setBar(1);
    state.done = true;
    $('#done').hidden = false;
  } catch (err) {
    setBar(null);
    if (err?.name === 'AbortError') setStatus('Cancelled', 'Nothing was saved');
    else {
      setStatus('Patching failed', 'See the message above');
      showError(err instanceof PatchError ? err.message : `Something went wrong: ${err?.message ?? err}`);
      if (!(err instanceof PatchError)) console.error(err);
    }
    state.done = true;
  } finally {
    state.busy = false;
    render();
  }
}

async function folderSink(root, path) {
  const parts = path.split('/');
  let dir = root;
  for (const p of parts.slice(0, -1)) dir = await dir.getDirectoryHandle(p, { create: true });
  const fh = await dir.getFileHandle(parts.at(-1), { create: true });
  const w = await fh.createWritable();
  return { write: (b) => w.write(b), close: () => w.close(), abort: () => w.abort().catch(() => {}) };
}

function zipSink(path, list) {
  const e = { path, parts: [], size: 0, crc: 0 };
  return {
    write: async (b) => { e.parts.push(new Blob([b])); e.crc = crc32(e.crc, b); e.size += b.length; },
    close: async () => { list.push(e); },
    abort: async () => {},
  };
}

// Optional English game name: app.db (or a param.sfo) in, the changed file saved back out.
async function renameTitle(file) {
  const note = $('#title-note'), meta = $('#title-meta');
  hideError();
  note.textContent = 'Working…';
  try {
    const bytes = new Uint8Array(await file.arrayBuffer());
    const kind = titleFileKind(bytes);
    if (!kind) throw new TitleError(`${file.name} is not app.db or param.sfo.`);
    const r = kind === 'sfo' ? renameSfo(bytes) : renameAppDb(await loadSqlJs(), bytes);
    if (!r.changed) {
      note.textContent = `Nothing to change: the name is already "${EN}".`;
      meta.textContent = 'Choose';
      return;
    }
    const name = kind === 'sfo' ? 'param.sfo' : 'app.db';
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([r.bytes], { type: 'application/octet-stream' }));
    a.download = name;
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 60_000);
    note.textContent = kind === 'sfo'
      ? 'Saved param.sfo: put it back in sce_sys/.'
      : 'Saved app.db: copy it back to ur0:shell/db/ and restart the Vita.';
    meta.textContent = 'Done';
  } catch (err) {
    note.textContent = 'Not changed';
    meta.textContent = 'Choose';
    showError(err instanceof TitleError ? err.message : `Something went wrong: ${err?.message ?? err}`);
    if (!(err instanceof TitleError)) console.error(err);
  }
}

function showError(msg) { $('#error').textContent = msg; $('#error-card').hidden = false; }
function hideError() { $('#error-card').hidden = true; }

init();
