# -*- coding: utf-8 -*-
"""IDEA-05B v5 · 可用性验证（Blender，几何代理 + 路径扫掠 + 场景图）
    blender -b --factory-startup --python tools/v5/usability_v5.py [-- render]
输出 model/v5/usability.json；带 render 时另出 renders/v5/usability_*.png

手指代理：指尖 = 胶囊体，半径 6（指尖厚 12 mm，成年人中位数量级）。
U1 勾杯：日盖开 100°，食指从前上方伸进杯后部、指腹勾住 T 形勾手翼板下沿 → 手指与日盖 / 邻盖 / 托盘的最小间隙
U2 提杯：杯竖直上提 0–35 mm → 与开着的日盖（含软唇、磁铁柱）/ 邻盖 / 托盘
U3 整盘提出：拨片 118°（错相联动全开）→ 托盘 + 7 杯上提 0–45 mm → 与 7 盖、驱动轴、铰链脊、拨片、底座
U4 提耳：耳下净空、伸出量；指尖胶囊从外侧水平伸到耳下 → 与底座 / 托盘
"""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'v2'))
sys.path.insert(0, HERE)
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import params as P

ROOT = os.path.dirname(os.path.dirname(HERE))
BLEND = os.path.join(ROOT, 'model', 'v5', 'IDEA-05_box_v5.blend')
MM = 0.001
FR = 6.0
RENDER = 'render' in sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else False

bpy.ops.wm.open_mainfile(filepath=BLEND)
O = bpy.data.objects
for c in bpy.context.view_layer.layer_collection.children:
    if c.name == 'Accessory':
        c.exclude = True


def capsule(name, a, b, r=FR):
    """世界坐标 mm 的两端点 → 胶囊网格（米）。"""
    a, b = Vector(a), Vector(b)
    L_ = (b - a).length
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=r)
    for v in bm.verts:
        if v.co.z > 0:
            v.co.z += L_
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    q = Vector((0, 0, 1)).rotation_difference((b - a).normalized())
    ob.matrix_world = Matrix.Translation(a * MM) @ q.to_matrix().to_4x4() @ Matrix.Scale(MM, 4)
    bpy.context.view_layer.update()
    return ob


def tree(objs):
    vs, fs = [], []
    for o in objs:
        dg = bpy.context.evaluated_depsgraph_get()
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        me.calc_loop_triangles(); mw = o.matrix_world; n0 = len(vs)
        vs += [mw @ v.co for v in me.vertices]
        fs += [tuple(n0 + k for k in t.vertices) for t in me.loop_triangles]
        oe.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs), vs


def min_gap(a_objs, b_objs):
    ta, va = tree(a_objs); tb, vb = tree(b_objs)
    if ta.overlap(tb):
        return -1.0
    best = 1e9
    for v in va:
        h = tb.find_nearest(v)
        if h[0] is not None:
            best = min(best, h[3])
    for v in vb:
        h = ta.find_nearest(v)
        if h[0] is not None:
            best = min(best, h[3])
    return round(best / MM, 2)


def with_children(o):
    return [o] + [c for c in o.children if c.type == 'MESH']


def lid(i, deg):
    O['Lid_%d' % i].rotation_euler = (math.radians(-deg), 0, 0)
    bpy.context.view_layer.update()


def gang(deg):
    for o in (O['DriveShaft'], O['Paddle']):
        o.rotation_euler = (math.radians(-deg), 0, 0)
    for i in range(P.CELL_N):
        lid(i, max(0.0, deg - P.DOG_IDLE - P.DOG_STAGGER * i))


res = {}
# ---------------------------------------------------------------- U1 勾杯
I = 3
cx = P.CELL_CX[I]
cup = O['CupV3_%d' % I]
lid(I, 100.0)
y_fl = P.CUP_Y0 + P.CUP_D - P.CUP_WALL - 0.8 - P.HANDLE_FLANGE      # 翼板前沿
z_fl = P.CUP_Z0 + P.CUP_H + P.HANDLE_H - P.HANDLE_T                 # 翼板下沿
tip = (cx, y_fl + 1.0, z_fl - FR)                                    # 指腹顶贴翼板下沿
f1 = capsule('Finger_hook', tip, (cx, y_fl - 22.0, z_fl + 30.0))
others = with_children(O['Lid_%d' % I])
res['U1_hook_cup'] = dict(
    finger_tip=tip,
    to_open_lid=min_gap([f1], others), to_lid_left=min_gap([f1], with_children(O['Lid_%d' % (I - 1)])),
    to_lid_right=min_gap([f1], with_children(O['Lid_%d' % (I + 1)])), to_tray=min_gap([f1], [O['TrayV3']]),
    to_cup_target=min_gap([f1], [cup]))

# ---------------------------------------------------------------- U2 提杯
z0 = cup.location.z
path = []
for dz in [k * 2.5 for k in range(0, 15)]:
    cup.location.z = z0 + dz * MM
    bpy.context.view_layer.update()
    path.append(dict(dz=dz, lid=min_gap([cup], others), left=min_gap([cup], with_children(O['Lid_%d' % (I - 1)])),
                     right=min_gap([cup], with_children(O['Lid_%d' % (I + 1)]))))
cup.location.z = z0
bpy.context.view_layer.update()
res['U2_lift_cup'] = dict(min_to_open_lid=min(p['lid'] for p in path), min_to_neighbors=min(min(p['left'], p['right']) for p in path),
                          path=path)
