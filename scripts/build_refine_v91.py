"""地面の微地形と質感：築地塀の足元の汚れ（部品v77、モデルv91）

使い方：
    blender --background heian_daidairi_detail_v90.blend \\
        --python build_refine_v91.py

モデルv90を開き、築地塀の足元に雨の跳ね返りの汚れ帯を
足して heian_daidairi_detail_v91.blend として保存する。

内容（2026-12-06）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E4「地面の微地形と質感」の残件。E4 のうち大路の轍・
  水たまり（部品v70）・路肩の草（部品v65）は実施済みで、
  築地塀の足元の汚れ（雨の跳ね返り）だけが残っていた。
  北高南低の傾斜は全オブジェクトのZを動かす大きな変更に
  なるため、提案の留保どおり今回は触れない
- 対象は版築の層線（MAT_TsuijiLine の *_Layers）を持つ
  築地塀66区画すべて：大内裏外郭の塀16区画（高さ5m）と
  推定レイヤーの官衙区画の塀50区画（高さ2.4m）。
  塀本体の平面範囲をそのまま使い、足元に汚れの帯を
  2段重ねる。下段は濃い泥色で高さの約4割、上段は
  やや淡い色で全高（外郭0.8m・官衙0.45m）。壁面から
  3〜5cmだけ張り出させ、既存の壁面・層線と重ならない
  ようにする。確度はD（一般的な経年変化からの模式）
- 素材は新規 MAT_TsuijiSplashLo（濃い泥色）と
  MAT_TsuijiSplashHi（淡い泥色）の2つ
- 新規分は新規コレクション COL_68_ExteriorRefine64。
  evidence は対象の塀に合わせる（外郭 schematic_prop、
  推定分 conjectural）。計132オブジェクト。
  建物ではないため、朝庭・内裏南庭・宴の松原には
  触れない。常設の景観のため日常の画にも出る
"""

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v91.blend"


def splash_material(name, color):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = 1.0
    return mat


def box_mesh(name, x0, x1, y0, y1, z0, z1, material):
    verts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(material)
    return mesh


# 版築の層線を持つ築地塀を対象にする（本体は _Layers を外した名前）
layers = [o for o in bpy.data.objects if o.type == 'MESH'
          and any(m and m.name == "MAT_TsuijiLine" for m in o.data.materials)]
assert len(layers) == 66, "tsuiji walls: %d" % len(layers)

mat_lo = splash_material("MAT_TsuijiSplashLo", (0.16, 0.13, 0.10))
mat_hi = splash_material("MAT_TsuijiSplashHi", (0.27, 0.23, 0.18))

col = bpy.data.collections.new("COL_68_ExteriorRefine64")
bpy.context.scene.collection.children.link(col)

for lay in layers:
    body = bpy.data.objects[lay.name[:-len("_Layers")]]
    bb = [body.matrix_world @ Vector(c) for c in body.bound_box]
    xs = [v.x for v in bb]
    ys = [v.y for v in bb]
    zs = [v.z for v in bb]
    height = max(zs) - min(zs)
    band_h = 0.8 if height > 4.0 else 0.45
    evidence = body.get("evidence") or "schematic_prop"
    # (接尾辞, 素材, 上端の高さ, 張り出し)
    for suffix, mat, top, proud in (
            ("_SplashHi", mat_hi, band_h, 0.03),
            ("_SplashLo", mat_lo, band_h * 0.4, 0.05)):
        mesh = box_mesh(body.name + suffix,
                        min(xs) - proud, max(xs) + proud,
                        min(ys) - proud, max(ys) + proud,
                        -0.02, top, mat)
        ob = bpy.data.objects.new(body.name + suffix, mesh)
        ob["evidence"] = evidence
        col.objects.link(ob)

print("OBJECTS=%d" % len(col.objects), flush=True)
assert len(col.objects) == 132, "splash objects missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V91", flush=True)
