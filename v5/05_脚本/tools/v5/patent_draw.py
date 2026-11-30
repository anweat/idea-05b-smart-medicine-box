# -*- coding: utf-8 -*-
"""IDEA-05B v5 · 专利附图成图（黑白线条、附图标记引线、剖面线）
    python3 tools/v5/patent_draw.py
读：design/patent/raw/*.png|json（patent_render.py 出的线稿 + 锚点）、model/v5/full_section.json / section_CC.json
写：design/patent/图01.png … 图12.png、design/patent/marks_used.json（每张图用了哪些附图标记，供一致性校验）
附图要求：黑色线条、均匀清晰、不着色；除必需词语外无注释；附图标记与说明书一一对应。
"""
import os, sys, json, math
from PIL import Image, ImageDraw, ImageFont, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import params as P

ROOT = os.path.dirname(os.path.dirname(HERE))
PAT = os.path.join(ROOT, 'design', 'patent')
RAW = os.path.join(PAT, 'raw')
FN = '/System/Library/Fonts/Helvetica.ttc'
FC = '/System/Library/Fonts/Hiragino Sans GB.ttc'
f_num = ImageFont.truetype(FN, 46)
f_cap = ImageFont.truetype(FC, 56)
f_box = ImageFont.truetype(FC, 34)
f_mark = ImageFont.truetype(FN, 54)
BLK, WHT = (0, 0, 0), (255, 255, 255)
USED = {}
# --sheet：只出拼版用的 6 张图（原图号 → 新图号），附图标记按实际用到的重新连续编号，不加图号（拼版时统一加）
SHEET = '--sheet' in sys.argv
FIGSEL = {3: 1, 2: 2, 5: 3, 6: 4, 7: 5}                 # 拨爪错相示意图不进拼版，原理用文字说明
SEL_MARKS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 19, 20, 21, 24, 25, 26, 27, 31, 32, 33]
# 拼版缩放比例（patent_sheet.py 写出）→ 反算各图标记字号，使拼版上所有附图标记一样大
SCALES = {}
if SHEET and os.path.exists(os.path.join(PAT, 'sheet', 'scales.json')):
    SCALES = {int(k): v for k, v in json.load(open(os.path.join(PAT, 'sheet', 'scales.json'))).items()}
CUR = {'fig': None}


def sty():
    """当前图的标记字号 / 引线宽 / 行距 / 边距（拼版模式按缩放反算，目标：拼版上字高约 40 px、线宽约 2.5 px）。"""
    sc = SCALES.get(FIGSEL.get(CUR['fig']), None) if SHEET else None
    if not sc:
        return f_num, 3, 66, 300, f_mark
    size = int(round(40 / sc))
    return ImageFont.truetype(FN, size), max(2, int(round(2.6 / sc))), int(size * 1.45), max(300, int(size * 4.2)), ImageFont.truetype(FN, int(round(48 / sc)))
REMAP = {str(o): str(k + 1) for k, o in enumerate(SEL_MARKS)} if SHEET else {}


def crop_white(im, pad=40):
    bg = Image.new('RGB', im.size, WHT)
    bb = ImageChops.difference(im.convert('RGB'), bg).getbbox()
    x0, y0, x1, y1 = bb
    return im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad))), (x0 - pad, y0 - pad)


