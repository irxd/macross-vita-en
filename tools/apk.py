"""Artdink APK archives (Macross Delta Scramble, PS Vita).

`data/pack.idx` is the index for `data.apk`, `data_rom.apk` and `field.apk`. All of them are Artdink chunk files:

    "ENDILTLE" + 8 zero bytes                          (little-endian marker)
    chunks: char tag[8], u64 size, body[size]          (until "GENEEOF ")

pack.idx chunks:
    PACKHEDR (one per pack)  u32 0x10000, u32 pack_no, u32 data_start, u32 2, u8 hash[16]
    PACKTOC                  u32 entry_size (0x28), u32 count, u32 header_size (0x10), u32 0, entries:
        dir:   u32 1,     u32 name, u32 0, u32 0, u32 first_child, u32 child_count, 0, 0, 0, 0
        file:  u32 0x200, u32 name, u32 pack, u32 0, u64 offset, u64 size, u64 zsize (0 = stored)
               (offset is absolute in the pack file; zsize != 0 means zlib data of that length)
    PACKFSLS                 sub-archives (packs inside the apks), u32 count, u32 entry_size, u32 header_size, 0;
                             entries: u32 name, u32 pack, u64 offset, u64 size, u8 hash[16]
    GENESTRT                 string table: u32 count, u32 header_size, u32 data_start, u32 total,
                             u32 offsets[count], then NUL-terminated UTF-8 names
    GENEEOF

The update has its own pack.idx + apks in `patch/data/`. Its pack names start with "patch/" (it also names a
`patch/data/debug_rom.apk` that is not shipped). Its file paths are the same `data/...` paths: they override the
base game's entries.

Usage:
    python -P tools/apk.py list <pack.idx>                 list files (path, pack, offset, size, zsize)
    python -P tools/apk.py extract <pack.idx> <out_dir> [path_prefix]
    python -P tools/apk.py subextract <pack.idx> <out_dir> [bundle ...]   PACKFSLS bundles -> <out_dir>/<bundle>/
"""
import struct
import sys
import zlib
from pathlib import Path

MAGIC = b'ENDILTLE' + bytes(8)
DIR, FILE, EMPTY = 1, 0x200, 0  # EMPTY: a 0-byte file


def read_chunks(data):
    """Return [(tag, body_offset, size)] of a chunk file."""
    if data[:16] != MAGIC:
        raise ValueError('not an ENDILTLE chunk file')
    out, off = [], 16
    while off + 16 <= len(data):
        tag = data[off:off + 8]
        size = struct.unpack_from('<Q', data, off + 8)[0]
        out.append((tag, off + 16, size))
        if tag == b'GENEEOF ':
            break
        off += 16 + size
    return out


def read_strtab(data, off):
    n, hdr, start, _total = struct.unpack_from('<4I', data, off)
    offs = struct.unpack_from(f'<{n}I', data, off + hdr)
    base = off + start
    return [data[base + o:data.index(b'\0', base + o)].decode('utf-8') for o in offs]


def build_strtab(strings, dedup=True, end_slot=True):
    """GENESTRT body: u32 count, u32 0x10, u32 data_start, u32 total, u32 offsets[count + 1] (the last one is the
    end of the string data; padded to 16), NUL-terminated UTF-8 strings (equal strings share one offset when
    dedup), padded to 16. pack.idx tables have no end slot (end_slot=False)."""
    offs, blob, seen = [], bytearray(), {}
    for s in strings:
        if dedup and s in seen:
            offs.append(seen[s])
            continue
        seen[s] = len(blob)
        offs.append(len(blob))
        blob += s.encode('utf-8') + b'\0'
    if end_slot:
        offs.append(len(blob))
    blob += bytes(-len(blob) % 16)
    start = 0x10 + 4 * len(offs)
    start += -start % 16
    head = struct.pack('<4I', len(strings), 0x10, start, start + len(blob))
    table = struct.pack(f'<{len(offs)}I', *offs)
    return head + table + bytes(start - 0x10 - len(table)) + bytes(blob)


def chunk(tag, body):
    """One chunk; the body is zero-padded to 16 bytes (the size field includes the padding)."""
    body = bytes(body) + bytes(-len(body) % 16)
    return tag + struct.pack('<Q', len(body)) + body


class Entry:
    __slots__ = ('index', 'path', 'pack', 'offset', 'size', 'zsize')

    def __init__(self, index, path, pack, offset, size, zsize):
        self.index, self.path, self.pack = index, path, pack
        self.offset, self.size, self.zsize = offset, size, zsize


