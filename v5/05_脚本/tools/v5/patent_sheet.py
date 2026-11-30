# -*- coding: utf-8 -*-
"""IDEA-05B v5 · 专利附图拼版（一张 A3 横版：6 幅附图 + 附图说明 / 附图标记 / 简要说明）
    python3 tools/v5/patent_draw.py --sheet && python3 tools/v5/patent_sheet.py
读 design/patent/sheet/panel_1..6.png、marks.json；写 design/patent/专利附图拼版_适老智能药盒.png / .pdf
"""
import os, json, re
from PIL import Image, ImageDraw, ImageFont, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PAT = os.path.join(ROOT, 'design', 'patent')
SH = os.path.join(PAT, 'sheet')
FC = '/System/Library/Fonts/Hiragino Sans GB.ttc'
F = lambda s, b=0: ImageFont.truetype(FC, s, index=b)
BLK, MUTE, WHT = (0, 0, 0), (90, 90, 90), (255, 255, 255)

W, H = 4961, 3508                     # A3 横向 @300 dpi
M = 110
LEFT_W = 3330
info = json.load(open(os.path.join(SH, 'marks.json')))

MARKS = ['底座', '托盘', '药杯', '日盖', '铰链脊', '驱动轴', '拨片', '干燥盆', '称重传感器', '定位球脚', '第一密封唇', '磁铁柱',
         '第一磁铁', '第二磁铁', '第二密封唇', '固态电解除湿模块', '传感板', '通光孔', '铰链节', '勾手', '倒药嘴', '提耳',
         '底板', '霍尔传感器', '开盖检测磁铁', '主板']
N = {name: k + 1 for k, name in enumerate(MARKS)}
FIGS = ['联动全开状态立体图', '俯视图（B-B、C-C 为剖切位置）', 'B-B 剖视图', '图3 中 I 处局部放大图', 'C-C 剖视局部图（磁吸闭锁处）']
_T = [
    '药盒包括{底座}、{托盘}、七个{药杯}和七个{日盖}。{日盖}经{铰链节}套装在{驱动轴}上，{驱动轴}支承于底座的{铰链脊}。{药杯}后侧设{勾手}、前侧设{倒药嘴}，{托盘}两端设{提耳}。',
    '浮动干燥腔：{托盘}经三个{定位球脚}放在{干燥盆}上，{干燥盆}由{称重传感器}支承。杯位底部的{通光孔}将七格连通到“托盘底—{第二密封唇}—{干燥盆}（含{底板}）”围成的腔；{日盖}下的{第一密封唇}压在{托盘}顶面。腔的全部边界都在秤上，密封力和温变压差不影响称重。',
    '主动防潮：{固态电解除湿模块}挂在{底板}下，干燥侧朝腔、潮湿侧朝底座；{传感板}上的湿度检测控制其启停，无需耗材。{传感板}经柔性排线接{主板}；盆底毛细呼吸管平衡温变压差。',
    '磁吸闭锁：{日盖}两侧的{磁铁柱}内嵌{第一磁铁}，与{托盘}槽底的{第二磁铁}吸合，合力线与{第一密封唇}的反力线重合，铰链不受力；开盖约 1 N，闭盖靠自重落下后吸合。',
    '错相联动（原理）：{驱动轴}上对应每个{铰链节}有一只拨爪，{铰链节}内开空程槽。七只拨爪的相位逐格错开 1.5°：拨动{拨片}时，{驱动轴}先空转 13°，再由拨爪依次推动第一至第七格{日盖}脱开磁吸并翻开，任一时刻只需克服约一个日盖的吸力，拨片峰值力由同时开启的约 36 N 降到约 9 N；{日盖}开过约 81° 后靠自重保持打开。单开一格时，{铰链节}在空程槽内转动，不带动{驱动轴}。',
    '开盖检测：{铰链脊}内的{霍尔传感器}感应{日盖}上的{开盖检测磁铁}；结合称重判断是否已取药。']
TEXT = [re.sub(r'\{(.+?)\}', lambda m: '%s%d' % (m.group(1), MARKS.index(m.group(1)) + 1), t) for t in _T]


def crop(im, pad=24):
    bb = ImageChops.difference(im.convert('RGB'), Image.new('RGB', im.size, WHT)).getbbox()
    return im.crop((max(0, bb[0] - pad), max(0, bb[1] - pad), min(im.width, bb[2] + pad), min(im.height, bb[3] + pad)))