def place_labels(im, anchors, L=None, over=None, margin=None, mx=None, my=90, gap=None):
    """附图标记排成左右两栏：按锚点高度排序、互不重叠，引线不交叉。over={num: 'L'|'R'} 指定放哪一栏。"""
    over = over or {}
    fnum, lw, g2, mx2, _ = sty()
    mx = mx or mx2; gap = gap or g2
    W, H = im.width + 2 * mx, im.height + 2 * my
    cv = Image.new('RGB', (W, H), WHT); cv.paste(im, (mx, my))
    d = ImageDraw.Draw(cv)
    pts = {k: (x + mx, y + my) for k, (x, y) in anchors.items()}
    cols = {'L': [], 'R': []}
    for k, (x, y) in pts.items():
        side = over.get(k) if isinstance(over.get(k), str) else ('L' if x < W / 2 else 'R')
        cols[side].append(k)
    for side, ks in cols.items():
        ks.sort(key=lambda k: pts[k][1])
        ys = []
        for k in ks:
            y = max(pts[k][1], (ys[-1] + gap) if ys else 40)
            ys.append(y)
        if ys and ys[-1] > H - 40:
            sh = ys[-1] - (H - 40)
            ys = [y - sh for y in ys]
            for j in range(1, len(ys)):
                ys[j] = max(ys[j], ys[j - 1] + gap)
        for k0, y in zip(ks, ys):
            ax, ay = pts[k0]
            k = REMAP.get(k0, k0)
            tw = d.textlength(k, font=fnum)
            oy = int(fnum.size * 0.6)
            if side == 'L':
                ex = mx - 30
                d.line([(ex, y), (ax, ay)], fill=BLK, width=lw)
                d.text((ex - tw - 10, y - oy), k, font=fnum, fill=BLK)
            else:
                ex = W - mx + 30
                d.line([(ex, y), (ax, ay)], fill=BLK, width=lw)
                d.text((ex + 10, y - oy), k, font=fnum, fill=BLK)
    return cv, (mx, my)


def caption(cv, text):
    if SHEET:
        return cv
    d = ImageDraw.Draw(cv)
    w = d.textlength(text, font=f_cap)
    H = cv.height + 120
    out = Image.new('RGB', (cv.width, H), WHT); out.paste(cv, (0, 0))
    ImageDraw.Draw(out).text(((cv.width - w) / 2, cv.height + 20), text, font=f_cap, fill=BLK)
    return out


def save(img, n, marks):
    if SHEET:
        if n in FIGSEL:
            os.makedirs(os.path.join(PAT, 'sheet'), exist_ok=True)
            img.save(os.path.join(PAT, 'sheet', 'panel_%d.png' % FIGSEL[n]))
            USED['图%d' % FIGSEL[n]] = sorted((REMAP[m] for m in marks), key=int)
            print('PANEL', FIGSEL[n], USED['图%d' % FIGSEL[n]])
        return
    path = os.path.join(PAT, '图%02d.png' % n)
    img.save(path, dpi=(300, 300))
    USED['图%d' % n] = sorted(marks, key=lambda s: int(s))
    print('FIG', path, USED['图%d' % n])


def raw_fig(raw, n, over=None, extra=None, L=170, drop=()):
    CUR['fig'] = n
    im = Image.open(os.path.join(RAW, raw + '.png')).convert('RGB')
    an = json.load(open(os.path.join(RAW, raw + '.json')))
    im, (ox, oy) = crop_white(im)
    an_num = {k: (v[0] - ox, v[1] - oy) for k, v in an.items() if k.isdigit()}
    if drop:
        an_num = {k: v for k, v in an_num.items() if k not in drop}
    cv, (mgx, mgy) = place_labels(im, an_num, over=over)
    if extra:
        extra(cv, {k: (v[0] - ox + mgx, v[1] - oy + mgy) for k, v in an.items()})
    save(caption(cv, '图%d' % n), n, an_num.keys())