lid(I, 0.0)

# ---------------------------------------------------------------- U3 整盘提出
gang(P.PADDLE['open_deg'])
mov = [O['TrayV3']] + [o for o in O if o.name.startswith(('CupV3_', 'TrayMag_', 'Pill_', 'TrayDay'))
                       and o.type == 'MESH' and o.parent is None]
fixed_lids = [c for i in range(P.CELL_N) for c in with_children(O['Lid_%d' % i])]
fixed = dict(lids=fixed_lids, shaft=[O['DriveShaft']], spine=[O['HingeSpine']], paddle=[O['Paddle']], base=[O['BaseShell']])
z_mov = {o.name: o.location.z for o in mov}
tp = []
for dz in [k * 3.0 for k in range(0, 16)]:
    for o in mov:
        o.location.z = z_mov[o.name] + dz * MM
    bpy.context.view_layer.update()
    tp.append(dict(dz=dz, **{k: min_gap([O['TrayV3']] + [o for o in mov if o.name.startswith('CupV3_')], v) for k, v in fixed.items()}))
for o in mov:
    o.location.z = z_mov[o.name]
bpy.context.view_layer.update()
res['U3_tray_out'] = dict(lid_angles=[round(max(0.0, P.PADDLE['open_deg'] - P.DOG_IDLE - P.DOG_STAGGER * i), 1) for i in range(7)],
                          min_gaps={k: min(r[k] for r in tp) for k in fixed}, path=tp)
gang(0.0)

# ---------------------------------------------------------------- U4 提耳
E = P.EAR
x_ear_out = P.TRAY_X0 - E['x_out']
f_ear = capsule('Finger_ear', (x_ear_out - 30.0, sum(E['y']) / 2, E['z'][0] - FR), (P.TRAY_X0 - FR - 0.3, sum(E['y']) / 2, E['z'][0] - FR))
res['U4_ear'] = dict(under_clearance_mm=round(E['z'][0] - P.BASE_TOP, 2), finger_thickness_mm=2 * FR,
                     ledge_mm=E['x_out'], ear_len_mm=E['y'][1] - E['y'][0],
                     finger_to_base=min_gap([f_ear], [O['BaseShell']]), finger_to_tray=min_gap([f_ear], [O['TrayV3']]),
                     finger_top_vs_ear_bottom=round(E['z'][0] - (E['z'][0] - FR + FR), 2))
json.dump(res, open(os.path.join(ROOT, 'model', 'v5', 'usability.json'), 'w'), ensure_ascii=False, indent=1)
print('USABILITY', json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'path'} for k, v in res.items()}, ensure_ascii=False))

# ---------------------------------------------------------------- 场景图
if RENDER:
    src = open(os.path.join(HERE, 'render_full.py'), encoding='utf-8').read()
    src = src[:src.index('modes = sys.argv')]
    g = dict(__name__='rf', __file__=os.path.join(HERE, 'render_full.py'))
    exec(compile(src, 'render_full', 'exec'), g)
    OUT = os.path.join(ROOT, 'renders', 'v5')
    def make_skin():
        m = bpy.data.materials.new('Skin'); m.use_nodes = True
        bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value = (0.86, 0.62, 0.50, 1); bs.inputs['Roughness'].default_value = 0.55
        return m

    def shot(name, cam_loc, target, lens, prep):
        global O, skin
        sc, fl, bd = g['setup']()          # setup() 自己会重新打开 BLEND
        O = bpy.data.objects
        skin = make_skin()
        for c in bpy.context.view_layer.layer_collection.children:
            if c.name == 'Accessory':
                c.exclude = True
        prep()
        g['camera'](sc, cam_loc, target, lens=lens)
        sc.cycles.samples = 48
        sc.render.filepath = os.path.join(OUT, name)
        bpy.ops.render.render(write_still=True)
        print('RENDERED', name)

    def prep_hook():
        lid(I, 100.0)
        f = capsule('Finger_hook', tip, (cx, y_fl - 22.0, z_fl + 30.0)); f.data.materials.append(skin)

    def prep_tray():
        gang(P.PADDLE['open_deg'])
        for o in [O['TrayV3']] + [o for o in O if o.name.startswith(('CupV3_', 'TrayMag_', 'Pill_', 'TrayDay')) and o.parent is None]:
            o.location.z += 0.040
        for xs in (P.TRAY_X0 - E['x_out'] - 30.0, P.TRAY_X0 + P.TRAY_W + E['x_out'] + 30.0):
            xe = P.TRAY_X0 - FR - 0.3 if xs < 100 else P.TRAY_X0 + P.TRAY_W + FR + 0.3
            f = capsule('Finger_ear', (xs, sum(E['y']) / 2, E['z'][0] - FR + 40.0), (xe, sum(E['y']) / 2, E['z'][0] - FR + 40.0))
            f.data.materials.append(skin)

    def prep_gang():
        gang(P.PADDLE['open_deg'])

    shot('usability_hook_cup', (cx * MM + 0.070, -0.060, 0.130), (cx * MM, 0.045, 0.040), 50, prep_hook)
    shot('usability_tray_out', (0.36, -0.46, 0.34), (0.160, 0.035, 0.060), 50, prep_tray)
    shot('usability_gang_open', (0.42, -0.40, 0.30), (0.200, 0.045, 0.040), 55, prep_gang)
