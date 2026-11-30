# -*- coding: utf-8 -*-
"""IDEA-05B v5 · 力学验证（集总模型，几何全部取自 params.py 与 model/v5/full_qa.json）
    python3 tools/v5/mech_v5.py
输出 model/v5/mech.json + design/39_力学曲线_v5.png

覆盖：
  1 单盖开合：软唇反力（沿唇环积分）+ 2 对磁铁（随间隙衰减）+ 自重 → 绕铰链力矩 → 前沿手指力；闭合吸合角
  2 联动全开：拨爪错相 vs 不错相，拨片手指力随转角
  3 温变压差：密封腔 ΔP → 日盖被顶开的临界温差；毛细呼吸管平衡时间与带入水汽
  4 称重：浮动质量 / 量程、各分流刚度、托盘底软唇对定位球预压的影响、开盖时读数跳变
  5 湿度：v5 材料下的进湿、格内平衡湿度、SPE 负荷
"""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))
# params.py 不依赖 bpy，可直接导入
import params as P
from PIL import Image, ImageDraw, ImageFont

qa = json.load(open(os.path.join(ROOT, 'model', 'v5', 'full_qa.json')))
VOL = {k: v['volume_mm3'] for k, v in qa['parts'].items()}
G = 9.81e-3                                   # N / g

# ------------------------------------------------------------------ 0 质量
RHO = dict(PP=0.90, PC=1.20, Al=2.70, FR4=1.85, TPE=0.90, NdFeB=7.5)
rib_v = (P.LID_CAV_W + 0.2) * (P.RIB_Y[1] - P.RIB_Y[0]) * (P.HINGE_Z + P.LID_H - P.LID_TOP_T - P.RIB_Z0)
knuckle_v = 2 * math.pi * P.KNUCKLE_R ** 2 * 4.2
m_lid = ((VOL['Lid_0'] + VOL['MagPost_0'] + rib_v + knuckle_v) * RHO['PC'] + VOL['LidLip_0'] * RHO['TPE']
         + (VOL['LidMag_0'] + math.pi * 1.5 ** 2 * 1.5) * RHO['NdFeB']) / 1000
mass = dict(tray=VOL['TrayV3'] * RHO['PP'] / 1000, cups=7 * VOL['CupV3_0'] * RHO['PP'] / 1000, lids=7 * m_lid,
            pan=VOL['Carrier'] * RHO['Al'] / 1000, sensor_plate=VOL['SensorPlate'] * RHO['FR4'] / 1000,
            spe_module=6.0, tray_magnets=14 * VOL['TrayMag_0_1'] * RHO['NdFeB'] / 1000,
            plenum_lip=VOL['PlenumLip'] * RHO['TPE'] / 1000, misc=3.0)
mass = {k: round(v, 1) for k, v in mass.items()}
m_float = sum(mass.values())
PILLS_MAX = 7 * 10 * 0.6                      # 每格 10 粒 × 0.6 g
LC_RANGE = 500.0

# ------------------------------------------------------------------ 1 单盖：软唇 + 磁铁 + 自重
C = P.CELL_SEAL
k_lip = C['E'] * C['t'] ** 3 / (4 * C['L'] ** 3)          # N / mm（单位唇长） / mm（挠度）
eps_lip = 1.5 * C['t'] * C['interf'] / C['L'] ** 2


def ring_path(hw, y0, y1, r, step=0.5):
    pts = []
    for (ax, ay, a0) in ((hw - r, y1 - r, 0), (-hw + r, y1 - r, 90), (-hw + r, y0 + r, 180), (hw - r, y0 + r, 270)):
        for k in range(10):
            t = math.radians(a0 + 90 * k / 9)
            pts.append((ax + r * math.cos(t), ay + r * math.sin(t)))
    out = []
    for j in range(len(pts)):
        (xa, ya), (xb, yb) = pts[j], pts[(j + 1) % len(pts)]
        n = max(1, int(math.hypot(xb - xa, yb - ya) / step))
        ds = math.hypot(xb - xa, yb - ya) / n
        out += [(xa + (xb - xa) * t / n, ya + (yb - ya) * t / n, ds) for t in range(n)]
    return out


