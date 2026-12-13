"""神泉苑の苑池の葦（部品v66、モデルv80）

使い方：
    blender --background heian_daidairi_detail_v79.blend \\
        --python build_refine_v80.py

モデルv79を開き、神泉苑の苑池の岸辺に葦の株を置いて
heian_daidairi_detail_v80.blend として保存する。

内容（2026-12-05）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E5「植生の作り分け」に関わる改善。苑池（部品v53で
  南寄りの一角に限った池、x 695〜905・y -415〜-205）の
  水際は、庭の地面と水面が直に接するだけで、岸辺の植生が
  なかった。池の岸辺に葦の株を並べる
- 葦は7枚の葉（高さ 0.95〜1.5m、外側に約10度傾ける）の束に
  2本のガマの穂（茶色の細い穂）を付けた形で、1つの共有メッ
  シュ（葉と穂で素材を分ける）で全株を作る。大きさ 0.8〜1.3
  倍、向きは乱数でばらつかせる（乱数種818）
- 置く場所は池の水際の外側（庭の地面の上、水際から約1.5m）。
  北岸（y=-203.5）・南岸（y=-416.5）・西岸（x=693.5）・
  東岸（x=906.5）に約8m間隔で並べる。法成橋の北側の石段
  （x=800付近）には置かない。中島は石の縁取りがあるため
  置かない。岸辺の堂・石灯籠・樹木・橋の1.5m以内にも置か
  ない（位置の照合で除外）
- 葦は水辺の植生で建物ではないため、朝庭・内裏南庭・宴の
  松原には触れない。常設の景観のため日常の画にも出る
- 新規分は新規コレクション COL_57_ExteriorRefine53、
  evidence=procedural_veg（E5 の扱いどおり）
"""

import bpy
import math
import random

from mathutils import Vector

SRC = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v79.blend"
DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v80.blend"

random.seed(818)

pond = bpy.data.objects["LM_SHINSENEN_Pond"]
FID = pond.get("facility_id", "")

# ---- 葦の共有メッシュ：7枚の葉の束＋2本の穂 ----
# 葉は下が広く上が細い板で、外側に約10度傾けて放射状に立てる。
# 穂は2本のいちばん高い葉の先に付ける茶色の細い直方体
verts = []
faces = []  # (verts_tuple, mat_index)
heights = (1.20, 1.45, 1.05, 1.35, 0.95, 1.50, 1.15)
for i in range(7):
    a = math.radians(i * (360.0 / 7.0) + 12.0)
    ca, sa = math.cos(a), math.sin(a)
    ta, tb = -sa, ca  # 接線方向（板の幅方向）
    h = heights[i]
    lean = math.tan(math.radians(10.0))
    w_bot, w_top = 0.035, 0.008
    r_top = lean * h
    b = len(verts)
    verts.append((-w_bot * ta, -w_bot * tb, 0.0))
    verts.append((w_bot * ta, w_bot * tb, 0.0))
    verts.append((r_top * ca + w_top * ta, r_top * sa + w_top * tb, h))
    verts.append((r_top * ca - w_top * ta, r_top * sa - w_top * tb, h))
    faces.append(((b, b + 1, b + 2, b + 3), 0))
