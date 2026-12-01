"""English for the few strings built into the eboot (pause menu, mission terrain, set-bonus levels).

Usage: python -P tools/build_eboot.py [--elf dump/eboot/patch/PCSG00947/eboot.bin.elf] [--auth .../self_auth.bin]
                                      [--out build/rePatch/PCSG00947]

Most on-screen text is in the GOP string tables, but a few strings are NUL-terminated UTF-8 in the eboot's read-only
data (the code is ARM, and loads their addresses with movw/movt pairs):
- the in-mission pause menu help lines ('#i{RD} #i{STA} ゲームに戻る', '#i{RR} ミッション終了')
- the mission terrain names (宇宙 / 空中 / 地上 and their combinations), copied into the mission info by index
- the set-bonus level suffixes (－ 小 中 大), printed after the effect name with '%s %s'
- '未設定' (weapon name fallback when a slot has no weapon)
The rest of the Japanese in the eboot is debug/assert messages and CSV column headers, which aren't shown.

text/eboot.json maps the first 10 hex digits of sha1(Japanese UTF-8) to English, like the string tables. Every
NUL-terminated string in the first (code + rodata) segment whose hash is in the table is overwritten in place: the
English must fit in the original bytes plus the NUL padding up to the next 4-byte boundary, the rest is filled with
NULs. Pointers don't move, so nothing else changes.

Input is the update 1.02 ELF from FAGDec (eboot.bin.elf); the output eboot.bin is a fake-signed SELF (tools/fself.py)
that rePatch loads from ux0:rePatch/PCSG00947/eboot.bin.
"""
import argparse
import hashlib
import json
import struct
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fself import authid_from_self_auth, make_fself, npdrm_from_content_id, official_info  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FAG = ROOT / 'dump/eboot/patch/PCSG00947'
TABLE = ROOT / 'text/eboot.json'


def seg0(elf):
    e_phoff, = struct.unpack_from('<I', elf, 28)
    _, off, _, _, filesz, *_ = struct.unpack_from('<8I', elf, e_phoff)
    return off, off + filesz


def patch(elf: bytes, table: dict) -> tuple[bytes, Counter]:
    out = bytearray(elf)
    lo, hi = seg0(elf)
    used, i = Counter(), lo
    while i < hi:
        j = elf.find(b'\0', i, hi)
        if j < 0:
            break
        s = elf[i:j]
        if s and elf[i - 1] == 0:
            k = hashlib.sha1(s).hexdigest()[:10]
            if k in table:
                try:
                    s.decode('utf8')
                except UnicodeDecodeError:
                    pass
                else:
                    end = j + 1
                    while end < hi and elf[end] == 0 and end % 4:
                        end += 1
                    en = table[k].encode('utf8')
                    if len(en) > end - i - 1:
                        raise ValueError(f'{k}: "{table[k]}" is {len(en)} bytes, only {end - i - 1} fit')
                    out[i:end] = en + bytes(end - i - len(en))
                    used[k] += 1
        i = j + 1
    return bytes(out), used


# The edition is built into the program: IsSoundEdition() is `mov r0, #0; bx lr` in PCSG00947's 1.02 eboot. When it
# returns 1 the game shows the Rune Pika Sound Edition title (title.ark all_limited), its 30 premium songs and
# ending_limited.ark. So PCSG00953 must never get PCSG00947's eboot as is.
SOUND_FLAG = 0x8146c4e8           # in PCSG00947's 1.02 ELF
SOUND_FLAG_953 = 0x8146c504       # in PCSG00953's own 1.02 ELF (a separate build: addresses differ)
# The SELF's NPDRM info (tools/fself.py) carries the content ID. Without it the Sound Edition finds no DLC: its DLC is
# installed under PCSG00947 (param.sfo INSTALL_DIR_ADDCONT) and the system falls back to the title ID. The block, the
# app version (1.02, not vita-make-fself's 1.00) and the minimum firmware (3.61) are copied from the update's official
# eboot.bin (with its signature, as tested on hardware), else made from these values.
VERSION_102, MIN_FW = 0x0001010200000000, 0x361
CONTENT_ID = {'PCSG00947': 'JP0700-PCSG00947_00-MACROSSDS0000000', 'PCSG00953': 'JP0700-PCSG00953_00-MACROSSDSRSE0000'}
FLAG_OFF, FLAG_ON = bytes.fromhex('0000a0e31eff2fe1'), bytes.fromhex('0100a0e31eff2fe1')