RING = ring_path(C['hw'], *C['y'], C['r'])
LIP_LEN = sum(p[2] for p in RING)
R_MAG = [P.HINGE_Y - (P.POCKET_CY + P.MAG['dy']), P.HINGE_Y - (P.POCKET_CY - P.MAG['dy'])]
CG = (35.0 - P.HINGE_Y, 47.0 - P.HINGE_Z)                  # 日盖重心相对铰链（y, z）
R_TAB = P.HINGE_Y - 10.0                                   # 前沿提片（y≈10）到铰链


def lip(theta):
    """软唇反力（N）与对铰链的力矩（N·mm，开盖方向为正）。"""
    F = T = 0.0
    for x, y, ds in RING:
        r = P.HINGE_Y - y
        d = C['interf'] - r * math.sin(theta)
        if d > 0:
            f = k_lip * d * ds
            F += f; T += f * r
    return F, T


def mag(g):
    return P.MAG['F0'] / (1 + g / P.MAG['g0']) ** 2


def hold_torque(theta, dP=0.0):
    """把盖保持关闭的净力矩（N·mm）：磁铁 + 自重 − 软唇 − 腔内压差。>0 表示盖会被吸回 / 需要用力才能打开。"""
    Tm = sum(mag(r * math.sin(theta)) * r for r in R_MAG)
    dy = CG[0] * math.cos(theta) + CG[1] * math.sin(theta)
    Tw = m_lid * G * (-dy)
    _, Tl = lip(theta)
    A_in = 2 * C['hw'] * (C['y'][1] - C['y'][0]) - (4 - math.pi) * C['r'] ** 2
    Tp = dP * 1e-6 * A_in * (P.HINGE_Y - sum(C['y']) / 2) if theta < C['interf'] / (P.HINGE_Y - sum(C['y']) / 2) else 0.0
    return Tm + Tw - Tl - Tp


ths = [math.radians(a / 10) for a in range(0, 151)]          # 0–15°
curve1 = [(math.degrees(t), hold_torque(t), max(0.0, hold_torque(t)) / R_TAB) for t in ths]
peak_open = max(c[2] for c in curve1)
capture = next((c[0] for c in curve1 if c[1] < 0), None)     # 超过这个角度自重 + 磁铁拉不回来
F_lip0, T_lip0 = lip(0.0)
single = dict(lip_len_mm=round(LIP_LEN, 1), lip_k_N_per_mm2=round(k_lip, 4), lip_strain=round(eps_lip, 3),
              lip_force_closed_N=round(F_lip0, 2), magnets_closed_N=round(2 * P.MAG['F0'], 2),
              lid_mass_g=round(m_lid, 2), hold_torque_closed_Nmm=round(hold_torque(0), 1),
              finger_force_at_front_tab_peak_N=round(peak_open, 2),
              lip_centroid_vs_magnet_mean_y=[round(sum(C['y']) / 2, 2), P.POCKET_CY],
              lip_engaged_below_deg=round(math.degrees(C['interf'] / (P.HINGE_Y - C['y'][1] + 0.0 + 1e-9) * 0 + C['interf'] / 4.0), 2),
              hold_torque_min_0to15deg_Nmm=round(min(c[1] for c in curve1), 1),
              gravity_keeps_open_above_deg=round(math.degrees(math.atan2(-CG[0], CG[1])), 1),
              hold_margin_vs_lip=round((2 * P.MAG['F0'] * sum(R_MAG) / 2) / T_lip0, 2))

# ------------------------------------------------------------------ 2 联动全开：拨片力
ARM = P.PADDLE['arm']


def gang_torque(phi_deg, stagger):
    T = 0.0
    for i in range(P.CELL_N):
        th = phi_deg - P.DOG_IDLE - stagger * i
        if th < 0:
            continue
        T += max(0.0, hold_torque(math.radians(th)))
        # 过了 90° 后自重反向，盖自己倒向全开，不再需要拨爪
    return T


