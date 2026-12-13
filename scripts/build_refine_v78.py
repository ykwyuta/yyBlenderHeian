"""朱雀大路の柳の並木（部品v64、モデルv78）

使い方：
    blender --background heian_daidairi_detail_v77.blend \\
        --python build_refine_v78.py

モデルv77を開き、朱雀大路の街路樹を柳の形に差し替えて
heian_daidairi_detail_v78.blend として保存する。

内容（2026-12-05）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E5「植生の作り分け」の残件。朱雀大路の街路樹は柳とされる
  （確度B）が、市街レイヤー（v8）では汎用の塊状の樹（幹＋樹冠
  3段、20本・80オブジェクト）が置かれたままだった
- 柳は枝垂れの形（幹＋垂れ下がる裾状の樹冠＋上の小丘＋裾の下縁
  から垂れる枝の房12枚）で、1つの共有メッシュ（2素材）で全本を
  作る。幹は既存の MAT_TrunkBrown、葉は新規の黄緑 MAT_WillowGreen
- 既存の20本の位置（x=±50、y=-150〜-2490、260m間隔）はその
  まま柳に置き換え、間を65m間隔で補って両側の並木にする
  （候補74本のうち石橋の上などに当たる3本を除く）。樹木の
  位置は市街レイヤーの配置そのままで、建物・道路・側溝には
  手を入れない。古い汎用樹80オブジェクトは除去する（元の姿は
  v77に残る）。樹冠2・3段目は幹から x に ±1.24m ずらして置か
  れていたため、除去は帯（|x|<60）で拾う
- 朝庭・内裏南庭・宴の松原には触れない。常設の景観のため日常
  の画にも出る
- 新規分は新規コレクション COL_55_ExteriorRefine51、
  evidence=procedural_veg（E5 の扱いどおり）
"""

import bpy
import math
import random
import re

SRC = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v77.blend"
DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v78.blend"

random.seed(818)

def base(n):
    return re.sub(r"\.\d+$", "", n)

# ---- 既存の朱雀大路の街路樹（幹＋樹冠3段、20本・80オブジェクト） ----
# 注意：樹冠2・3段目は幹から x に ±1.24m ずらして置かれているため、
# x=±50 の完全一致では拾えない。帯（|x|<60）で拾う
old_trees = [ob for ob in bpy.data.objects
             if base(ob.name) in ("CITY_Tree_Trunk", "CITY_Tree_Canopy",
                                  "CITY_Tree_Canopy2", "CITY_Tree_Canopy3")
             and abs(ob.location.x) < 60.0
             and -2600 < ob.location.y < 0]
old_positions = sorted(set((round(ob.location.x), round(ob.location.y))
                           for ob in old_trees))
print("OLD_TREES=%d POSITIONS=%d" % (len(old_trees), len(old_positions)), flush=True)

# ---- 柳の共有メッシュ（幹＋垂れ下がる裾＋上の小丘、2素材） ----
verts = []
faces = []  # (tuple, mat_index)

# 幹：8角、z 0→3.6、r 0.34→0.22
for k, (z, r) in enumerate(((0.0, 0.34), (3.6, 0.22))):
    for i in range(8):
        a = math.radians(i * 45.0)
        verts.append((r * math.cos(a), r * math.sin(a), z))
verts.append((0.0, 0.0, 3.6))  # 16 幹の頂点キャップ中心
for i in range(8):
    j = (i + 1) % 8
    faces.append(((i, j, 8 + j, 8 + i), 0))
    faces.append(((16, 8 + j, 8 + i), 0))

# 裾（垂れ下がる樹冠）：12角、上が細く下が広い
rings = [(5.0, 0.7), (4.0, 2.2), (2.8, 3.0), (1.9, 3.2)]
ring_base = len(verts)
for (z, r) in rings:
    for i in range(12):
        a = math.radians(i * 30.0)
        verts.append((r * math.cos(a), r * math.sin(a), z))
verts.append((0.0, 0.0, 5.2))  # 裾の頂点中心
top_c = len(verts) - 1
for k in range(len(rings) - 1):
    a0 = ring_base + k * 12
    b0 = a0 + 12
    for i in range(12):
        j = (i + 1) % 12
        faces.append(((a0 + i, a0 + j, b0 + j, b0 + i), 1))
for i in range(12):
    j = (i + 1) % 12
    faces.append(((top_c, ring_base + j, ring_base + i), 1))

# 上の小丘：円錐、底 z=5.0 r=1.5、頂点 z=6.4
dome_base = len(verts)
for i in range(12):
    a = math.radians(i * 30.0)
    verts.append((1.5 * math.cos(a), 1.5 * math.sin(a), 5.0))
