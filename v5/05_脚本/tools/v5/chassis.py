# -*- coding: utf-8 -*-
"""IDEA-05B · 整机 v3 的底座内部件（mm 场景建模，坐标同 params.py）

称重链：托盘 3 个半球脚 → 浮动架（锥窝 / V 槽 / 平面 = Maxwell 三点运动学定位）
        → 后中 1 只单点平行梁称重传感器（厨房秤架构）→ 底座固定座。
托盘、浮动架与底座之间全部留缝；4 个过载限位只在超载时才碰。
"""
import math
import bmesh
import params as P
import parts
import lib as L


def carrier(m):
    """称重浮动架：前梁（平面支承）+ 后梁（锥窝 + V 槽）+ 两端横梁，一体。"""
    x0, x1 = P.RAIL_X
    fz0, fz1 = P.RAIL_F['z']
    rz0, rz1 = P.RAIL_R['z']
    fr = L.add_box('Carrier', x1 - x0, P.RAIL_F['y'][1] - P.RAIL_F['y'][0], fz1 - fz0,
                   ((x0 + x1) / 2, sum(P.RAIL_F['y']) / 2, (fz0 + fz1) / 2), m)
    parts_ = [L.add_box('rr', x1 - x0, P.RAIL_R['y'][1] - P.RAIL_R['y'][0], rz1 - rz0,
                        ((x0 + x1) / 2, sum(P.RAIL_R['y']) / 2, (rz0 + rz1) / 2))]
    bw = P.END_BEAM_W
    for xe in (x0 + bw / 2, x1 - bw / 2):
        parts_.append(L.add_box('end', bw, P.RAIL_R['y'][1] - P.RAIL_F['y'][0], fz1 - rz0,
                                (xe, (P.RAIL_F['y'][0] + P.RAIL_R['y'][1]) / 2, (rz0 + fz1) / 2)))
    # v5：底板 → 浮动架变成封闭"干燥盆"，传感板 / SPE / 腔内湿度都装在盆上
    f0, f1 = P.PAN['floor_z']
    parts_.append(L.add_box('floor', x1 - x0, P.PAN['y'][1] - P.PAN['y'][0], f1 - f0,
                            ((x0 + x1) / 2, sum(P.PAN['y']) / 2, (f0 + f1) / 2)))
    L.union_into(fr, parts_)
    S = P.SPE                                 # SPE 干侧窗口
    L.boolean(fr, L.add_box('spewin', S['win'][0], S['win'][1], 3.0, (sum(S['x']) / 2, sum(S['y']) / 2, (f0 + f1) / 2)))
    # 锥窝 / V 槽：90° 夹角，球心落在 TRAY_Z0 时与两斜面相切
    apex = P.TRAY_Z0 - P.BALL_R / math.sin(math.radians(45))
    top = rz1 + 1.0
    r_top = top - apex
    cx, cy = P.KIN['cone']
    L.boolean(fr, L.add_cyl('cone', 0.001, r_top, (cx, cy, (apex + top) / 2), seg=48, r2=r_top))
    vx, vy = P.KIN['vee']
    L.boolean(fr, L.add_prism_x('vee', [(vy - r_top, top), (vy + r_top, top), (vy, apex)], vx - 7, vx + 7))
    L.bevel(fr, 0.4, 2, 32)
    L.assign(fr, m)
    return fr


def load_cell(m_al, m_dark, m_base):
    """500 g 微型平行梁（双孔应变区），固定端坐在底座凸台，自由端经垫块托住后梁。"""
    Lc, S, x0, y, z0 = P.LC['L'], P.LC['S'], P.LC['x0'], P.LC['y'], P.LC['z0']
    beam = L.add_box('LoadCell', Lc, S, S, (x0 + Lc / 2, y, z0 + S / 2), m_al)
    zc = z0 + S / 2
    for dx in (-5.0, 5.0):
        L.boolean(beam, L.add_cyl('h', 2.0, S + 2, (x0 + Lc / 2 + dx, y, zc), axis='Y', seg=32))
    L.boolean(beam, L.add_box('slot', 10.0, S + 2, 0.9, (x0 + Lc / 2, y, zc)))
    L.assign(beam, m_al)
    gauge = L.add_box('StrainGauge', 9.0, 3.0, 0.15, (x0 + Lc / 2, y, z0 + S + 0.07), m_dark)
    boss = L.add_box('LC_Boss', 10.0, 6.0, z0 - 2.0, (x0 + 5.0, y, (2.0 + z0) / 2), m_base)
    spacer = L.add_box('LC_Spacer', 10.0, 6.0, P.RAIL_R['z'][0] - (z0 + S),
                       (x0 + Lc - 5.0, y, (z0 + S + P.RAIL_R['z'][0]) / 2), m_dark)
    return [beam, gauge, boss, spacer]


