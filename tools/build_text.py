"""English text for the GOP text tables (`data/gop/text/ja/gop_text_*.gop`).

Translations: `text/gop/<table>.json` (table = file name without `gop_text_` and `.gop`, e.g. `menu`), mapping the
first 10 hex digits of sha1(Japanese UTF-8) to the English. No Japanese is stored in the repo.

Every Japanese string of a table's GENESTRT is replaced by its translation (rows refer to strings by index, so
nothing else changes). Strings without a translation stay Japanese and are counted.

    python -P -X utf8 tools/build_text.py dump [out.json]     source strings for translating (local only: extracted/)
    python -P -X utf8 tools/build_text.py stats               translated / missing per table
"""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gop import ChunkFile, is_japanese  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEXT_DIR = ROOT / 'text' / 'gop'
TEXT_PREFIX = 'data/gop/text/ja/'


def key(s):
    return hashlib.sha1(s.encode('utf-8')).hexdigest()[:10]


def table_name(path):
    return Path(path).name[len('gop_text_'):-len('.gop')]


def load_translations(table):
    p = TEXT_DIR / f'{table}.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}


def test_english(s):
    """Placeholder English for pipeline tests: each run of Japanese becomes Latin text of a similar width,
    keeping line breaks and placeholders."""
    words = 'Lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor'.split()
    i = 0

    def rep(m):
        nonlocal i
        n = max(1, len(m.group()) // 3)
        out = ' '.join(words[(i + k) % len(words)] for k in range(n))
        i += n
        return out
    return re.sub(r'[　-鿿＀-￯]+', rep, s)


_ADV = None


def advances():
    """codepoint -> advance (px) in the patched main font (font.py scales the Latin glyphs)."""
    global _ADV
    if _ADV is None:
        import font
        _ADV = {code: v[6] for code, (_, v) in font.records(font.patched('multibyte_a')[0]).items()}
    return _ADV


CODE = re.compile(r'#C\{[^}]*\}|#i\{[^}]*\}|%\d*[sd]|%\d+%|%%')


def text_width(s):
    adv = advances()
    w = 0
    for m in re.split(f'({CODE.pattern})', s):
        if not m:
            continue
        if m.startswith('#C{'):
            continue
        if m.startswith('#i{'):
            w += 24
        elif m.startswith('%') and m != '%%':
            w += 60 if m.endswith('s') else 30
        else:
            w += sum(adv.get(ord(c), 24) for c in m)
    return w


def wrap(en, ja):
    """Word-wrap each English line to the width of the Japanese box (its widest line). One-line Japanese strings
    are labels and are left alone. Returns (text, too_many_lines)."""
    ja_lines = ja.split('\n')
    if len(ja_lines) < 2:
        return en, False
    box = max(text_width(l) for l in ja_lines)
    out = []
    for line in en.split('\n'):
        if text_width(line) <= box:
            out.append(line)
            continue
        cur = ''
        for word in line.split(' '):
            cand = f'{cur} {word}' if cur else word
            if cur and text_width(cand) > box:
                out.append(cur)
                cur = word
            else:
                cur = cand
        out.append(cur)
    return '\n'.join(out), len(out) > len(ja_lines)


def translate_gop(data, table, stats=None, test=False):
    cf = ChunkFile(data)
    tr = load_translations(table)
    used, missing = set(), 0
    end = cf.strings.index('TABLE') if 'TABLE' in cf.strings else len(cf.strings)   # metadata after it
    for i, s in enumerate(cf.strings[:end]):
        if not is_japanese(s):
            continue
        k = key(s)
        if k in tr:
            cf.strings[i], over = wrap(tr[k], s)
            used.add(k)
            if over and stats is not None:
                stats.setdefault('_lines', []).append((table, k))
        elif test:
            cf.strings[i] = test_english(s)
        else:
            missing += 1
    if stats is not None:
        st = stats.setdefault(table, {'translated': 0, 'missing': 0, 'unused': set(tr)})
        st['translated'] += len(used)
        st['missing'] += missing
        st['unused'] -= used
    return cf.build()


def context_pairs(strings):
    """(id, japanese) pairs: each Japanese string with the TEXT_* id before it."""
    last = ''
    for s in strings:
        if s == 'TABLE':      # table metadata follows (author, description): never shown
            return
        if is_japanese(s):
            yield last, s
        elif s.startswith(('TEXT_', 'CV_')):
            last = s


def source_tables(src):
    """{table: bytes} from a dict-like source of the 28 text GOPs (path -> bytes)."""
    return {table_name(p): b for p, b in src.items() if p.startswith(TEXT_PREFIX)}


def main(argv):
    import apk
    if not argv or argv[0] not in ('dump', 'stats'):
        print(__doc__)
        return 1
    idx = apk.PackIndex(ROOT / 'decrypted/patch/PCSG00947/patch/data/pack.idx')
    sp = idx.read_subpack('resident')
    src = {e.path: sp.read(e) for e in sp.files if e.path.startswith(TEXT_PREFIX)}
    tables = source_tables(src)
    if argv[0] == 'dump':
        out = Path(argv[1]) if len(argv) > 1 else ROOT / 'extracted' / 'text_dump.json'
        dump = {}
        for t, b in sorted(tables.items()):
            tr = load_translations(t)
            rows, seen = [], set()
            for ident, s in context_pairs(ChunkFile(b).strings):
                k = key(s)
                if k in seen:
                    continue
                seen.add(k)
                rows.append({'key': k, 'id': ident, 'ja': s, 'en': tr.get(k, '')})
            dump[t] = rows
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(dump, ensure_ascii=False, indent=1), encoding='utf-8')
        print(f'{out}: {sum(len(v) for v in dump.values())} strings in {len(dump)} tables')
    else:
        stats = {}
        for t, b in sorted(tables.items()):
            translate_gop(b, t, stats)
        lines = stats.pop('_lines', [])
        tot_t = tot_m = 0
        for t, st in stats.items():
            tot_t += st['translated']
            tot_m += st['missing']
            extra = f', {len(st["unused"])} unused' if st['unused'] else ''
            print(f'{t:16} {st["translated"]:5} translated {st["missing"]:5} missing{extra}')
        print(f'total: {tot_t} translated, {tot_m} missing')
        for t, k in lines:
            print(f'LINES {t} {k}: wrapped English has more lines than the Japanese')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
