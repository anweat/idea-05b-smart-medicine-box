# -*- coding: utf-8 -*-
"""IDEA-05B v4 · 单格湿度预算（一阶集总模型，25 °C）
    python3 tools/v4/moisture_budget.py
输出 model/v4/moisture_budget.json + design/36_湿度预算_v4.png

模型：B · dRH/dt = K_in · (RH_amb − RH) − G_A · RH
  B    格内吸湿缓冲（mg / 单位RH）= 空气 + 药片吸附
  K_in 进湿导率（mg/天/单位RH）= Σ 材料渗透 + 开盖换气（均摊）+ 缝隙扩散
  G_A  A 方案除湿导率：格 → 导气孔 → 脊内风道 → SPE 模块（模块侧视为 RH≈0，即最好情况）
渗透系数取文献典型值（Barrer，量级 ±2×），几何取自 v4 模型参数。结论只用于方案间比较。
"""
import json, math, os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PSAT = 3169.0                  # Pa, 25 °C
CSAT = 23.05                   # g/m³, 25 °C 饱和水汽密度
D_AIR = 2.5e-5                 # m²/s, 水汽在空气中的扩散系数
BARRER = 3.348e-16             # mol·m/(m²·s·Pa)
DAY = 86400.0


def perm(barrer, area_m2, thick_m):
    """材料渗透 → mg/天/单位RH"""
    mol_s = barrer * BARRER * area_m2 * PSAT / thick_m
    return mol_s * 18.0 * 1000 * DAY


def diff(area_m2, len_m):
    """静止空气扩散通道 → mg/天/单位RH"""
    return D_AIR * area_m2 / len_m * CSAT * 1000 * DAY


# ---------------- 几何（v4 参数）
V_AIR = 38e-6                                   # 格内空气 ≈ 杯位 + 日盖腔（密封唇内）− 药杯实体
LID_A, LID_T = 4.3e-3, 1.5e-3                   # 日盖顶 + 四壁
WIN_A, WIN_T = 10e-3 * 24e-3, 2.0e-3            # 通光窗
TRAY_A, TRAY_T = 3.2e-3, 2.0e-3                 # 托盘杯位朝外（底 + 前后壁）
SEAL_L = 2 * (39.9 + 56.4) * 1e-3               # 密封唇周长 m
SEAL_H, SEAL_W = 0.55e-3, 0.8e-3                # 压缩后垫厚 / 唇宽（渗透路径）
OPEN_PER_DAY = 2 / 7                            # 每格每周开 2 次（当天取药 + 周装药），每次整腔换气

P = dict(PC=1400, COC=10, PP=65, silicone=40000, bromobutyl=150)

B_AIR = V_AIR * CSAT * 1000                     # mg/单位RH
B_PILL = 50.0                                   # 一格药片的吸附缓冲（中等，量级估计）
K_OPEN = B_AIR * OPEN_PER_DAY


def k_in(lid, gasket):
    parts = dict(lid=perm(P[lid], LID_A, LID_T), window=perm(P[lid], WIN_A, WIN_T),
                 tray=perm(P['PP'], TRAY_A, TRAY_T), gasket=perm(P[gasket], SEAL_L * SEAL_H, SEAL_W), opening=K_OPEN)
    return sum(parts.values()), {k: round(v, 3) for k, v in parts.items()}


# v3 实际：通光孔是通孔 + 日盖不压密封垫（下沿离垫 0.1、两侧压在杯位空隙上）→ 两条空气通道
K_V3 = diff(10e-3 * 24e-3, 30e-3) + diff(0.19 * 0.1e-3, 2.0e-3)

# ---------------- A：导气孔 Ø0.8 × 13 mm（凸台横孔 + 竖孔 + 密封圈 + 脊内竖孔），风道 Ø2，SPE 在 x=160
R_PORT = 13e-3 / (D_AIR * math.pi * 0.4e-3 ** 2)
R_SEG = 44.43e-3 / (D_AIR * math.pi * 1.0e-3 ** 2)
to_k = lambda R: CSAT * 1000 * DAY / R
G_NEAR = to_k(R_PORT)                            # 中间格（正对模块）
G_FAR = to_k(R_PORT + 6 * R_SEG)                 # 最远格：前 3 段风道分别承担 3/2/1 格的流量
# 首版 A（未修正）：导气孔 Ø0.6，风道 Ø1.6，模块在 x=53
G_V0_FAR = to_k(13e-3 / (D_AIR * math.pi * 0.3e-3 ** 2) + 21 * 44.43e-3 / (D_AIR * math.pi * 0.8e-3 ** 2))

