"""朱雀大路の轍と水たまり（部品v70、モデルv84）

使い方：
    blender --background heian_daidairi_detail_v83.blend \\
        --python build_refine_v84.py

モデルv83を開き、朱雀大路の路面に牛車の轍と水たまりを置いて
heian_daidairi_detail_v84.blend として保存する。

内容（2026-12-06）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E6「生活の気配（人以外）」の残件。炊煙（v82）・干し物
  （v83）・鳥（v77）は済み。筏と小舟・轍と水たまり・夜の灯り
  は利用者の環境・植生レイヤー（v22）にはあるが、この
  大内裏モデルの系譜にはまだ無かった。この回は轍と水たまり
  だけを扱い、筏と小舟・夜の灯りは後の回に残す
- 筏と小舟はこの回では扱わない：提案の置き場所は堀川の筏と
  河原の小舟だが、この系譜には鴨川・桂川・堀川運河の水面が
  まだ無く（v81で堀川運河は東市・西市の屋台列と干渉するため
  見送り済み）、置く水面が無いため
- 夜の灯りもこの回では扱わない：市街の石灯籠（187基）は火袋が
  石の無垢の箱で、中に火を入れても隠れて見えないため、灯籠の
  形を変える別案が必要。後の回で検討する
- 轍：牛車の通る往復2車線。輪距は模型の牛車（CITY_Cart1〜3、
  車輪の中心間 2.16m）に合わせ、東行き車線の中心 x=+16m・
  西行き車線の中心 x=-18mとして、轍は x=14.92/17.08/
  -19.08/-16.92 の4本。Cart1（x=16）とCart2（x=-18）の
  車輪はちょうど轍の上に来る（Cart3 は x=14 で片輪のみ重
  なる）。幅0.35m・厚さ0.02mの暗い帯を y=-3820〜-40
  （長さ3780m）に通す。朱雀大路（CITY_SuzakuRoad、x=±42、
  y=-3850〜0）の路面の上。側溝（x=±46）・路肩の草（x=±44）
  ・柳（x=±50）にはかからない。朱雀門の基壇の手前（y=-40）
  で止める。道路は上面 z=0.05 の薄い箱のため、轍の上面は
  z=0.07、水たまりは z=0.075 に置く（初版は z=0.02 に置いて
  道路の中に埋もれて描画に見えなかったため直した）
- 水たまり：雨上がりの路面の水たまり。楕円の薄い板（z=0.075、
  轍の上面0.07より少し上）で、長径1.2〜3.2m。
  道路を24区間に分け、1区間に1つずつ、x は -38〜+38mで
  乱数（乱数種818）。路面上の他の物と重ならないことを
  2Dバウンディングボックスで照合する
- 轍は新規素材 MAT_Rut（暗い茶灰色）、水たまりは新規素材
  MAT_Puddle（暗い青灰色、Roughness 0.12で空を少し映す）。
  轍は1つのメッシュ、水たまりは1つのメッシュを全個で共有
  するため新規メッシュは2つだけ
- 建物ではないため、朝庭・内裏南庭・宴の松原には触れない。
  E8・E9・E10には手をつけていない。E9は利用者の判断待ちの
  選択制のため対象外とした
- 新規分は新規コレクション COL_61_ExteriorRefine57、
  evidence=procedural_life（E6 の扱いどおり）
"""

import bpy
import math
import mathutils
import random

SRC = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v83.blend"
DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v84.blend"

random.seed(818)

# ---- 共有メッシュ（from_pydata のみ。bpy.ops は使わない） ----
def get_mat(name, color, roughness):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


mat_rut = get_mat("MAT_Rut", (0.10, 0.08, 0.055), 1.0)
mat_puddle = get_mat("MAT_Puddle", (0.16, 0.19, 0.22), 0.12)

# 轍：0.35 x 3780 x 0.02 の薄い直方体、原点は中心
verts = []
for dx in (-0.175, 0.175):
    for dy in (-1890.0, 1890.0):
        for dz in (-0.01, 0.01):
            verts.append((dx, dy, dz))
