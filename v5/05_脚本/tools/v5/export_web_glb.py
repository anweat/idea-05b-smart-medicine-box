# -*- coding: utf-8 -*-
"""给 3D 实时预览页导出 3 种状态的 GLB（Draco 压缩）：闭盖 / 周三开盖 / 一拨全开
    blender -b --factory-startup --python tools/v5/export_web_glb.py
输出 model/v5/web/{closed,open,allopen}.glb
"""
import os, math
import bpy, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import params as P

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'model', 'v5', 'web')
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'model', 'v5', 'IDEA-05_box_v5.blend'))


def pose(lids, gang):
    """lids：单独打开的格；gang：拨片联动全开（v5 拨爪错相：拨片 118°，第 i 格日盖 105 − 1.5 i 度）。"""
    for o in bpy.data.objects:
        if o.parent is not None:
            continue
        if o.name.startswith('Lid_'):
            i = int(o.name.split('_')[1])
            deg = (P.PADDLE['open_deg'] - P.DOG_IDLE - P.DOG_STAGGER * i) if gang else (100 if i in lids else 0)
        elif o.name.startswith(('DriveShaft', 'Paddle')):
            deg = P.PADDLE['open_deg'] if gang else 0
        else:
            continue
        o.rotation_euler = (math.radians(-deg), 0, 0)
    bpy.context.view_layer.update()


for name, lids, gang in (('closed', (), False), ('open', (2,), False), ('allopen', (), True)):
    pose(lids, gang)
    path = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_yup=True,
                              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6)
    print('WEBGLB', name, os.path.getsize(path))
