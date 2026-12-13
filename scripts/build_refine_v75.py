"""宴の松原の松林化（部品v61、モデルv75）

使い方：
    blender --background heian_daidairi_detail_v74.blend \
        --python build_refine_v75.py

モデルv74を開き、宴の松原（EN_MATSUBARA、中心 (-310, 820)、
200m×300mの砂地）に松を16本足して
heian_daidairi_detail_v75.blend として保存する。

内容（2026-12-04）：
- 利用者の提案 docs/proposal/01_non-building-enrichment.md
  の E5「植生の作り分け」の残件。宴の松原は v5 以来ずっと
  松14本だけで、提案書 E5 は「松14本（v5）を密度の高い
  松林に」としている。松を16本足して計30本の松林にする
- 松は建物ではないため、朝庭・南庭・宴の松原に建物を
  足さないという方針に反しない。広場の地面（EN_Ground）
  や既存の松14本には手を入れない
- 新しい松は既存の松とまったく同じ作り（幹1本＋樹冠2段）
  で、既存のメッシュ（幹 Cylinder.1176、樹冠 Icosphere）
  と素材（MAT_TrunkBrown / MAT_PineGreen）を共有する。
  新規メッシュ・新規素材は作らない
- 樹冠の高さは既存の松と同じ比例（幹中心 z の 2.637倍と
  3.637倍）で置く。大きさは 0.85〜1.2 倍、向きは乱数で
  ばらつかせる（乱数種 818、プロジェクトの慣例どおり）
- 配置は広場の内側（x -400..-220、y 680..960）で、既存
  の松と新しい松どうしから 14m 以上離す。広場の中に
  建物はなく、他のオブジェクトと重ならない
- 新規分は新規コレクション COL_52_ExteriorRefine48、
  evidence=procedural_veg。facility_id=EN_MATSUBARA
"""
import bpy
import random

SRC = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v74.blend"
DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v75.blend"

# --- collection -------------------------------------------------------
col = bpy.data.collections.get("COL_52_ExteriorRefine48")
if col is None:
    col = bpy.data.collections.new("COL_52_ExteriorRefine48")
    bpy.context.scene.collection.children.link(col)

# --- reuse the existing pine meshes (no new mesh data) -----------------
trunk0 = bpy.data.objects.get("EN_Pine_Trunk")
crown0 = bpy.data.objects.get("EN_Pine_Crown.001")
if trunk0 is None or crown0 is None:
    raise RuntimeError("existing pine objects not found")
TRUNK_MESH = trunk0.data
CROWN_MESH = crown0.data
print("TRUNK_MESH=%s CROWN_MESH=%s" % (TRUNK_MESH.name, CROWN_MESH.name),
      flush=True)

# --- placement ---------------------------------------------------------
# EN_Ground plate: centre (-310, 820), 200 x 300, top z = 0.25
GROUND_TOP = 0.25
X0, X1 = -400.0, -220.0
Y0, Y1 = 680.0, 960.0
MIN_DIST = 14.0
N_NEW = 16

existing = [(o.location.x, o.location.y)
            for o in bpy.data.objects
            if o.name.startswith("EN_Pine_Trunk")]
print("EXISTING_PINES=%d" % len(existing), flush=True)

rng = random.Random(818)
spots = []
tries = 0
while len(spots) < N_NEW and tries < 20000:
    tries += 1
    x = rng.uniform(X0, X1)
    y = rng.uniform(Y0, Y1)
    if all((x - px) ** 2 + (y - py) ** 2 >= MIN_DIST ** 2
           for px, py in existing + spots):
        spots.append((x, y))
print("SPOTS=%d tries=%d" % (len(spots), tries), flush=True)
if len(spots) < N_NEW:
    raise RuntimeError("could only place %d pines" % len(spots))

# --- build the new pines ----------------------------------------------
n_obj = 0
for i, (x, y) in enumerate(spots):
    n = 15 + i
    s = rng.uniform(0.85, 1.2)
    rot = rng.uniform(0, 6.2831853)
    sink = rng.uniform(0, 0.15)
    tz = GROUND_TOP + 1.24 * s - sink

    trunk = bpy.data.objects.new("MATSUBARA_Pine_Trunk_%02d" % n,
                                 TRUNK_MESH)
    trunk.location = (x, y, tz)
    trunk.rotation_euler = (0.0, 0.0, rot)
    trunk.scale = (s, s, s)
    trunk["facility_id"] = "EN_MATSUBARA"
    trunk["evidence"] = "procedural_veg"
    col.objects.link(trunk)
    n_obj += 1

    for suffix, mult in (("A", 2.637), ("B", 3.637)):
        cr = bpy.data.objects.new(
            "MATSUBARA_Pine_Crown%s_%02d" % (suffix, n), CROWN_MESH)
        cr.location = (x, y, tz * mult)
        cr.rotation_euler = (0.0, 0.0, rot + rng.uniform(-0.3, 0.3))
        cr.scale = (s, s, s)
        cr["facility_id"] = "EN_MATSUBARA"
        cr["evidence"] = "procedural_veg"
        col.objects.link(cr)
        n_obj += 1

print("PINES_ADDED=%d OBJECTS_ADDED=%d" % (len(spots), n_obj), flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V75", flush=True)
