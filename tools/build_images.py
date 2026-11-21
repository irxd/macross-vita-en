"""English for the Japanese text drawn into UI textures.

    python -P -X utf8 tools/build_images.py [--preview DIR]      (build_patch.py calls build())

Each texture edit erases the Japanese (each row refilled from a background pixel left of it, or cleared to
transparent) and draws the English with a Windows font (imagetext.py). Sprite rectangles come from the ARK
layouts (ark.py); only the DXT blocks that touch an edit are re-encoded. Textures are read from the update when it
has them, else from the base game.
"""
import argparse
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image  # noqa: E402
import apk  # noqa: E402
import ark  # noqa: E402
from imagetext import Style, patch_gxt, render  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TID = 'PCSG00947'
_IDX = {}


def game_file(path):
    """Bytes of a game file: the update's copy, else the base game's."""
    if not _IDX:
        _IDX['upd'] = apk.PackIndex(ROOT / 'decrypted/patch' / TID / 'patch/data/pack.idx')
        _IDX['base'] = apk.PackIndex(ROOT / 'decrypted/app' / TID / 'data/pack.idx')
    for k in ('upd', 'base'):
        idx = _IDX[k]
        for e in idx.files:
            if e.path == path and idx.pack_file(e.pack).exists():
                return idx.read(e)
    raise KeyError(path)


# ---------------------------------------------------------------- drawing
def erase(img, box, sample=None):
    """Clear box. sample=None: transparent; sample='left': each row gets the colour of the pixel left of the box;
    or an (r, g, b, a) colour."""
    x0, y0, x1, y1 = box
    if sample is None:
        img.paste((0, 0, 0, 0), box)
    elif sample == 'left':
        # each row: blend from the pixel left of the box to the pixel right of it (keeps gradients)
        px = img.load()
        for y in range(y0, y1):
            a = px[max(0, x0 - 1), y]
            b = px[min(img.width - 1, x1), y]
            n = max(1, x1 - x0)
            for x in range(x0, x1):
                k = (x - x0 + 0.5) / n
                px[x, y] = tuple(round(p + (q - p) * k) for p, q in zip(a, b))
    else:
        img.paste(sample, box)


def draw(img, box, text, st, sample=None, align=None):
    """Erase box and draw text in it: centred (or st.align), vertically centred, squeezed/shrunk to fit."""
    box = (max(0, box[0]), max(0, box[1]), min(img.width, box[2]), min(img.height, box[3]))
    erase(img, box, sample)
    if not text:
        return box
    x0, y0, x1, y1 = box
    s = render(text, st)
    maxw, maxh = x1 - x0, y1 - y0
    if s.width > maxw:
        k = maxw / s.width
        if k < 0.75:
            s = s.resize((max(1, round(s.width * k / 0.75)), max(1, round(s.height * k / 0.75))), Image.LANCZOS)
        s = s.resize((min(maxw, s.width), s.height), Image.LANCZOS)
    if s.height > maxh:
        k = maxh / s.height
        s = s.resize((max(1, round(s.width * k)), maxh), Image.LANCZOS)
    a = align or st.align
    x = x0 + st.indent if a == 'left' else x0 + (maxw - s.width) // 2
    y = y0 + (maxh - s.height) // 2
    layer = Image.new('RGBA', img.size)
    layer.paste(s, (x, y))
    img.alpha_composite(layer.crop(box), box[:2])
    return box


def edits(*items):
    """[(box, text, style, sample)] -> edit function for patch_gxt."""
    def edit(img):
        return [draw(img, box, text, st, sample) for box, text, st, sample in items]
    return edit


# ---------------------------------------------------------------- styles
MENU_TITLE = Style(font='arialbi.ttf', size=26, fill=(255, 255, 255), outline=(40, 60, 70), ow=2, align='left',
                   indent=0)
LABEL = Style(font='arial.ttf', size=17, fill=(255, 255, 255), align='left', indent=0)
UNIT = Style(font='arialbd.ttf', size=13, fill=(255, 255, 255), outline=(30, 30, 30), ow=1)
LIMIT_ON = Style(font='arialbd.ttf', size=15, fill=(255, 255, 255))
LIMIT_OFF = replace(LIMIT_ON, fill=(110, 110, 110))
DLG = Style(font='arialbd.ttf', size=18, fill=(120, 245, 175), glow=(40, 200, 120), gr=1.5, glow_alpha=0.6,
            align='left', indent=1)
CAMP_WORD = Style(font='arial.ttf', size=18, fill=(255, 255, 255))
CAMP_NAME = Style(font='arialbd.ttf', size=17, fill=(255, 255, 255), outline=(30, 30, 40), ow=2)


def topmenu():
    s = ark.sprites(game_file('data/ui/topmenu/topmenu.ark'))
    items = []
    for name, text in (('word_campaign', 'Mission'), ('word_setting', 'Hangar'), ('word_shop', 'Shop'),
                       ('word_option', 'Options'), ('word_record', 'Record')):
        _, x, y, w, h = s[name]
        items.append(((x + 10, y + 5, x + 165, y + 38), text, MENU_TITLE, 'left'))
    for (x0, y0, x1, y1), text in (((12, 494, 160, 516), 'Credits'), ((12, 561, 160, 583), 'Play Time'),
                                   ((12, 628, 170, 649), 'Sorties'), ((12, 654, 170, 676), 'Enemies Downed'),
                                   ((12, 682, 170, 703), 'Missions Cleared'), ((12, 709, 170, 730), 'Characters'),
                                   ((12, 736, 170, 757), 'Aircraft')):
        items.append(((x0, y0 - 1, x1, y1 + 4), text, LABEL, 'left'))     # + the Japanese drop shadow
    for name, text in (('tex_jikan', 'h'), ('tex_fun', 'm'), ('tex_nin', ''), ('tex_ki', ''), ('tex_kai', '')):
        items.append((ark.box(s, name), text, UNIT, None))
    for name, text in (('limit_camp', 'Side Unlock'), ('limit_terrain', 'Terrain Unlock'),
                       ('limit_skill', 'Skill Unlock')):
        items.append((ark.box(s, name + '_on'), text, LIMIT_ON, 'left'))
        items.append((ark.box(s, name + '_off'), text, LIMIT_OFF, 'left'))
    return edits(*items)


