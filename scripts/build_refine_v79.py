"""下草・路傍の草むら（部品v65、モデルv79）

使い方：
    blender --background heian_daidairi_detail_v78.blend \\
        --python build_refine_v79.py

モデルv78を開き、路傍と御溝水の土手の外側に草むらを置いて
heian_daidairi_detail_v79.blend として保存する。

内容（2026-12-05）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E5「植生の作り分け」の残件「下草・路傍：空地・塀の足元・
  河原に草むら」。E5 の残りの項目はこれだけだった（柳・左近
  の梅と右近の橘・宴の松原・田畑は実施済み）。E8・E9・E10
  には手をつけない。E9 は利用者の判断待ちの選択制のため対象外
- 草むらは6枚の葉の束（高さ 0.28〜0.45m）で、1つの共有メッ
  シュ（12面・新規素材 MAT_GrassRoadside のみ）で全株を作る。
  大きさ 0.8〜1.4 倍、向きは乱数でばらつかせる（乱数種818）
- 置く場所は2か所。朱雀大路の路肩（道路の端 x=±42 と側溝
  x=±46 の間の x=±44、y=-160〜-2480、約26m間隔）と、御溝
  水の土手の外側（水路の土手の外縁から約2.5m外側：東西
  x=±597、南 y=-15.5、北 y=1409.5、大内裏の四辺に沿って
  約26m間隔）。どちらも地面の上に直接置く
- 石橋の上（朱雀大路の側溝を渡る橋、y=-550・-1100・-1650・
  -2200 の前後14mは東西大路の幅にかかるため置かない）と、
  御溝水の石橋のある門の前（門の中心から8m以内）には置かない。
  南側の土手では朱雀大路と南北大路の上も除く。建物・塀・樹木・
  橋などの固い物の2m以内にも置かない（位置の照合で除外）
- 草むらは建物ではないため、朝庭・内裏南庭・宴の松原には
  触れない。常設の景観のため日常の画にも出る
- 新規分は新規コレクション COL_56_ExteriorRefine52、
  evidence=procedural_veg（E5 の扱いどおり）
"""

import bpy
import math
import random
import re

SRC = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v78.blend"
DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v79.blend"

random.seed(818)

def base(n):
    return re.sub(r"\.\d+$", "", n)

# ---- 草むらの共有メッシュ：6枚の葉の束 ----
# 葉は下が広く上が細い板で、外側に約15度傾けて放射状に立てる。
# 高さは葉ごとに変えて不揃いにする
verts = []
faces = []
for i in range(6):
    a = math.radians(i * 60.0 + 10.0)
    ca, sa = math.cos(a), math.sin(a)
    ta, tb = -sa, ca  # 接線方向（板の幅方向）
    h = (0.28, 0.36, 0.44, 0.31, 0.40, 0.34)[i]
    lean = math.tan(math.radians(15.0))
    w_bot, w_top = 0.06, 0.012
    r_top = lean * h
    b = len(verts)
    verts.append((-w_bot * ta, -w_bot * tb, 0.0))
    verts.append((w_bot * ta, w_bot * tb, 0.0))
    verts.append((r_top * ca + w_top * ta, r_top * sa + w_top * tb, h))
    verts.append((r_top * ca - w_top * ta, r_top * sa - w_top * tb, h))
    faces.append((b, b + 1, b + 2))
    faces.append((b, b + 2, b + 3))

mesh = bpy.data.meshes.new("GrassTuft")
mesh.from_pydata(verts, [], faces)
mesh.update()

mat = bpy.data.materials.get("MAT_GrassRoadside")
if mat is None:
    mat = bpy.data.materials.new("MAT_GrassRoadside")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.42, 0.50, 0.18, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
mesh.materials.append(mat)
print("GRASS_MESH verts=%d faces=%d" % (len(mesh.vertices), len(mesh.polygons)), flush=True)

