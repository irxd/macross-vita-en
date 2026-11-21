"""Install the decrypted game into Vita3K for testing, and copy the patched files over it.

    python -P scripts/vita3k_install.py [--ux0 <Vita3K ux0 folder>] [--base] [--dlc] [--original]

--base       (re)copy the decrypted game with update 1.02 merged in (Vita3K reads only ux0/app; it merges updates
             when it installs them; 1.02 keeps its own patch/data and patch/stream folders), make an fself eboot from
             dump/eboot/patch/*/eboot.bin.elf, and add the NoNpDrm license
--dlc        install the 3 DLC (decrypted keys_XX.dat + sce_sys) to ux0/addcont and their licenses to ux0/license
--original   put the unpatched game files back instead of the patched ones (files the build adds are removed)
Without flags, only the files in build/rePatch/PCSG00947 are copied.
"""
import argparse, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from fself import make_fself

TID = 'PCSG00947'
DEFAULT_UX0 = Path.home() / 'AppData/Roaming/Vita3K/Vita3K/ux0'
DEC = [ROOT / 'decrypted/patch' / TID, ROOT / 'decrypted/app' / TID]    # 1.02 first
ELF = ROOT / 'dump/eboot/patch' / TID / 'eboot.bin.elf'


def content_id(rif):
    """Content id stored at 0x10 in a NoNpDrm .rif / work.bin."""
    return rif.read_bytes()[0x10:0x40].split(b'\0')[0].decode()


def original(rel):
    return next((d / rel for d in DEC if (d / rel).is_file()), None)


def fself_eboot():
    # the decrypted eboot.bin is still an encrypted SELF; Vita3K runs the fself made from FAGDec's ELF
    return make_fself(ELF.read_bytes(), compress=False)


def install_license(ux0, rif):
    dst = ux0 / 'license' / TID / f'{content_id(rif)}.rif'
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(rif, dst)
    print(f'license {dst.name}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ux0', type=Path, default=DEFAULT_UX0)
    ap.add_argument('--base', action='store_true')
    ap.add_argument('--dlc', action='store_true')
    ap.add_argument('--original', action='store_true')
    a = ap.parse_args()
    app = a.ux0 / 'app' / TID
    if a.base:
        for src in reversed(DEC):
            print(f'copying {src} -> {app}')
            shutil.copytree(src, app, dirs_exist_ok=True)
        (app / 'eboot.bin').write_bytes(fself_eboot())
        # the game's sce_module/*.suprx stay NPDRM-encrypted; Vita3K decrypts them with the NoNpDrm license
        install_license(a.ux0, ROOT / 'dump/app' / TID / 'sce_sys/package/work.bin')
    if a.dlc:
        for d in sorted(p for p in (ROOT / 'decrypted/addcont' / TID).iterdir() if p.is_dir()):
            dst = a.ux0 / 'addcont' / TID / d.name
            print(f'copying {d} -> {dst}')
            shutil.copytree(d, dst, dirs_exist_ok=True)
            for rif in (ROOT / 'dump/license' / TID / d.name).glob('*.rif'):
                install_license(a.ux0, rif)
    patched = ROOT / 'build/rePatch' / TID
    files = sorted(p for p in patched.rglob('*') if p.is_file()) if patched.is_dir() else []
    for f in files:
        rel = f.relative_to(patched)
        dst = app / rel
        if not a.original:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, dst)
            print(f'patched {rel}')
        elif rel.as_posix() == 'eboot.bin':
            dst.write_bytes(fself_eboot())
            print(f'restored {rel}')
        elif (src := original(rel)) is not None:
            shutil.copyfile(src, dst)
            print(f'restored {rel}')
        else:
            dst.unlink(missing_ok=True)
            print(f'removed {rel}')


if __name__ == '__main__':
    main()