def stops(m):
    """4 个过载限位柱（TPE 头），与浮动架底面留 STOP_GAP。"""
    out = []
    for (x, y, rail) in ((22.0, 11.0, P.RAIL_F), (298.0, 11.0, P.RAIL_F),
                         (32.0, 59.0, P.RAIL_R), (288.0, 59.0, P.RAIL_R)):
        top = rail['z'][0] - P.STOP_GAP
        out.append(L.add_cyl('Stop', 2.5, top - 2.0, (x, y, (top + 2.0) / 2), seg=32, m=m))
    return out


def spine(m):
    """底座铰链脊：日盖铰链挂在底座上（不在托盘上），托盘才能整盘取出；顶面让开驱动轴，内藏霍尔。"""
    (x0, x1), (y0, y1), (z0, z1) = P.SPINE['x'], P.SPINE['y'], P.SPINE['z']
    sp = parts.prism_z('HingeSpine', parts.rr(x1 - x0, y1 - y0, 2.0, (x0 + x1) / 2, (y0 + y1) / 2), z0 - 0.5,
                       P.SPINE_STRIP_TOP, m)
    L.bevel(sp, 0.8, 2, 32)
    for cx in P.CELL_CX:                     # 日盖铰链节让位
        for dx in (-16, 16):
            L.boolean(sp, L.add_cyl('kn', 2.6, 5.0, (cx + dx, P.HINGE_Y, P.HINGE_Z), axis='X', seg=32))
    R = P.RH_SENSOR                          # v4：环境湿度传感器通气孔（腔外）
    L.boolean(sp, L.add_cyl('vent', R['vent_r'], 3.0, (R['x'], R['y'], P.SPINE_STRIP_TOP), seg=24))
    L.assign(sp, m)
    return sp


def hall_and_magnets(m_chip, m_mag):
    """每格 1 颗霍尔（藏在铰链脊里）+ 日盖后壁 1 颗 Ø3×1.5 磁铁（随盖转）。"""
    halls, mags = [], []
    for i, cx in enumerate(P.CELL_CX):
        halls.append(L.add_box('Hall_%d' % i, 3.0, 1.4, 1.0, (cx, 65.2, P.SPINE_STRIP_TOP - 0.9), m_chip))
        mags.append(L.add_cyl('Magnet_%d' % i, 1.5, 1.5, (cx, 65.0, P.HALL_MAG_Z), axis='Y', seg=24, m=m_mag))
    return halls, mags


def ir_parts(m_led, m_ir, m_on, today=2):
    """传感板上每格：1 颗导光 LED + 1 对红外对管，正对托盘通光孔，两侧是托盘隔光墙。"""
    out = []
    for i, cx in enumerate(P.CELL_CX):
        out.append(L.add_box('LED_%d' % i, 3.0, 3.0, 0.8, (cx, P.POCKET_CY, 22.2), m_on if i == today else m_led))
        for dy in (-7.0, 7.0):
            out.append(L.add_box('IR_%d' % i, 2.4, 2.0, 1.0, (cx, P.POCKET_CY + dy, 22.3), m_ir))
    return out


def seal_parts(m_rib, m_lip):
    """v5：日盖 TPE 软唇（二次注塑，建模为已压下状态）+ PC 后筋（日盖局部坐标）。"""
    C = P.CELL_SEAL
    ribs, lips = [], []
    W, D = 2 * C['hw'], C['y'][1] - C['y'][0]
    yc = sum(C['y']) / 2 - P.HINGE_Y
    z0, z1 = C['z'][0] - P.HINGE_Z, C['z'][1] - P.HINGE_Z
    w = C['w_model']
    for i in range(P.CELL_N):
        h = P.LID_H - P.LID_TOP_T + 0.05
        zb = P.RIB_Z0 - P.HINGE_Z
        y0, y1 = P.RIB_Y
        ribs.append(L.add_box('LidRib_%d' % i, P.LID_CAV_W + 0.2, y1 - y0, h - zb, (0, (y0 + y1) / 2 - P.HINGE_Y, zb + (h - zb) / 2), m_rib))
        lip = parts.prism_z('LidLip_%d' % i, parts.rr(W + w, D + w, C['r'] + w / 2, 0, yc, seg=10), z0, z1, m_lip)
        L.boolean(lip, parts.prism_z('li', parts.rr(W - w, D - w, C['r'] - w / 2, 0, yc, seg=10), z0 - 1, z1 + 1))
        L.assign(lip, m_lip)
        lips.append(lip)
    return ribs, lips


