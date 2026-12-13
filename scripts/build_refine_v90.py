"""大気と光：空の雲（部品v76、モデルv90）

使い方：
    blender --background heian_daidairi_detail_v89.blend \\
        --python build_refine_v90.py

モデルv89を開き、京の上空に雲を足して
heian_daidairi_detail_v90.blend として保存する。

内容（2026-12-06）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E2「大気と光」の残件「雲」。E1（遠景の地形）・
  E3（河川と水路）・E5（植生）・E6（生活の気配）は
  この系譜でも項目がほぼ実施済みになり、E8・E10 は
  未着手、E9 は利用者の判断待ちのため対象外。
  v89 で三方の山並みが入ったが、空は無地のままで、
  どの方向を向いても空に何も無い画になっていた
- 利用者自身の v21 環境レイヤーには霞と雲と時刻の
  プリセットがあるが、この大内裏モデルの系譜には
  入っていない。ここではボリューム（描画が重くなる）
  ではなく、扁平な楕円体を重ねた半透明の雲の塊を
  共有メッシュで置く軽い表現にする。確度は表現の
  調整のため「—」（提案の扱いどおり）。
  evidence は procedural_env
- 作るもの：積雲の塊30個。1個は扁平な楕円体9個を
  重ねた共有メッシュ（幅約300m・奥行き約170m・
  高さ約60m）で、大きさ1.0〜2.4倍、向きと位置は
  乱数（乱数種818）でばらつかせる。京と山並みの
  上空（x=-4200〜4200、y=-5200〜4200、高さ650〜
  1150m）に散らす。影は落とさない（visible_shadow
  を切る。半透明の塊の影が地面に濃い斑になるため）
- 素材は新規 MAT_Cloud（青みのある白、Alpha 0.9。
  空が淡い灰色のため、真っ白で薄い雲は空に溶けて
  見えなかった。初版で確認して色を落とし濃くした）
- 新規分は新規コレクション COL_67_ExteriorRefine63、
  evidence=procedural_env。計30オブジェクト。
  建物ではないため、朝庭・内裏南庭・宴の松原には
  触れない。常設の景観のため日常の画にも出る
"""

import bpy
import math
import random

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v90.blend"

rng = random.Random(818)


def cloud_material():
    mat = bpy.data.materials.get("MAT_Cloud")
    if mat is None:
        mat = bpy.data.materials.new("MAT_Cloud")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.80, 0.84, 0.90, 1.0)
        bsdf.inputs["Alpha"].default_value = 0.9
        bsdf.inputs["Roughness"].default_value = 1.0
        for key in ("Emission Color", "Emission"):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = (0.9, 0.92, 0.96, 1.0)
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.03
        mat.blend_method = 'BLEND'
    return mat


def ellipsoid_verts_faces(cx, cy, cz, rx, ry, rz, seg=14, rings=9):
    """扁平な楕円体の頂点と面（from_pydata 用）。"""
    verts = [(cx, cy, cz + rz)]
    for r in range(1, rings):
        phi = math.pi * r / rings
        for i in range(seg):
            a = 2 * math.pi * i / seg
            verts.append((cx + rx * math.sin(phi) * math.cos(a),
                          cy + ry * math.sin(phi) * math.sin(a),
                          cz + rz * math.cos(phi)))
    verts.append((cx, cy, cz - rz))
    bottom = len(verts) - 1
    faces = []
    for i in range(seg):
        faces.append((0, 1 + (i + 1) % seg, 1 + i))
    for r in range(rings - 2):
        base = 1 + r * seg
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((base + i, base + j,
                          base + seg + j, base + seg + i))
    base = 1 + (rings - 2) * seg
    for i in range(seg):
        faces.append((base + i, base + (i + 1) % seg, bottom))
    return verts, faces


def cloud_mesh(material):
    """積雲の塊1個分の共有メッシュ。底は平らに寄せる。"""
    # (x, y, z, rx, ry, rz)：中心の大きな塊＋周りの小さい塊
    puffs = [
        (0.0, 0.0, 6.0, 95.0, 62.0, 30.0),
        (-85.0, 10.0, 0.0, 62.0, 45.0, 22.0),
        (85.0, -8.0, 2.0, 68.0, 48.0, 24.0),
        (-40.0, -38.0, -2.0, 55.0, 40.0, 20.0),
        (45.0, 36.0, 0.0, 58.0, 42.0, 21.0),
        (-135.0, -18.0, -6.0, 42.0, 32.0, 16.0),
        (138.0, 16.0, -5.0, 45.0, 34.0, 17.0),
        (-18.0, 18.0, 22.0, 52.0, 40.0, 24.0),
        (30.0, -20.0, 18.0, 46.0, 36.0, 22.0),
    ]
    verts, faces = [], []
    for puff in puffs:
        v, f = ellipsoid_verts_faces(*puff)
        off = len(verts)
        verts.extend(v)
        faces.extend(tuple(i + off for i in face) for face in f)
    mesh = bpy.data.meshes.new("CloudPuff")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.materials.append(material)
    return mesh


col = bpy.data.collections.new("COL_67_ExteriorRefine63")
bpy.context.scene.collection.children.link(col)

mesh = cloud_mesh(cloud_material())

# 京と山並みの上空に散らす。格子＋乱数のずれで偏りを避ける
positions = []
for gx in range(6):
    for gy in range(5):
        x = -4200.0 + gx * 1680.0 + rng.uniform(-520.0, 520.0)
        y = -5200.0 + gy * 2350.0 + rng.uniform(-700.0, 700.0)
        z = rng.uniform(650.0, 1150.0)
        positions.append((x, y, z))

for i, (x, y, z) in enumerate(positions):
    ob = bpy.data.objects.new("ENV3_Cloud%02d" % (i + 1), mesh)
    ob["evidence"] = "procedural_env"
    ob.location = (x, y, z)
    s = rng.uniform(1.0, 2.4)
    ob.scale = (s, s * rng.uniform(0.8, 1.1), s)
    ob.rotation_euler = (0.0, 0.0, rng.uniform(0.0, 2 * math.pi))
    ob.visible_shadow = False
    col.objects.link(ob)

print("OBJECTS=%d" % len(col.objects), flush=True)
assert len(col.objects) == 30, "cloud objects missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V90", flush=True)