verts.append((0.0, 0.0, 6.4))
apex = len(verts) - 1
for i in range(12):
    j = (i + 1) % 12
    faces.append(((apex, dome_base + j, dome_base + i), 1))

# 垂れ下がる枝の房：裾の下縁から地面近くまで垂れる細い板12枚。
# 放射方向に立て、長さを3段階で変えて枝垂れらしくする
for i in range(12):
    a = math.radians(i * 30.0 + 15.0)
    ca, sa = math.cos(a), math.sin(a)
    # 接線方向の単位ベクトル（板の幅方向）
    ta, tb = -sa, ca
    w = 0.22
    z_top, r_top = 1.9, 3.15
    z_bot = 0.45 + 0.30 * (i % 3)
    r_bot = 3.45
    b = len(verts)
    verts.append((r_top * ca - w * ta, r_top * sa - w * tb, z_top))
    verts.append((r_top * ca + w * ta, r_top * sa + w * tb, z_top))
    verts.append((r_bot * ca + w * ta, r_bot * sa + w * tb, z_bot))
    verts.append((r_bot * ca - w * ta, r_bot * sa - w * tb, z_bot))
    faces.append(((b, b + 1, b + 2), 1))
    faces.append(((b, b + 2, b + 3), 1))

mesh = bpy.data.meshes.new("Willow")
mesh.from_pydata(verts, [], [f for f, _ in faces])
for poly, (_, mi) in zip(mesh.polygons, faces):
    poly.material_index = mi
mesh.update()

mat_trunk = bpy.data.materials.get("MAT_TrunkBrown")
mat_leaf = bpy.data.materials.get("MAT_WillowGreen")
if mat_leaf is None:
    mat_leaf = bpy.data.materials.new("MAT_WillowGreen")
    mat_leaf.use_nodes = True
    bsdf = mat_leaf.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.42, 0.52, 0.16, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
mesh.materials.append(mat_trunk)
mesh.materials.append(mat_leaf)
print("WILLOW_MESH verts=%d faces=%d" % (len(mesh.vertices), len(mesh.polygons)), flush=True)

# ---- 候補位置：既存20本の位置を含む65m間隔の格子 ----
candidates = []
for x in (-50.0, 50.0):
    for k in range(37):
        candidates.append((x, -150.0 - 65.0 * k))
print("CANDIDATES=%d" % len(candidates), flush=True)

# 除外判定：石橋の上（8m以内）と、幹に当たる固い物（4.5m以内）
SKIP_NAMES = ("CITY_Tree", "CITY_SuzakuDitch", "CITY_DitchPlank",
              "ROAD_", "CITY_Ground")
others = [ob for ob in bpy.data.objects
          if ob.type == 'MESH'
          and not any(ob.name.startswith(s) for s in SKIP_NAMES)]
skipped = []
kept = []
for (x, y) in candidates:
    reason = None
    for ob in others:
        dx = abs(ob.location.x - x)
        dy = abs(ob.location.y - y)
        if base(ob.name) == "CITY_DitchBridge" and dx < 8.0 and dy < 8.0:
            reason = "bridge"
            break
        if dx < 4.5 and dy < 4.5 and ob.dimensions.z > 0.5:
            reason = base(ob.name)
            break
    if reason:
        skipped.append((x, y, reason))
    else:
        kept.append((x, y))
print("KEPT=%d SKIPPED=%d" % (len(kept), len(skipped)), flush=True)
for s in skipped:
    print("  SKIP x=%s y=%s (%s)" % s, flush=True)

# ---- 古い汎用樹を除去し、柳を置く ----
for ob in old_trees:
    bpy.data.objects.remove(ob, do_unlink=True)

col = bpy.data.collections.new("COL_55_ExteriorRefine51")
bpy.context.scene.collection.children.link(col)

n_obj = 0
side_count = {"W": 0, "E": 0}
for (x, y) in kept:
    side = "W" if x < 0 else "E"
    side_count[side] += 1
    ob = bpy.data.objects.new("WLW_Suzaku_%s_%02d" % (side, side_count[side]), mesh)
    ob.location = (x, y, 0.0)
    ob.rotation_euler = (0.0, 0.0, random.uniform(0.0, math.radians(360.0)))
    s = random.uniform(0.9, 1.3)
    ob.scale = (s, s, s)
    ob["evidence"] = "procedural_veg"
    col.objects.link(ob)
    n_obj += 1

print("WILLOWS=%d REMOVED_OLD=%d" % (n_obj, len(old_trees)), flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V78", flush=True)