def _at(elf, va, n=8):
    e_phoff, = struct.unpack_from('<I', elf, 28)
    _, off, vaddr, *_ = struct.unpack_from('<8I', elf, e_phoff)
    return off + va - vaddr


def set_sound_edition(elf: bytes) -> bytes:
    """An eboot for the Sound Edition: PCSG00953's own ELF is checked and kept; PCSG00947's gets the flag set."""
    o = _at(elf, SOUND_FLAG_953)
    if elf[o:o + 8] == FLAG_ON:
        print('Sound Edition ELF: IsSoundEdition() already returns 1')
        return elf
    o = _at(elf, SOUND_FLAG)
    if elf[o:o + 8] != FLAG_OFF:
        raise ValueError(f'unknown ELF: {elf[o:o + 8].hex()} at {SOUND_FLAG:#x}')
    print('PCSG00947 ELF: IsSoundEdition() set to return 1')
    return elf[:o] + FLAG_ON + elf[o + 8:]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--elf', type=Path, default=FAG / 'eboot.bin.elf')
    ap.add_argument('--auth', type=Path, default=None, help='default: self_auth.bin next to the ELF')
    ap.add_argument('--title', default='PCSG00947', choices=('PCSG00947', 'PCSG00953'), type=str.upper,
                    help='PCSG00953: the Rune Pika Sound Edition (IsSoundEdition set to 1)')
    ap.add_argument('--out', type=Path, default=None, help='default: build/rePatch/<title>')
    ap.add_argument('--self', type=Path, default=None,
                    help="the update's official eboot.bin, for its NPDRM info (default: decrypted/patch/<title>/)")
    a = ap.parse_args()
    a.out = a.out or ROOT / 'build/rePatch' / a.title
    auth = a.auth or a.elf.with_name('self_auth.bin')
    table = json.loads(TABLE.read_text(encoding='utf8'))
    elf, used = patch(a.elf.read_bytes(), table)
    if a.title == 'PCSG00953':
        elf = set_sound_edition(elf)
    unused = set(table) - set(used)
    if unused:
        print(f'warning: {len(unused)} entries not found in the ELF: {sorted(unused)[:5]}')
    multi = {k: n for k, n in used.items() if n > 1}
    if multi:       # short strings could also match stray bytes in code: every entry is expected once
        print(f'warning: entries replaced more than once: {multi}')
    self_path = a.self or ROOT / 'decrypted/patch' / a.title / 'eboot.bin'
    info = official_info(self_path.read_bytes()) if self_path.is_file() else None
    if info is None:
        print(f'warning: no official SELF at {self_path}: header fields made from the content ID, without signature')
        info = {'npdrm': npdrm_from_content_id(CONTENT_ID[a.title]), 'version': VERSION_102, 'min_fw': MIN_FW}
    elif CONTENT_ID[a.title].encode() not in info['npdrm']:
        raise ValueError(f'{self_path} is not the {a.title} eboot')
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / 'eboot.bin').write_bytes(make_fself(elf, authid=authid_from_self_auth(auth), compress=False, **info))
    # rePatch gives a replaced eboot the capabilities in self_auth.bin next to it. Without it the game runs with
    # default ones: it boots, but DLC from ux0:reAddcont fails and hides the installed DLC too (tested on hardware)
    (a.out / 'self_auth.bin').write_bytes(auth.read_bytes())
    print(f'eboot.bin: {sum(used.values())} strings replaced ({len(used)} of {len(table)} entries)')


if __name__ == '__main__':
    main()
