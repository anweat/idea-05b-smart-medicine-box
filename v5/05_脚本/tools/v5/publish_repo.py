# -*- coding: utf-8 -*-
"""把 v5（含 v4 防潮试验记录）同步进 GitHub 仓库工作副本（不动 v1 / v3 内容，只追加 / 覆盖 v5 部分）
    python3 tools/v5/publish_repo.py <仓库工作副本目录>
写入：
    v5/            文档、模型、打印件、渲染图、脚本、校验数据 + README
    README.md      许可一节之后加 v5 一节（只加一次）
    docs/v5/       GitHub Pages：index.html（介绍页）+ 3d.html（3D 实时预览）+ assets/
    docs/index.html、docs/v3/index.html   顶部入口条指向 v5（每次按最新文案重写）
专利附图与商业模式画布也同步（课程作业，不申请专利，公开无碍）。
之后在仓库目录里 git add / commit / push。
"""
import os, re, sys, shutil, glob, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
REPO = os.path.abspath(sys.argv[1])
J = lambda *p: os.path.join(ROOT, *p)

FILES = {
    '01_设计文档': [J('design', f) for f in ('38_v5_复杂度收敛与力学可用性验证.md', '35_防潮方案v4_试验报告.md', '42_成本估算_v5.md',
                                         '41_整机v5_剖面B-B.png', '39_力学曲线_v5.png',
                                         '37_整机v4_剖面B-B_防潮.png', '36_湿度预算_v4.png')],
    '02_三维模型': [J('model', 'v5', f) for f in ('IDEA-05_box_v5.blend', 'IDEA-05_box_v5.glb', 'IDEA-05_box_v5_closed.glb')]
                 + [J('model', 'v4', 'IDEA-05_box_v4.blend')],
    '03_打印件': sorted(glob.glob(J('stl', 'v5_*.stl'))),
    '04_渲染图': sorted(glob.glob(J('renders', 'v5', '*.png'))) + sorted(glob.glob(J('renders', 'v5', 'full', '*.png'))),
    '05_脚本/tools/v5': sorted(glob.glob(J('tools', 'v5', '*.py'))),
    '05_脚本/tools/v4': sorted(glob.glob(J('tools', 'v4', '*.py'))),
    '05_脚本/tools/v2': [J('tools', 'v2', 'lib.py')],
    '05_脚本/tools': [J('tools', 'draw_lib.py')],
    '06_校验数据/v5': sorted(glob.glob(J('model', 'v5', '*.json'))),
    '07_专利附图': sorted(glob.glob(J('design', 'patent', '图*.png'))) + [J('design', 'patent', '专利附图说明_v5.md')],
    '08_商业模式画布': [J('design', f) for f in ('商业模式画布_适老智能药盒.png', '商业模式画布_适老智能药盒.pdf', '43_商业模式画布_v5.md')],
    '06_校验数据/v4': sorted(glob.glob(J('model', 'v4', '*.json'))),
}

V5_README = '''# IDEA-05B 智能药盒 · v5（2026-11-30）

在 v3 的基础上解决**防潮**，并把结构收敛到可量产的复杂度：外形（320 × 70 × 52、7 个烟灰日盖）不变，**用户不再有任何耗材**。

| 变化 | v3 | v5 |
|---|---|---|
| 防潮 | 每盖 1 片硅胶干燥片（耗材，且格子并不密封） | 7 格经通光孔连通到**浮动干燥盆**，1 个固态电解除湿模块（SPE）按腔内湿度启停，格内约 48%（梅雨季 80%） |
| 日盖密封 | 名义上有，实际盖压不到密封面 | 日盖二次注塑 **TPE 软唇**，整圈贴合（3 格 × 354 点校验） |
| 日盖闭锁 | 按压弹开（未建模） | 每盖 2 对小磁铁，开盖手指力约 1 N，闭盖靠自重 + 磁吸 |
| 称重 | 托盘 → 浮动架 → 单点称重 | 同左；密封力、温变压差都在秤上内部抵消，浮动件对固定件最小间隙 0.24 mm |
| 联动全开 | 7 拨爪同相（拨片约 36 N） | 拨爪错相 1.5°/格，拨片峰值约 9 N |
| 压差 | — | 盆底毛细呼吸管 φ0.5×50，平衡时间约 2 s |

v4 是中间的防潮试验版（每格导气口 / 底座整体做干燥腔），两种方案的试验数据与放弃理由见 `01_设计文档/35_防潮方案v4_试验报告.md`。

## 目录

```
v5/
├─ 01_设计文档/   v5 复杂度收敛与力学 / 可用性验证、v4 防潮试验报告、剖面图、力学曲线、湿度预算
├─ 02_三维模型/   整机 IDEA-05_box_v5.blend（米制 1:1）+ GLB（开盖 / 闭盖）；v4 整机 .blend
├─ 03_打印件/     装药漏斗模板 STL（mm）
├─ 04_渲染图/     可用性场景（勾杯 / 整盘提出 / 错相联动全开）、倒药仿真帧
├─ 05_脚本/       tools/v5（params.py 一处改参数）、tools/v4
├─ 06_校验数据/   几何（full_qa）、力学（mech）、可用性（usability）、倒药仿真、湿度预算
├─ 07_专利附图/   图1–图12 黑白线稿（Blender Freestyle + 脚本标注）+ 附图说明 / 附图标记说明
└─ 08_商业模式画布/ BMI 模板填写版（PNG / PDF）+ 文字版
```

## 重建

脚本按原工作区目录结构写（`tools/`、`model/`、`renders/`、`design/` 同级），Blender 5.2：

```bash
B=/Applications/Blender.app/Contents/MacOS/Blender
$B -b --factory-startup --python tools/v5/build_full.py           # 整机集成 + 几何校验（读第一版 model/IDEA-05_box.blend）
python3 tools/v5/mech_v5.py                                         # 力学 + 湿度
$B -b --factory-startup --python tools/v5/usability_v5.py -- render # 可用性 + 场景图
$B -b --factory-startup --python tools/v5/sim_pour.py               # 倒药刚体仿真
```

边界：力学为集总模型（未做有限元）；磁铁吸力、SPE 价格与除湿速率、TPE 透湿、称重重复性均未实测；不是医疗器械。

## 许可

CC BY-NC 4.0（署名 · 非商业）。**商业使用需事先联系作者授权**：GitHub [@anweat](https://github.com/anweat)。详见仓库根目录 [`LICENSE`](../LICENSE)。
'''

