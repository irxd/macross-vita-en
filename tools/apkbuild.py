"""Write Artdink APK indexes and archives (see apk.py for the format).

The patch only rebuilds the **update's** pack set (`patch/data/pack.idx`, `data_rom.apk`, `data.apk`):

- Changed files are appended to the end of `data_rom.apk` (original data stays where it is, so xdelta patches stay
  small). Files the update doesn't have yet (base-game only) are added to its tree: the update's entries override the
  base game's by path.
- Changed bundled files (PACKFSHD bundles inside `data.apk`, e.g. `systext`, `resident`) are written into a rebuilt
  bundle appended to the end of `data.apk`; its PACKFSLS entry (offset, size, MD5) is updated in `data.apk` and
  in `pack.idx`.
- PACKHEDR hashes are kept as they are (they aren't an MD5 of the pack; probably a build id).
"""
import hashlib
import struct
import zlib

from apk import DIR, EMPTY, FILE, MAGIC, PackIndex, SubPack, build_strtab, chunk, read_chunks, read_strtab

ALIGN = 0x200       # file data alignment inside data_rom.apk
BUNDLE_ALIGN = 0x800


class Node:
    __slots__ = ('kind', 'pack', 'offset', 'size', 'zsize', 'children')

    def __init__(self, kind=DIR, pack=0, offset=0, size=0, zsize=0):
        self.kind, self.pack, self.offset, self.size, self.zsize = kind, pack, offset, size, zsize
        self.children = {} if kind == DIR else None


def tree_from_index(entries):
    """entries: iterable of (path, kind, pack, offset, size, zsize) -> root Node."""
    root = Node()
    for path, kind, pack, off, size, zsize in entries:
        parts = path.split('/')
        d = root
        for p in parts[:-1]:
            d = d.children.setdefault(p, Node())
        d.children[parts[-1]] = Node(kind, pack, off, size, zsize)
    return root


def build_toc(root, names):
    """Serialise the tree. `names` is the list to append to (it may already hold pack names); names are added in
    depth-first order, each once. Entries: every directory's children form one block, sorted by name, and blocks are
    allocated depth-first. Returns the PACKTOC body."""
    index = {n: i for i, n in enumerate(names)}

    def name(s):
        if s not in index:
            index[s] = len(names)
            names.append(s)
        return index[s]

    def walk_names(node):
        for k in sorted(node.children, key=lambda s: s.encode()):
            name(k)
            if node.children[k].kind == DIR:
                walk_names(node.children[k])

    name('')
    walk_names(root)
    entries = [None]

    def alloc(node, slot, nm):
        kids = sorted(node.children.items(), key=lambda kv: kv[0].encode())
        first = len(entries)
        entries.extend([None] * len(kids))
        entries[slot] = struct.pack('<6I16x', DIR, name(nm), 0, 0, first if kids else 0, len(kids))
        for i, (k, ch) in enumerate(kids):
            if ch.kind == DIR:
                alloc(ch, first + i, k)
            else:
                entries[first + i] = struct.pack('<IIII QQQ', ch.kind, name(k), ch.pack, 0, ch.offset, ch.size,
                                                 ch.zsize)

    alloc(root, 0, '')
    return struct.pack('<4I', 0x28, len(entries), 0x10, 0) + b''.join(entries)


def fsls_body(items):
    """items: [(name_index, pack, offset, size, md5)]"""
    return struct.pack('<4I', len(items), 0x28, 0x10, 0) + b''.join(
        struct.pack('<IIQQ16s', *it) for it in items)


def walk_files(node, prefix=''):
    for k, ch in node.children.items():
        if ch.kind == DIR:
            yield from walk_files(ch, f'{prefix}{k}/')
        else:
            yield prefix + k, ch


def find(root, path):
    node = root
    for p in path.split('/'):
        node = node.children.get(p) if node.children is not None else None
        if node is None:
            return None
    return node


