"""More texture edits (hangar, shop, result, options, mission lists, event screens, HUD), merged into
build_images.EDITS.

EDITS maps a game path (data/ui/.../x.gxt) to a function returning an edit (see build_images.edits()).
Boxes are sprite rectangles from the ARK layouts where the Japanese has a sprite, else measured ink bounds
(padded to cover drop shadows and glows).
"""
from dataclasses import replace


def _bi():
    import build_images as bi
    return bi


def _sprites(path):
    bi = _bi()
    return bi.ark.sprites(bi.game_file(path))


def _box(spr, name, dx0=0, dy0=0, dx1=0, dy1=0):
    return _bi().ark.box(spr, name, dx0, dy0, dx1, dy1)


def _st(**kw):
    from imagetext import Style
    return Style(**kw)


def _edits(*items):
    """Like build_images.edits(), plus:
    - sample=('col', x, dy): refill each row of the box with the pixel at (x, y + dy) of the original texture (a
      clean column of an identical button), then draw on that;
    - sample='vert': refill each column from the pixel above the box to the pixel below it (vertical gradients);
    - style.align='right': text right-aligned in the box;
    - style given as a function (img, box) -> Style: colours sampled from the original lettering."""
    bi = _bi()

    def edit(img):
        orig = img.copy()
        src = orig.load()
        out = []
        for box, text, st, sample in items:
            box = (max(0, box[0]), max(0, box[1]), min(img.width, box[2]), min(img.height, box[3]))
            x0, y0, x1, y1 = box
            if callable(st):
                st = st(orig, box)
            px = img.load()
            if isinstance(sample, tuple) and sample and sample[0] == 'col':
                _, sx, dy = sample
                for y in range(y0, y1):
                    c = src[sx, y + dy]
                    for x in range(x0, x1):
                        px[x, y] = c
                inner, sample = (x0 + 1, y0, x1 - 1, y1), 'left'
            elif sample == 'vert':
                for x in range(x0, x1):
                    a, b = src[x, max(0, y0 - 1)], src[x, min(img.height - 1, y1)]
                    n = max(1, y1 - y0)
                    for y in range(y0, y1):
                        k = (y - y0 + 0.5) / n
                        px[x, y] = tuple(round(p + (q - p) * k) for p, q in zip(a, b))
                inner, sample = (x0 + 1, y0, x1 - 1, y1), 'left'
            else:
                inner = box
            if st.align == 'right' and text:
                bi.erase(img, inner, sample)
                from imagetext import render
                w = render(text, st).width
                inner = (max(inner[0], inner[2] - w - st.indent), inner[1], inner[2] - st.indent, inner[3])
                st = replace(st, align='center')
            bi.draw(img, inner, text, st, sample)
            out.append(box)
        return out
    return edit