phis = [p / 10 for p in range(0, int(P.PADDLE['open_deg'] * 10) + 1, 2)]
g_st = [(p, gang_torque(p, P.DOG_STAGGER) / ARM) for p in phis]
g_no = [(p, gang_torque(p, 0.0) / ARM) for p in phis]
# 过 90° 时自重（中段）也要拨爪托：自重力矩
w_mid = m_lid * G * abs(CG[0]) * 7 / ARM
gang = dict(paddle_arm_mm=ARM, idle_deg=P.DOG_IDLE, stagger_deg=P.DOG_STAGGER,
            peak_staggered_N=round(max(v for _, v in g_st), 2), peak_simultaneous_N=round(max(v for _, v in g_no), 2),
            lift_7_lids_weight_N=round(w_mid, 2),
            final_lid_angles_deg=[round(P.PADDLE['open_deg'] - P.DOG_IDLE - P.DOG_STAGGER * i, 1) for i in range(7)])

# ------------------------------------------------------------------ 3 温变压差 + 毛细呼吸管
P0, T0 = 101325.0, 298.15
A_in = 2 * C['hw'] * (C['y'][1] - C['y'][0]) - (4 - math.pi) * C['r'] ** 2
r_c = P.HINGE_Y - sum(C['y']) / 2
dP_crit = hold_torque(0) / (A_in * 1e-6 * r_c) * 1e6 / 1e6     # Pa（hold_torque 里压差项单位 Pa·mm²·mm → N·mm）
dP_crit = hold_torque(0) / (A_in * r_c) * 1e6
dT_crit = dP_crit / P0 * T0
V_plenum = 7 * 38.0 + (P.PLENUM_LIP['x'][1] - P.PLENUM_LIP['x'][0]) * (P.PLENUM_LIP['y'][1] - P.PLENUM_LIP['y'][0]) * 3.5 / 1000   # mL
B = P.BREATHER
Lb = (B['x'][1] - B['x'][0]) * 1e-3
rb = B['r_in'] * 1e-3
C_visc = math.pi * rb ** 4 / (8 * 1.81e-5 * Lb)               # m³/(s·Pa)
tau_eq = V_plenum * 1e-6 / (P0 * C_visc)
breath_ml_5C = V_plenum * 5 / T0
G_br_diff = 2.5e-5 * math.pi * rb ** 2 / Lb * 23.05 * 1000 * 86400   # mg/天/单位RH
pressure = dict(lid_area_in_seal_mm2=round(A_in, 0), dP_to_pop_lid_Pa=round(dP_crit, 0), dT_to_pop_lid_C=round(dT_crit, 2),
                plenum_volume_mL=round(V_plenum, 0), breather=dict(bore_mm=2 * B['r_in'], len_mm=Lb * 1000,
                equalize_tau_s=round(tau_eq, 2), air_in_per_5C_drop_mL=round(breath_ml_5C, 1),
                vapor_in_per_5C_drop_mg=round(breath_ml_5C * 1e-6 * 18.4 * 1000, 3),
                diffusion_mg_day_per_RH=round(G_br_diff, 3)),
                note='腔的全部边界（日盖、托盘、软唇、干燥盆）都在秤上，压差只是内力，不影响读数；但会顶开日盖 → 需要呼吸管')