# A 简化版（共享干燥腔）：格 → 杯四周 0.15 缝（深 15）→ 通光孔 10×24（长 2）→ 托盘底下到腔内（约 30×20 截面、30 长）
G_PLENUM = 1 / (1 / diff(2 * (38 + 54) * 1e-3 * 0.15e-3, 15e-3) + 1 / diff(10e-3 * 24e-3, 2e-3) + 1 / diff(30e-3 * 20e-3, 30e-3))
K_BASE = perm(500, 0.06, 2.5e-3)                # ABS 底座外壳透湿（腔的进湿，0.06 m²，壁厚 2.5）
PLENUM_RH = 0.45                                # SPE 由腔内湿度传感器控制在 45%

# 电解功耗：H2O → ½O2 + 2H⁺ + 2e⁻，1 mg/天 = 0.124 mA（法拉第效率 100%）
MA_PER_MGDAY = 1e-3 / 18 * 2 * 96485 / DAY * 1000

scen = []
for name, lid, gas, mode in [('v3 现状（未密封）', None, None, None),
                             ('C1 PC 盖 + 硅胶垫', 'PC', 'silicone', None),
                             ('C2 PC 盖 + 溴化丁基垫（只密封）', 'PC', 'bromobutyl', None),
                             ('C2 + A 每格导气口（上一版）', 'PC', 'bromobutyl', 'port'),
                             ('C2 + A 共享干燥腔（本版）', 'PC', 'bromobutyl', 'plenum')]:
    if lid is None:
        K, br = K_V3, dict(air_paths=round(K_V3, 1))
    else:
        K, br = k_in(lid, gas)
    G = {'port': G_FAR, 'plenum': G_PLENUM}.get(mode, 0.0)
    sink = PLENUM_RH if mode == 'plenum' else 0.0
    eq = (K * 0.75 + G * sink) / (K + G)
    scen.append(dict(name=name, mode=mode, K_in=round(K, 3), G_A=round(G, 3), sink_RH=sink, breakdown=br,
                     RH_eq_at_amb75=round(eq * 100, 1), tau_hours_with_pills=round((B_AIR + B_PILL) / (K + G) * 24, 1)))


# ---------------- 14 天时程：梅雨季环境 RH = 80% ± 10%（日周期），装药时药片与环境平衡（RH0 = 80%）
def run(K, G, sink, days=14, dt=1 / 288):
    rh, t, out = 0.80, 0.0, []
    while t <= days + 1e-9:
        amb = 0.80 + 0.10 * math.sin(2 * math.pi * t)
        if sink == 0.0 and G:                      # 导气口版：风道侧按 0，格内低于 40% 停
            g, sk = (G if rh > 0.40 else 0.0), 0.0
        else:
            g, sk = G, sink
        rh += dt * (K * (amb - rh) - g * (rh - sk)) / (B_AIR + B_PILL)
        out.append((t, amb, rh))
        t += dt
    return out


curves = {s['name']: run(s['K_in'], s['G_A'], s['sink_RH']) for s in scen}

res = dict(assumptions=dict(T_C=25, V_air_mL=V_AIR * 1e6, B_air_mg_per_RH=round(B_AIR, 3), B_pill_mg_per_RH=B_PILL,
                            permeability_barrer=P, opening_per_day=round(OPEN_PER_DAY, 3),
                            port=dict(bore_mm=0.8, len_mm=13), manifold=dict(d_mm=2.0, spe_x=160)),
           G_A=dict(near=round(G_NEAR, 3), far=round(G_FAR, 3), first_draft_far=round(G_V0_FAR, 3)),
           scenarios=scen,
           day7_far=[dict(name=k, rh=round(v[int(7 * 288)][2] * 100, 1)) for k, v in curves.items()],
           day14_far=[dict(name=k, rh=round(v[-1][2] * 100, 1)) for k, v in curves.items()],
           spe_current=dict(mA_per_mg_day=round(MA_PER_MGDAY, 4)))
