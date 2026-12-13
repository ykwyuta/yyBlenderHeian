"""地面の微地形と質感：朱雀大路の道の縁の縁石（部品v78、モデルv92）

使い方：
    blender --background heian_daidairi_detail_v91.blend \\
        --python build_refine_v92.py

モデルv91を開き、朱雀大路の両縁に縁石列を足して
heian_daidairi_detail_v92.blend として保存する。

内容（2026-12-07）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E4「地面の微地形と質感」の残件「道の縁」。E4 のうち
  大路の轍・水たまり（部品v70）・路肩の草（部品v65）・
  築地塀の足元の汚れ（部品v77）は実施済みで、路面と
  路肩の境目だけが何もないままだった。北高南低の傾斜は
  全オブジェクトのZを動かす大きな変更になるため、提案の
  留保どおり今回は触れない。E8・E10は未着手、E9は
  利用者の判断待ちのため対象外
- 朱雀大路（CITY_SuzakuRoad、x=±42、y=-3850〜0、上面
  z=0.05）の両縁、x=±42.6 を中心に幅0.9mの縁石を並べる。
  路肩の草（x=±44）と側溝（x=±45.2〜46.8）にはかからない。
  石は長さ約2.6m・間隔約0.25mで、位置・長さ・高さ
  （上面z=0.20〜0.28）に乱数（乱数種818）でばらつきを
  付け、素材は明暗2色を石ごとに割り当てる。確度はD
  （道の縁の仕上げの模式）
- 側溝を渡る板（CITY_DitchPlank 52枚）と橋
  （CITY_DitchBridge 14基）のある位置では、通り抜けを
  塞がないよう縁石を空ける。空ける範囲は既存オブジェクト
  の平面範囲から取る
- 縁石は東西1メッシュずつにまとめるため新規オブジェクト
  は2件だけ。素材は新規 MAT_RoadEdgeStone（明）と
  MAT_RoadEdgeStoneDark（暗）
- 新規分は新規コレクション COL_69_ExteriorRefine65、
  evidence=procedural_env。建物ではないため、朝庭・
  内裏南庭・宴の松原には触れない。常設の景観のため
  日常の画にも出る
"""

import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v92.blend"

random.seed(818)


def stone_material(name, color):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = 1.0
    return mat


def bbox(o):
    vs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (min(v.x for v in vs), max(v.x for v in vs),
            min(v.y for v in vs), max(v.y for v in vs))


road = bpy.data.objects["CITY_SuzakuRoad"]
rx0, rx1, ry0, ry1 = bbox(road)
assert (rx0, rx1) == (-42.0, 42.0), (rx0, rx1)

# 側溝を渡る板と橋の位置は空ける（通り抜けを塞がない）
gaps = []
for o in bpy.data.objects:
    if o.name.startswith(("CITY_DitchPlank", "CITY_DitchBridge")):
        _, _, gy0, gy1 = bbox(o)
        gaps.append((gy0 - 0.6, gy1 + 0.6))
assert len(gaps) == 66, "crossings: %d" % len(gaps)

mat_light = stone_material("MAT_RoadEdgeStone", (0.42, 0.40, 0.36))
mat_dark = stone_material("MAT_RoadEdgeStoneDark", (0.30, 0.28, 0.25))

col = bpy.data.collections.new("COL_69_ExteriorRefine65")
bpy.context.scene.collection.children.link(col)

total = 0
for side, cx in (("East", 42.6), ("West", -42.6)):
    verts, faces, mat_idx = [], [], []
    y = -3835.0
    while y < -35.0:
        length = 2.6 + random.uniform(-0.25, 0.25)
        y0, y1 = y, y + length
        y += 2.85
        if any(y0 < g1 and y1 > g0 for g0, g1 in gaps):
            continue
        x = cx + random.uniform(-0.05, 0.05)
        top = random.uniform(0.20, 0.28)
        base = len(verts)
        for dx, dy, dz in ((-0.45, 0, -0.05), (0.45, 0, -0.05),
                           (0.45, length, -0.05), (-0.45, length, -0.05),
                           (-0.40, 0.04, top), (0.40, 0.04, top),
                           (0.40, length - 0.04, top),
                           (-0.40, length - 0.04, top)):
            verts.append((x + dx, y0 + dy, dz))
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                  (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            faces.append(tuple(base + i for i in f))
            mat_idx.append(1 if random.random() < 0.35 else 0)
        total += 1
    mesh = bpy.data.meshes.new("SuzakuRoadEdge" + side)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat_light)
    mesh.materials.append(mat_dark)
    for poly, mi in zip(mesh.polygons, mat_idx):
        poly.material_index = mi
    ob = bpy.data.objects.new("SuzakuRoadEdge" + side, mesh)
    ob["evidence"] = "procedural_env"
    col.objects.link(ob)
    print("EDGE_%s verts=%d" % (side, len(verts)), flush=True)

print("STONES=%d OBJECTS=%d" % (total, len(col.objects)), flush=True)
assert len(col.objects) == 2 and total > 2000, "road edge missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V92", flush=True)