def _sampled(base):
    """Style factory: fill = mean colour of the brightest opaque lettering in the box, glow = mean of its halo."""
    def make(img, box):
        solid, halo = [], []
        for r, g, b, a in img.crop(box).getdata():
            if a >= 235:
                solid.append((r + g + b, (r, g, b)))
            elif 50 <= a <= 170:
                halo.append((r, g, b))
        solid.sort(reverse=True)
        top = [c for _, c in solid[:max(1, len(solid) // 3)]] or [(255, 255, 255)]

        def mean(cs):
            return tuple(sum(c[i] for c in cs) // len(cs) for i in range(3))
        return replace(base, fill=mean(top), glow=mean(halo) if halo else base.glow)
    return make


# ---------------------------------------------------------------- shared styles
def _styles():
    white = _st(font='arialbd.ttf', size=16, fill=(255, 255, 255), shadow=(1, 1, (20, 25, 40)), align='left',
                indent=0)
    return dict(
        LABEL=white,
        LABEL_C=replace(white, align='center'),
        # light lettering on the teal buttons (dark drop shadow)
        BUTTON=_st(font='arialbd.ttf', size=16, fill=(236, 242, 242), shadow=(1, 1, (30, 70, 70))),
        # cyan glowing captions
        CYAN=_st(font='arialbd.ttf', size=14, fill=(205, 245, 255), glow=(60, 150, 255), gr=1.5, glow_alpha=0.7,
                 align='left', indent=1),
    )


# ---------------------------------------------------------------- hangar
def hangar_00():
    bi, s, S = _bi(), _sprites('data/ui/hangar/hangar.ark'), _styles()
    L, B, C = S['LABEL'], S['BUTTON'], S['CYAN']
    small = replace(L, size=13)
    items = []
    _, _, ay, _, _ = s['skill_icon_awake']
    for name, text in (('skill_icon_technique', 'Technique'), ('skill_icon_awake', 'Awakening'),
                       ('skill_icon_unique', 'Unique'), ('skill_icon_sense', 'Sense'),
                       ('skill_icon_extra', 'Extra')):
        _, x, y, w, h = s[name]          # clean column: left edge of the 覚醒 button
        items.append(((x + 2, y, x + w - 2, y + 22), text, B, ('col', 110, ay - y)))
    for name, text in (('unit1', 'Unit 1'), ('unit2', 'Unit 2'), ('unit3', 'Unit 3')):
        items.append((_box(s, name), text, small, None))
    for name, text in (('support_shoot', 'Shoot +'), ('support_grapple', 'Melee +'),
                       ('support_mobility', 'Mobil. +'), ('support_defense', 'Def. +'),
                       ('support_concentrate', 'Focus +'), ('support_soul', 'Soul +'),
                       ('TEXTURE0035', 'SP Cost:')):
        items.append((_box(s, name), text, L, None))
    for name, text in (('TEXTURE0031', 'Support Ability'), ('TEXTURE0032', 'Set Bonus'),
                       ('TEXTURE0034', 'Support Skill'), ('TEXTURE0003', 'Affinity')):
        items.append((_box(s, name, 0, -1, 0, 1), text, C, None))
    for name, text in (('tune_power', 'Power'), ('tune_induction', 'Homing'), ('tune_shoot', 'Multi-Lock'),
                       ('tune_range', 'Range'), ('tune_speed', 'Bullet Speed'), ('tune_reload', 'Reload Speed'),
                       ('tune_number', 'Ammo'), ('tune_accuracy', 'Accuracy'), ('tune_time', 'Duration'),
                       ('tune_endurance', 'Durability'), ('tune_climb', 'Increase'),
                       ('TEXTURE0007', 'Unit Members'), ('org', 'In Squad'),
                       ('tsugi', 'Next Skill'), ('shuutoku', 'Learn'),
                       ('t_defense', 'DEF'), ('t_speed', 'Speed'), ('t_boost', 'Boost'), ('t_turn', 'Turn'),
                       ('t_radar', 'Radar'), ('tex_possession', 'Funds'),
                       ('color1', 'Color 1'), ('color2', 'Color 2'), ('color3', 'Color 3'), ('color4', 'Color 4')):
        items.append((_box(s, name), text, L, None))
    # weapon tabs (one sprite holding five buttons; SP-A stays)
    for top, text in ((0, 'Main'), (27, 'Sub 1'), (54, 'Sub 2'), (80, 'Special')):
        items.append(((439, top, 510, top + 23), text, B, ('col', 440, 107 - top)))     # SP-A button column
    # sortie button
    big = _st(font='arialbd.ttf', size=30, fill=(215, 245, 238), outline=(40, 90, 90), ow=1,
              shadow=(2, 2, (20, 60, 60)))
    items.append(((334, 452, 446, 496), 'SORTIE', big, 'left'))
    return _edits(*items)


def hangar_graph_00():
    s = _sprites('data/ui/hangar/hangar.ark')
    st = _st(font='arialbd.ttf', size=13, fill=(255, 255, 255), shadow=(1, 1, (40, 40, 40)))
    items = []
    for name, text in (('TEXTURE0025', 'Shooting'), ('TEXTURE0026', 'Melee'), ('TEXTURE0027', 'Mobility'),
                       ('TEXTURE0028', 'Defense'), ('TEXTURE0029', 'Focus'), ('TEXTURE0030', 'Soul')):
        _, x, y, w, h = s[name]
        items.append(((x + 1, y + 1, x + w - 1, y + h - 1), text, st, ('col', x + 3, 0)))
    return _edits(*items)


def hangar_graph():
    """Older stat badges (no ARK sprite uses them; patched in case the code does)."""
    white = (255, 255, 255, 255)
    st = _st(font='arialbd.ttf', size=11, fill=(0, 0, 0))
    items = []
    for (y0, y1), text in zip(((1, 17), (20, 36), (39, 55), (58, 74), (77, 93), (96, 112)),
                              ('Shoot', 'Melee', 'Mobil.', 'Def.', 'Soul', 'Focus')):
        items.append(((198, y0 + 1, 231, y1), text, st, white))
    for (y0, y1), text in zip(((1, 14), (16, 28), (30, 42), (45, 57), (60, 72), (74, 87)),
                              ('SH', 'ME', 'MO', 'DE', 'SO', 'FO')):
        items.append(((237, y0 + 1, 255, y1), text, st, white))
    return _edits(*items)


# ---------------------------------------------------------------- mission / chronicle lists
SIDE_GLOW = dict(font='arialbd.ttf', size=18, fill=(228, 242, 255), glow=(60, 190, 255), gr=2, glow_alpha=0.8)


def list_select():
    s = _sprites('data/ui/list_select/list_select.ark')
    st = _st(**SIDE_GLOW)
    _, x, y, w, h = s['name_windermere']
    items = [((x, y, x + w, y + h), 'Windermere', st, None),
             ((x, y + h, x + w, y + 2 * h), 'Chaos', st, None),
             (_box(s, 'name_ex'), 'Extra', st, None),
             ((0, 403, 100, 429), 'Fixed Squad', _st(font='arial.ttf', size=18, fill=(255, 255, 255),
                                                     align='left', indent=1), None)]
    return _edits(*items)


def mission():
    s = _sprites('data/ui/mission/mission.ark')
    lab = _st(font='arialbd.ttf', size=14, fill=(255, 255, 255), glow=(120, 190, 255), gr=1.5, glow_alpha=0.7,
              align='left', indent=1)
    name = _st(font='arialbd.ttf', size=19, fill=((255, 255, 255), (205, 195, 255)), shadow=(2, 2, (120, 70, 210)),
               outline=(150, 110, 230), ow=1)
    items = [((79, 235, 130, 256), 'Difficulty', lab, ('col', 220, 0)),
             ((270, 235, 334, 256), 'Time Limit', lab, ('col', 420, 0)),
             ((79, 304, 154, 325), 'High Score', lab, ('col', 220, 0))]
    for n, text in (('name_chaos', 'Chaos'), ('name_windermere', 'Windermere'), ('name_ex', 'Extra')):
        items.append((_box(s, n), text, name, None))
    return _edits(*items)


# ---------------------------------------------------------------- pilot setup / result
def _big_button():
    return _st(font='arialbd.ttf', size=28, fill=(215, 245, 238), outline=(40, 90, 90), ow=1,
               shadow=(2, 2, (20, 60, 60)))


def making():
    return _edits(((292, 303, 400, 349), 'CONFIRM', _big_button(), 'left'))


def result_making():
    s = _sprites('data/ui/result/result.ark')
    st = _st(font='arialbd.ttf', size=16, fill=(255, 255, 255), shadow=(1, 1, (20, 25, 40)), align='left', indent=0)
    items = [(_box(s, n), t, st, None) for n, t in (('get_credit', 'Credits Earned'), ('get_tp', 'TP Earned'),
                                                    ('get_exp_', 'EXP Earned'), ('TEXTURE0023', 'Clear Time'))]
    return _edits(*items)


def result_01():
    s = _sprites('data/ui/result/result.ark')
    glow = _st(font='arialbd.ttf', size=19, fill=(255, 255, 255), glow=(120, 220, 255), gr=2, glow_alpha=0.6,
               align='left', indent=1)
    small = replace(glow, size=15, align='center')
    items = [(_box(s, 'TEXTURE0004'), 'Battle Score', glow, None),
             (_box(s, 'TEXTURE0005'), 'Technical Score', glow, None),
             (_box(s, 'btlScore'), 'Battle Score', small, None),
             (_box(s, 'TechScore'), 'Technical Score', small, None),
             ((24, 167, 250, 205), 'Total Score', replace(glow, size=23), ('col', 320, 0)),
             ((333, 292, 490, 325), 'Clear Time', replace(glow, size=17), ('col', 560, 0))]
    return _edits(*items)


# ---------------------------------------------------------------- options
def option_menu():
    s = _sprites('data/ui/option_menu/option_menu.ark')
    st = _st(font='arial.ttf', size=17, fill=(255, 255, 255), align='left', indent=1)
    items = [(_box(s, n), t, st, None) for n, t in (('vol_bgm', 'Music'), ('vol_se', 'Sound FX'),
                                                    ('vol_voice', 'Voice'))]
    items += [(_box(s, n), t, replace(st, align='center'), None)
              for n, t in (('btn_word_vol', 'Volume'), ('btn_word_key', 'Button Config'),
                           ('btn_word_staff', 'Staff Credits'), ('btn_word_exit', 'Quit Mission'))]
    return _edits(*items)


def option_keyconfig():
    s = _sprites('data/ui/option_keyconfig/option_keyconfig.ark')
    frag = _st(font='arialbd.ttf', size=13, fill=(255, 255, 255), align='left', indent=0)
    item = _st(font='arialbd.ttf', size=13, fill=(255, 255, 255))
    head = _st(font='arialbd.ttf', size=14, fill=(255, 255, 255))
    btn = _st(font='arialbd.ttf', size=14, fill=(240, 245, 250), shadow=(1, 1, (20, 40, 60)))
    items = []
    for n, t in (('TEXTURE0000', 'or touch screen'), ('TEXTURE0002', 'SP Attack'),
                 ('TEXTURE0003', 'Support Skill'), ('TEXTURE0004', 'Sp. Wpn'), ('TEXTURE0005', 'Sp. Melee'),
                 ('TEXTURE0006', 'Anti-Missile Action'), ('TEXTURE0007', 'Down'),
                 ('TEXTURE0008', '(Battroid/GERWALK)'), ('TEXTURE0009', 'while dashing'),
                 ('TEXTURE0010', 'Dash Melee'), ('TEXTURE0011', 'Purge Pack'), ('TEXTURE0016', 'Brake'),
                 ('TEXTURE0012', 'Reload Main'), ('TEXTURE0013', 'Tap 2x'), ('TEXTURE0015', '(Fighter)')):
        items.append((_box(s, n), t, frag, None))
    for n, t in (('setting_standard', 'Standard'), ('setting_realflight', 'Real Flight'),
                 ('setting_normal', 'Normal'), ('setting_reverseUD', 'Invert Y'), ('setting_reverseLR', 'Invert X'),
                 ('setting_reverseALL', 'Invert All'), ('setting_on', 'On'), ('setting_off', 'Off'),
                 ('assign_mainweapon', 'Main Weapon'), ('assign_subweapon', 'Sub Weapon'),
                 ('assign_melee', 'Melee/Brake'), ('assign_guard', 'Guard'), ('assign_boost', 'Jump/Boost'),
                 ('assign_dash', 'Dash/Roll')):
        items.append((_box(s, n), t, item, None))
    for n, t in (('setting_flightmode', 'Flight Mode'), ('setting_opr', 'Controls'),
                 ('setting_cutcam', 'Cinematic Cam'), ('setting_camsens', 'Camera Speed'),
                 ('setting_camzoom', 'Camera Zoom'), ('setting_camopr', 'Camera Control')):
        items.append((_box(s, n), t, head, None))
    _, _, cy, _, _ = s['assign_bg_clear']
    for n, t in (('assign_lock', 'Lock ON/OFF'), ('assign_direction', 'Wingman Orders'), ('assign_move', 'Move'),
                 ('assign_changeweapon', 'Switch Weapon'), ('assign_camopr', 'Camera'), ('assign_menu', 'Menu'),
                 ('assign_transformF', 'To Fighter'), ('assign_transformG', 'To GERWALK'),
                 ('assign_transformB', 'To Battroid')):
        _, x, y, w, h = s[n]
        items.append(((x + 6, y + 1, x + w - 6, y + h - 1), t, btn, ('col', x + w // 2, cy - y)))
    items.append(((30, 473, 238, 503), 'Save and Exit', replace(_big_button(), size=20), 'left'))
    return _edits(*items)


# ---------------------------------------------------------------- shop
def shop():
    s = _sprites('data/ui/shop/shop.ark')
    ball = _st(font='arialbd.ttf', size=19, fill=(255, 255, 255), outline=(45, 45, 45), ow=2)
    tab = _st(font='arialbd.ttf', size=17, fill=(255, 255, 255), shadow=(2, 2, (120, 105, 170)), align='left',
              indent=1)
    items = []
    for n, t in (('btn_pilot', 'Pilots'), ('btn_plane', 'Aircraft'), ('btn_support', 'Support'),
                 ('btn_other', 'Unlocks')):
        _, x, y, w, h = s[n]
        items.append(((x + 9, y + 39, x + 96, y + 65), t, ball, 'vert'))
    for n, t in (('tab_chaos', 'Chaos'), ('tab_win', 'Windermere'), ('tab_extra', 'Extra')):
        items.append((_box(s, n), t, tab, None))
    items.append(((232, 83, 298, 106), 'Funds', _st(font='arialbd.ttf', size=16, fill=(20, 20, 60)),
                  ('col', 330, 0)))
    return _edits(*items)


def common_window():
    st = _st(font='arial.ttf', size=14, fill=(255, 255, 255), align='left', indent=1)
    return _edits(((0, 116, 102, 134), '○ Next', st, None), ((130, 116, 230, 134), '× Back', st, None),
                  ((0, 134, 130, 150), '○ Skip', st, None))


# ---------------------------------------------------------------- event (operator) screens and HUD
def _headline(size=22):
    return _sampled(_st(font='arialbd.ttf', size=size, fill=(255, 255, 255), glow=(150, 160, 200), gr=2,
                        glow_alpha=0.8))


def ope_demo():
    st = _headline()
    r = lambda f: (lambda img, box: replace(f(img, box), align='right', indent=2))   # noqa: E731
    items = []
    for box, text in (((119, 73, 274, 103), 'Enemy Ace Spotted'), ((573, 73, 760, 103), 'Defense Target Found'),
                      ((119, 105, 309, 135), 'Enemies Wiped Out'), ((573, 105, 809, 135), 'Allies Spotted'),
                      ((119, 137, 273, 167), 'Leave Battle Area'), ((573, 137, 777, 167), 'Attack Target Found'),
                      ((119, 169, 346, 199), 'Target Point Spotted'), ((573, 169, 870, 199), 'Enemies Spotted')):
        items.append((box, text, r(st), None))
    return _edits(*items)


def ope_top():
    st = _headline()
    rows = ((1, 31), (53, 81), (104, 132), (155, 183), (206, 234), (257, 285))
    left = ('Defense Successful', 'Allies Withdrew', 'Enemy Ace Withdrew', 'Enemies Appeared', 'Enemy Ace Appeared',
            'Target Point Spotted')
    right = ('Defense Failed', 'Enemies Withdrew', 'Wingman Shot Down', 'Attack Target Destroyed',
             'Attack Target Appeared')
    items = [((2, y0, 254, y1), t, st, None) for (y0, y1), t in zip(rows, left)]
    items += [((258, y0, 510, y1), t, st, None) for (y0, y1), t in zip(rows, right)]
    return _edits(*items)


def ope_w207():
    st = _sampled(_st(font='arialbd.ttf', size=16, fill=(255, 220, 120), glow=(230, 60, 40), gr=2, glow_alpha=0.9))
    rows = {1: (73, 93), 2: (109, 129), 3: (146, 165), 4: (182, 201), 5: (217, 237), 6: (254, 272), 7: (289, 307),
            8: (326, 344)}
    cols = {1: (1, 127), 2: (129, 255), 3: (257, 383)}
    heads = {(1, 1): 'Enemies Appeared', (1, 2): 'Enemy Ace Appeared', (1, 3): 'Attack Target Appeared',
             (2, 1): 'Defense Target Destroyed', (2, 2): 'Allies Withdrew', (2, 3): 'Defense Target Appeared',
             (3, 1): 'Allies Appeared', (3, 2): 'Enemy Ace Destroyed', (3, 3): 'Attack Target Destroyed',
             (4, 1): 'Defense Target Escaped', (4, 2): 'Rescue Complete', (4, 3): 'Allies Escaped',
             (5, 1): 'Enemy Ace Withdrew', (6, 1): 'Ally Shot Down', (7, 2): 'Target Heavily Damaged',
             (7, 3): 'Target Damaged', (8, 1): 'Wingman Shot Down'}
    items = []
    for (r, c), t in heads.items():
        items.append(((cols[c][0], rows[r][0], cols[c][1], rows[r][1]), t, st, None))
    # "残り <n> 秒/分/個" counters: 残り -> Left, units -> sec/min (count unit dropped)
    for (x0, x1, r, t) in ((144, 178, 5, 'Left'), (219, 243, 5, 'sec'), (272, 307, 5, 'Left'),
                           (348, 371, 5, 'min'), (145, 183, 6, 'Left'), (220, 241, 6, ''),
                           (274, 311, 6, 'Left'), (343, 370, 6, 'min'), (16, 54, 7, 'Left'), (83, 113, 7, 'sec')):
        items.append(((x0, rows[r][0], x1, rows[r][1]), t, st, None))
    return _edits(*items)


def hud_00():
    """Wingman command labels (partner_command_* sprites in data/hud/hud.ark)."""
    s = _sprites('data/hud/hud.ark')
    st = _st(font='arialbd.ttf', size=13, fill=(255, 255, 255), outline=(30, 30, 40), ow=1)
    return _edits((_box(s, 'partner_command_1'), 'Free Combat', st, None),
                  (_box(s, 'partner_command_3'), 'Focus Fire', st, None),
                  (_box(s, 'partner_command_2'), 'Spread Fire', st, None))


def title_copyrights():
    st = _st(font='arialbd.ttf', size=13, fill=(255, 255, 255), outline=(40, 40, 40), ow=1, align='left', indent=1)
    return _edits(((0, 0, 384, 19), '© 1982,1984,1994,1997,2002,2013,2015 BIGWEST', st, None),
                  ((0, 19, 384, 37), '© 2007 BIGWEST/MACROSS F PROJECT · MBS', st, None),
                  ((0, 37, 384, 55), '© 2009,2011 BIGWEST/MACROSS F THE MOVIE PROJECT', st, None))


def title_logo():
    """Rune Pika Sound Edition (PCSG00953): the subtitle strip under the logo (sprite TEXTURE0003, shown only by
    the title.ark layout all_limited). Coral-to-pink letters, white outline, pale pink rim; the note from a
    symbol font."""
    from PIL import Image
    from imagetext import render
    st = _st(font='seguibl.ttf', size=40, fill=((242, 112, 92), (228, 62, 122)), outline=(255, 255, 255), ow=3,
             outline2=(248, 196, 214), ow2=5)
    box = (0, 258, 493, 325)

    def edit(img):
        parts = [render('Rune Pika', st, pad=8, crop=False), render('♪', replace(st, font='seguisym.ttf'), pad=8, crop=False),
                 render('Sound Edition', st, pad=8, crop=False)]
        parts = [p.crop((p.getbbox()[0], 0, p.getbbox()[2], p.height)) for p in parts]
        gap = 6
        line = Image.new('RGBA', (sum(p.width for p in parts) + gap * (len(parts) - 1), max(p.height for p in parts)))
        x = 0
        for p in parts:
            line.alpha_composite(p, (x, (line.height - p.height) // 2))
            x += p.width + gap
        line = line.crop(line.getbbox())
        w, h = box[2] - box[0] - 4, box[3] - box[1] - 2
        k = min(1.0, h / line.height)
        line = line.resize((round(line.width * k), round(line.height * k)), Image.LANCZOS)
        if line.width > w:
            line = line.resize((w, line.height), Image.LANCZOS)
        img.paste((0, 0, 0, 0), box)
        layer = Image.new('RGBA', img.size)
        layer.paste(line, (box[0] + 4, box[1] + (box[3] - box[1] - line.height) // 2))
        img.alpha_composite(layer.crop(box), box[:2])
        return [box]
    return edit


EDITS = {
    'data/title/logo.gxt': title_logo,
    'data/ui/hangar/hangar_00.gxt': hangar_00,
    'data/ui/hangar/hangar_graph_00.gxt': hangar_graph_00,
    'data/ui/hangar/hangar_graph.gxt': hangar_graph,
    'data/ui/list_select/list_select.gxt': list_select,
    'data/ui/hangar/list_select.gxt': list_select,       # identical copy (no ARK uses it)
    'data/ui/mission/mission.gxt': mission,
    'data/ui/initial_setting/making.gxt': making,
    'data/ui/result/making.gxt': result_making,
    'data/ui/result/result_01.gxt': result_01,
    'data/ui/option_menu/option_menu_00.gxt': option_menu,
    'data/ui/option_keyconfig/option_keyconfig_00.gxt': option_keyconfig,
    'data/ui/shop/shop_00.gxt': shop,
    'data/ui/texture/common_window.gxt': common_window,
    'data/event2d/ope_demo.gxt': ope_demo,
    'data/event2d/ope_top.gxt': ope_top,
    'data/event2d/ope_w207.gxt': ope_w207,
    'data/hud/hud_00.gxt': hud_00,
    'data/title/title_copyrights.gxt': title_copyrights,
}