P = {k: crop(Image.open(os.path.join(SH, 'panel_%d.png' % k)).convert('RGB')) for k in range(1, 6)}
sheet = Image.new('RGB', (W, H), WHT)
d = ImageDraw.Draw(sheet)
d.text((M, 70), '适老智能药盒 · 专利附图', font=F(76, 1), fill=BLK)
d.text((M + 1000, 96), '一种带浮动干燥腔的称重式智能药盒（IDEA-05B v5）', font=F(44), fill=MUTE)
d.line([(M, 190), (W - M, 190)], fill=BLK, width=3)

# ---- 左侧 6 幅图：固定格位，图按比例放进格子（居中），格下标图号
CELLS = {1: (0, 0, 1640, 1230), 3: (1700, 0, 3330, 1230),
         2: (0, 1330, 1640, 1820), 5: (0, 1930, 1640, 3060),
         4: (1700, 1330, 3330, 3060)}
SCALES = {}
Y0 = 240
for k, (x0, y0, x1, y1) in CELLS.items():
    bw, bh = x1 - x0, y1 - y0
    sc = min(bw / P[k].width, bh / P[k].height)
    SCALES[k] = sc
    w, h = int(P[k].width * sc), int(P[k].height * sc)
    x, y = M + x0 + (bw - w) // 2, Y0 + y0 + (bh - h) // 2
    sheet.paste(P[k].resize((w, h), Image.LANCZOS), (x, y))
    cap = '图%d' % k
    d.text((M + x0 + bw / 2 - d.textlength(cap, font=F(46)) / 2, Y0 + y1 + 8), cap, font=F(46), fill=BLK)

# ---- 右侧文字栏
X0 = M + LEFT_W + 90
TW = W - M - X0
d.line([(X0 - 45, 230), (X0 - 45, H - M)], fill=(180, 180, 180), width=2)
fh, ft, fs = F(50, 1), F(38), F(36)


def para(text, y, font, lh=1.5, indent=0):
    cur = ''
    NO_START = '、，。：；）」”°'
    for ch in text:
        if d.textlength(cur + ch, font=font) > TW - indent and ch not in NO_START:
            carry = ''
            if ch.isdigit():                       # 附图标记 / 数值不拆行：把行尾连着的数字一起带到下一行
                while cur and (cur[-1].isdigit() or cur[-1] == '.'):
                    carry = cur[-1] + carry; cur = cur[:-1]
            d.text((X0 + indent, y), cur, font=font, fill=BLK); y += int(font.size * lh); cur = carry
        cur += ch
    d.text((X0 + indent, y), cur, font=font, fill=BLK)
    return y + int(font.size * lh)


y = 240
d.text((X0, y), '附图说明', font=fh, fill=BLK); y += 80
for k, t in enumerate(FIGS):
    y = para('图%d　%s' % (k + 1, t), y, ft, 1.45)
y += 26
d.text((X0, y), '附图标记', font=fh, fill=BLK); y += 80
col_w = TW // 3
rows = (len(MARKS) + 2) // 3
for k, name in enumerate(MARKS):
    c, r = divmod(k, rows)
    d.text((X0 + c * col_w, y + r * 54), '%d %s' % (k + 1, name), font=fs, fill=BLK)
y += rows * 54 + 40
d.text((X0, y), '简要说明', font=fh, fill=BLK); y += 80
for t in TEXT:
    y = para(t, y, ft, 1.55) + 22
BOTTOM_TEXT_Y = y

json.dump(SCALES, open(os.path.join(SH, 'scales.json'), 'w'))
out = os.path.join(PAT, '专利附图拼版_适老智能药盒')
sheet.save(out + '.png', dpi=(300, 300))
sheet.save(out + '.pdf', resolution=300.0)

# ---- 一致性：图里出现的标记 = 标记表；正文提到的标记 ⊇ 图里出现的
in_figs = {int(m) for ms in info['used'].values() for m in ms}
legend = set(range(1, len(MARKS) + 1))
named = {N[n] for n in MARKS if re.search(re.escape(n) + r'\s?' + str(N[n]) + r'(?!\d)', ''.join(TEXT))}
print('fig_not_legend', sorted(in_figs - legend), 'legend_not_fig', sorted(legend - in_figs), 'legend_not_in_text', sorted(legend - named),
      'text_bottom_y', BOTTOM_TEXT_Y, '/', H - M)
print('OUT', out)
