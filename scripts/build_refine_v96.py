"""地面の微地形と質感：大路の道の縁の縁石（部品v82、モデルv96）

使い方：
    blender --background heian_daidairi_detail_v95.blend \\
        --python build_refine_v96.py

モデルv95を開き、大路の縁石を足して
heian_daidairi_detail_v96.blend として保存する。

内容（2026-12-07）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E4「地面の微地形と質感」の残件「道の縁」。朱雀大路の
  縁石は部品v78で実施済みだが、ほかの大路（東西の大路7本
  CITY_AveEW1〜7、幅24m／南北の大路8本 CITY_AveNS系、
  幅20m）は路面の板の縁が無地のままだった。E8・E10は
  未着手、E9は利用者の判断待ちのため対象外。北高南低の
  傾斜は全オブジェクトのZを動かす大きな変更になるため
  提案の留保どおり触れていない
- 各大路の両縁（路面の端から0.6m外側を中心）に幅0.9m・
  長さ約3.9m・上面z=0.20〜0.28の縁石を並べる（乱数種818、
  確度D）。素材は部品v78の MAT_RoadEdgeStone／
  MAT_RoadEdgeStoneDark を石ごとに割り当てる
- 大路同士の交差部（朱雀大路との交差を含む）と、
  ランドマーク（羅城門・東市・西市・東寺・西寺・神泉苑）
  の平面範囲では、通り抜けと建物を塞がないよう空ける。
  南北の大路のうち大内裏の南端に接する2本（x=±574）は
  y>-40 の区間にも置かない
- 縁石は1メッシュにまとめるため新規オブジェクトは1件
  だけ。新規コレクション COL_73_ExteriorRefine69、
  evidence=procedural_env。建物ではないため、朝庭・
  内裏南庭・宴の松原には触れない。常設の景観のため
  日常の画にも出る
"""

import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v96.blend"

random.seed(818)

city = bpy.data.collections.get("COL_70_City")
ew = sorted([o for o in city.objects if o.name.startswith("CITY_AveEW")],
            key=lambda o: o.location.y)
ns = sorted([o for o in city.objects if o.name.startswith("CITY_AveNS")],
            key=lambda o: o.location.x)
print("EW=%d NS=%d" % (len(ew), len(ns)), flush=True)
assert len(ew) == 7 and len(ns) == 8, "avenues missing"

# ランドマークの平面範囲（縁石を置かない）
rects = []
for o in city.objects:
    if not o.name.startswith("LM_"):
        continue
    xs, ys = [], []
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        xs.append(w.x)
        ys.append(w.y)
    rects.append((min(xs) - 2.0, max(xs) + 2.0,
                  min(ys) - 2.0, max(ys) + 2.0))


def blocked(x, y):
    for x0, x1, y0, y1 in rects:
        if x0 <= x <= x1 and y0 <= y <= y1:
            return True
    return False


mat_light = bpy.data.materials["MAT_RoadEdgeStone"]
mat_dark = bpy.data.materials["MAT_RoadEdgeStoneDark"]

col = bpy.data.collections.new("COL_73_ExteriorRefine69")
bpy.context.scene.collection.children.link(col)

verts, faces, mat_idx = [], [], []
stones = 0
skipped = 0


def add_stone(cx, cy, dx, dy):
    """中心(cx,cy)、長さ方向の半分(dx,dy)の縁石を1個足す。"""
    global stones
    # 長さ方向に直交する幅方向（半幅0.45m）
    length = (dx * dx + dy * dy) ** 0.5
    wx, wy = -dy / length * 0.45, dx / length * 0.45
    z_top = random.uniform(0.20, 0.28)
    z_bot = -0.05
    base = len(verts)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        verts.append((cx + sx * dx + sy * wx,
                      cy + sx * dy + sy * wy, z_bot))
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        verts.append((cx + sx * dx + sy * wx,
                      cy + sx * dy + sy * wy, z_top))
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    dark = 1 if random.random() < 0.4 else 0
    for q in quads:
        faces.append(tuple(base + i for i in q))
        mat_idx.append(dark)
    stones += 1


STEP = 4.25       # 石の長さ約3.9m＋間隔約0.35m
HALF_LEN = 1.95

# 東西の大路（両縁は y = 中心 ± (12+0.6)）
for ave in ew:
    cy = ave.location.y
    x0 = ave.location.x - ave.dimensions.x / 2.0 + 2.0
    x1 = ave.location.x + ave.dimensions.x / 2.0 - 2.0
    for side in (-12.6, 12.6):
        x = x0
        while x < x1:
            cx = x + HALF_LEN
            # 朱雀大路（幅84m）と南北の大路（幅20m）との交差部
            cross = abs(cx) < 50.0 or any(
                abs(cx - a.location.x) < 16.0 for a in ns)
            if cross or blocked(cx, cy + side):
                skipped += 1
            else:
                add_stone(cx, cy + side, HALF_LEN, 0.0)
            x += STEP

# 南北の大路（両縁は x = 中心 ± (10+0.6)）
for ave in ns:
    cx0 = ave.location.x
    y0 = ave.location.y - ave.dimensions.y / 2.0 + 2.0
    y1 = ave.location.y + ave.dimensions.y / 2.0 - 2.0
    for side in (-10.6, 10.6):
        y = y0
        while y < y1:
            cy = y + HALF_LEN
            cross = any(abs(cy - a.location.y) < 18.0 for a in ew)
            near_daidairi = abs(cx0) < 600.0 and cy > -40.0
            if cross or near_daidairi or blocked(cx0 + side, cy):
                skipped += 1
            else:
                add_stone(cx0 + side, cy, 0.0, HALF_LEN)
            y += STEP

mesh = bpy.data.meshes.new("AvenueEdgeStones")
mesh.from_pydata(verts, [], faces)
mesh.update()
mesh.materials.append(mat_light)
mesh.materials.append(mat_dark)
for poly, mi in zip(mesh.polygons, mat_idx):
    poly.material_index = mi
ob = bpy.data.objects.new("ROAD_AvenueEdgeStones", mesh)
ob["evidence"] = "procedural_env"
col.objects.link(ob)

print("STONES=%d SKIPPED=%d VERTS=%d OBJECTS=%d"
      % (stones, skipped, len(verts), len(col.objects)), flush=True)
assert len(col.objects) == 1 and stones > 15000, "edge stones missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V96", flush=True)