ROOT_SECTION = '''## 新版 v5（2026-11-30）

- 文件：[`v5/`](v5/)，说明见 [`v5/README.md`](v5/README.md)
- 防潮改为**浮动干燥盆 + 固态电解除湿**（无耗材），日盖 TPE 软唇 + 磁吸闭锁，拨爪错相联动全开；含几何 / 力学 / 可用性 / 倒药仿真校验。

---

'''

dst = os.path.join(REPO, 'v5')
if os.path.isdir(dst):
    shutil.rmtree(dst)
n = 0
for sub, files in FILES.items():
    d = os.path.join(dst, sub)
    os.makedirs(d, exist_ok=True)
    for f in files:
        if os.path.isfile(f):
            shutil.copy2(f, os.path.join(d, os.path.basename(f)))
            n += 1
        else:
            print('MISSING', f)
open(os.path.join(dst, 'README.md'), 'w', encoding='utf-8').write(V5_README)

rd = os.path.join(REPO, 'README.md')
txt = open(rd, encoding='utf-8').read()
if '## 新版 v5' not in txt:
    key = '## 新版 v3'
    txt = txt.replace(key, ROOT_SECTION + key, 1) if key in txt else ROOT_SECTION + txt
    open(rd, 'w', encoding='utf-8').write(txt)
print('COPIED', n, 'files →', dst)

# ---------------------------------------------------------------- docs/v5 页面 + 入口条
web = os.path.join(REPO, 'docs', 'v5')
os.makedirs(web, exist_ok=True)
subprocess.run([sys.executable, os.path.join(HERE, 'make_3d_page.py'), web, '../assets/model-viewer.min.js'], check=True)
subprocess.run([sys.executable, os.path.join(HERE, 'make_intro.py'), os.path.join(web, 'index.html'), '3d.html'], check=True)
LIC = 'https://github.com/anweat/idea-05b-smart-medicine-box/blob/main/LICENSE'


def banner(prefix, here_is_v3=False):
    lead = '当前为 v3（2026-10-26），已有新版 v5' if here_is_v3 else '新版 v5：无耗材主动防潮 · 软唇密封 + 磁吸日盖 · 错相联动全开'
    return ('<div id="v5-banner" style="background:#0F8A6E;color:#fff;text-align:center;font-size:14px;padding:9px 16px">'
            f'{lead} · <a href="{prefix}" style="color:#fff;font-weight:700">看介绍页</a> · '
            f'<a href="{prefix}3d.html" style="color:#fff;font-weight:700">3D 实时预览</a>'
            f' · <a href="{LIC}" style="color:#fff">CC BY-NC 4.0，商用请联系</a></div>')


for page, prefix, is_v3 in ((os.path.join(REPO, 'docs', 'index.html'), 'v5/', False),
                            (os.path.join(REPO, 'docs', 'v3', 'index.html'), '../v5/', True)):
    t = open(page, encoding='utf-8').read()
    if banner(prefix, is_v3) in t:                 # 入口条已是最新文案：不动（避免每次运行多出空行）
        continue
    t = re.sub(r'<div id="v5-banner".*?</div>\n?', '', t, flags=re.S)
    if not is_v3:
        t = re.sub(r'<div id="v3-banner".*?</div>\n?', '', t, flags=re.S)       # 旧的 v3 入口条由 v5 入口条取代
    t = re.sub(r'(<body[^>]*>)', lambda m: m.group(1) + '\n' + banner(prefix, is_v3) + '\n', t, count=1)
    open(page, 'w', encoding='utf-8').write(t)
txt = open(rd, encoding='utf-8').read()
if '介绍页**：https://anweat.github.io/idea-05b-smart-medicine-box/v5/' not in txt:
    txt = txt.replace('- 文件：[`v5/`](v5/)，说明见 [`v5/README.md`](v5/README.md)',
                      '- **介绍页**：https://anweat.github.io/idea-05b-smart-medicine-box/v5/　·　**3D 实时预览**：https://anweat.github.io/idea-05b-smart-medicine-box/v5/3d.html\n'
                      '- 文件：[`v5/`](v5/)，说明见 [`v5/README.md`](v5/README.md)', 1)
    open(rd, 'w', encoding='utf-8').write(txt)
print('DOCS', web)
