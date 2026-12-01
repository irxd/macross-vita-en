"""Check that a built update carries no unchanged game files.

    python -P -X utf8 tools/check_leaks.py [<title> ...]      (default: every built edition)

The patches are xdelta files against the update's own pack.idx/data.apk/data_rom.apk, so anything xdelta can't
copy from those files ends up inside the patch. This lists every file of build/rePatch/<title>/patch/data whose
stored bytes are not already in the update's archives (TOC entries or bundle entries) and whose content is
identical to an original game file (base game or update): unchanged game data the patch would distribute.
Exit code 1 if there is any. scripts/make_release.py runs it before packaging.
"""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import apk  # noqa: E402

TITLES = ('PCSG00947', 'PCSG00953')


def _h(b):
    return hashlib.sha1(b).hexdigest()


def _raw(idx, e):
    with open(idx.pack_file(e.pack), 'rb') as f:
        f.seek(e.offset)
        return f.read(e.zsize or e.size)


def _bundles(idx):
    for n, pack, _, _ in idx.subpacks:
        if idx.pack_file(pack).name == 'data.apk' and idx.pack_file(pack).exists():
            yield n, idx.read_subpack(n)


def leaks(tid):
    """[(where, path, size)] unchanged game files in build/rePatch/<tid>."""
    base = apk.PackIndex(ROOT / 'decrypted/app' / tid / 'data/pack.idx')
    upd = apk.PackIndex(ROOT / 'decrypted/patch' / tid / 'patch/data/pack.idx')
    out = apk.PackIndex(ROOT / 'build/rePatch' / tid / 'patch/data/pack.idx')
    orig = set()                    # content of every original file
    for idx in (base, upd):
        orig |= {_h(idx.read(e)) for e in idx.files if idx.pack_file(e.pack).exists()}
        for _, sp in _bundles(idx):
            orig |= {_h(sp.read(e)) for e in sp.files}
    # stored bytes xdelta can copy from the update's own files
    copyable = {_h(_raw(upd, e)) for e in upd.files if upd.pack_file(e.pack).exists()}
    for _, sp in _bundles(upd):
        copyable |= {_h(sp.data[e.offset:e.offset + (e.zsize or e.size)]) for e in sp.files}
    found = []
    for e in out.files:
        if out.pack_file(e.pack).exists() and _h(_raw(out, e)) not in copyable and _h(out.read(e)) in orig:
            found.append(('toc', e.path, e.size))
    for n, sp in _bundles(out):
        for e in sp.files:
            if _h(sp.data[e.offset:e.offset + (e.zsize or e.size)]) not in copyable and _h(sp.read(e)) in orig:
                found.append((n, e.path, e.size))
    return found


def main(argv):
    titles = argv or [t for t in TITLES if (ROOT / 'build/rePatch' / t / 'patch/data/pack.idx').is_file()]
    bad = 0
    for t in titles:
        found = leaks(t)
        print(f'{t}: {len(found)} unchanged game files in the patch')
        for where, path, size in found:
            print(f'   {where}: {path} ({size:,} bytes)')
        bad += len(found)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
