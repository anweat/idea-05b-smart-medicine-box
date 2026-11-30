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
    L.union_into(fr, parts_)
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
        mags.append(L.add_cyl('Magnet_%d' % i, 1.5, 1.5, (cx, 65.0, 44.6), axis='Y', seg=24, m=m_mag))
    return halls, mags


def ir_parts(m_led, m_ir, m_on, today=2):
    """传感板上每格：1 颗导光 LED + 1 对红外对管，正对托盘通光孔，两侧是托盘隔光墙。"""
    out = []
    for i, cx in enumerate(P.CELL_CX):
        out.append(L.add_box('LED_%d' % i, 3.0, 3.0, 0.8, (cx, P.POCKET_CY, 22.2), m_on if i == today else m_led))
        for dy in (-7.0, 7.0):
            out.append(L.add_box('IR_%d' % i, 2.4, 2.0, 1.0, (cx, P.POCKET_CY + dy, 22.3), m_ir))
    return out


def seal_parts(m_rib):
    """C：日盖内后密封筋 + 密封唇（日盖局部坐标）。"""
    S = P.SEAL
    ribs = []
    for i in range(P.CELL_N):
        y0, y1 = S['rib_y']
        h = P.LID_H - P.LID_TOP_T + 0.05
        zb = S['bead']['z'][0] - P.HINGE_Z          # 后密封筋底面 = 密封唇底面
        rib = L.add_box('LidRib_%d' % i, P.LID_CAV_W + 0.2, y1 - y0, h - zb, (0, (y0 + y1) / 2 - P.HINGE_Y, zb + (h - zb) / 2), m_rib)
        B = S['bead']
        W, D = 2 * B['hw'], B['y'][1] - B['y'][0]
        yc = sum(B['y']) / 2 - P.HINGE_Y
        z0, z1 = B['z'][0] - P.HINGE_Z, B['z'][1] - P.HINGE_Z
        bead = parts.prism_z('bead', parts.rr(W + B['w'], D + B['w'], B['r'] + B['w'] / 2, 0, yc, seg=10), z0, z1)
        L.boolean(bead, parts.prism_z('bi', parts.rr(W - B['w'], D - B['w'], B['r'] - B['w'] / 2, 0, yc, seg=10), z0 - 1, z1 + 1))
        L.union_into(rib, [bead])
        L.assign(rib, m_rib)
        ribs.append(rib)
    return ribs


def latch_hooks(m):
    """日盖两侧卡钩（日盖局部坐标）：右钩在格中心 +dy、左钩在 −dy，卡点朝外。"""
    Q = P.LATCH
    out = []
    for i in range(P.CELL_N):
        hs = []
        for s_ in (1, -1):
            y = P.POCKET_CY + s_ * Q['dy'] - P.HINGE_Y
            x0, x1 = Q['x']
            zt = Q['z_tip'] - P.HINGE_Z
            h = L.add_box('hook', x1 - x0, Q['len'], 1.2 - zt, (s_ * (x0 + x1) / 2, y, (zt + 1.2) / 2))
            bz0, bz1 = Q['bump'][1] - P.HINGE_Z, Q['bump'][2] - P.HINGE_Z
            L.union_into(h, [L.add_box('bump', Q['bump'][0] + 0.1, Q['len'], bz1 - bz0,
                                       (s_ * (x1 + (Q['bump'][0] - 0.1) / 2), y, (bz0 + bz1) / 2))])
            hs.append(h)
        L.union_into(hs[0], hs[1:])
        hs[0].name = 'LatchHook_%d' % i
        L.assign(hs[0], m)
        out.append(hs[0])
    return out


def latch_cutters(gasket_only=False):
    """托盘格板槽 + 槽壁凹窝（世界坐标）；gasket_only 时只给密封垫开让位孔。"""
    Q = P.LATCH
    out = []
    for cx in P.CELL_CX:
        for s_ in (1, -1):
            y = P.POCKET_CY + s_ * Q['dy']
            a0, a1 = Q['slot']
            if gasket_only:
                out.append(L.add_box('gh', a1 - a0 + 0.2, Q['slot_len'] + 0.2, 4.0, (cx + s_ * (a0 + a1) / 2, y, P.TRAY_Z1)))
                continue
            sl = L.add_box('slot', a1 - a0, Q['slot_len'], P.TRAY_Z1 - Q['slot_z0'] + 1.0,
                           (cx + s_ * (a0 + a1) / 2, y, (Q['slot_z0'] + P.TRAY_Z1 + 1.0) / 2))
            dz0, dz1 = Q['bump'][1] - 0.1, Q['bump'][2] + 0.1
            L.union_into(sl, [L.add_box('dim', Q['dimple'] + 0.1, Q['len'] + 0.2, dz1 - dz0,
                                        (cx + s_ * (a1 + (Q['dimple'] - 0.1) / 2), y, (dz0 + dz1) / 2))])
            out.append(sl)
    return out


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


def spe_and_sensors(m_spe, m_chip):
    S, R = P.SPE, P.RH_PLENUM
    spe = L.add_box('SPE_Module', S['x'][1] - S['x'][0], S['y'][1] - S['y'][0], S['z'][1] - S['z'][0],
                    (sum(S['x']) / 2, sum(S['y']) / 2, sum(S['z']) / 2), m_spe)
    rh = L.add_box('RH_Plenum', R['s'], R['s'], R['z'][1] - R['z'][0], (R['x'], R['y'], sum(R['z']) / 2), m_chip)
    return spe, rh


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
