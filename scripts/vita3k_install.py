"""Install the decrypted game into Vita3K for testing, and copy the patched files over it.

    python -P scripts/vita3k_install.py [--ux0 <Vita3K ux0 folder>] [--title PCSG00953] [--base] [--dlc] [--original]

--base       (re)copy the decrypted game with update 1.02 merged in (Vita3K reads only ux0/app; it merges updates
             when it installs them; 1.02 keeps its own patch/data and patch/stream folders), make an fself eboot from
             dump/eboot/patch/PCSG00947/eboot.bin.elf, and add the NoNpDrm license
--dlc        install the 3 DLC (decrypted keys_XX.dat + sce_sys) to ux0/addcont and their licenses to ux0/license
--original   put the unpatched game files back instead of the patched ones (files the build adds are removed)
--title      PCSG00947 (default) or PCSG00953, the Rune Pika Sound Edition: its own decrypted game and update
             (decrypted/app|patch/PCSG00953; license from its NoNpDrm work.bin in dump/). Without its decrypted
             update, PCSG00947's patch/ folder stands in. Without its FAGDec ELF, --base keeps the update's own
             encrypted eboot.bin (Vita3K decrypts it with the license).
--original-eboot  with the patched files, keep the game's own eboot (data patch only, like a player without
             FAGDec)
Without flags, only the files in build/rePatch/<title> are copied.
"""
import argparse, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from fself import make_fself

BUILD_TID = 'PCSG00947'                       # the build and the FAGDec eboot are PCSG00947's
DEFAULT_UX0 = Path.home() / 'AppData/Roaming/Vita3K/Vita3K/ux0'


def elf(tid):
    return ROOT / 'dump/eboot/patch' / tid / 'eboot.bin.elf'


def sources(tid):
    """[(folder, subfolder to copy or None for all)], update first: where the original files come from."""
    upd = ROOT / 'decrypted/patch' / tid
    if not upd.is_dir():
        upd = ROOT / 'decrypted/patch' / BUILD_TID
        print(f'no decrypted update for {tid}: using {BUILD_TID}\'s patch/ folder as a stand-in')
    # another title's update: only its patch/ data, so the game keeps its own param.sfo and title id
    return [(upd, None if upd.name == tid else 'patch'), (ROOT / 'decrypted/app' / tid, None)]


def work_bin(tid):
    for d in (ROOT / 'dump/app' / tid, ROOT / 'dump/rune pika edition' / tid, *(ROOT / 'dump').glob(f'*/app/{tid}')):
        if (d / 'sce_sys/package/work.bin').is_file():
            return d / 'sce_sys/package/work.bin'
    sys.exit(f'no NoNpDrm work.bin for {tid} in dump/')


def content_id(rif):
    """Content id stored at 0x10 in a NoNpDrm .rif / work.bin."""
    return rif.read_bytes()[0x10:0x40].split(b'\0')[0].decode()


def original(dec, rel):
    for d, sub in dec:
        if sub and not rel.as_posix().startswith(sub + '/'):
            continue
        if (d / rel).is_file():
            return d / rel
    return None


def fself_eboot(tid):
    # the decrypted eboot.bin is still an encrypted SELF; Vita3K runs the fself made from FAGDec's ELF, or the
    # encrypted original (decrypted with the license) when there is no ELF
    if elf(tid).is_file():
        return make_fself(elf(tid).read_bytes(), compress=False)
    return None


def install_license(ux0, tid, rif):
    dst = ux0 / 'license' / tid / f'{content_id(rif)}.rif'
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(rif, dst)
    print(f'license {dst.name}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ux0', type=Path, default=DEFAULT_UX0)
    ap.add_argument('--title', default=BUILD_TID, choices=('PCSG00947', 'PCSG00953'), type=str.upper)
    ap.add_argument('--base', action='store_true')
    ap.add_argument('--dlc', action='store_true')
    ap.add_argument('--original', action='store_true')
    ap.add_argument('--original-eboot', action='store_true')
    a = ap.parse_args()
    tid = a.title
    app = a.ux0 / 'app' / tid
    dec = sources(tid)
    if a.base:
        for src, sub in reversed(dec):
            print(f'copying {src / (sub or "")} -> {app / (sub or "")}')
            shutil.copytree(src / (sub or ''), app / (sub or ''), dirs_exist_ok=True)
        if (eb := fself_eboot(tid)) is not None:
            (app / 'eboot.bin').write_bytes(eb)
        # the game's sce_module/*.suprx stay NPDRM-encrypted; Vita3K decrypts them with the NoNpDrm license
        install_license(a.ux0, tid, work_bin(tid))
    if a.dlc:
        for d in sorted(p for p in (ROOT / 'decrypted/addcont' / tid).iterdir() if p.is_dir()):
            dst = a.ux0 / 'addcont' / tid / d.name
            print(f'copying {d} -> {dst}')
            shutil.copytree(d, dst, dirs_exist_ok=True)
            for rif in (ROOT / 'dump/license' / tid / d.name).glob('*.rif'):
                install_license(a.ux0, tid, rif)
    patched = ROOT / 'build/rePatch' / tid
    files = sorted(p for p in patched.rglob('*') if p.is_file()) if patched.is_dir() else []
    for f in files:
        rel = f.relative_to(patched)
        dst = app / rel
        restore = a.original or (a.original_eboot and rel.as_posix() == 'eboot.bin')
        if not restore:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, dst)
            print(f'patched {rel}')
        elif rel.as_posix() == 'eboot.bin' and (eb := fself_eboot(tid)) is not None:
            dst.write_bytes(eb)
            print(f'restored {rel}')
        elif (src := original(dec, rel)) is not None:
            shutil.copyfile(src, dst)
            print(f'restored {rel}')
        else:
            dst.unlink(missing_ok=True)
            print(f'removed {rel}')


if __name__ == '__main__':
    main()
