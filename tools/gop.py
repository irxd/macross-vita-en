"""Artdink GOP data tables (`.gop`), and ENDILTLE chunk files with a GENESTRT string table (`.ark`).

    (no file header: a .gop starts directly with its first chunk; an .ark starts with "ENDILTLE" + 8 zero bytes)
    GOP GFIN, GOP GMET (schema), GOP GREC, GENESTRT (strings), GOP GDAT (rows), GENEEOF

Rows refer to strings by **index** into GENESTRT, so a string can be replaced by rebuilding only the GENESTRT chunk.
Text tables (`data/gop/text/ja/gop_text_*.gop`) hold `TEXT_*` ids and their UTF-8 text, with `\\n` line breaks and
`%1%`-style placeholders.

    python -P -X utf8 tools/gop.py strings <file>      print index and string
"""
import struct
import sys

from apk import MAGIC, build_strtab, chunk, read_strtab


class ChunkFile:
    def __init__(self, data):
        # .ark files start with the ENDILTLE marker, .gop files start directly with their first chunk
        self.magic = MAGIC if data[:16] == MAGIC else b''
        if not self.magic and data[:4] != b'GOP ':
            raise ValueError('not an Artdink chunk file')
        self.chunks, off = [], len(self.magic)
        while off + 16 <= len(data):
            tag = data[off:off + 8]
            size = struct.unpack_from('<Q', data, off + 8)[0]
            self.chunks.append([tag, data[off + 16:off + 16 + size]])
            off += 16 + size
            if tag == b'GENEEOF ':
                break
        self.tail = data[off:]
        st = self.strtab_chunk()
        self.dedup = False
        self.strings = read_strtab(st[1], 0) if st else []
        if st:
            n, hdr, _, _ = struct.unpack_from('<4I', st[1], 0)
            offs = struct.unpack_from(f'<{n}I', st[1], hdr)
            self.dedup = len(set(offs)) < n
        self._orig = list(self.strings)

    def strtab_chunk(self):
        return next((c for c in self.chunks if c[0] == b'GENESTRT'), None)

    def build(self):
        if self.strtab_chunk() and self.strings != self._orig:
            self.strtab_chunk()[1] = build_strtab(self.strings, self.dedup)
        return self.magic + b''.join(chunk(t, b) for t, b in self.chunks) + self.tail


def is_japanese(s):
    return any('　' <= c <= '鿿' or '＀' <= c <= '￯' for c in s)


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] != 'strings':
        print(__doc__)
        sys.exit(1)
    cf = ChunkFile(open(sys.argv[2], 'rb').read())
    for i, s in enumerate(cf.strings):
        print(i, repr(s))
