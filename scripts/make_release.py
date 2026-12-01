"""Build the English patch and package it as xdelta files (no game data is distributed).

Usage (from the repo root):
    python -P scripts/make_release.py <version>          e.g.  python -P scripts/make_release.py 0.1.0
    python -P scripts/make_release.py <version> --no-build   package the current build/ without rebuilding

Needs xdelta3 (tools/bin/xdelta3.exe, D:/Personal/shin-gundam-musou-en/tools/bin/xdelta3.exe, or on PATH) and, per
edition (PCSG00947 standard, PCSG00953 Rune Pika Sound Edition; an edition whose files are missing is skipped):
    decrypted/app/<title>/     game 1.00 (scripts/decrypt_vita.ps1), read by the build
    decrypted/patch/<title>/   update 1.02: its patch/data/{pack.idx,data.apk,data_rom.apk} are the patch sources
    dump/eboot/patch/<title>/  eboot.bin.elf + self_auth.bin of update 1.02 (FAGDec), for tools/build_eboot.py

The two editions' updates differ (compiled shaders, the Sound Edition's premium song bank), so each gets its own
patches against its own files. The edition is also built into the eboot (tools/build_eboot.py), so each eboot patch
starts from that edition's own FAGDec ELF. Without PCSG00953's ELF, the Sound Edition gets the data patches only;
build/rePatch/PCSG00953/eboot.bin is then made from PCSG00947's ELF with the edition flag set, for local tests only.

Steps per edition: clean build/rePatch/<title>, run tools/build_patch.py (text, font, images into the update's pack
set) and tools/build_eboot.py, then make one xdelta patch per changed file against its 1.02 original (round-trip
checked). The eboot patch goes from FAGDec's eboot.bin.elf (origin "eboot") to the fself rePatch loads.

Output:
    release/macross-delta-scramble-en-<version>/        patches/ + manifest.json + checksums.txt + tools/
    release/macross-delta-scramble-en-<version>.zip     the same, zipped: this is what gets published
    release/macross-delta-scramble-en-<version>-rePatch-LOCAL-ONLY.zip
                                                        the patched rePatch folders, for your own testing.
                                                        They hold game data: never publish it.
    docs/patcher/patches/                               patches + manifest.json for the web patcher
Patch files of the standard edition sit at patches/<path>.xdelta, the Sound Edition's at patches/PCSG00953/<path>.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EDITIONS = ['PCSG00947', 'PCSG00953']         # standard, Rune Pika Sound Edition
TID = EDITIONS[0]
WEB = ROOT / 'docs/patcher/patches'
NAME = 'macross-delta-scramble-en'
PLAYER_TOOLS = [ROOT / 'scripts/apply_patches.py', ROOT / 'tools/rename_title.py', ROOT / 'tools/build_sfo.py']


def build_dir(tid):
    return ROOT / 'build/rePatch' / tid


def elf(tid):
    return ROOT / 'dump/eboot/patch' / tid / 'eboot.bin.elf'      # FAGDec output of the 1.02 eboot


def has_game(tid):
    return (ROOT / 'decrypted/patch' / tid / 'patch/data/pack.idx').is_file() and \
        (ROOT / 'decrypted/app' / tid / 'data/pack.idx').is_file()


def run(*args):
    print('>', ' '.join(str(a) for a in args), flush=True)
    subprocess.run([str(a) for a in args], check=True)


def sha1(path):
    h = hashlib.sha1()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def find_xdelta():
    for p in (ROOT / 'tools/bin/xdelta3.exe', Path('D:/Personal/shin-gundam-musou-en/tools/bin/xdelta3.exe')):
        if p.exists():
            return p
    for name in ('xdelta3', 'xdelta'):
        p = shutil.which(name)
        if p:
            return Path(p)
    sys.exit('xdelta3 not found: put xdelta3.exe in tools/bin/ or on PATH')


def original(tid, rel):
    """(origin, file) the patched file is made from; None for a local-only file (an eboot without its ELF)."""
    if rel == 'eboot.bin':          # the player gives FAGDec's decrypted ELF, not the encrypted SELF
        return ('eboot', elf(tid)) if elf(tid).is_file() else None
    if rel == 'self_auth.bin':      # FAGDec writes it next to eboot.bin.elf; rePatch needs it next to eboot.bin
        return ('eboot', elf(tid).with_name(rel)) if elf(tid).is_file() else None
    for origin, d in (('patch', ROOT / 'decrypted/patch' / tid), ('app', ROOT / 'decrypted/app' / tid)):
        if (d / rel).is_file():
            return origin, d / rel
    raise FileNotFoundError(f'no original for {rel} in decrypted/patch/{tid} or decrypted/app/{tid}')


def zip_dir(src, zpath, arc_root):
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted(src.rglob('*')):
            if p.is_file():
                z.write(p, p.relative_to(arc_root))


def build(tid):
    out = build_dir(tid)
    if out.exists():
        shutil.rmtree(out)
    run(sys.executable, '-P', '-X', 'utf8', ROOT / 'tools/build_patch.py', '--title', tid)
    src = elf(tid) if elf(tid).is_file() else elf(TID)     # Sound Edition without its ELF: local test eboot
    if src.is_file():
        run(sys.executable, '-P', ROOT / 'tools/build_eboot.py', '--elf', src, '--title', tid, '--out', out)
    else:
        print(f'skipping the eboot: {elf(tid)} not found')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('version')
    ap.add_argument('--no-build', action='store_true', help='package build/ as it is')
    a = ap.parse_args()
    xdelta = find_xdelta()
    titles = [t for t in EDITIONS if has_game(t)]
    for t in set(EDITIONS) - set(titles):
        print(f'skipping {t}: decrypted game or update not found')
    if TID not in titles:
        sys.exit(f'{TID} is needed')

    # 1. build from the pristine game files
    if not a.no_build:
        for t in titles:
            build(t)

    # the patches must not carry unchanged game files (tools/check_leaks.py)
    run(sys.executable, '-P', '-X', 'utf8', ROOT / 'tools/check_leaks.py', *titles)

    # 2. xdelta: original -> patched, one patch per changed file
    out = ROOT / 'release' / f'{NAME}-{a.version}'
    if out.exists():
        shutil.rmtree(out)
    (out / 'patches').mkdir(parents=True)
    lines, manifest, skipped = [], [], []
    for t in titles:
        files = sorted(p for p in build_dir(t).rglob('*') if p.is_file())
        if not files:
            sys.exit(f'nothing built in {build_dir(t)}')
        for dst in files:
            rel = dst.relative_to(build_dir(t)).as_posix()
            org = original(t, rel)
            if org is None:
                skipped.append(f'{t}/{rel} (local test only: no {t} FAGDec ELF)')
                continue
            origin, src = org
            src_sha, dst_sha = sha1(src), sha1(dst)
            if src_sha == dst_sha and rel != 'self_auth.bin':     # self_auth.bin: copied as is (a no-op patch)
                skipped.append(f'{t}/{rel}')
                continue
            name = rel + '.xdelta' if t == TID else f'{t}/{rel}.xdelta'
            patch = out / 'patches' / name
            patch.parent.mkdir(parents=True, exist_ok=True)
            # -S none: no secondary (LZMA) compression and -A: no app header, so the web patcher's small VCDIFF
            # decoder (docs/patcher/vcdiff.js) reads the same files that desktop xdelta tools apply
            # -B: a source window as big as the original (data_rom.apk is ~90 MB, more than the 64 MB default), so
            # the unchanged part is matched as one long copy and the patch holds only the appended files
            srcwin = max(1 << 24, 1 << (src.stat().st_size - 1).bit_length())
            run(xdelta, '-e', '-9', '-S', 'none', '-A', '-B', srcwin, '-f', '-s', src, dst, patch)
            check = out / 'verify.tmp'      # round trip: the patch must recreate our file exactly
            run(xdelta, '-d', '-f', '-s', src, patch, check)
            ok = sha1(check) == dst_sha
            check.unlink()
            assert ok, f'{rel}: applying the patch does not reproduce {dst}'
            target = f'rePatch/{t}/{rel}'
            lines.append(f'{rel}  [{t} {origin}] {src_sha} -> ux0:{target} {dst_sha}')
            manifest.append({'patch': name, 'titleIds': [t],
                             'source': {'path': src.name if origin == 'eboot' else rel, 'origin': origin,
                                        'size': src.stat().st_size, 'sha1': src_sha},
                             'target': {'path': target, 'size': dst.stat().st_size, 'sha1': dst_sha}})
    man = {'version': a.version, 'titleId': TID, 'titleIds': titles, 'gameVersion': '1.02', 'files': manifest}
    (out / 'patches/manifest.json').write_text(json.dumps(man, indent=1) + '\n', encoding='utf-8')
    (out / 'checksums.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    (out / 'tools').mkdir()
    for p in PLAYER_TOOLS:
        shutil.copy(p, out / 'tools' / p.name)
    shutil.copy(ROOT / 'README.md', out / 'README.md')

    # 3. web patcher copy
    if WEB.exists():
        shutil.rmtree(WEB)
    shutil.copytree(out / 'patches', WEB)

    # 4. zips
    zpath = out.parent / (out.name + '.zip')
    zip_dir(out, zpath, out.parent)
    local = out.parent / f'{out.name}-rePatch-LOCAL-ONLY.zip'
    zip_dir(ROOT / 'build/rePatch', local, ROOT / 'build')     # rePatch/<title>/...

    psize = sum(p.stat().st_size for p in (out / 'patches').rglob('*.xdelta'))
    print(f'\n{len(manifest)} patches ({psize:,} bytes) for {", ".join(titles)}, {len(skipped)} files skipped')
    for s in skipped:
        print('  skipped:', s)
    print(f'wrote {zpath} ({zpath.stat().st_size:,} bytes)')
    print(f'wrote {local} ({local.stat().st_size:,} bytes)  <- game data, for local testing only')
    print(f'web patcher files in {WEB.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