def mag_posts(m_post, m_mag):
    """日盖两侧磁铁柱（日盖局部坐标）：柱底嵌 1 块磁铁，柱底面 = 贴合面 z_contact。"""
    Q = P.MAG
    posts, mags = [], []
    for i in range(P.CELL_N):
        ps, ms = [], []
        for s_ in (1, -1):
            y = P.POCKET_CY + s_ * Q['dy'] - P.HINGE_Y
            x0, x1 = Q['post_x']
            zc = Q['z_contact'] - P.HINGE_Z
            ps.append(L.add_box('post', x1 - x0, Q['post_len'], 1.3 - zc, (s_ * (x0 + x1) / 2, y, (zc + 1.3) / 2)))
            mx, my, mz = Q['mag']
            ms.append(L.add_box('m', mx, my, mz, (s_ * (x0 + x1) / 2, y, zc + mz / 2)))
        L.union_into(ps[0], ps[1:]); ps[0].name = 'MagPost_%d' % i; L.assign(ps[0], m_post)
        L.union_into(ms[0], ms[1:]); ms[0].name = 'LidMag_%d' % i; L.assign(ms[0], m_mag)
        posts.append(ps[0]); mags.append(ms[0])
    return posts, mags


def mag_slots():
    """托盘格板磁铁槽（世界坐标，布尔刀具）+ 槽底磁铁（返回实体）。"""
    Q = P.MAG
    cuts, mags = [], []
    for i, cx in enumerate(P.CELL_CX):
        for s_ in (1, -1):
            y = P.POCKET_CY + s_ * Q['dy']
            a0, a1 = Q['slot_x']
            zb = Q['z_contact'] - Q['mag'][2]
            cuts.append(L.add_box('slot', a1 - a0, Q['slot_len'], P.TRAY_Z1 - zb + 1.0,
                                  (cx + s_ * (a0 + a1) / 2, y, (zb + P.TRAY_Z1 + 1.0) / 2)))
            mx, my, mz = Q['mag']
            mags.append(L.add_box('TrayMag_%d_%d' % (i, s_ > 0), mx, my, mz,
                                  (cx + s_ * sum(Q['post_x']) / 2, y, zb + mz / 2)))
    return cuts, mags


def plenum_lip(m):
    """托盘底 ↔ 浮动架的一圈软唇（世界坐标）：底在浮动架里，顶比托盘底高 comp（压缩量）。"""
    Q = P.PLENUM_LIP
    (x0, x1), (y0, y1), w, r = Q['x'], Q['y'], Q['w'], Q['r']
    cx, cy, W, D = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    lip = parts.prism_z('PlenumLip', parts.rr(W + w, D + w, r + w / 2, cx, cy, seg=8), 21.0, P.TRAY_Z0 + Q['comp'], m)
    L.boolean(lip, parts.prism_z('li', parts.rr(W - w, D - w, r - w / 2, cx, cy, seg=8), 20.0, 26.0))
    L.assign(lip, m)
    return lip


