"""Text rendering into UI textures and GXT write-back (from the Battride War patch).

render(text, Style) draws text with a Windows font (outline, glow, shadow, gradient, slant, small caps);
place(img, box, text, Style) clears a box and draws the text centred into it (squeezed to fit);
patch_gxt(data, edit) decodes a single-texture GXT, calls edit(img) -> changed boxes, and re-encodes only the DXT
blocks that touch those boxes.
"""
import sys
from dataclasses import dataclass, replace  # noqa: F401
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402
import gxt  # noqa: E402

FONTS = Path('C:/Windows/Fonts')
MIN_SQUEEZE = 0.7      # narrowest horizontal squeeze before text is scaled down instead


# ---------------------------------------------------------------- text rendering
@dataclass(frozen=True)
class Style:
    font: str = 'arialbd.ttf'
    size: int = 14
    fill: tuple = (255, 255, 255)          # colour, or (top, bottom) gradient
    outline: tuple = None                  # colour
    ow: int = 0                            # outline width
    outline2: tuple = None                 # second (outer) outline colour
    ow2: int = 0
    glow: tuple = None                     # colour
    gr: float = 0                          # glow radius
    glow_alpha: float = 1.0
    shadow: tuple = None                   # (dx, dy, colour)
    slant: float = 0.0
    align: str = 'center'                  # center | left
    indent: int = 2
    bg: tuple = None                       # fill the region with this colour instead of clearing it
    spacing: int = 0                       # extra line spacing for multi-line text
    smallcaps: float = 0                   # >0: lowercase letters drawn as capitals at this scale


def _runs(line, st):
    """[(text, font)] for one line (small caps split into big/small runs)."""
    big = ImageFont.truetype(str(FONTS / st.font), st.size)
    if not st.smallcaps:
        return [(line, big)]
    small = ImageFont.truetype(str(FONTS / st.font), round(st.size * st.smallcaps))
    out = []
    for ch in line:
        f = small if ch.islower() else big
        c = ch.upper()
        if out and out[-1][1] is f:
            out[-1] = (out[-1][0] + c, f)
        else:
            out.append((c, f))
    return out


def _gradient(size, top, bottom, y0=0.25, y1=0.75):
    w, h = size
    g = Image.new('RGBA', size)
    d = ImageDraw.Draw(g)
    for y in range(h):
        k = min(1.0, max(0.0, (y / max(1, h - 1) - y0) / (y1 - y0)))
        d.line([(0, y), (w, y)], fill=tuple(int(a + (c - a) * k) for a, c in zip(top, bottom)) + (255,))
    return g


def render(text, st, pad=None, crop=True):
    """Text image cropped to its pixels; crop=False keeps the full canvas (same glyph positions for any style
    with the same text, font, size and slant when the same pad is given)."""
    f = ImageFont.truetype(str(FONTS / st.font), st.size)
    pad = pad if pad is not None else max(st.ow, st.ow2) + int(st.gr * 2) + 4
    lines = [_runs(l, st) for l in text.split('\n')]
    asc, desc = f.getmetrics()
    lh = asc + desc + st.spacing
    widths = [sum(fo.getlength(t) for t, fo in runs) for runs in lines]
    w = int(max(widths)) + 2 * pad + int(st.size * st.slant) + 2
    h = lh * len(lines) + 2 * pad
    mask = Image.new('L', (w, h))
    d = ImageDraw.Draw(mask)
    for i, (runs, lw) in enumerate(zip(lines, widths)):
        x = pad if st.align == 'left' else pad + (max(widths) - lw) / 2
        for t, fo in runs:
            d.text((x, pad + i * lh + asc), t, font=fo, fill=255, anchor='ls')
            x += fo.getlength(t)
    if st.slant:
        mask = mask.transform(mask.size, Image.AFFINE, (1, st.slant, -st.slant * h / 2, 0, 1, 0), Image.BICUBIC)
    img = Image.new('RGBA', (w, h))
    if st.glow:
        g = mask.filter(ImageFilter.MaxFilter(2 * st.ow + 1)) if st.ow else mask
        g = g.filter(ImageFilter.GaussianBlur(st.gr)).point(lambda v: min(255, int(v * 2 * st.glow_alpha)))
        img.paste(st.glow + (255,), (0, 0), g)
    if st.shadow:
        dx, dy, col = st.shadow
        sh = Image.new('L', (w, h))
        sh.paste(mask, (dx, dy))
        img.paste(col + (255,), (0, 0), sh)
    if st.outline2 and st.ow2:
        img.paste(st.outline2 + (255,), (0, 0), mask.filter(ImageFilter.MaxFilter(2 * st.ow2 + 1)))
    if st.outline and st.ow:
        img.paste(st.outline + (255,), (0, 0), mask.filter(ImageFilter.MaxFilter(2 * st.ow + 1)))
    if isinstance(st.fill[0], tuple):
        top = mask.getbbox() or (0, 0, w, h)
        grad = Image.new('RGBA', (w, h))
        grad.paste(_gradient((w, top[3] - top[1]), *st.fill), (0, top[1]))
        img.paste(grad, (0, 0), mask)
    else:
        img.paste(st.fill + (255,), (0, 0), mask)
    bb = img.getchannel('A').getbbox()
    return img.crop(bb) if bb and crop else img