# ------------------------------------------------------------------ 4 称重
Q = P.PLENUM_LIP
k_plip = Q['E'] * Q['t'] ** 3 / (4 * Q['L'] ** 3)
plip_len = 2 * ((Q['x'][1] - Q['x'][0]) + (Q['y'][1] - Q['y'][0])) - (8 - 2 * math.pi) * Q['r']
F_plip = k_plip * Q['comp'] * plip_len
W_on_balls = (mass['tray'] + mass['cups'] + mass['lids'] + mass['tray_magnets']) * G
k_lc = 4.9 / 0.2                                              # 500 g 平行梁满量程挠度约 0.2 mm（典型值）
E_fpc, t_fpc, w_fpc, L_fpc = 4000.0, P.FPC['t'], P.FPC['x'][1] - P.FPC['x'][0], P.FPC['x'][1] - P.FPC['x'][0]
k_fpc = 3 * E_fpc * (w_fpc * t_fpc ** 3 / 12) / L_fpc ** 3
weigh = dict(mass_g=mass, floating_total_g=round(m_float, 1), with_max_pills_g=round(m_float + PILLS_MAX, 1),
             load_cell_range_g=LC_RANGE, range_used=round((m_float + PILLS_MAX) / LC_RANGE, 2),
             plenum_lip=dict(len_mm=round(plip_len, 0), force_N=round(F_plip, 3), tray_weight_on_balls_N=round(W_on_balls, 2),
                             fraction_of_ball_preload=round(F_plip / W_on_balls, 3)),
             shunts=dict(fpc_k_N_per_mm=round(k_fpc, 4), load_cell_k_N_per_mm=k_lc, fpc_share=round(k_fpc / (k_fpc + k_lc), 5)),
             min_float_fixed_gap_mm=round(min(r[2] for r in qa['weigh_isolation_lt0.3'] if r[0] != 'LC_Spacer'), 3),
             lid_open_reading_step_g=round(m_lid, 2),
             note='闭盖时日盖经软唇 + 磁铁挂在托盘上（在秤上）；开某一格时该盖重量转给铰链，读数少 %.1f g，按霍尔状态补偿' % m_lid)

# ------------------------------------------------------------------ 5 湿度（v5 材料）
BARRER = 3.348e-16


def perm(b, A, t):
    return b * BARRER * A * 3169 / t * 18 * 1000 * 86400


def diff(A, L):
    return 2.5e-5 * A / L * 23.05 * 1000 * 86400


K_cell = dict(lid_PC=perm(1400, 4.3e-3, 1.5e-3), lip_TPE=perm(1000, LIP_LEN * 1e-3 * C['L'] * 1e-3, C['t'] * 1e-3),
              tray_PP=perm(65, 3.2e-3, 2e-3), opening=38e-6 * 23.05 * 1000 * 2 / 7)
K_plen = dict(tray_bottom_PP=perm(65, (Q['x'][1] - Q['x'][0]) * (Q['y'][1] - Q['y'][0]) * 1e-6, 2e-3),
              plenum_lip_butyl=perm(150, plip_len * 1e-3 * Q['L'] * 1e-3, Q['t'] * 1e-3), breather=G_br_diff)
G_cell = 1 / (1 / diff(2 * (P.CUP_W + P.CUP_D) * 1e-3 * 0.15e-3, 15e-3) + 1 / diff(10e-3 * 24e-3, 2e-3) + 1 / diff(30e-3 * 20e-3, 30e-3))
Kc, Kp = sum(K_cell.values()), sum(K_plen.values())
RH_SET = 0.45
hum = dict(K_cell=round(Kc, 2), K_cell_breakdown={k: round(v, 3) for k, v in K_cell.items()},
           K_plenum=round(Kp, 2), K_plenum_breakdown={k: round(v, 3) for k, v in K_plen.items()}, G_cell=round(G_cell, 1))
for amb in (0.80, 0.70, 0.60):
    mg = (7 * Kc + Kp) * (amb - RH_SET)
    mA = mg * 1e-3 / 18 * 2 * 96485 / 86400 * 1000
    hum['amb%d' % int(amb * 100)] = dict(cell_RH=round((Kc * amb + G_cell * RH_SET) / (Kc + G_cell) * 100, 1),
                                         spe_mg_day=round(mg, 1), mA_ideal=round(mA, 2), mW_3V_eff50=round(mA * 6, 1),
                                         Wh_day=round(mA * 6 * 24 / 1000, 3))