def dialog():
    """dialog.gxt: button words. Their sprites are texture 0 (dialog.gxt) in both dialog.ark and dialog_result.ark;
    dialog_result.ark adds the page words."""
    s = ark.sprites(game_file('data/dialog/dialog_result.ark'))
    words = {'word_ok': 'OK', 'word_decide': 'Select', 'word_cancel': 'Cancel', 'word_retry': 'Retry',
             'word_exit': 'Quit', 'word_next_page': 'Next', 'word_back_page': 'Back'}
    return edits(*[(ark.box(s, k), v, DLG, None) for k, v in words.items() if s[k][0] == 0])


RESULT_WORD = Style(font='arialbd.ttf', size=18, fill=(255, 255, 255), outline=(25, 30, 45), ow=1, align='left',
                    indent=1)


def dialog_result():
    """dialog_result.gxt (texture 2 of dialog_result.ark): level-up and bonus popups on the result screen."""
    s = ark.sprites(game_file('data/dialog/dialog_result.ark'))
    small = replace(RESULT_WORD, size=14, align='center', indent=0)
    items = [(ark.box(s, 'first_bonus'), 'First Clear Bonus', RESULT_WORD, None),
             (ark.box(s, 'TEXTURE0006'), 'Level Up!', RESULT_WORD, None),
             (ark.box(s, 'TEXTURE0000'), 'You received:', RESULT_WORD, None),
             (ark.box(s, 'TEXTURE0014'), 'Credits', replace(RESULT_WORD, align='center'), None)]
    for name, text in (('title_shoot', 'Shoot'), ('title_grapple', 'Melee'), ('title_mobility', 'Mobil.'),
                       ('title_defense', 'Def.'), ('title_concentrate', 'Focus'), ('title_soul', 'Soul')):
        items.append((ark.box(s, name), text, small, None))
    return edits(*items)


def camp_select():
    s = ark.sprites(game_file('data/ui/camp_select/camp_select.ark'))
    items = [(ark.box(s, 'word'), 'Select a side', CAMP_WORD, None)]
    for name, text in (('icon_win', 'Windermere'), ('icon_chaos', 'Chaos'), ('icon_ex', 'Extra')):
        _, x, y, w, h = s[name]
        items.append(((x, y + 132, x + w, y + h), text, CAMP_NAME, None))
    return edits(*items)


def _paste(img, text, st, x, y):
    s = render(text, st)
    layer = Image.new('RGBA', img.size)
    layer.paste(s, (x if x is not None else (img.width - s.width) // 2 if img.width <= 960 else
                    (960 - s.width) // 2, y))
    img.alpha_composite(layer)
    return s


def boot_notice():
    """boot00.gxt (2048x1024 RGB, picture in the top-left 960x544): the anti-piracy notice panel."""
    def edit(img):
        box = (200, 78, 762, 448)
        img.paste((239, 239, 239, 255), box)
        title = Style(font='segoeuib.ttf', size=32, fill=(207, 72, 41))
        body = Style(font='segoeui.ttf', size=23, fill=(95, 93, 95), align='left', spacing=4)
        _paste(img, 'Notice', title, None, 90)
        _paste(img, 'Distributing game software over the internet\n'
                    'without the permission of the rights holder,\n'
                    'or downloading it while knowing that it is an\n'
                    'illegal distribution, is strictly prohibited by law.', body, 216, 148)
        _paste(img, 'Thank you for your understanding\nand cooperation.', body, 216, 306)
        return [box]
    return edit


def boot_autosave():
    """boot06.gxt (960x544 RGB): the auto-load / auto-save notice."""
    def edit(img):
        box = (60, 150, 900, 400)
        img.paste((0, 0, 0, 255), box)
        st = Style(font='arialbd.ttf', size=27, fill=(255, 255, 255), spacing=8)
        _paste(img, 'This game supports auto-load and auto-save.', st, None, 222)
        _paste(img, 'Do not turn off the power while auto-saving.', st, None, 292)
        return [box]
    return edit


EDITS = {
    'data/menu/title/ja/boot00.gxt': boot_notice,
    'data/menu/title/ja/boot06.gxt': boot_autosave,
    'data/ui/topmenu/topmenu.gxt': topmenu,
    'data/dialog/dialog.gxt': dialog,
    'data/dialog/dialog_result.gxt': dialog_result,
    'data/ui/camp_select/camp_select.gxt': camp_select,
}

import images_ui  # noqa: E402  (more edits; imports this module's helpers)
EDITS.update(images_ui.EDITS)


def build(preview=None):
    """{game path: patched GXT bytes}"""
    out = {}
    for path, make in EDITS.items():
        data, img = patch_gxt(game_file(path), make())
        out[path] = data
        if preview:
            preview.mkdir(parents=True, exist_ok=True)
            bg = Image.new('RGBA', img.size, (20, 30, 60, 255))
            bg.alpha_composite(img)
            bg.save(preview / (path.replace('/', '_')[:-4] + '.png'))
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview', type=Path)
    a = ap.parse_args()
    for p in build(a.preview):
        print(p)