def place(img, region, text, st, valign=None):
    """Clear region and draw text into it (squeezed horizontally to fit)."""
    x0, y0, x1, y1 = region
    if st.bg:
        img.paste(st.bg + (255,), region)
    else:
        img.paste((0, 0, 0, 0), region)
    s = render(text, st)
    maxw, maxh = x1 - x0, y1 - y0
    if s.width > maxw:
        r = maxw / s.width
        if r < MIN_SQUEEZE:     # too long: shrink uniformly first, then squeeze
            k = r / MIN_SQUEEZE
            s = s.resize((max(1, round(s.width * k)), max(1, round(s.height * k))), Image.LANCZOS)
        s = s.resize((maxw, s.height), Image.LANCZOS)
    if s.height > maxh:
        s = s.crop((0, (s.height - maxh) // 2, s.width, (s.height - maxh) // 2 + maxh))
    x = x0 + st.indent if st.align == 'left' else x0 + (maxw - s.width) // 2
    x = min(x, x1 - s.width)
    y = y0 + (maxh - s.height) // 2 if valign is None else y0 + valign
    layer = Image.new('RGBA', img.size)
    layer.paste(s, (x, y))
    img.alpha_composite(layer.crop(region), region[:2])



def encode_blocks(img, t, raw, boxes):
    """Re-encode the 4x4 blocks covering boxes; returns new raw (swizzled) texture data."""
    if gxt.fmt_name(t) not in ('UBC1', 'UBC3'):
        return write_pixels(img, t, raw, boxes)
    from dxt import encode_dxt5_block, encode_dxt1_block
    bw, bh, unit, _ = gxt.layout(t)
    lin = bytearray(gxt.unswizzle(raw, bw, bh, unit))
    px = img.load()
    enc = encode_dxt5_block if gxt.fmt_name(t) == 'UBC3' else encode_dxt1_block
    done = set()
    for box in boxes:
        for by in range(max(0, box[1] // 4), min(bh, (box[3] + 3) // 4)):
            for bx in range(max(0, box[0] // 4), min(bw, (box[2] + 3) // 4)):
                if (bx, by) in done:
                    continue
                done.add((bx, by))
                blk = [px[bx * 4 + i % 4, by * 4 + i // 4] for i in range(16)]
                lin[(by * bw + bx) * unit:(by * bw + bx + 1) * unit] = enc(blk)
    out = gxt.swizzle(lin, bw, bh, unit, len(raw))
    top = gxt._p2(bw) * gxt._p2(bh) * unit           # keep the mip levels after the top level unchanged
    return out[:top] + bytes(raw[top:])


def write_pixels(img, t, raw, boxes):
    """Uncompressed formats (U8U8U8, U8U8U8U8): write back only the pixels in boxes."""
    f = gxt.fmt_name(t)
    unit = {'U8U8U8': 3, 'U8U8U8U8': 4}[f]
    bgr = (t['fmt'] & 0xF000) == 0x1000
    typ = t['type'] & 0xFF000000
    w, h = t['w'], t['h']
    out = bytearray(raw)
    px = img.load()
    if typ in (0, 0xA0000000):
        pw, ph = gxt._p2(w), gxt._p2(h)
        m = min(pw, ph)

        def pos(x, y):
            tile, lx, ly = (x // m, x % m, y) if pw >= ph else (y // m, x, y % m)
            return tile * m * m + gxt._morton(lx, ly)
    else:
        stride = len(raw) // h // unit

        def pos(x, y):
            return y * stride + x
    for x0, y0, x1, y1 in boxes:
        for y in range(max(0, y0), min(h, y1)):
            for x in range(max(0, x0), min(w, x1)):
                r, g, b, a = px[x, y]
                c = (b, g, r, a) if bgr else (r, g, b, a)
                o = pos(x, y) * unit
                out[o:o + unit] = bytes(c[:unit])
    return bytes(out)


def patch_gxt(data, edit):
    """edit(img) -> list of changed boxes. Single-texture GXT only."""
    g = gxt.parse(data)
    t = g['texs'][0]
    img = gxt.decode(data, t, g)
    boxes = edit(img)
    raw = data[t['off']:t['off'] + t['size']]
    out = bytearray(data)
    out[t['off']:t['off'] + t['size']] = encode_blocks(img, t, raw, boxes)
    return bytes(out), img
