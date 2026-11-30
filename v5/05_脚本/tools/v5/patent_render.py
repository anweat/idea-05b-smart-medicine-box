# -*- coding: utf-8 -*-
"""IDEA-05B v5 · 专利附图线稿（Blender Freestyle：白底黑线、无着色）+ 附图标记锚点投影
    blender -b --factory-startup --python tools/v5/patent_render.py [-- fig1 fig2 ...]
输出 design/patent/raw/<fig>.png（线稿）与 <fig>.json（附图标记 → 像素坐标）；标注由 patent_draw.py 完成。
锚点按"装配态世界坐标（mm）+ 所属零件"给，零件被抬起 / 旋转后自动跟随。
"""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'v2'))
sys.path.insert(0, HERE)
import bpy, bmesh
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
import params as P

ROOT = os.path.dirname(os.path.dirname(HERE))
BLEND = os.path.join(ROOT, 'model', 'v5', 'IDEA-05_box_v5.blend')
OUT = os.path.join(ROOT, 'design', 'patent', 'raw')
os.makedirs(OUT, exist_ok=True)
MM = 0.001
RES = (2400, 1700)
HIDE_PREFIX = ('BackTxt', 'BattTxt', 'Brand', 'T1', 'T2', 'T3', 'TrayDay', 'UI_Plane', 'Pl_', 'Pill', 'Floor', 'Backdrop',
               'LoadingTemplate', 'StatusLed')
CX = P.CELL_CX


def load():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    for c in bpy.context.view_layer.layer_collection.children:
        if c.name == 'Accessory':
            c.exclude = True
    for o in bpy.data.objects:
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    for o in bpy.data.objects:
        if o.name.startswith(HIDE_PREFIX):
            o.hide_render = True
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = RES[0], RES[1], 100
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1.0
    m = bpy.data.materials.new('PatentWhite'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (1, 1, 1, 1); em.inputs[1].default_value = 1.0
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0])
    vl = sc.view_layers[0]
    vl.material_override = m
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = 1.0
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(140)
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new('L')
    ls.select_by_visibility = True
    ls.visibility = 'VISIBLE'
    ls.select_by_edge_types = True
    ls.select_silhouette = ls.select_border = ls.select_crease = True
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new('LS')
    ls.linestyle.color = (0, 0, 0)
    ls.linestyle.thickness = 2.2
    for i in range(P.CELL_N):                  # 日盖上的"周一…周日"字样是网格里的独立小岛：附图不要文字，删掉
        me = bpy.data.objects['Lid_%d' % i].data
        bm = bmesh.new(); bm.from_mesh(me)
        seen, kill = set(), []
        for v0 in bm.verts:
            if v0.index in seen:
                continue
            comp, stack = [], [v0]
            seen.add(v0.index)
            while stack:
                v = stack.pop(); comp.append(v)
                for e in v.link_edges:
                    w = e.other_vert(v)
                    if w.index not in seen:
                        seen.add(w.index); stack.append(w)
            xs = [v.co.x for v in comp]; ys = [v.co.y for v in comp]; zs = [v.co.z for v in comp]
            if max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)) < 0.008:
                kill += comp
        bmesh.ops.delete(bm, geom=list(set(kill)), context='VERTS')
        bm.to_mesh(me); bm.free()
    for i in range(P.CELL_N):                  # 存档里周三格是开着的：先全部复位成闭盖
        bpy.data.objects['Lid_%d' % i].rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    return sc, {o.name: o.matrix_world.copy() for o in bpy.data.objects}


def cam(sc, direction, target, scale):
    cd = bpy.data.cameras.new('cam'); cd.type = 'ORTHO'; cd.ortho_scale = scale; cd.clip_start, cd.clip_end = 0.001, 50
    o = bpy.data.objects.new('cam', cd); sc.collection.objects.link(o)
    d = Vector(direction).normalized()
    t = Vector(target) * MM
    o.location = t + d * 2.0
    if d.z > 0.99:
        o.rotation_euler = (0, 0, 0)                 # 俯视：前面在下、+X 向右
    elif d.z < -0.99:
        o.rotation_euler = (math.pi, 0, 0)           # 仰视：+X 向右、前面在上
    else:
        o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = o
    bpy.context.view_layer.update()
    return o


