"""Artdink ARK UI layouts (`.ark`): sprite rectangles in their GXT textures.

    "ENDILTLE" + 8 zero bytes
    ARK ARKF   header
    ARK TEX2   texture list (names in GENESTRT)
    ARK TXOS   sprites: u32 count, u32 entry_size (0x40), u32 header_size (0x10), 0; entries (16 x u32):
               [0] flags (0x80000000), [1] ?, [2] texture index, [3] x, [4] y, [5] w, [6] h, [7..8] 0x10001,
               [11] name (GENESTRT index)
    ARK LAY2   layout objects (positions, animation), not needed for texture edits
    GENESTRT, GENEEOF

    python -P -X utf8 tools/ark.py <file.ark>     list sprites
"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gop import ChunkFile  # noqa: E402


def sprites(data):
    """{name: (texture_index, x, y, w, h)}"""
    cf = ChunkFile(data)
    tx = next(b for t, b in cf.chunks if t == b'ARK TXOS')
    n, esz, hdr, _ = struct.unpack_from('<4I', tx)
    out = {}
    for i in range(n):
        e = struct.unpack_from('<%dI' % (esz // 4), tx, hdr + i * esz)     # entries are 0x40 or 0x30 bytes
        out[cf.strings[e[11]]] = (e[2], e[3], e[4], e[5], e[6])
    return out


def box(spr, name, dx0=0, dy0=0, dx1=0, dy1=0):
    """(x0, y0, x1, y1) of a sprite, optionally shrunk/moved by deltas."""
    _, x, y, w, h = spr[name]
    return (x + dx0, y + dy0, x + w + dx1, y + h + dy1)


if __name__ == '__main__':
    for name, v in sprites(Path(sys.argv[1]).read_bytes()).items():
        print(name, *v)