def membrane(m, inner, outer):
    """浮动架 ↔ 底座的松弛阻隔膜：平环（内沿粘浮动架侧面、外沿粘底座内壁）+ 中间一圈下垂折环。
    inner/outer = (x0, x1, y0, y1)。"""
    Q = P.MEMBRANE
    z, t, fd = Q['z'], Q['t'], Q['fold']
    rect = lambda b, k, r=1.0: parts.rr(b[1] - b[0] + 2 * k, b[3] - b[2] + 2 * k, r, (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, seg=8)
    mem = parts.prism_z('Membrane', rect(outer, 0.0, 6.5), z, z + t, m)   # 外沿圆角随底座内腔 R6
    L.boolean(mem, parts.prism_z('mi', rect(inner, 0.0), z - 1, z + 1))
    # 折环：内外沿中线处一圈 U 形下垂（两片竖壁 + 底）
    mid = tuple((a + b) / 2 for a, b in zip(inner, outer))
    gx = min(inner[0] - outer[0], outer[1] - inner[1], inner[2] - outer[2], outer[3] - inner[3]) / 2
    fold = parts.prism_z('fold', rect(mid, gx * 0.35, 3.5), z - fd, z + t)
    L.boolean(fold, parts.prism_z('fi', rect(mid, gx * 0.35 - t, 3.5 - t), z - fd + t, z + 1))
    L.union_into(mem, [fold])
    L.boolean(mem, parts.prism_z('mi2', rect(inner, 0.0), z - fd - 1, z + 1))
    L.assign(mem, m)
    return mem


def spe_and_sensors(m_spe, m_chip, m_fpc):
    S, R, F = P.SPE, P.RH_PLENUM, P.FPC
    spe = L.add_box('SPE_Module', S['x'][1] - S['x'][0], S['y'][1] - S['y'][0], S['z'][1] - S['z'][0],
                    (sum(S['x']) / 2, sum(S['y']) / 2, sum(S['z']) / 2), m_spe)
    rh = L.add_box('RH_Plenum', R['s'], R['s'], R['z'][1] - R['z'][0], (R['x'], R['y'], sum(R['z']) / 2), m_chip)
    # FPC：传感板端头 → 穿盆底（灌封）→ 下垂 U 形 → 主板顶面
    (x0, x1), (y0, y1), t, zl = F['x'], F['y'], F['t'], F['z_loop']
    f0 = P.PAN['floor_z'][0]
    pcb_top = 12.8
    segs = [L.add_box('v1', t, y1 - y0, f0 + 0.7 - zl, (x1, (y0 + y1) / 2, (f0 + 0.7 + zl) / 2)),     # 穿盆底下垂
            L.add_box('h', x1 - x0 + t, y1 - y0, t, ((x0 + x1) / 2, (y0 + y1) / 2, zl)),                 # 水平段
            L.add_box('v2', t, y1 - y0, zl - pcb_top, (x0, (y0 + y1) / 2, (zl + pcb_top) / 2))]          # 落到主板
    L.union_into(segs[0], segs[1:])
    segs[0].name = 'FPC'
    L.assign(segs[0], m_fpc)
    B = P.BREATHER                        # 毛细呼吸管：贴在盆底下，一端穿盆底进腔，一端朝底座腔
    br = L.add_cyl('Breather', B['r_out'], B['x'][1] - B['x'][0], (sum(B['x']) / 2, B['y'], B['z']), axis='X', seg=16, m=m_chip)
    L.union_into(br, [L.add_cyl('up', B['r_out'], P.PAN['floor_z'][0] - B['z'] + 0.6, (B['x'][1], B['y'], (B['z'] + P.PAN['floor_z'][0] + 0.6) / 2), seg=16)])
    L.boolean(br, L.add_cyl('bore', B['r_in'], B['x'][1] - B['x'][0] + 2, (sum(B['x']) / 2, B['y'], B['z']), axis='X', seg=12))
    L.assign(br, m_chip)
    return spe, rh, segs[0], br


def rh_sensor(m_chip):
    """铰链脊内的环境温湿度传感器（SHT4x 级，1.5×1.5），在密封腔外读环境湿度。"""
    R = P.RH_SENSOR
    return L.add_box('RH_Sensor', R['s'], R['s'], R['z'][1] - R['z'][0], (R['x'], R['y'], sum(R['z']) / 2), m_chip)


def gasket(m):
    """v4：整片硅胶垫坐托盘顶面（z41.5–42.3），开口 = 杯位口（含导入）；日盖前沿 / 两侧壁 / 后密封筋压在上面。"""
    k = (P.LEADIN_DZ + 0.6) / P.LEADIN_DZ
    g = parts.prism_z('Gasket_v3', parts.rr(P.TRAY_W - 2.0, P.TRAY_D - 2.0, 3.5, P.TRAY_X0 + P.TRAY_W / 2, P.TRAY_CY),
                      *P.SEAL['z'], m)
    for cx in P.CELL_CX:
        L.boolean(g, parts.prism_z('o', parts.rr(P.POCKET_W + 2 * P.LEADIN_X * k + 0.1, P.POCKET_D + 2 * P.LEADIN_Y * k + 0.1,
                                                 P.POCKET_R + 0.6, cx, P.POCKET_CY), P.SEAL['z'][0] - 1, P.SEAL['z'][1] + 1))
    for c in latch_cutters(gasket_only=True):          # 卡钩让位孔（在密封唇外侧）
        L.boolean(g, c)
    return g
