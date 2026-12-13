"""遠景の鳥の群れ（部品v63、モデルv77）

使い方：
    blender --background heian_daidairi_detail_v76.blend \\
        --python build_refine_v77.py

モデルv76を開き、遠景に小さな鳥の群れを置いて
heian_daidairi_detail_v77.blend として保存する。

内容（2026-12-05）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E6「生活の気配（人以外）」の残件。炊煙・干し物・筏と
  小舟・轍と水たまり・夜の灯りは利用者が E5・E6 として実装済み
  だが、遠景の鳥の群れはまだなかった
- 鳥は翼を広げた V 字の簡略な形（2 枚の三角形、翼幅 1.24m）
  で、1 つのメッシュを全羽で共有する。色は暗い灰色の新規素材
  MAT_Bird。顔・装束の細部はなく、遠景のシルエットだけ
- 群れは 4 か所に各 12 羽（計 48 羽）。朱雀大路の上空（朱雀門の
  南、北向き）、大極殿・朝堂院の上空（東向き）、神泉苑の上空
  （南向き）、東寺の上空（西向き）。高度は 85〜120m で、建物や
  樹木にはかからない。群れの中では位置・向き・大きさを乱数で
  ばらつかせる（乱数種 818）
- 鳥は空にいるだけなので、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る。動画で動かすことはこの回
  ではしない（軸線動画は「動画はあとで」の決定どおり保留）
- 新規分は新規コレクション COL_54_ExteriorRefine50、
  evidence=procedural_life（E6 の扱いどおり）
"""

import bpy
import math
import random

SRC = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v76.blend"
DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v77.blend"

random.seed(818)

col = bpy.data.collections.new("COL_54_ExteriorRefine50")
bpy.context.scene.collection.children.link(col)

# 鳥のメッシュ：鼻先・尾・左右の翼端の 4 頂点、2 枚の三角形。
# 前方は +Y。翼端を少し持ち上げて V 字にする
verts = [
    (0.0, 0.20, 0.0),    # 0 鼻先
    (0.0, -0.20, 0.0),   # 1 尾
    (-0.62, -0.02, 0.16),  # 2 左翼端
    (0.62, -0.02, 0.16),   # 3 右翼端
]
faces = [(0, 1, 2), (0, 3, 1)]
mesh = bpy.data.meshes.new("Bird")
mesh.from_pydata(verts, [], faces)
mesh.update()

mat = bpy.data.materials.get("MAT_Bird")
if mat is None:
    mat = bpy.data.materials.new("MAT_Bird")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.07, 0.07, 0.08, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
mesh.materials.append(mat)

# 群れ：(名前, 中心 x, y, z, 進行方向の方位角 deg・0=北(+Y))
FLOCKS = [
    ("F1_Suzaku", 0.0, -300.0, 85.0, 0.0),
    ("F2_Daigokuden", 0.0, 700.0, 120.0, 90.0),
    ("F3_Shinsen", 800.0, -200.0, 100.0, 180.0),
    ("F4_Toji", 480.0, -3700.0, 110.0, 270.0),
]
BIRDS_PER_FLOCK = 12

n_obj = 0
for name, cx, cy, cz, heading in FLOCKS:
    for i in range(BIRDS_PER_FLOCK):
        # 群れの中心から水平 40m 以内・上下 8m 以内に散らす
        dx = random.uniform(-40.0, 40.0)
        dy = random.uniform(-40.0, 40.0)
        dz = random.uniform(-8.0, 8.0)
        # 群れの進行方向を中心に ±15 度、傾き ±8 度
        h = math.radians(heading + random.uniform(-15.0, 15.0))
        tilt = math.radians(random.uniform(-8.0, 8.0))
        s = random.uniform(0.8, 1.5)
        ob = bpy.data.objects.new("BRD_%s_%02d" % (name, i + 1), mesh)
        ob.location = (cx + dx, cy + dy, cz + dz)
        ob.rotation_euler = (tilt, 0.0, h)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n_obj += 1

print("BIRDS=%d FLOCKS=%d MESHES=1" % (n_obj, len(FLOCKS)), flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V77", flush=True)