def pack_header(hedr, toc_body, fsls, names, end_slot=False):
    """pack.idx or .apk header. Archive-level string tables have no end slot (end_slot=False)."""
    out = MAGIC + b''.join(chunk(b'PACKHEDR', h) for h in hedr) + chunk(b'PACKTOC ', toc_body)
    out += chunk(b'PACKFSLS', fsls) + chunk(b'GENESTRT', build_strtab(names, False, end_slot)) + chunk(b'GENEEOF ', b'')
    return out


class ApkHeader:
    """The header of one .apk (PACKHEDR, PACKTOC, PACKFSLS, GENESTRT) and where its data starts."""

    def __init__(self, data):
        tags = {}
        for t, o, s in read_chunks(data):
            tags.setdefault(t, []).append((o, s))
        self.hedr = bytearray(data[tags[b'PACKHEDR'][0][0]:][:0x20])
        self.names = read_strtab(data, tags[b'GENESTRT'][0][0])
        toff = tags[b'PACKTOC '][0][0]
        esz, n, hdr, _ = struct.unpack_from('<4I', data, toff)
        self.toc = [struct.unpack_from('<IIII QQQ', data, toff + hdr + i * esz) for i in range(n)]
        foff, fsize = tags[b'PACKFSLS'][0]
        n, esz, hdr, _ = struct.unpack_from('<4I', data, foff)
        self.fsls = [list(struct.unpack_from('<IIQQ16s', data, foff + hdr + i * esz)) for i in range(n)]
        self.data_start = struct.unpack_from('<I', self.hedr, 8)[0]
        self.header_end = tags[b'GENEEOF '][0][0]

    def files(self):
        """(path, kind, pack, offset, size, zsize) from this header's own tree."""
        out = []

        def walk(i, prefix):
            kind, name, a, b, first, count, zs = self.toc[i]
            if kind == DIR:
                nm = self.names[name]
                for c in range(first & 0xffffffff, (first & 0xffffffff) + (first >> 32)):
                    walk(c, f'{prefix}{nm}/' if nm else prefix)
            else:
                out.append((prefix + self.names[name], kind, a, first, count, zs))

        walk(0, '')
        return out


def compress(data):
    return zlib.compress(data, 9)


def build_subpack(sp, replace=None, only_replaced=False):
    """Rebuild a PACKFSHD bundle (apk.SubPack). replace: {path: new uncompressed bytes}. Header: u32 0x10000,
    u32 0x20, u32 count, u32 0x20, u32 offset of the GENEEOF chunk, 3 x u32 0. Files follow GENEEOF in index
    order, 16-byte aligned, zlib unless stored in the original.
    only_replaced: keep only the replaced files (a base-game bundle added to the update: the untouched files stay
    in the base game, so the patch carries no unchanged game data)."""
    replace = replace or {}
    files = [e for e in sp.files if e.path in replace] if only_replaced else sp.files
    blobs = []
    for e in files:
        if e.path in replace:
            raw = replace[e.path]
            blobs.append((compress(raw) if e.zsize else raw, len(raw), bool(e.zsize)))
        else:
            blobs.append((sp.data[e.offset:e.offset + (e.zsize or e.size)], e.size, bool(e.zsize)))
    n = len(files)
    head_len = 16 + 16 + 0x20 + 0x20 * n
    head_len += -head_len % 16
    strtab = chunk(b'GENESTRT', build_strtab(sp.names, False, False))
    eof_at = head_len + len(strtab)
    data_at = eof_at + 16
    entries, pos = [], data_at
    for e, (blob, size, z) in zip(files, blobs):
        entries.append(struct.pack('<IIQQQ', sp.names.index(e.path), e.pack, pos, size, len(blob) if z else 0))
        pos += len(blob) + (-len(blob) % 16)
    hd = struct.pack('<8I', 0x10000, 0x20, n, 0x20, eof_at, 0, 0, 0) + b''.join(entries)
    out = bytearray(MAGIC + chunk(b'PACKFSHD', hd) + strtab + chunk(b'GENEEOF ', b''))
    assert len(out) == data_at
    for blob, _, _ in blobs:
        out += blob + bytes(-len(blob) % 16)
    return bytes(out)