def project(sc, M0, anchors):
    out = {}
    for num, (obj, p) in anchors.items():
        ob = bpy.data.objects[obj]
        pw = ob.matrix_world @ M0[obj].inverted() @ (Vector(p) * MM)
        c = world_to_camera_view(sc, sc.camera, pw)
        out[num] = [round(c.x * RES[0], 1), round((1 - c.y) * RES[1], 1)]
    return out


def lid(i, deg):
    bpy.data.objects['Lid_%d' % i].rotation_euler = (math.radians(-deg), 0, 0)


def gang(deg):
    for n in ('DriveShaft', 'Paddle'):
        bpy.data.objects[n].rotation_euler = (math.radians(-deg), 0, 0)
    for i in range(P.CELL_N):
        lid(i, max(0.0, deg - P.DOG_IDLE - P.DOG_STAGGER * i))
    bpy.context.view_layer.update()


def only(keep):
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        top = o
        while top.parent is not None:
            top = top.parent
        o.hide_render = not (top.name in keep or top.name.startswith(tuple(k for k in keep if k.endswith('_'))))


def lift(prefixes, dz):
    for o in bpy.data.objects:
        if o.parent is None and o.type == 'MESH' and o.name.startswith(tuple(prefixes)):
            o.location.z += dz * MM
    bpy.context.view_layer.update()


def render(sc, M0, name, anchors):
    sc.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    json.dump(project(sc, M0, anchors), open(os.path.join(OUT, name + '.json'), 'w'))
    print('PATENT_RAW', name)


c3, c4 = CX[3], CX[4]
ISO = (0.55, -0.85, 0.55)


def fig1():
    sc, M0 = load()
    cam(sc, ISO, (160, 35, 26), 0.36)
    render(sc, M0, 'fig1', {
        '1': ('BaseShell', (250, 0.2, 10)), '2': ('TrayV3', (280, 4.0, 33)), '4': ('Lid_4', (c4, 30, 51.6)),
        '7': ('Paddle', (318.6, 61.0, 34.0)), '26': ('TrayV3', (P.TRAY_X0 + P.TRAY_W + 2.5, 34, 41.0))})


def fig2():
    sc, M0 = load()
    gang(P.PADDLE['open_deg'])
    cam(sc, ISO, (160, 40, 40), 0.36)
    y_fl = P.CUP_Y0 + P.CUP_D - P.CUP_WALL - 0.8 - P.HANDLE_FLANGE
    render(sc, M0, 'fig2', {
        '2': ('TrayV3', (300, 4.0, 36)), '3': ('CupV3_5', (CX[5] + 12, 30, P.CUP_Z0 + 14.0)),
        '4': ('Lid_6', (CX[6], 30, 51.6)), '6': ('DriveShaft', (CX[1], 66.0, 42.0 + 0.95)),
        '7': ('Paddle', (318.6, 61.0, 34.0)), '11': ('LidLip_4', (CX[4] + 19.95, 40, 42.0)),
        '12': ('MagPost_3', (c3 + 21.0, P.POCKET_CY + 6, 41.0)), '21': ('Hinge_2_16', (CX[2] + 16, 66, 44.35)),
        '24': ('CupV3_2', (CX[2], y_fl + 2.0, P.CUP_Z0 + P.CUP_H + P.HANDLE_H)),
        '25': ('CupV3_1', (CX[1], P.CUP_Y0 + 0.5, P.CUP_Z0 + P.LIP_Z + 0.5)),
        '26': ('TrayV3', (P.TRAY_X0 + P.TRAY_W + P.EAR['x_out'] - 0.5, sum(P.EAR['y']) / 2, P.EAR['z'][1]))})