# ---- 候補位置 ----
BRIDGE_Y = (-550.0, -1100.0, -1650.0, -2200.0)  # 朱雀大路の側溝の石橋
GATE_X = (-291.0, 0.0, 291.0)   # 南北の門の x
GATE_Y = (279.0, 558.0, 836.0)  # 東西の門の y

candidates = []  # (x, y, zone)

def jittered(lo, hi, step):
    vals = []
    v = lo
    while v <= hi:
        vals.append(v + random.uniform(-6.0, 6.0))
        v += step
    return vals

# 朱雀大路の路肩。側溝を渡る石橋のある東西大路（幅24m）の
# 前後14mは道路の上になるので置かない
for x in (-44.0, 44.0):
    for y in jittered(-2480.0, -160.0, 26.0):
        if any(abs(y - b) < 14.0 for b in BRIDGE_Y):
            continue
        candidates.append((x, y, "Suzaku"))
# 御溝水の土手の外側：東西
for x in (-597.0, 597.0):
    for y in jittered(12.0, 1382.0, 26.0):
        if any(abs(y - g) < 8.0 for g in GATE_Y):
            continue
        candidates.append((x, y, "MoatEW"))
# 御溝水の土手の外側：南北。南側は朱雀大路（x=±42、側溝±46）
# と南北大路（x=±574、幅20m）の上になる範囲を除く
for y in (-15.5, 1409.5):
    for x in jittered(-572.0, 572.0, 26.0):
        if any(abs(x - g) < 8.0 for g in GATE_X):
            continue
        if y < 0 and (abs(x) < 52.0 or abs(abs(x) - 574.0) < 12.0):
            continue
        candidates.append((x, y, "MoatNS"))
print("CANDIDATES=%d" % len(candidates), flush=True)

# ---- 除外判定：固い物の2m以内には置かない ----
SKIP_NAMES = ("CITY_Ground", "CITY_SuzakuDitch", "CITY_DitchPlank",
              "ROAD_", "ENV_Mizubori", "WLW_")
others = []
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    if any(ob.name.startswith(s) for s in SKIP_NAMES):
        continue
    if ob.dimensions.z < 0.3:
        continue
    # 候補のある帯の近くにある物だけ拾う
    x, y = ob.location.x, ob.location.y
    near = (abs(x) < 70.0 and -2600.0 < y < 0.0) or \
           (585.0 < abs(x) < 610.0 and -30.0 < y < 1430.0) or \
           (abs(x) < 610.0 and (-30.0 < y < 0.0 or 1395.0 < y < 1430.0))
    if near:
        others.append(ob)
print("NEAR_OBSTACLES=%d" % len(others), flush=True)

kept = []
skipped = []
for (x, y, zone) in candidates:
    hit = None
    for ob in others:
        if abs(ob.location.x - x) < 2.0 and abs(ob.location.y - y) < 2.0:
            hit = base(ob.name)
            break
    if hit:
        skipped.append((x, y, zone, hit))
    else:
        kept.append((x, y, zone))
print("KEPT=%d SKIPPED=%d" % (len(kept), len(skipped)), flush=True)
for s in skipped[:20]:
    print("  SKIP x=%.1f y=%.1f %s (%s)" % s, flush=True)

# ---- 草むらを置く ----
col = bpy.data.collections.new("COL_56_ExteriorRefine52")
bpy.context.scene.collection.children.link(col)

counts = {}
n_obj = 0
for (x, y, zone) in kept:
    counts[zone] = counts.get(zone, 0) + 1
    ob = bpy.data.objects.new("GRASS_%s_%03d" % (zone, counts[zone]), mesh)
    ob.location = (x, y, 0.0)
    ob.rotation_euler = (0.0, 0.0, random.uniform(0.0, math.radians(360.0)))
    s = random.uniform(0.8, 1.4)
    ob.scale = (s, s, s)
    ob["evidence"] = "procedural_veg"
    col.objects.link(ob)
    n_obj += 1

print("GRASS=%d %s" % (n_obj, counts), flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V79", flush=True)
