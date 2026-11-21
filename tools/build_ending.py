"""English ending credits (staff roll, cast, music): the tall scrolling textures in data/ending/.

    python -P -X utf8 tools/build_ending.py bands [names...] [--out DIR]   numbered line bands as PNG pages
    python -P -X utf8 tools/build_ending.py preview [names...] [--out DIR] the English pages (and a side-by-side)

Each texture is a 960-wide DXT5 strip of white text on transparent. Its paragraphs ("blocks": runs of rows with
ink, split by a gap of BLOCK_GAP empty rows) are found automatically. text/ending.json gives one entry per block,
in order:

    "="                 keep the original block (already English, or a logo)
    ""                  erase the block
    "line\\nline"       the block's rows of text: the block height is divided evenly between the lines; each line
                        is centred on the block, or
    "left | right"      a two-column line: left part right-aligned to the block's column gap, right part
                        left-aligned after it (cast lists, music credits); " | name" = right column only
    "@text"             a part starting with @ is drawn smaller (the small role labels of the music credits)

The text size follows the line pitch, so the scroll layout and timing stay the same.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dataclasses import replace  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from imagetext import Style, render  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / 'text' / 'ending.json'
NAMES = ['ending_staff_0', 'ending_staff_1', 'ending_staff_2', 'ending_cast_a', 'ending_cast_b', 'ending_cast_c',
         'ending_music_normal', 'ending_music_run0', 'ending_music_run1', 'ending_music_dlc']
ALPHA = 40          # ink threshold
BLOCK_GAP = 5       # empty rows that end a block
COL_PAD = 9         # space on each side of the column split
SIZE = 0.80         # font size / line pitch
SMALL = 0.72        # @small parts
FONT = 'segoeuib.ttf'
SYMBOL_FONT = 'seguisym.ttf'   # for SYMBOLS
SYMBOLS = set(chr(0x2606) + chr(0x2605) + chr(0x266a))   # white/black star, note


def path(name):
    return f'data/ending/{name}.gxt'


def decode(name):
    import build_images
    import gxt
    data = build_images.game_file(path(name))
    g = gxt.parse(data)
    return data, gxt.decode(data, g['texs'][0], g)


def bands(img):
    """[(y0, y1, x0, x1, gap)] text blocks; gap = (gx0, gx1) of the widest empty column run inside the block
    (the column gap of two-column lists), or None."""
    a = img.getchannel('A').point(lambda v: 255 if v >= ALPHA else 0)
    w, h = a.size
    rows = [bool(a.crop((0, y, w, y + 1)).getbbox()) for y in range(h)]
    out, y = [], 0
    while y < h:
        if not rows[y]:
            y += 1
            continue
        y0 = y
        while y < h and any(rows[y:y + BLOCK_GAP]):
            y += 1
        y1 = y
        while not rows[y1 - 1]:
            y1 -= 1
        x0, _, x1, _ = a.crop((0, y0, w, y1)).getbbox()
        cols = a.crop((0, y0, w, y1)).resize((w, 1), Image.BOX).load()
        best, x = None, x0
        while x < x1:
            if cols[x, 0]:
                x += 1
                continue
            g0 = x
            while x < x1 and not cols[x, 0]:
                x += 1
            if best is None or x - g0 > best[1] - best[0]:
                best = (g0, x)
        out.append((y0, y1, x0, x1, best))
        y += 1
    return out


def _style(size):
    return Style(font=FONT, size=size, fill=(255, 255, 255), align='center', indent=0)


def _part(text, size):
    small = text.startswith('@')
    text = text[1:] if small else text
    if not text.strip():
        return None
    st = _style(round(size * SMALL) if small else size)
    if any(c in SYMBOLS for c in text):     # segoeuib lacks them: render runs with the symbol font, side by side
        runs, cur = [], ''
        for c in text:
            if c in SYMBOLS:
                runs += [(cur, st), (c, replace(st, font=SYMBOL_FONT))]
                cur = ''
            else:
                cur += c
        runs.append((cur, st))
        ims = [render(t, s, pad=4, crop=False) for t, s in runs if t]
        ims = [i.crop((i.getbbox()[0], 0, i.getbbox()[2], i.height)) if i.getbbox() else i for i in ims]
        sp = round(size * 0.25)
        im = Image.new('RGBA', (sum(i.width for i in ims) + sp * (len(ims) - 1), max(i.height for i in ims)))
        x = 0
        for i in ims:
            im.alpha_composite(i, (x, (im.height - i.height) // 2))
            x += i.width + sp
        return im
    im = render(text, st, pad=4, crop=False)
    bb = im.getbbox()
    return im.crop((bb[0], 0, bb[2], im.height))      # full line height: same baseline for every line


def draw_band(img, band, entry):
    y0, y1, x0, x1, gap = band
    if entry == '=':
        return None
    if isinstance(entry, dict):         # {"rows": n, "text": ...}: only the top n rows (a logo below stays)
        y1, entry = y0 + entry['rows'], entry['text']
    box = (max(0, x0 - 2), max(0, y0 - 1), min(img.width, x1 + 2), min(img.height, y1 + 1))
    img.paste((0, 0, 0, 0), box)
    if not entry:
        return box
    lines = entry.split('\n')
    pitch = (y1 - y0 + 2) / len(lines)
    size = max(9, round(min(pitch, 30) * SIZE))
    layer = Image.new('RGBA', img.size)
    split = (gap[0] + gap[1]) // 2 if gap else (x0 + x1) // 2
    for k, line in enumerate(lines):
        cy = y0 - 1 + pitch * (k + 0.5)
        if ' | ' in line or line.startswith('| ') or line.endswith(' |'):
            left, _, right = (line + ' ').partition('| ')
            left, right = left.strip(), right.strip()
            for part, side in ((left, 'l'), (right, 'r')):
                im = _part(part, size) if part else None
                if not im:
                    continue
                lx1 = split - COL_PAD if gap else x1            # no column gap: the block is one column
                rx0 = split + COL_PAD if gap else x0
                if side == 'l':
                    im = _fit(im, lx1 - 8)
                    x = lx1 - im.width
                else:
                    im = _fit(im, img.width - 8 - rx0)
                    x = rx0
                layer.alpha_composite(im, (x, round(cy - im.height / 2)))
        else:
            im = _part(line, size)
            if not im:
                continue
            im = _fit(im, img.width - 16)
            x = round(min(max(8, (x0 + x1) / 2 - im.width / 2), img.width - 8 - im.width))
            layer.alpha_composite(im, (x, round(cy - im.height / 2)))
    img.alpha_composite(layer)
    bb = layer.getbbox()
    if bb:
        box = (min(box[0], bb[0]), min(box[1], bb[1]), max(box[2], bb[2]), max(box[3], bb[3]))
    return box


def _fit(im, maxw):
    if im.width > maxw > 0:
        im = im.resize((maxw, im.height), Image.LANCZOS)
    return im


def load():
    """Merged entries of text/ending*.json ({texture name: [entry per block]}; keys starting with _ are notes)."""
    out = {}
    for f in sorted(TEXT.parent.glob('ending*.json')):
        out.update(json.loads(f.read_text(encoding='utf-8')))
    return out


def edit_for(name, entries):
    def edit(img):
        bs = bands(img)
        if len(entries) != len(bs):
            raise ValueError(f'{name}: {len(bs)} bands, {len(entries)} entries in text/ending.json')
        boxes = [draw_band(img, b, e) for b, e in zip(bs, entries)]
        return [b for b in boxes if b]
    return edit


def build():
    """{game path: patched GXT bytes} for every texture with entries in text/ending.json."""
    from imagetext import patch_gxt
    import build_images
    out = {}
    for name, entries in load().items():
        if name.startswith('_'):
            continue
        data, _ = patch_gxt(build_images.game_file(path(name)), edit_for(name, entries))
        out[path(name)] = data
    return out


# ---------------------------------------------------------------- CLI helpers
def _pages(img, outdir, stem, page=1100):
    bg = Image.new('RGBA', img.size, (0, 0, 0, 255))
    bg.alpha_composite(img)
    bg = bg.convert('RGB')
    files = []
    for i, y in enumerate(range(0, img.height, page)):
        f = outdir / f'{stem}_{i}.png'
        bg.crop((0, y, img.width, min(img.height, y + page))).save(f)
        files.append(f)
    return files


def cmd_bands(names, outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 13)
    for name in names:
        _, img = decode(name)
        bs = bands(img)
        canvas = Image.new('RGBA', img.size, (0, 0, 0, 255))
        canvas.alpha_composite(img)
        d = ImageDraw.Draw(canvas)
        for i, (y0, y1, x0, x1, gap) in enumerate(bs):
            d.rectangle((x0 - 2, y0 - 1, x1 + 1, y1), outline=(255, 60, 60, 255))
            if gap:
                d.line(((gap[0] + gap[1]) // 2, y0, (gap[0] + gap[1]) // 2, y1), fill=(60, 160, 255, 255))
            d.text((4, y0), f'{i} ({y1 - y0}px)', font=font, fill=(255, 220, 0, 255))
        _pages(canvas, outdir, name + '_bands')
        print(name, len(bs), 'bands')


def cmd_preview(names, outdir):
    from imagetext import patch_gxt
    import build_images
    outdir.mkdir(parents=True, exist_ok=True)
    tr = load()
    for name in names:
        if name not in tr:
            print(name, 'no entries')
            continue
        _, orig = decode(name)
        _, img = patch_gxt(build_images.game_file(path(name)), edit_for(name, tr[name]))
        both = Image.new('RGBA', (img.width * 2, img.height), (0, 0, 0, 255))
        both.alpha_composite(orig, (0, 0))
        both.alpha_composite(img, (img.width, 0))
        _pages(both.resize((img.width, img.height // 2 * 1)) if False else both, outdir, name + '_cmp')
        print(name, 'ok')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('bands', 'preview'))
    ap.add_argument('names', nargs='*')
    ap.add_argument('--out', type=Path, default=ROOT / 'extracted' / 'ending')
    a = ap.parse_args()
    names = a.names or NAMES
    {'bands': cmd_bands, 'preview': cmd_preview}[a.cmd](names, a.out)