def fig3():
    sc, M0 = load()
    sc.render.resolution_x, sc.render.resolution_y = 2400, 2800
    global RES
    RES = (2400, 2800)
    lift(['LoadCell', 'StrainGauge', 'LC_Spacer'], 34)
    lift(['Carrier', 'SensorPlate', 'LED_', 'IR_', 'SPE_', 'RH_Plenum', 'Breather', 'FPC', 'PlenumLip'], 80)
    lift(['TrayV3', 'TrayMag_'], 140)
    lift(['CupV3_'], 196)
    lift(['Lid_'], 256)
    cam(sc, (0.50, -0.86, 0.36), (160, 35, 140), 0.50)
    render(sc, M0, 'fig3', {
        '1': ('BaseShell', (60, 0.2, 10)), '5': ('HingeSpine', (40, 64.2, 38)), '6': ('DriveShaft', (310.0, 66.0, 42.95)),
        '9': ('LoadCell', (178, 55.9, 16.0)), '8': ('Carrier', (300, 8.0, 21.0)), '19': ('SensorPlate', (60, 17.0, 21.5)),
        '15': ('PlenumLip', (240, 14.5, 24.5)), '2': ('TrayV3', (60, 4.0, 33)), '14': ('TrayMag_1_1', (CX[1] + 21.0, P.POCKET_CY + 6, 40.6)),
        '3': ('CupV3_0', (CX[0] - 19, 20, P.CUP_Z0 + 10)), '4': ('Lid_0', (CX[0], 30, 51.6)), '7': ('Paddle', (318.6, 61.0, 34.0))})
    RES = (2400, 1700)


def fig7():
    """日盖仰视（单盖）。"""
    sc, M0 = load()
    only(['Lid_3'])
    cam(sc, (0, 0, -1), (c3, 36, 42), 0.115)
    render(sc, M0, 'fig7', {
        '4': ('Lid_3', (c3 - 21.3, 30, 44)), '11': ('LidLip_3', (c3 - 19.95, 20, 42.0)),
        '12': ('MagPost_3', (c3 + 21.0, P.POCKET_CY + 6 + 3.5, 41.0)), '13': ('LidMag_3', (c3 - 21.0, P.POCKET_CY - 6, 40.6)),
        '21': ('Hinge_3_16', (c3 + 16, 66.0, 42 - 2.3))})


def fig8():
    """干燥盆俯视（托盘拿走）。"""
    sc, M0 = load()
    only(['Carrier', 'SensorPlate', 'LED_', 'IR_', 'RH_Plenum', 'PlenumLip'])
    cam(sc, (0, 0, 1), (160, 35, 21), 0.33)
    render(sc, M0, 'fig8', {
        '8': ('Carrier', (12.5, 40, 21.8)), '15': ('PlenumLip', (120, 15.0, 25.0)), '19': ('SensorPlate', (240, 25, 21.8)),
        '17': ('RH_Plenum', (P.RH_PLENUM['x'], P.RH_PLENUM['y'], 22.4)), '28': ('Carrier', (P.KIN['cone'][0], P.KIN['cone'][1], 23.0)),
        '29': ('Carrier', (P.KIN['vee'][0], P.KIN['vee'][1], 23.0)), '30': ('Carrier', (P.KIN['flat'][0], P.KIN['flat'][1] - 1.5, 21.8))})


def fig9():
    """干燥盆仰视。"""
    sc, M0 = load()
    only(['Carrier', 'SPE_Module', 'Breather', 'FPC'])
    cam(sc, (0, 0, -1), (160, 35, 19), 0.33)
    render(sc, M0, 'fig9', {
        '27': ('Carrier', (60, 30, 19.5)), '16': ('SPE_Module', (160, 42, 16.0)), '18': ('Breather', (115, P.BREATHER['y'], 17.9)),
        '23': ('FPC', (291, 35, 14.5)), '8': ('Carrier', (12.5, 40, 19.5))})


def figtop():
    sc, M0 = load()
    cam(sc, (0, 0, 1), (160, 35, 30), 0.34)
    xb, xc = CX[3], CX[3] + 21.0                 # 剖切位置 B-B（第四格中轴）、C-C（第四格右侧磁铁柱）
    render(sc, M0, 'figtop', {'4': ('Lid_1', (CX[1], 40, 51.6)), '7': ('Paddle', (318.6, 63, 40.0)),
                              'B0': ('BaseShell', (xb, -8, 52)), 'B1': ('BaseShell', (xb, 78, 52)),
                              'C0': ('BaseShell', (xc, -8, 52)), 'C1': ('BaseShell', (xc, 78, 52))})


FIGS = dict(figtop=figtop, fig1=fig1, fig2=fig2, fig3=fig3, fig7=fig7, fig8=fig8, fig9=fig9)
todo = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(FIGS)
for k in todo:
    FIGS[k]()