# 穂：葉1（高さ1.45m）と葉5（高さ1.50m）の先端に立てる
for i, h in ((1, 1.45), (5, 1.50)):
    a = math.radians(i * (360.0 / 7.0) + 12.0)
    ca, sa = math.cos(a), math.sin(a)
    lean = math.tan(math.radians(10.0))
    cx, cy = lean * h * ca, lean * h * sa
    hw, hh = 0.03, 0.15  # 穂の半幅・半高さ
    b = len(verts)
    verts.append((cx - hw, cy - hw, h - hh))
    verts.append((cx + hw, cy - hw, h - hh))
    verts.append((cx + hw, cy + hw, h - hh))
    verts.append((cx - hw, cy + hw, h - hh))
    verts.append((cx - hw, cy - hw, h + hh))
    verts.append((cx + hw, cy - hw, h + hh))
    verts.append((cx + hw, cy + hw, h + hh))
    verts.append((cx - hw, cy + hw, h + hh))
    for f in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
              (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        faces.append((tuple(b + k for k in f), 1))

mesh = bpy.data.meshes.new("ReedClump")
mesh.from_pydata(verts, [], [f[0] for f in faces])
for poly, f in zip(mesh.polygons, faces):
    poly.material_index = f[1]
mesh.update()

mat_leaf = bpy.data.materials.get("MAT_ReedGreen")
if mat_leaf is None:
    mat_leaf = bpy.data.materials.new("MAT_ReedGreen")
    mat_leaf.use_nodes = True
    bsdf = mat_leaf.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.42, 0.50, 0.19, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
mat_head = bpy.data.materials.get("MAT_ReedHead")
if mat_head is None:
    mat_head = bpy.data.materials.new("MAT_ReedHead")
    mat_head.use_nodes = True
    bsdf = mat_head.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.32, 0.20, 0.10, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
mesh.materials.append(mat_leaf)
mesh.materials.append(mat_head)
print("REED_MESH verts=%d faces=%d" % (len(mesh.vertices), len(mesh.polygons)), flush=True)

# ---- 候補位置：池の水際の外側（庭の地面の上） ----
# 池の水面は x 695〜905・y -415〜-205（部品v53）。水際から約1.5m外側
def jittered(lo, hi, step):
    vals = []
    v = lo
    while v <= hi:
        vals.append(v + random.uniform(-2.5, 2.5))
        v += step
    return vals

candidates = []  # (x, y, edge)
for x in jittered(700.0, 900.0, 8.0):
    if abs(x - 800.0) < 4.0:  # 法成橋の北側の石段
        continue
    candidates.append((x, -203.5, "N"))
for x in jittered(700.0, 900.0, 8.0):
    candidates.append((x, -416.5, "S"))
for y in jittered(-410.0, -210.0, 8.0):
    candidates.append((693.5, y, "W"))
for y in jittered(-410.0, -210.0, 8.0):
    candidates.append((906.5, y, "E"))
print("CANDIDATES=%d" % len(candidates), flush=True)

# ---- 除外判定：岸辺の固い物の1.5m以内には置かない ----
# 世界座標のバウンディングボックスで判定する（絶対座標の頂点で
# 作られた物は location が (0,0,0) のため）。池そのものと庭の
# 地面は除外する
SKIP_PREFIX = ("LM_SHINSENEN_Pond", "LM_SHINSENEN_Garden_",
               "CITY_Ground", "GRASS_")

def world_bbox(ob):
    mw = ob.matrix_world
    corners = [mw @ Vector(c) for c in ob.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)

obstacles = []
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    if any(ob.name.startswith(s) for s in SKIP_PREFIX):
        continue
    near_shinsen = ob.name.startswith("LM_SHINSENEN_")
    if not near_shinsen:
        # 市街の物は神泉苑の区画内（x 640〜960・y -480〜-60）にある物だけ
        if not ob.name.startswith("CTY_"):
            continue
        lx, ly = ob.location.x, ob.location.y
        if not (640.0 < lx < 960.0 and -480.0 < ly < -60.0):
            continue
    x0, x1, y0, y1, z0, z1 = world_bbox(ob)
    if z1 < 0.05:  # 地面より低い物は無視
        continue
    obstacles.append((ob.name, x0, x1, y0, y1, z1))
print("OBSTACLES=%d" % len(obstacles), flush=True)

kept = []
skipped = []
for (x, y, edge) in candidates:
    hit = None
    for (name, x0, x1, y0, y1, z1) in obstacles:
        if x0 - 1.5 < x < x1 + 1.5 and y0 - 1.5 < y < y1 + 1.5:
            hit = name
            break
    if hit:
        skipped.append((x, y, edge, hit))
    else:
        kept.append((x, y, edge))
print("KEPT=%d SKIPPED=%d" % (len(kept), len(skipped)), flush=True)
for s in skipped:
    print("  SKIP x=%.1f y=%.1f %s (%s)" % s, flush=True)

# ---- 葦を置く ----
col = bpy.data.collections.new("COL_57_ExteriorRefine53")
bpy.context.scene.collection.children.link(col)

counts = {}
n_obj = 0
for (x, y, edge) in kept:
    counts[edge] = counts.get(edge, 0) + 1
    ob = bpy.data.objects.new("REED_%s_%03d" % (edge, counts[edge]), mesh)
    ob.location = (x, y, 0.06)  # 庭の地面の上面
    ob.rotation_euler = (0.0, 0.0, random.uniform(0.0, math.radians(360.0)))
    s = random.uniform(0.8, 1.3)
    ob.scale = (s, s, s)
    if FID:
        ob["facility_id"] = FID
    ob["evidence"] = "procedural_veg"
    col.objects.link(ob)
    n_obj += 1

print("REED=%d %s" % (n_obj, counts), flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V80", flush=True)