out = dict(single_lid=single, gang_open=gang, pressure=pressure, weighing=weigh, humidity=hum)
json.dump(out, open(os.path.join(ROOT, 'model', 'v5', 'mech.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))

# ------------------------------------------------------------------ 图：3 栏
F = '/System/Library/Fonts/Hiragino Sans GB.ttc'
f1, f2, f3 = ImageFont.truetype(F, 32), ImageFont.truetype(F, 22), ImageFont.truetype(F, 18)
W, H = 2400, 900
im = Image.new('RGB', (W, H), (248, 248, 246)); d = ImageDraw.Draw(im)
d.text((60, 30), 'v5 力学验证曲线（集总模型 · 参数取自 params.py）', font=f1, fill=(30, 30, 30))
INK, MUTE, A1, A2, A3 = (40, 40, 40), (120, 120, 120), (20, 120, 90), (200, 90, 30), (90, 110, 200)


def panel(x0, title, xlab, ylab, xr, yr, series, hlines=()):
    y0, w, h = 150, 660, 560
    d.text((x0, 100), title, font=f2, fill=INK)
    X = lambda v: x0 + 60 + (w - 60) * (v - xr[0]) / (xr[1] - xr[0])
    Y = lambda v: y0 + h - h * (v - yr[0]) / (yr[1] - yr[0])
    for k in range(6):
        v = yr[0] + (yr[1] - yr[0]) * k / 5
        d.line([(X(xr[0]), Y(v)), (X(xr[1]), Y(v))], fill=(225, 225, 222))
        d.text((x0, Y(v) - 10), ('%.0f' if yr[1] - yr[0] > 10 else '%.1f') % v, font=f3, fill=MUTE)
    for k in range(6):
        v = xr[0] + (xr[1] - xr[0]) * k / 5
        d.text((X(v) - 10, y0 + h + 8), ('%.0f' if xr[1] - xr[0] > 10 else '%.1f') % v, font=f3, fill=MUTE)
    d.text((x0 + 60 + (w - 60) / 2 - 40, y0 + h + 36), xlab, font=f3, fill=MUTE)
    d.text((x0, y0 - 30), ylab, font=f3, fill=MUTE)
    for v, lab, col in hlines:
        d.line([(X(xr[0]), Y(v)), (X(xr[1]), Y(v))], fill=col, width=2)
        d.text((X(xr[1]) - 260, Y(v) - 26), lab, font=f3, fill=col)
    ly = y0 + 10
    for pts, lab, col in series:
        pts = [(X(a), Y(min(max(b, yr[0]), yr[1]))) for a, b in pts]
        d.line(pts, fill=col, width=4)
        d.line([(X(xr[0]) + 20, ly + 10), (X(xr[0]) + 60, ly + 10)], fill=col, width=4)
        d.text((X(xr[0]) + 70, ly), lab, font=f3, fill=INK)
        ly += 30


panel(60, '① 单盖：开盖所需前沿手指力', '开盖角度（°）', 'N', (0, 6), (0, 1.5),
      [([(a, f) for a, _, f in curve1 if a <= 6], '前沿提片手指力（磁铁 - 软唇 + 自重）', A1)])
panel(860, '② 联动全开：拨片手指力', '拨片转角（°）', 'N', (0, 40), (0, 40),
      [([(a, f) for a, f in g_no if a <= 40], '7 只拨爪同相', A2), ([(a, f) for a, f in g_st if a <= 40], '错相 1.5°/格（v5）', A1)],
      [(20.0, '老人拇指舒适上限 ~20 N（参考）', MUTE)])
dTs = [t / 10 for t in range(0, 61)]
panel(1660, '③ 温升 → 腔内压差把日盖顶开', '温升 ΔT（°C）', 'N·mm', (0, 6), (-150, 150),
      [([(t, hold_torque(0, P0 * t / T0)) for t in dTs], '无呼吸管：净保持力矩', A2),
       ([(t, hold_torque(0, 0.0)) for t in dTs], '有呼吸管（τ≈%.0f s）' % tau_eq, A1)],
      [(0.0, '< 0 = 日盖被顶开', (180, 60, 60))])
im.save(os.path.join(ROOT, 'design', '39_力学曲线_v5.png'))
print('saved')
