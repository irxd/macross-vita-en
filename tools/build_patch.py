"""Build the patched update pack set into build/rePatch/<title>/patch/data/.

    python -P -X utf8 tools/build_patch.py [--test] [--title PCSG00953]

--test   fill untranslated text with Latin placeholder text (pipeline check in Vita3K)
--title  PCSG00947 (default) or PCSG00953, the Rune Pika Sound Edition: built on that title's own decrypted game and
         update (its update differs only in compiled shaders and the premium song bank, so the same text, images
         and fonts apply; their sources are read from PCSG00947)

The text GOPs are written to every place the game can read them from:
- the update's TOC (data_rom.apk): all 28 tables (the update only had 8; the rest are added to its tree)
- the update's `resident` bundle (data.apk): all 28 tables (with the fonts)
- fonts: smaller Latin glyphs (font.py) in the update's `resident` bundle
- the base game's bundles the update doesn't have (`hud`, `systext`): only their changed files are added to the
  update's data.apk (the untouched ones stay in the base game, so no unchanged game data is in the patch)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apk  # noqa: E402
import apkbuild  # noqa: E402
import build_ending  # noqa: E402
import build_images  # noqa: E402
import font  # noqa: E402
from build_text import TEXT_PREFIX, table_name, translate_gop  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TITLES = ('PCSG00947', 'PCSG00953')


def paths(tid):
    """(base game data, update data, output) folders of a title."""
    return (ROOT / 'decrypted/app' / tid / 'data', ROOT / 'decrypted/patch' / tid / 'patch/data',
            ROOT / 'build/rePatch' / tid / 'patch/data')


def really_changed(sp, changed):
    """{path: bytes} of a bundle's files whose content we really change: an unchanged file stays as it is (no
    recompressed copy of game data in the patch)."""
    return {e.path: changed[e.path] for e in sp.files if e.path in changed and changed[e.path] != sp.read(e)}


def main(argv):
    test = '--test' in argv
    tid = argv[argv.index('--title') + 1].upper() if '--title' in argv else TITLES[0]
    if tid not in TITLES:
        sys.exit(f'unknown title {tid}')
    BASE, UPDATE, OUT = paths(tid)
    print(f'{tid}: {UPDATE}')
    base, upd = apk.PackIndex(BASE / 'pack.idx'), apk.PackIndex(UPDATE / 'pack.idx')
    stats = {}

    def tr(path, data, count=False):
        return translate_gop(data, table_name(path), stats if count else None, test)

    # TOC copies: the update's version when it has one, else the base game's
    upd_files = {e.path: e for e in upd.files if upd.pack_file(e.pack).exists()}
    toc = {}
    for e in base.files:
        if e.path.startswith(TEXT_PREFIX):
            src = (upd, upd_files[e.path]) if e.path in upd_files else (base, e)
            toc[e.path] = tr(e.path, src[0].read(src[1]), True)

    # bundles: every bundle holding a changed file is rebuilt (the update's) or added (base-only ones)
    images = build_images.build()
    if '--credits' in argv:                     # English ending credits: off, the release keeps them Japanese
        images.update(build_ending.build())
    for path, data in images.items():
        toc[path] = data
    # a file that comes out unchanged is left out: the patch must not carry copies of game data
    base_files = {e.path: e for e in base.files}

    def original(path):
        if path in upd_files:
            return upd.read(upd_files[path])
        return base.read(base_files[path]) if path in base_files else None
    same = sorted(p for p, d in toc.items() if d == original(p))
    for p in same:
        del toc[p]
    if same:
        print('unchanged, left out:', ', '.join(p.rsplit('/', 1)[-1] for p in same))
    changed = dict(toc)
    changed.update(font.patched_files())        # smaller Latin glyphs (only in `resident`)
    upd_bundles = {n for n, pack, _, _ in upd.subpacks if upd.pack_file(pack).name == 'data.apk'}
    bundles, base_bundles = {}, {}
    for name in sorted(upd_bundles):
        sp = upd.read_subpack(name)
        repl = really_changed(sp, changed)
        if repl:
            bundles[name] = repl
    for name, pack, _, _ in base.subpacks:
        if name in upd_bundles or base.pack_file(pack).name != 'data.apk':
            continue
        sp = base.read_subpack(name)
        repl = really_changed(sp, changed)
        if repl:                                # only the changed files go in (apkbuild: only_replaced)
            base_bundles[name] = (sp, repl)
    print('bundles:', ', '.join(sorted(bundles)), '| added from the base game:', ', '.join(sorted(base_bundles)))

    for p in apkbuild.write_update(UPDATE, OUT, toc, bundles, base_bundles):
        print('wrote', p.relative_to(ROOT))
    lines = stats.pop('_lines', [])
    tt = sum(s['translated'] for s in stats.values())
    tm = sum(s['missing'] for s in stats.values())
    if lines:
        print(f'{len(lines)} strings overflow their box (see build_text.py stats)')
    print(f'text: {tt} translated, {tm} missing' + (' (placeholder text)' if test and tm == 0 else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
