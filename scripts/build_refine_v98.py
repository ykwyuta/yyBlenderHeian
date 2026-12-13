"""大路の路肩の草むら（部品v84、モデルv98）

使い方：
    blender --background heian_daidairi_detail_v97.blend \\
        --python build_refine_v98.py

モデルv97を開き、朱雀大路以外の大路の路肩に草むらを足して
heian_daidairi_detail_v98.blend として保存する。

内容（2026-12-07）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE4「地面の微地形と質感」の「路肩の草」。朱雀大路の路肩は
  部品v65（モデルv79）で実施済みだが、ほかの大路（東西の
  大路7本、幅24m／南北の大路8本、幅20m）は縁石（部品v82）・
  轍と水たまり（部品v83）が入っただけで、路肩は無地のまま
  だった。E8・E10は未着手、E9は利用者の判断待ちのため対象外。
  北高南低の傾斜は全オブジェクトのZを動かす大きな変更になる
  ため提案の留保どおり触れていない
- 草むらは14枚の葉の束（高さ0.45〜0.8m、部品v80と同じ作り）
  を、大路の両縁の縁石の外側0.9〜1.6mに約6.5m間隔・
  採用率0.8で置く（乱数種818、確度D）。素材は部品v65の
  MAT_GrassRoadside と部品v80の MAT_TsuijiGrassDry の2色を
  株ごとに割り当てる
- 大路同士の交差部（朱雀大路との交差を含む）とランドマーク
  （羅城門・東市・西市・東寺・西寺・神泉苑）の平面範囲、
  建物・塀・樹木など既存物の平面範囲にかかる位置には置かない。
  南北の大路のうち大内裏の南端に接する2本（x=±574）は
  y>-60の区間にも置かない（部品v82・v83と同じ）
- 草むらは1メッシュにまとめるため新規オブジェクトは1件だけ。
  新規コレクション COL_75_ExteriorRefine71、
  evidence=procedural_veg（部品v65の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。常設の
  景観のため日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v98.blend"

random.seed(818)


def bbox(ob):
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [v.x for v in bb]
    ys = [v.y for v in bb]
    zs = [v.z for v in bb]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


city = bpy.data.collections.get("COL_70_City")
ew = sorted([o for o in city.objects
             if o.name.startswith("CITY_AveEW") and "Tree" not in o.name],
            key=lambda o: o.location.y)
ns = sorted([o for o in city.objects
             if o.name.startswith("CITY_AveNS") and "Tree" not in o.name],
            key=lambda o: o.location.x)
print("EW=%d NS=%d" % (len(ew), len(ns)), flush=True)
assert len(ew) == 7 and len(ns) == 8, "avenues missing"

# ランドマークの平面範囲（草を置かない）
rects = []
for o in city.objects:
    if not o.name.startswith("LM_"):
        continue
    x0, x1, y0, y1, z0, z1 = bbox(o)
    rects.append((x0 - 2.0, x1 + 2.0, y0 - 2.0, y1 + 2.0))


def in_rects(x, y):
    for x0, x1, y0, y1 in rects:
        if x0 <= x <= x1 and y0 <= y <= y1:
            return True
    return False


# 既存物の平面範囲を格子に入れ、草が建物・塀・樹木に
# かからないようにする。地面・道路・既存の草・轍・水たまり・
# 縁石などの薄い物は障害物にしない（部品v80と同じ照合）
CELL = 20.0
grid = {}
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    if ob.name.startswith(("GRASS_", "RUT_", "PUDDLE_")):
        continue
    x0, x1, y0, y1, z0, z1 = bbox(ob)
    if z1 < 0.35 or z0 > 1.5:
        continue
    if (x1 - x0) > 60.0 and (y1 - y0) > 60.0:
        continue
    for gx in range(int(x0 // CELL), int(x1 // CELL) + 1):
        for gy in range(int(y0 // CELL), int(y1 // CELL) + 1):
            grid.setdefault((gx, gy), []).append((x0, x1, y0, y1))


def blocked(x, y, margin=0.45):
    for x0, x1, y0, y1 in grid.get((int(x // CELL), int(y // CELL)), ()):
        if x0 - margin < x < x1 + margin and y0 - margin < y < y1 + margin:
            return True
    return False


mat_green = bpy.data.materials["MAT_GrassRoadside"]
mat_dry = bpy.data.materials["MAT_TsuijiGrassDry"]

col = bpy.data.collections.new("COL_75_ExteriorRefine71")
bpy.context.scene.collection.children.link(col)

verts, faces, mat_idx = [], [], []
tufts = 0
skipped = 0


def add_tuft(x, y):
    global tufts
    dry = 1 if random.random() < 0.28 else 0
    for i in range(14):
        a = random.uniform(0.0, 2.0 * math.pi)
        ca, sa = math.cos(a), math.sin(a)
        ta, tb = -sa, ca
        r0 = random.uniform(0.0, 0.55)
        bx, by = x + r0 * ca, y + r0 * sa
        h = random.uniform(0.45, 0.8)
        lean = random.uniform(0.15, 0.32) * h
        w_bot, w_top = 0.055, 0.010
        base = len(verts)
        verts.append((bx - w_bot * ta, by - w_bot * tb, 0.01))
        verts.append((bx + w_bot * ta, by + w_bot * tb, 0.01))
        verts.append((bx + lean * ca + w_top * ta,
                      by + lean * sa + w_top * tb, 0.01 + h))
        verts.append((bx + lean * ca - w_top * ta,
                      by + lean * sa - w_top * tb, 0.01 + h))
        faces.append((base, base + 1, base + 2))
        faces.append((base, base + 2, base + 3))
        mat_idx.extend((dry, dry))
    tufts += 1


SPACING = 6.5
ADOPT = 0.8

# 東西の大路（幅24m、路肩は中心から±(12+0.9〜1.6)m）
for ave in ew:
    cy = ave.location.y
    x_lo = ave.location.x - ave.dimensions.x / 2.0 + 6.0
    x_hi = ave.location.x + ave.dimensions.x / 2.0 - 6.0
    n = int((x_hi - x_lo) // SPACING)
    for i in range(n + 1):
        x = x_lo + SPACING * i + random.uniform(-2.2, 2.2)
        if abs(x) < 52.0:  # 朱雀大路との交差部
            continue
        if any(abs(x - a.location.x) < 15.0 for a in ns):
            continue
        for side in (-1.0, 1.0):
            if random.random() > ADOPT:
                continue
            y = cy + side * (12.0 + random.uniform(0.9, 1.6))
            if in_rects(x, y) or blocked(x, y):
                skipped += 1
                continue
            add_tuft(x, y)

# 南北の大路（幅20m、路肩は中心から±(10+0.9〜1.6)m）
for ave in ns:
    cx = ave.location.x
    y_lo = ave.location.y - ave.dimensions.y / 2.0 + 6.0
    y_hi = ave.location.y + ave.dimensions.y / 2.0 - 6.0
    if abs(cx) < 600.0:
        y_hi = min(y_hi, -60.0)  # 大内裏の南端の手前で止める
    n = int((y_hi - y_lo) // SPACING)
    for i in range(n + 1):
        y = y_lo + SPACING * i + random.uniform(-2.2, 2.2)
        if any(abs(y - a.location.y) < 17.0 for a in ew):
            continue
        for side in (-1.0, 1.0):
            if random.random() > ADOPT:
                continue
            x = cx + side * (10.0 + random.uniform(0.9, 1.6))
            if in_rects(x, y) or blocked(x, y):
                skipped += 1
                continue
            add_tuft(x, y)

mesh = bpy.data.meshes.new("AvenueGrass")
mesh.from_pydata(verts, [], faces)
mesh.update()
mesh.materials.append(mat_green)
mesh.materials.append(mat_dry)
for poly, mi in zip(mesh.polygons, mat_idx):
    poly.material_index = mi
ob = bpy.data.objects.new("GRASS_Avenues", mesh)
ob["evidence"] = "procedural_veg"
col.objects.link(ob)

print("TUFTS=%d SKIPPED=%d VERTS=%d OBJECTS=%d"
      % (tufts, skipped, len(verts), len(col.objects)), flush=True)
assert len(col.objects) == 1 and tufts > 5000, "avenue grass missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V98", flush=True)