quads = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
         (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
mesh_rut = bpy.data.meshes.new("RutStrip")
mesh_rut.from_pydata(verts, [], list(quads))
mesh_rut.materials.append(mat_rut)
mesh_rut.update()
print("RUT_MESH verts=%d faces=%d" % (len(mesh_rut.vertices), len(mesh_rut.polygons)), flush=True)

# 水たまり：半径1mの20角形の平らな円板（上面向き、z=0）
NSEG = 20
verts = [(math.cos(2.0 * math.pi * j / NSEG), math.sin(2.0 * math.pi * j / NSEG), 0.0)
         for j in range(NSEG)]
mesh_puddle = bpy.data.meshes.new("PuddleDisc")
mesh_puddle.from_pydata(verts, [], [tuple(range(NSEG))])
mesh_puddle.materials.append(mat_puddle)
mesh_puddle.update()
print("PUDDLE_MESH verts=%d faces=%d" % (len(mesh_puddle.vertices), len(mesh_puddle.polygons)), flush=True)

# ---- 朱雀大路の路面上のブロッカーを集める ----
# ワールド座標のバウンディングボックスで判定する（原点が (0,0) に
# ある大きなメッシュがあるため location+dimensions ではだめ）。
# 地面の高さ（z 0〜0.1）にかかる物だけを対象にする
road = bpy.data.objects.get("CITY_SuzakuRoad")
assert road is not None, "CITY_SuzakuRoad not found"
print("ROAD loc=%s dim=%s" % (tuple(round(v, 1) for v in road.location),
                              tuple(round(v, 1) for v in road.dimensions)), flush=True)


def world_bbox2d(ob):
    mw = ob.matrix_world
    xs, ys = [], []
    for c in ob.bound_box:
        v = mw @ mathutils.Vector(c)
        xs.append(v.x)
        ys.append(v.y)
    return min(xs), max(xs), min(ys), max(ys)


def world_zrange(ob):
    mw = ob.matrix_world
    zs = [(mw @ mathutils.Vector(c)).z for c in ob.bound_box]
    return min(zs), max(zs)


blockers = []
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    nm = ob.name
    if nm.startswith("CITY_SuzakuRoad") or nm.startswith("CITY_SuzakuDitch"):
        continue
    z0, z1 = world_zrange(ob)
    if z1 < 0.0 or z0 > 0.1:
        continue
    x0, x1, y0, y1 = world_bbox2d(ob)
    if x1 < -42.0 or x0 > 42.0 or y1 < -3850.0 or y0 > 0.0:
        continue
    if x1 - x0 < 0.05 and y1 - y0 < 0.05:
        continue
    blockers.append((nm, x0, x1, y0, y1))
print("ROAD_BLOCKERS=%d" % len(blockers), flush=True)
for b in blockers[:20]:
    print("  BLOCKER %s x %.1f..%.1f y %.1f..%.1f" % b, flush=True)


def overlaps(x0, x1, y0, y1, margin=0.3):
    for (nm, bx0, bx1, by0, by1) in blockers:
        if (x0 - margin < bx1 and x1 + margin > bx0 and
                y0 - margin < by1 and y1 + margin > by0):
            return nm
    return None


col = bpy.data.collections.new("COL_61_ExteriorRefine57")
bpy.context.scene.collection.children.link(col)

# ---- 轍 4本 ----
RUT_X = (14.92, 17.08, -19.08, -16.92)
RUT_Y_CENTER = -1930.0
for i, rx in enumerate(RUT_X):
    ob = bpy.data.objects.new("RUT_Suzaku_%d" % (i + 1), mesh_rut)
    ob.location = (rx, RUT_Y_CENTER, 0.06)
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
print("RUTS=4", flush=True)

# ---- 水たまり 24個 ----
# y=-3800〜-60 を24区間に分け、1区間に1つ。x は -38〜+38 で乱数
N_PUDDLES = 24
placed = []
skipped = 0
y0, y1 = -3800.0, -60.0
seg = (y1 - y0) / N_PUDDLES
for i in range(N_PUDDLES):
    cy = y0 + seg * (i + 0.5) + random.uniform(-40.0, 40.0)
    chosen = None
    for _try in range(12):
        cx = random.uniform(-38.0, 38.0)
        rx = random.uniform(1.2, 3.2)
        ry = random.uniform(0.8, 2.0)
        hit = overlaps(cx - rx, cx + rx, cy - ry, cy + ry)
        if hit is None:
            chosen = (cx, cy, rx, ry)
            break
    if chosen is None:
        skipped += 1
        print("SKIP puddle segment %d (y=%.1f)" % (i, cy), flush=True)
        continue
    cx, cy, rx, ry = chosen
    ob = bpy.data.objects.new("PUDDLE_Suzaku_%02d" % (i + 1), mesh_puddle)
    ob.location = (cx, cy, 0.075)
    ob.scale = (rx, ry, 1.0)
    ob.rotation_euler = (0.0, 0.0, random.uniform(0.0, math.pi))
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    placed.append((cx, cy, rx, ry))
    print("PLACED PUDDLE at (%.1f, %.1f) r=%.1fx%.1f" % (cx, cy, rx, ry), flush=True)

n_obj = len(col.objects)
print("PUDDLES=%d SKIPPED=%d OBJECTS=%d" % (len(placed), skipped, n_obj), flush=True)
assert len(placed) >= 20, "placed %d puddles, too few" % len(placed)
ys = [p[1] for p in placed]
xs = [p[0] for p in placed]
print("PLACED X %.1f..%.1f Y %.1f..%.1f" % (min(xs), max(xs), min(ys), max(ys)), flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V84", flush=True)