# 共享干燥腔的 SPE 负荷：7 格 + 底座外壳，腔内维持 45%
k2 = next(s for s in scen if s['mode'] == 'plenum')['K_in']
for amb in (0.80, 0.70, 0.60):
    mg = (7 * k2 + K_BASE) * (amb - PLENUM_RH)
    res['spe_current']['amb%d' % int(amb * 100)] = dict(mg_day=round(mg, 1), mA_ideal=round(mg * MA_PER_MGDAY, 2),
                                                      mW_at_3V_eff50=round(mg * MA_PER_MGDAY * 2 * 3, 1),
                                                      Wh_day=round(mg * MA_PER_MGDAY * 2 * 3 * 24 / 1000, 2))
res['G_A']['plenum'] = round(G_PLENUM, 1)
res['K_base'] = round(K_BASE, 1)
json.dump(res, open(os.path.join(ROOT, 'model', 'v4', 'moisture_budget.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))

# ---------------- 图
F = '/System/Library/Fonts/Hiragino Sans GB.ttc'
f1, f2, f3 = ImageFont.truetype(F, 34), ImageFont.truetype(F, 22), ImageFont.truetype(F, 20)
W, H = 1900, 1000
im = Image.new('RGB', (W, H), (248, 248, 246)); d = ImageDraw.Draw(im)
d.text((70, 36), '单格湿度时程（最远格 · 梅雨季环境 80%±10% · 25 °C）', font=f1, fill=(30, 30, 30))
d.text((70, 88), '一阶集总模型；渗透系数取文献量级；共享干燥腔由腔内湿度传感器控制在 45%。药片缓冲 50 mg/单位RH。仅作方案比较。',
       font=f3, fill=(110, 110, 110))
x0, y0, x1, y1 = 140, 150, 1340, 880
X = lambda t: x0 + (x1 - x0) * t / 14
Y = lambda rh: y1 - (y1 - y0) * (rh - 0.2) / 0.8
for r in range(2, 11):
    yy = Y(r / 10); d.line([(x0, yy), (x1, yy)], fill=(225, 225, 222))
    d.text((x0 - 70, yy - 12), '%d%%' % (r * 10), font=f3, fill=(120, 120, 120))
for t in range(0, 15, 2):
    d.text((X(t) - 10, y1 + 12), str(t), font=f3, fill=(120, 120, 120))
d.text(((x0 + x1) / 2 - 20, y1 + 44), '天', font=f2, fill=(90, 90, 90))
d.rectangle([x0, Y(0.65), x1, Y(0.35)], outline=None, fill=(232, 243, 236))
d.text((x0 + 10, Y(0.65) + 6), '药品存放推荐区间 35–65%RH（片剂防潮 / 胶囊不脆）', font=f3, fill=(70, 130, 90))
amb = curves['v3 现状（未密封）']
d.line([(X(t), Y(a)) for t, a, _ in amb[::3]], fill=(215, 215, 215), width=2)
cols = {'v3 现状（未密封）': (110, 110, 110), 'C1 PC 盖 + 硅胶垫': (214, 120, 60), 'C2 PC 盖 + 溴化丁基垫（只密封）': (200, 160, 40),
        'C2 + A 每格导气口（上一版）': (170, 90, 170), 'C2 + A 共享干燥腔（本版）': (20, 120, 90)}
ly = 170
for name, c in cols.items():
    pts = [(X(t), Y(r)) for t, _, r in curves[name][::3]]
    d.line(pts, fill=c, width=5 if '本版' in name else 3)
    d.line([(1380, ly + 12), (1430, ly + 12)], fill=c, width=5)
    d.text((1442, ly), name, font=f3, fill=(40, 40, 40))
    d.text((1442, ly + 30), '第 7 天 %.0f%% · 第 14 天 %.0f%%' % (curves[name][int(7 * 288)][2] * 100, curves[name][-1][2] * 100),
           font=f3, fill=(110, 110, 110))
    ly += 80
d.text((1380, ly + 10), '灰细线 = 环境湿度', font=f3, fill=(140, 140, 140))
im.save(os.path.join(ROOT, 'design', '36_湿度预算_v4.png'))
print('saved')
