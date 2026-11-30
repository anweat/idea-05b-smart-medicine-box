# -*- coding: utf-8 -*-
"""整机 v4 · 剖面 B–B 工程图（轮廓来自 model/v3/full_section.json，颜色取各零件材质）
    python3 tools/v3/draw_full_section.py
"""
import os, sys, json
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import params as P
from draw_lib import font

ROOT = os.path.dirname(os.path.dirname(HERE))
data = json.load(open(os.path.join(ROOT, 'model', 'v4', 'full_section.json')))
qa = json.load(open(os.path.join(ROOT, 'model', 'v4', 'full_qa.json')))['weigh_chain']

W, H = 2400, 2420
BG, INK, MUTE, ACC, DIM = (247, 248, 250), (40, 48, 60), (120, 130, 145), (18, 118, 100), (200, 90, 30)
im = Image.new('RGB', (W, H), BG)
d = ImageDraw.Draw(im)
F = dict(t=font(46), b=font(24), s=font(21), xs=font(18))
d.text((70, 48), '整机 v4 剖面 B–B（防潮：日盖密封 + 底座共享干燥腔）', fill=INK, font=F['t'])
d.text((70, 112), '剖切位置：第四格中轴。左为前侧，右为铰链侧；单位 mm。下方为前下角放大 4×（软唇 + 阻隔膜）。', fill=MUTE, font=F['b'])

S = 17.0
OX, OY = 640, 1180                         # y=0 → OX；z=0 → OY
T = lambda y, z: (OX + y * S, OY - z * S)


def srgb(c):
    return tuple(int(255 * min(1.0, max(0.0, v)) ** (1 / 2.2)) for v in c)


ORDER = ['BaseShell', 'BackPlate', 'ControlBand', 'Seam', 'HingeSpine', 'DriveShaft', 'Battery', 'PCB', 'LoadCell',
         'StrainGauge', 'SensorPlate', 'LED_', 'IR_', 'Carrier', 'TrayV3', 'Gasket_v3', 'CupV3', 'LightWin', 'Lid_', 'LidRib', 'PortBoss',
         'PlenumLip', 'Membrane', 'SPE_', 'RH_', 'Magnet', 'Hall']
rank = lambda p: next((i for i, k in enumerate(ORDER) if p['name'].startswith(k)), 99)
for p in sorted(data['parts'], key=rank):
    if p['name'].startswith('BackTxt'):
        continue
    col = srgb(p['color'])
    if p['name'].startswith('Lid_'):
        col = (196, 204, 212)
    if p['name'].startswith('CupV3'):
        col = (178, 214, 230)
    for lp, cl in zip(p['loops'], p['closed']):
        pts = [T(y, z) for y, z in lp]
        if cl and len(pts) > 2:
            d.polygon(pts, fill=col, outline=INK, width=2)
        else:
            d.line(pts, fill=INK, width=2)


def leader(anchor, label, side, slot):
    ax, ay = T(*anchor)
    x = OX - 60 if side < 0 else OX + 70 * S + 60
    y = 210 + slot * 56
    tw = d.textlength(label, font=F['s'])
    tx = x - tw - 14 if side < 0 else x + 14
    d.line([(ax, ay), (x, y)], fill=ACC, width=2)
    d.ellipse([ax - 5, ay - 5, ax + 5, ay + 5], fill=ACC)
    d.text((tx, y - 13), label, fill=ACC, font=F['s'])


y0, z0 = P.CUP_Y0, P.CUP_Z0
B = P.SEAL['bead']
LEFT = [((20.0, 51.2), '日盖（烟灰 PC，外观不变）'),
        ((B['y'][0], 42.6), '盖内密封唇（外观不可见）'),
        ((4.6, 41.9), '整片丁基密封垫 0.8（压缩 0.25）'),
        ((y0 + 5.0, z0 + P.LIP_Z - 0.4), '唇台 + R12 圆弧杯底'),
        ((5.5, 33.0), '托盘（药芯，不含电子元件）'),
        ((P.POCKET_CY - 6.0, 25.8), '通光孔 = 呼吸孔（保持通孔）'),
        ((15.0, 24.4), '托盘底软唇（托盘与浮动架之间）'),
        ((P.POCKET_CY - 7.0, 22.4), '红外对管 + 导光 LED'),
        ((7.6, 19.4), '松弛阻隔膜（浮动架 — 底座，刚度≈0）'),
        ((11.0, 20.6), '称重浮动架（铝）'),
        ((3.2, 24.4), '称重浮动缝 %.1f（在干燥腔外）' % qa['tray_to_base_gap']),
        ((25.0, 12.0), '主板（在干燥腔内）'),
        ((25.0, 6.0), '电池'),
        ((2.0, 3.0), '底座（暖白 ABS，= 干燥腔外壳）')]