def _copy(src, dst, start, length, bufsize=1 << 24):
    src.seek(start)
    while length > 0:
        b = src.read(min(bufsize, length))
        if not b:
            raise IOError('unexpected end of file')
        dst.write(b)
        length -= len(b)


def write_update(src_dir, out_dir, files=None, bundles=None, base_bundles=None):
    """Write a patched copy of the update's pack set.

    src_dir:  folder with the update's pack.idx, data.apk, data_rom.apk (decrypted .../patch/data)
    out_dir:  where to write pack.idx, data.apk, data_rom.apk (field.apk is never changed)
    files:    {path: bytes} for the TOC (data_rom.apk); paths the update doesn't have are added
    bundles:  {bundle name: {path: bytes}} changes to bundles of the update's data.apk
    base_bundles: {bundle name: (apk.SubPack from the base game, {path: bytes})} bundles the update doesn't have;
              they are added to the update's data.apk
    Returns the list of written files.
    """
    from pathlib import Path
    src_dir, out_dir = Path(src_dir), Path(out_dir)
    files, bundles, base_bundles = files or {}, bundles or {}, base_bundles or {}
    out_dir.mkdir(parents=True, exist_ok=True)
    idx = PackIndex(src_dir / 'pack.idx')
    pack_no = {Path(n).name: i for i, n in enumerate(idx.names[:len(idx.packs)])}
    rom_no, dat_no = pack_no['data_rom.apk'], pack_no['data.apk']

    # --- data_rom.apk ---------------------------------------------------------------------------------------
    rom_path = src_dir / 'data_rom.apk'
    with open(rom_path, 'rb') as fh:
        rom = ApkHeader(fh.read(0x400000))
    rom_size = rom_path.stat().st_size
    root = tree_from_index(rom.files())
    for path in files:
        if find(root, path) is None:
            parts = path.split('/')
            d = root
            for p in parts[:-1]:
                d = d.children.setdefault(p, Node())
            d.children[parts[-1]] = Node(FILE)
    names = [idx.names[rom_no]]
    toc = build_toc(root, names)
    hedr = bytearray(rom.hedr)
    head = pack_header([bytes(hedr)], toc, fsls_body([]), names)
    ds = len(head) + (-len(head) % BUNDLE_ALIGN)
    shift = ds - rom.data_start
    old_end = rom_size + shift
    pos = old_end + (-old_end % ALIGN)
    appended = []
    for path, node in walk_files(root):
        if path in files:
            raw = files[path]
            blob = compress(raw)
            node.kind, node.pack, node.offset, node.size, node.zsize = FILE, 0, pos, len(raw), len(blob)
            appended.append((pos, blob))
            pos += len(blob) + (-len(blob) % ALIGN)
        else:
            node.offset += shift
    struct.pack_into('<I', hedr, 8, ds)
    names = [idx.names[rom_no]]
    toc = build_toc(root, names)
    head = pack_header([bytes(hedr)], toc, fsls_body([]), names)
    assert len(head) <= ds
    with open(rom_path, 'rb') as src, open(out_dir / 'data_rom.apk', 'wb') as dst:
        dst.write(head + bytes(ds - len(head)))
        _copy(src, dst, rom.data_start, rom_size - rom.data_start)
        for at, blob in appended:
            dst.write(bytes(at - dst.tell()))
            dst.write(blob)
        dst.write(bytes(-dst.tell() % 16))
    rom_hedr = bytes(hedr)

    # --- data.apk -------------------------------------------------------------------------------------------
    dat_path = src_dir / 'data.apk'
    dat_size = dat_path.stat().st_size
    with open(dat_path, 'rb') as fh:
        dat = ApkHeader(fh.read(0x800))
    with open(dat_path, 'rb') as fh:
        new_bundles = {}
        for name, repl in bundles.items():
            e = next(f for f in dat.fsls if dat.names[f[0]] == name)
            fh.seek(e[2])
            new_bundles[name] = build_subpack(SubPack(fh.read(e[3])), repl)
    for name, (sp, repl) in base_bundles.items():
        new_bundles[name] = build_subpack(sp, repl, only_replaced=True)
    bnames = list(dat.names)
    fsls = {dat.names[f[0]]: list(f) for f in dat.fsls}
    pos = dat_size + (-dat_size % BUNDLE_ALIGN)
    tail = []
    for name, blob in new_bundles.items():
        if name not in bnames:
            bnames.append(name)
        fsls[name] = [bnames.index(name), 0, pos, len(blob), hashlib.md5(blob).digest()]
        tail.append((pos, blob))
        pos += len(blob) + (-len(blob) % BUNDLE_ALIGN)
    dnames = bnames[:2]
    dtoc = build_toc(Node(), dnames)
    assert dnames == bnames[:2]
    items = [fsls[n] for n in sorted(fsls, key=lambda s: s.encode())]
    dhead = pack_header([bytes(dat.hedr)], dtoc, fsls_body(items), bnames)
    assert len(dhead) <= dat.data_start, 'data.apk header outgrew its data start'
    with open(dat_path, 'rb') as src, open(out_dir / 'data.apk', 'wb') as dst:
        dst.write(dhead + bytes(dat.data_start - len(dhead)))
        _copy(src, dst, dat.data_start, dat_size - dat.data_start)
        for at, blob in tail:
            dst.write(bytes(at - dst.tell()))
            dst.write(blob)

    # --- pack.idx -------------------------------------------------------------------------------------------
    entries = [(e.path, idx.toc[e.index][0], e.pack, e.offset, e.size, e.zsize) for e in idx.files
               if e.pack != rom_no]
    entries += [(p, n.kind, rom_no, n.offset, n.size, n.zsize) for p, n in walk_files(root)]
    iroot = tree_from_index(entries)
    inames = idx.names[:len(idx.packs)]
    itoc = build_toc(iroot, inames)
    tags = {t: (o, s) for t, o, s in read_chunks(idx.data)}
    fo = tags[b'PACKFSLS'][0]
    n, esz, hh, _ = struct.unpack_from('<4I', idx.data, fo)
    ifsls = [list(struct.unpack_from('<IIQQ16s', idx.data, fo + hh + i * esz)) for i in range(n)]
    byname = {(idx.names[f[0]], f[1]): f for f in ifsls}
    for name, f in fsls.items():
        byname[(name, dat_no)] = [None, dat_no, f[2], f[3], f[4]]
    keyed = sorted(byname.items(), key=lambda kv: (kv[0][1], [i for i, f in enumerate(ifsls) if f is kv[1]] or [n]))
    for (name, _), f in keyed:
        if name not in inames:
            inames.append(name)
    for (name, _), f in byname.items():
        f[0] = inames.index(name)
    ilist = [byname[k] for k in sorted(byname, key=lambda k: k[0].encode())]
    hedrs = [idx.data[o:o + 0x20] for t, o, s in read_chunks(idx.data) if t == b'PACKHEDR']
    h = bytearray(hedrs[rom_no])
    h[8:12] = rom_hedr[8:12]          # new data start; the rest (pack number, hash) stays
    hedrs[rom_no] = bytes(h)
    (out_dir / 'pack.idx').write_bytes(pack_header(hedrs, itoc, fsls_body(ilist), inames))
    return [out_dir / 'pack.idx', out_dir / 'data.apk', out_dir / 'data_rom.apk']
