# -*- coding: utf-8 -*-
"""适老智能药盒 · 商业模式画布：在 BMI 模板（PDF 转 5000 px 图）上逐格填中文
    python3 tools/v5/fill_bmc.py <模板 PNG（qlmanage 渲染）>
输出 design/商业模式画布_适老智能药盒.png / .pdf；内容同时写 design/43_商业模式画布_v5.md
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = sys.argv[1]
FONT = '/System/Library/Fonts/Hiragino Sans GB.ttc'
RED, INK, MUTE = (226, 28, 48), (30, 30, 30), (110, 110, 110)

# 格子（模板 5000 px 宽时的像素）：(x0, y0, x1, y1, 文字起始 y)
BOX = {
    'KP': (74, 268, 971, 2655, 520), 'KA': (974, 268, 1871, 1460, 490), 'KR': (974, 1463, 1871, 2655, 1690),
    'VP': (1874, 268, 3125, 2655, 590), 'CR': (3128, 268, 4025, 1460, 490), 'CH': (3128, 1463, 4025, 2655, 1715),
    'CS': (4028, 268, 4925, 2655, 560), 'COST': (74, 2658, 2498, 3381, 2860), 'REV': (2501, 2658, 4925, 3381, 2860)}
NAME = {'KP': '重要伙伴', 'KA': '关键业务', 'KR': '核心资源', 'VP': '价值主张', 'CR': '客户关系', 'CH': '渠道通路',
        'CS': '客户细分', 'COST': '成本结构', 'REV': '收入来源'}

# 每格：[(小标题 or None, [条目…]), …]
C = {
    'CS': [('付费与决策', ['成年子女：35–55 岁，异地或工作忙，负责给父母分药']),
           ('使用者', ['居家多病共存老人：65 岁以上，每天服 3 种以上药物', '手不灵活、视力下降、容易漏服']),
           ('合作机构（第二阶段）', ['社区卫生中心、家庭医生团队', '医院慢病门诊、药学门诊', '养老机构、居家养老服务商'])],
    'VP': [('给老人', ['倒出 / 推出取药，不用捏', '日盖轻抬约 1 N 即开，闭合自动吸合', '到点亮灯 + 语音提醒，不用手机', '自动除湿防潮，无耗材']),
           ('给子女', ['一周的药一次装完，不串格', '远程知道“药取了没有”，漏服及时提醒']),
           ('给医疗机构', ['经患者授权的服药依从性数据', '出院带药、慢病长处方的居家衔接', '减少因漏服导致的复诊与再入院']),
           ('产品 + 服务', ['智能药盒 + 家属小程序 + 机构随访看板'])],
    'CR': [(None, ['家属小程序：老人零学习成本', '首次装药视频指导、在线客服', '机构：专人对接、培训、设备运维支持，定期依从性报告', '家庭医生 / 药师依据数据随访，提供专业服务'])],
    'CH': [(None, ['线上：京东、天猫健康、抖音（面向子女）', '连锁药店慢病专区', '医疗机构推荐：社区卫生中心、家庭医生签约、医院出院宣教与药学门诊', '养老机构集采', '重阳、春节礼品场景'])],
    'KA': [(None, ['研发迭代、老人可用性测试', '委托生产、品控、称重标定', '小程序与云平台运营，数据安全合规', '医疗机构合作拓展与对接服务（培训、运维、报告）', '售后服务'])],
    'KR': [(None, ['结构专利：取药杯、浮动干燥腔、错相联动开盖、磁吸软唇', '称重 + 红外 + 开盖多传感器融合判断', '参数化三维设计与仿真验证流程', '小程序、云平台、机构随访看板', '合作医疗机构与临床验证数据'])],
    'KP': [(None, ['注塑厂 / ODM 代工', '除湿模块、称重传感器、主控芯片供应商', '云平台服务商', '社区卫生服务中心、家庭医生团队、医院药学部与慢病门诊', '连锁药店、养老机构', '高校 / 医院：依从性临床验证', '电商平台'])],
    'COST': [(None, ['单台物料约 ¥218 + 除湿模块（待询价）', '一次性模具约 ¥13–21 万', '认证：3C、无线电、EMC', '云服务、数据安全与隐私合规', '机构对接与运维服务人员', '渠道佣金与药店分成、营销、售后'])],
    'REV': [(None, ['硬件一次买断：建议零售 ¥399', '家属订阅 ¥9.9 / 月（基础功能免费；多家属共享、服药周报、漏服电话提醒）',
                    '医疗机构服务费：按管理患者数 / 年（设备 + 随访看板 + 运维）', '机构批量采购；政府适老化与居家养老服务采购', '配件：备用药杯、装药漏斗板'])]}


def layout(d, box, items, size):
    x0, _, x1, y1, ys = box
    fh = ImageFont.truetype(FONT, int(size * 1.0), index=1)
    fb = ImageFont.truetype(FONT, size, index=0)
    pad, lh, gap = 46, int(size * 1.42), int(size * 0.55)
    W = x1 - x0 - 2 * pad
    ops, y = [], ys
    for head, lines in items:
        if head:
            ops.append(('h', x0 + pad, y, head, fh)); y += lh
        for t in lines:
            bullet = '• '
            bw = d.textlength(bullet, font=fb)
            cur, first = '', True
            NO_START, NO_END = '、，。：；）」”）％%', '（「“'
            for ch in t:
                if d.textlength(cur + ch, font=fb) > W - bw and ch not in NO_START:     # 避头：标点不放行首
                    carry = ''
                    while cur and cur[-1] in NO_END:                                     # 避尾：开括号带到下一行
                        carry = cur[-1] + carry; cur = cur[:-1]
                    ops.append(('t', x0 + pad + (0 if first else bw), y, (bullet if first else '') + cur, fb)); y += lh
                    cur, first = carry, False
                cur += ch
            ops.append(('t', x0 + pad + (0 if first else bw), y, (bullet if first else '') + cur, fb)); y += lh
        y += gap
    return ops, y <= y1 - 30


im = Image.open(SRC).convert('RGB')
d = ImageDraw.Draw(im)
for k, items in C.items():
    size = 50
    while True:
        ops, ok = layout(d, BOX[k], items, size)
        if ok or size <= 30:
            break
        size -= 2
    for kind, x, y, t, f in ops:
        d.text((x, y), t, font=f, fill=RED if kind == 'h' else INK)
    print(k, 'font', size, 'fit' if ok else 'OVERFLOW')
ft = ImageFont.truetype(FONT, 78, index=1)
fs = ImageFont.truetype(FONT, 40, index=0)
title = '适老智能药盒（IDEA-05B v5）'
d.text((4925 - d.textlength(title, font=ft), 110), title, font=ft, fill=INK)
sub = '家属买断 + 可选订阅 · 药店 / 社区 / 医疗机构渠道 · 2026-11-30'
d.text((4925 - d.textlength(sub, font=fs), 205), sub, font=fs, fill=MUTE)

out = os.path.join(ROOT, 'design', '商业模式画布_适老智能药盒')
im.save(out + '.png')
im.save(out + '.pdf', resolution=300.0 * 5000 / 4961)          # A3 横向 ≈ 4961 px @300 dpi
md = ['# 适老智能药盒 · 商业模式画布（v5）', '', '> 画布图：`design/商业模式画布_适老智能药盒.png` / `.pdf`（在 BMI 模板上填写）；脚本 `tools/v5/fill_bmc.py`。', '']
for k in ('CS', 'VP', 'CH', 'CR', 'REV', 'KR', 'KA', 'KP', 'COST'):
    md.append('## ' + NAME[k])
    for head, lines in C[k]:
        if head:
            md.append('**%s**' % head)
        md += ['- ' + t for t in lines]
        md.append('')
open(os.path.join(ROOT, 'design', '43_商业模式画布_v5.md'), 'w', encoding='utf-8').write('\n'.join(md))
print('OUT', out)
