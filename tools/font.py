"""Smaller Latin glyphs in the game font (data/font/multibyte_a.abf + multibyte_a_0.gxt, in the `resident` bundle).

English is much wider than Japanese at the stock glyph size, so the Latin glyphs (ASCII, Latin-1, curly quotes,
ellipsis) are scaled down to SCALE: each glyph's bitmap is resampled in place in the atlas (same top-left corner)
and its record is updated. Kana, kanji and full-width symbols are unchanged.

ABF = big-endian BFNT ("ENDIBIGE"): chunks BFNTHEAD, BFNTHDET, BFNTHCMN, BFNTPBLK, BFNTCBLK (glyph records), GENEEOF.
Glyph record (32 bytes): u32 code, u16 x, y, w, h (tight rectangle in the atlas), x-offset, y-offset (from the line
origin to the glyph top; the baseline is at y-offset + h of 'A', 34 px in multibyte_a), advance, u16 (15), 8 x 0.
The atlas is one 2048x2048 swizzled DXT5 GXT texture.

    python -P tools/font.py preview <out.png> "text"     render text with the patched font (layout check)
"""
import struct
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dxt  # noqa: E402
import gxt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCALE = 0.8
SPACE_ADVANCE = 6      # the stock space (12 px) leaves wide gaps between scaled words
FONTS = ('multibyte_a', 'multibyte_c')
LATIN = set(range(0x20, 0x7f)) | set(range(0xa0, 0x100)) | {0x2018, 0x2019, 0x201c, 0x201d, 0x2026, 0x152, 0x153}


def records(abf):
    off = abf.index(b'BFNTCBLK')
    size = struct.unpack_from('>I', abf, off + 8)[0]
    out = {}
    for p in range(off + 16, off + 16 + size, 32):
        v = struct.unpack_from('>I8H', abf, p)
        out[v[0]] = (p, list(v[1:]))
    return out


def scale_font(abf, gtx, scale=SCALE, codes=LATIN):
    """Return (abf, gxt) with the given glyphs scaled down."""
    abf = bytearray(abf)
    recs = records(abf)
    _, a = recs[ord('A')]
    baseline = a[5] + a[3]
    g = gxt.parse(gtx)
    t = g['texs'][0]
    w, h = t['w'], t['h']
    raw = gtx[t['off']:t['off'] + t['size']]
    lin = bytearray(dxt.unswizzle_blocks(raw, w, h))
    img = dxt.decode_dxt5(bytes(lin), w, h)
    touched = set()
    for code in sorted(codes):
        if code not in recs:
            continue
        p, (x, y, gw, gh, xo, yo, adv, lh) = recs[code]
        if gw and gh:
            glyph = img.crop((x, y, x + gw, y + gh))
            nw, nh = max(1, round(gw * scale)), max(1, round(gh * scale))
            small = glyph.resize((nw, nh), Image.LANCZOS)
            img.paste((0, 0, 0, 0), (x, y, x + gw, y + gh))
            img.paste(small, (x, y))
            for by in range(y // 4, (y + gh + 3) // 4):
                for bx in range(x // 4, (x + gw + 3) // 4):
                    touched.add((bx, by))
            nyo = baseline - round((baseline - yo) * scale)
            gw, gh, yo = nw, nh, nyo
        nadv = SPACE_ADVANCE if code == 0x20 else round(adv * scale)
        struct.pack_into('>5H', abf, p + 8, gw, gh, round(xo * scale), yo, nadv)
    px = img.load()
    bw = w // 4
    for bx, by in touched:
        block = [px[bx * 4 + i, by * 4 + j] for j in range(4) for i in range(4)]
        lin[(by * bw + bx) * 16:(by * bw + bx) * 16 + 16] = dxt.encode_dxt5_block(block)
    out = bytearray(gtx)
    out[t['off']:t['off'] + t['size']] = dxt.swizzle_blocks(bytes(lin), w, h)
    return bytes(abf), bytes(out)


@lru_cache(maxsize=None)
def source(name):
    import apk
    idx = apk.PackIndex(ROOT / 'decrypted/patch/PCSG00947/patch/data/pack.idx')
    sp = idx.read_subpack('resident')
    files = {e.path: e for e in sp.files}
    return (sp.read(files[f'data/font/{name}.abf']), sp.read(files[f'data/font/{name}_0.gxt']))


@lru_cache(maxsize=None)
def patched(name='multibyte_a'):
    """(abf, gxt) of a patched font, from the update's resident bundle."""
    return scale_font(*source(name))


def patched_files():
    """{bundle path: bytes} for build_patch.py."""
    out = {}
    for name in FONTS:
        abf, gtx = patched(name)
        out[f'data/font/{name}.abf'] = abf
        out[f'data/font/{name}_0.gxt'] = gtx
    return out


def preview(path, text, name='multibyte_a'):
    abf, gtx = patched(name)
    recs = records(abf)
    g = gxt.parse(gtx)
    t = g['texs'][0]
    img = dxt.decode_dxt5(dxt.unswizzle_blocks(gtx[t['off']:t['off'] + t['size']], t['w'], t['h']), t['w'], t['h'])
    lines = text.split('\\n')
    out = Image.new('RGBA', (900, 40 * len(lines) + 10), (30, 40, 70, 255))
    for row, line in enumerate(lines):
        pen = 10
        for ch in line:
            if ord(ch) not in recs:
                pen += 24
                continue
            _, (x, y, gw, gh, xo, yo, adv, lh) = recs[ord(ch)]
            if gw and gh:
                glyph = img.crop((x, y, x + gw, y + gh))
                out.alpha_composite(glyph, (pen + xo, row * 40 + yo - 10))
            pen += adv
    out.save(path)


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == 'preview':
        preview(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
        sys.exit(1)