class PackIndex:
    def __init__(self, path):
        self.path = Path(path)
        self.data = data = self.path.read_bytes()
        self.chunks = read_chunks(data)
        tags = {}
        for tag, off, size in self.chunks:
            tags.setdefault(tag, []).append((off, size))
        self.names = read_strtab(data, tags[b'GENESTRT'][0][0])
        self.packs = []
        for off, _ in tags[b'PACKHEDR']:
            _ver, no, start, _x = struct.unpack_from('<4I', data, off)
            self.packs.append((no, start))
        toff = tags[b'PACKTOC '][0][0]
        esz, n, hdr, _ = struct.unpack_from('<4I', data, toff)
        self.toc = [struct.unpack_from('<IIII QQQ', data, toff + hdr + i * esz) for i in range(n)]
        self.entry_size = esz
        self.files = []
        self._walk(0, '')
        self.subpacks = []
        if b'PACKFSLS' in tags:
            foff = tags[b'PACKFSLS'][0][0]
            fn, fesz, fhdr, _ = struct.unpack_from('<4I', data, foff)  # count first here
            for i in range(fn):
                name, pack, off, size = struct.unpack_from('<IIQQ', data, foff + fhdr + i * fesz)
                self.subpacks.append((self.names[name] if name < len(self.names) else f'#{name}', pack, off, size))

    def _walk(self, i, prefix):
        kind, name, a, b, first, count, zs = self.toc[i]
        if kind == DIR:
            first, count = first & 0xffffffff, first >> 32
            nm = self.names[name]
            p = f'{prefix}{nm}/' if nm else prefix
            for c in range(first, first + count):
                self._walk(c, p)
        elif kind in (FILE, EMPTY):
            self.files.append(Entry(i, prefix + self.names[name], a, first, count, zs))
        else:
            raise ValueError(f'unknown TOC entry kind {kind:#x} at {i}')

    def pack_file(self, pack_no):
        """Pack file path for a pack number (names[pack_no] is its relative path, e.g. data/data_rom.apk)."""
        name = Path(self.names[pack_no])
        # pack.idx sits in the pack's own folder: strip that folder's depth to get the app root
        return self.path.parents[len(name.parent.parts)] / name

    def read(self, e, fh=None):
        close = fh is None
        fh = fh or open(self.pack_file(e.pack), 'rb')
        try:
            fh.seek(e.offset)
            raw = fh.read(e.zsize or e.size)
        finally:
            if close:
                fh.close()
        out = zlib.decompress(raw) if e.zsize else raw
        if len(out) != e.size:
            raise ValueError(f'{e.path}: size {len(out)} != {e.size}')
        return out

    def read_subpack(self, name):
        for n, pack, off, size in self.subpacks:
            if n == name:
                with open(self.pack_file(pack), 'rb') as fh:
                    fh.seek(off)
                    return SubPack(fh.read(size))
        raise KeyError(name)


class SubPack:
    """A preload bundle listed in PACKFSLS (boot, resident, systext, ...). Chunk file:

        PACKFSHD  u32 0x10000, u32 header_size (0x20), u32 count, u32 entry_size (0x20), u32 0x100, 0, 0, 0,
                  entries: u32 name, u32 flags (2), u64 offset, u64 size, u64 zsize (0 = stored)
                  (offset is relative to the start of the bundle)
        GENESTRT  full paths (data/font/..., data/gop/...)
        GENEEOF   then the file data

    Some bundled files also exist in the main TOC (they must be patched in both places), others only here
    (data/font/* is only in `resident`).
    """

    def __init__(self, data):
        self.data = data
        tags = {t: (o, s) for t, o, s in read_chunks(data)}
        self.names = read_strtab(data, tags[b'GENESTRT'][0])
        hoff = tags[b'PACKFSHD'][0]
        _ver, hdr, n, esz = struct.unpack_from('<4I', data, hoff)
        self.files = []
        for i in range(n):
            name, flags, off, size, zsize = struct.unpack_from('<IIQQQ', data, hoff + hdr + i * esz)
            self.files.append(Entry(i, self.names[name], flags, off, size, zsize))

    def read(self, e):
        raw = self.data[e.offset:e.offset + (e.zsize or e.size)]
        out = zlib.decompress(raw) if e.zsize else raw
        if len(out) != e.size:
            raise ValueError(f'{e.path}: size {len(out)} != {e.size}')
        return out


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    cmd, idx = argv[0], PackIndex(argv[1])
    if cmd == 'list':
        for e in idx.files:
            print(f'{e.path}\t{e.pack}\t{e.offset:#x}\t{e.size}\t{e.zsize}')
        for s in idx.subpacks:
            print('SUBPACK', *s, sep='\t')
    elif cmd == 'extract':
        out = Path(argv[2])
        prefix = argv[3] if len(argv) > 3 else ''
        handles = {}
        for e in idx.files:
            if not e.path.startswith(prefix):
                continue
            if e.pack not in handles:
                pf = idx.pack_file(e.pack)
                handles[e.pack] = open(pf, 'rb') if pf.exists() else None
                if handles[e.pack] is None:
                    print(f'warning: {pf} is missing, skipping its files', file=sys.stderr)
            fh = handles[e.pack]
            if fh is None:
                continue
            dst = out / e.path
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(idx.read(e, fh))
        for fh in handles.values():
            if fh:
                fh.close()
    elif cmd == 'subextract':
        out = Path(argv[2])
        names = argv[3:] or [s[0] for s in idx.subpacks]
        for name in names:
            sp = idx.read_subpack(name)
            for e in sp.files:
                dst = out / name / e.path
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(sp.read(e))
            print(f'{name}: {len(sp.files)} files')
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