# ---------------------------------------------------------------- 剖视图
def hatch_poly(base, pts, step, direction, solid=False):
    mask = Image.new('L', base.size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    lay = Image.new('RGB', base.size, WHT)
    dl = ImageDraw.Draw(lay)
    if solid:
        dl.rectangle([0, 0, base.width, base.height], fill=BLK)
    else:
        for c in range(-base.height, base.width + base.height, step):
            if direction > 0:
                dl.line([(c, 0), (c + base.height, base.height)], fill=BLK, width=2)
            else:
                dl.line([(c, base.height), (c + base.height, 0)], fill=BLK, width=2)
    base.paste(lay, (0, 0), mask)


SKIP = ('Seam', 'ControlBand', 'BackPlate', 'StrainGauge', 'LED_', 'IR_', 'Speaker', 'Spk_', 'BattTxt', 'BackTxt')


def section(js, S, y_rng, z_rng, anchors, n, over=None, L=150, detail=None, mark=None):
    CUR['fig'] = n
    data = json.load(open(os.path.join(ROOT, 'model', 'v5', js)))
    (y0, y1), (z0, z1) = y_rng, z_rng
    W, H = int((y1 - y0) * S), int((z1 - z0) * S)
    im = Image.new('RGB', (W, H), WHT)
    T = lambda y, z: ((y - y0) * S, (z1 - z) * S)
    parts = [p for p in data['parts'] if not p['name'].startswith(SKIP)]
    for k, p in enumerate(parts):
        for lp, cl in zip(p['loops'], p['closed']):
            if not cl or len(lp) < 3:
                continue
            ys, zs = [q[0] for q in lp], [q[1] for q in lp]
            if max(ys) < y0 or min(ys) > y1 or max(zs) < z0 or min(zs) > z1:
                continue
            pts = [T(y, z) for y, z in lp]
            thin = min(max(ys) - min(ys), max(zs) - min(zs)) < 0.9
            hatch_poly(im, pts, max(9, int(S * 0.55)), 1 if k % 2 else -1, solid=thin)
            ImageDraw.Draw(im).polygon(pts, outline=BLK, width=3)
    d = ImageDraw.Draw(im)
    if detail:                                     # 局部放大标识圈
        (dy0, dy1), (dz0, dz1), lab = detail
        a, b = T(dy0, dz1), T(dy1, dz0)
        d.ellipse([a[0] - 10, a[1] - 10, b[0] + 10, b[1] + 10], outline=BLK, width=3)
        d.text((a[0] - 40, a[1] - 80), lab, font=sty()[4], fill=BLK)
    an_px = {k: T(*v) for k, v in anchors.items()}
    cv, (mgx, mgy) = place_labels(im, an_px, over=over)
    if mark:
        dm = ImageDraw.Draw(cv); dm.text((mgx, 10), mark, font=sty()[4], fill=BLK)
    save(caption(cv, '图%d' % n), n, anchors.keys())


# ---------------------------------------------------------------- 图 1–4、8–10：线稿
raw_fig('fig1', 1)


def cut_marks(cv, an):
    """剖切符号：线端粗短画 + 指向 −X 的投射箭头，字母放在短画外端；B、C 两组短画长度错开，字母不重叠。"""
    d = ImageDraw.Draw(cv)
    fm = sty()[4]
    u = fm.size / 54
    for k, L in (('B', 70), ('C', 150)):
        (x0, y0), (x1, y1) = an[k + '0'], an[k + '1']
        for (xa, ya), sgn in (((x0, y0), 1), ((x1, y1), -1)):
            ye = ya + sgn * L * u
            d.line([(xa, ya), (xa, ye)], fill=BLK, width=max(3, int(6 * u)))
            d.line([(xa, ye), (xa - 45 * u, ye)], fill=BLK, width=max(2, int(3 * u)))
            d.polygon([(xa - 45 * u, ye - 10 * u), (xa - 45 * u, ye + 10 * u), (xa - 66 * u, ye)], fill=BLK)
            tw = d.textlength(k, font=fm)
            d.text((xa + 10 * u, ye - (fm.size * 1.05 if sgn > 0 else -0.1 * fm.size) - (0 if sgn > 0 else 0)), k, font=fm, fill=BLK)


raw_fig('figtop', 2, extra=cut_marks)
raw_fig('fig2', 3, drop=('25',))
raw_fig('fig3', 4)
raw_fig('fig7', 8)
raw_fig('fig8', 9)
raw_fig('fig9', 10)

# ---------------------------------------------------------------- 图 5：B-B 剖视（全）
cy0, cz0 = P.CUP_Y0, P.CUP_Z0
y_fl = P.CUP_Y0 + P.CUP_D - P.CUP_WALL - 0.8 - P.HANDLE_FLANGE
BB = {'1': (1.0, 6.0), '2': (5.5, 33.0), '3': (cy0 + 30.0, cz0 + 3.6), '4': (25.0, 51.0), '5': (67.0, 31.0), '6': (66.0, 42.0),
      '8': (11.0, 20.6), '27': (30.0, 19.85), '9': (150.0 * 0 + 59.0, 16.0), '10': (P.KIN['flat'][1], 23.2), '11': (P.CELL_SEAL['y'][0], 42.3),
      '15': (P.PLENUM_LIP['y'][0], 23.0), '16': (sum(P.SPE['y']) / 2, 17.75), '19': (P.POCKET_CY + 8.0, 21.0), '20': (P.POCKET_CY, 25.8),
      '24': (y_fl + 2.0, cz0 + P.CUP_H + P.HANDLE_H - 0.8), '25': (cy0 + 1.0, cz0 + P.LIP_Z + 0.3), '31': (65.2, 39.9), '32': (65.0, P.HALL_MAG_Z),
      '33': (25.0, 12.0)}
section('full_section.json', 26, (-1.0, 71.0), (-1.0, 57.0), BB, 5, L=130,
        detail=((2.0, 20.0), (15.0, 28.0), 'I'), mark='B-B')

# ---------------------------------------------------------------- 图 6：I 处放大（托盘底软唇 + 干燥盆）
I6 = {'1': (4.0, 22.0), '2': (10.0, 26.5), '8': (11.0, 20.6), '10': (P.KIN['flat'][1], 23.0), '15': (P.PLENUM_LIP['y'][0], 23.6),
      '27': (18.0, 19.85), '19': (18.5, 21.0)}
section('full_section.json', 70, (2.0, 20.0), (15.0, 28.0), I6, 6, L=150, mark='I')

# ---------------------------------------------------------------- 图 7：C-C 剖视局部（磁吸闭锁）
MQ = P.MAG
CC = {'4': (30.0, 48.0), '2': (30.0, 38.0), '12': (P.POCKET_CY + MQ['dy'] - 2.5, 41.6), '13': (P.POCKET_CY + MQ['dy'], MQ['z_contact'] + 0.75),
      '14': (P.POCKET_CY + MQ['dy'], MQ['z_contact'] - 0.75)}
section('section_CC.json', 70, (28.0, 52.0), (35.0, 50.0), CC, 7, L=160, mark='C-C')

# ---------------------------------------------------------------- 图 11：拨爪错相示意（各格铰链节端视，自左至右第 1–7 格）
S11 = 70.0
W11, H11 = 2400, 760
im = Image.new('RGB', (W11, H11), WHT); d = ImageDraw.Draw(im)
anc11 = {}
for i in range(P.CELL_N):
    cx, cy = 200 + i * 330, 360
    R_k, R_b = P.KNUCKLE_R * S11, (P.PIN_R + P.HINGE_CLEAR) * S11
    d.ellipse([cx - R_k, cy - R_k, cx + R_k, cy + R_k], outline=BLK, width=4)                 # 铰链节
    a0, a1 = P.NOTCH['deg']
    R_n = P.NOTCH['r'] * S11
    d.pieslice([cx - R_n, cy - R_n, cx + R_n, cy + R_n], -a1, -a0, outline=BLK, width=3, fill=WHT)   # 空程槽（图像 y 向下，角度取反）
    d.ellipse([cx - R_b, cy - R_b, cx + R_b, cy + R_b], outline=BLK, width=3, fill=WHT)
    R_s = P.PIN_R * S11
    d.ellipse([cx - R_s, cy - R_s, cx + R_s, cy + R_s], outline=BLK, width=4)                 # 驱动轴
    ang = math.radians(P.DOG['rest_deg'] + P.DOG_IDLE + P.DOG_STAGGER * i)                     # 拨爪方向（+y 起逆时针）
    r0, r1 = P.DOG['r'][0] * S11, P.DOG['r'][1] * S11
    t = P.DOG['t'] / 2 * S11
    ux, uy = math.cos(ang), -math.sin(ang)
    px, py = -uy, ux
    poly = [(cx + ux * r0 + px * t, cy + uy * r0 + py * t), (cx + ux * r1 + px * t, cy + uy * r1 + py * t),
            (cx + ux * r1 - px * t, cy + uy * r1 - py * t), (cx + ux * r0 - px * t, cy + uy * r0 - py * t)]
    d.polygon(poly, outline=BLK, fill=BLK)
    if i == 0:
        anc11 = {'21': (cx - R_k * 0.71, cy - R_k * 0.71), '6': (cx + R_s * 0.6, cy - R_s * 0.6),
                 '22': ((poly[1][0] + poly[2][0]) / 2, (poly[1][1] + poly[2][1]) / 2)}
cv, _ = place_labels(im, anc11, over={'21': 'L', '6': 'R', '22': 'L'})
save(caption(cv, '图11'), 11, anc11.keys())

# ---------------------------------------------------------------- 图 12：控制流程
W12, H12 = 2000, 2350
im = Image.new('RGB', (W12, H12), WHT); d = ImageDraw.Draw(im)
BOX = [('S1', '湿度传感器读取干燥腔内相对湿度'), ('S2', '相对湿度高于设定上限？'), ('S3', '启动固态电解除湿模块'),
       ('S4', '相对湿度低于设定下限？'), ('S5', '停止固态电解除湿模块'),
       ('S6', '霍尔传感器判断各日盖开合状态'), ('S7', '按开盖数量补偿日盖重量后读取称重值'), ('S8', '与上次全部闭盖时的称重值比较，判断取药')]
xs, w, h, gap = 400, 1200, 150, 95
ys = []
for k, (s, t) in enumerate(BOX):
    y = 60 + k * (h + gap)
    ys.append(y)
    if s in ('S2', 'S4'):
        cxm, cym = xs + w / 2, y + h / 2
        d.polygon([(xs, cym), (cxm, y), (xs + w, cym), (cxm, y + h)], outline=BLK, width=4)
    else:
        d.rectangle([xs, y, xs + w, y + h], outline=BLK, width=4)
    tw = d.textlength(t, font=f_box)
    d.text((xs + (w - tw) / 2, y + h / 2 - 22), t, font=f_box, fill=BLK)
    d.text((xs - 110, y + h / 2 - 22), s, font=f_box, fill=BLK)
    if k:
        d.line([(xs + w / 2, ys[k - 1] + h), (xs + w / 2, y)], fill=BLK, width=4)
        d.polygon([(xs + w / 2 - 14, y - 24), (xs + w / 2 + 14, y - 24), (xs + w / 2, y)], fill=BLK)
for s_from, s_to, lab in (('S2', 'S1', '否'), ('S4', 'S3', '否')):
    a, b = ys[int(s_from[1]) - 1] + h / 2, ys[int(s_to[1]) - 1] + h / 2
    xr = xs + w + 120
    d.line([(xs + w, a), (xr, a), (xr, b), (xs + w, b)], fill=BLK, width=4)
    d.polygon([(xs + w + 24, b - 14), (xs + w + 24, b + 14), (xs + w, b)], fill=BLK)
    d.text((xs + w + 20, a - 60), lab, font=f_box, fill=BLK)
for s in ('S2', 'S4'):
    y = ys[int(s[1]) - 1]
    d.text((xs + w / 2 + 20, y + h + 20), '是', font=f_box, fill=BLK)
d.line([(xs + w / 2, ys[4] + h), (xs + w / 2, ys[5])], fill=BLK, width=0)
save(caption(im, '图12'), 12, [])
json.dump(dict(used=USED, remap=REMAP) if SHEET else USED, open(os.path.join(PAT, 'sheet', 'marks.json') if SHEET else os.path.join(PAT, 'marks_used.json'), 'w'), ensure_ascii=False, indent=1)