RIGHT = [((sum(P.SEAL['rib_y']) / 2, 47.0), '盖内后密封筋'),
         ((P.HINGE_Y, P.HINGE_Z), '驱动轴 + 浮动铰链（竖向长孔 ±%.2f）' % P.HINGE_SLOT),
         ((65.0, 44.6), '磁铁 φ3（随盖转）'),
         ((66.6, 39.8), '霍尔（开盖检测）'),
         ((67.5, 31.0), '铰链脊'),
         ((50.0, 29.0), '药杯'),
         ((P.RH_PLENUM['y'], 22.1), '腔内湿度传感器（控制 SPE 启停）'),
         ((59.0, 22.2), '浮动架后梁（加宽，托软唇）'),
         ((59.0, 16.0), '500 g 单点称重传感器'),
         ((sum(P.SPE['y']) / 2, 14.0), 'SPE 固态电解除湿模块（干侧朝腔，湿侧朝机外）')]
# 标签按锚点高度从上到下排，引线少交叉
for i, (a, t) in enumerate(sorted(LEFT, key=lambda r: -r[0][1])):
    leader(a, t, -1, i * 1.05 + 0.4)
for i, (a, t) in enumerate(sorted(RIGHT, key=lambda r: -r[0][1])):
    leader(a, t, 1, i * 1.25 + 0.4)

# 尺寸：总高 52 / 浮动缝
x = OX + 70 * S + 26
for zz in (0, 52):
    d.line([T(70, zz), (x + 8, T(70, zz)[1])], fill=DIM, width=1)
d.line([(x, T(70, 0)[1]), (x, T(70, 52)[1])], fill=DIM, width=2)
d.text((x + 10, (T(70, 0)[1] + T(70, 52)[1]) / 2 - 12), '52', fill=DIM, font=F['s'])
d.text((OX - 10, OY + 30), '前', fill=MUTE, font=F['b'])
d.text((OX + 70 * S - 20, OY + 30), '后', fill=MUTE, font=F['b'])
# 前下角放大 4×：y 2–20，z 14–28
IS, IX, IY = 4 * S, 560, 2300
Y0, Y1, Z0, Z1 = 2.0, 20.0, 14.0, 27.0
Ti = lambda y, z: (IX + (y - Y0) * IS, IY - (z - Z0) * IS)
box = [Ti(Y0, Z1), Ti(Y1, Z0)]
d.rectangle([box[0], box[1]], outline=MUTE, width=2, fill=(252, 252, 253))
for p in sorted(data['parts'], key=rank):
    col = srgb(p['color'])
    if p['name'].startswith('CupV3'):
        col = (178, 214, 230)
    for lp, cl in zip(p['loops'], p['closed']):
        if not any(Y0 - 1 < y < Y1 + 1 and Z0 - 1 < z < Z1 + 1 for y, z in lp):
            continue
        pts = [Ti(min(max(y, Y0), Y1), min(max(z, Z0), Z1)) for y, z in lp]
        if cl and len(pts) > 2:
            d.polygon(pts, fill=col, outline=INK, width=2)
        else:
            d.line(pts, fill=INK, width=2)
for (ay, az), t in [((15.0, 23.0), '软唇'), ((5.0, 18.6), '阻隔膜折环'), ((3.2, 24.4), '浮动缝（腔外）'), ((11.0, 20.6), '浮动架')]:
    px, py = Ti(ay, az)
    d.text((px + 8, py - 30), t, fill=DIM, font=F['s'])
d.text((box[0][0], box[0][1] - 34), '前下角 4×：干燥腔边界 = 托盘底软唇 + 浮动架 + 阻隔膜 + 底座', fill=DIM, font=F['xs'])
d.rectangle([T(Y0, Z1), T(Y1, Z0)], outline=DIM, width=2)
d.line([T(Y0, Z0), box[0]], fill=DIM, width=1)
d.text((70, H - 70), '干燥腔 = 底座内腔 + 7 格（经通光孔相通）。边界：日盖密封唇 / 托盘底软唇（托盘—浮动架，同在秤上）/ 松弛阻隔膜（浮动架—底座）/ 底座外壳。'
       '日盖两侧卡钩钩在托盘格板上、铰链为长孔：密封力在日盖—托盘内部闭环，不进秤。', fill=MUTE, font=F['xs'])
out = os.path.join(ROOT, 'design', '37_整机v4_剖面B-B_防潮.png')
im.save(out)
print('SHEET', out)
