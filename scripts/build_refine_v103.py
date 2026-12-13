"""小路の道の縁の縁石（部品v89、モデルv103）

使い方：
    blender --background heian_daidairi_detail_v102.blend \\
        --python build_refine_v103.py

モデルv102を開き、小路の路面の両縁に縁石を足して
heian_daidairi_detail_v103.blend として保存する。

内容（2026-12-08）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE4「地面の微地形と質感」の「道の縁」。朱雀大路
  （部品v78）とほかの大路（部品v82）は縁石まで入ったが、
  小路は路面（部品v86）・路肩の草（部品v87）・轍と
  水たまり（部品v88）が入っても路面の縁が無地のまま
  だった。E8・E10は未着手、E9は利用者の判断待ちのため
  対象外。北高南低の傾斜は全オブジェクトのZを動かす
  大きな変更になるため提案の留保どおり触れていない
- 縁石は幅9mの路面の両縁、中心から±4.8mの位置に
  幅0.6m・長さ約6.2m・上面z=0.15〜0.21の石を約6.65m
  間隔で並べた（乱数種818、確度D。素材は部品v78の
  MAT_RoadEdgeStone／MAT_RoadEdgeStoneDarkを石ごとに
  割り当て）。路肩の草（中心から4.75〜5.35m）とは
  一部重なるが、石の間や脇から草が出る形になる
- 大路・朱雀大路・小路同士の交差部、ランドマーク
  （羅城門・東市・西市・東寺・西寺・神泉苑）の平面範囲、
  建物・塀・樹木など既存物の平面範囲、大内裏の範囲
  （|x|<600、y>-10）にかかる石は置かない
- 縁石は1メッシュにまとめるため新規オブジェクトは
  1件だけ。新規コレクションCOL_80_ExteriorRefine76、
  evidence=procedural_env（部品v82と同じ扱い）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v103.blend"

random.seed(818)


def bbox(ob):
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [v.x for v in bb]
    ys = [v.y for v in bb]
    zs = [v.z for v in bb]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


city = bpy.data.collections.get("COL_70_City")

# ランドマークの平面範囲（縁石を置かない）
rects = []
for o in city.objects:
    if not o.name.startswith("LM_"):
        continue
    x0, x1, y0, y1, z0, z1 = bbox(o)
    rects.append((x0 - 2.0, x1 + 2.0, y0 - 2.0, y1 + 2.0))


def rect_hit(x0, x1, y0, y1):
    for a0, a1, b0, b1 in rects:
        if x0 < a1 and x1 > a0 and y0 < b1 and y1 > b0:
            return True
    return False


# 既存物の平面範囲を格子に入れる。地面・道路・草・轍・
# 水たまり・縁石・側溝などの薄い物は障害物にしない
# （部品v86〜v88と同じ照合）
CELL = 20.0
grid = {}
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    if ob.name.startswith(("GRASS_", "RUT_", "PUDDLE_", "DITCH_")):
        continue
    x0, x1, y0, y1, z0, z1 = bbox(ob)
    if z1 < 0.35 or z0 > 1.5:
        continue
    if (x1 - x0) > 60.0 and (y1 - y0) > 60.0:
        continue
    for gx in range(int(x0 // CELL), int(x1 // CELL) + 1):
        for gy in range(int(y0 // CELL), int(y1 // CELL) + 1):
            grid.setdefault((gx, gy), []).append((x0, x1, y0, y1))


def blocked(x0, x1, y0, y1, margin=0.2):
    seen = set()
    for gx in range(int(x0 // CELL), int(x1 // CELL) + 1):
        for gy in range(int(y0 // CELL), int(y1 // CELL) + 1):
            for r in grid.get((gx, gy), ()):
                if r in seen:
                    continue
                seen.add(r)
                if (x0 - margin < r[1] and x1 + margin > r[0]
                        and y0 - margin < r[3] and y1 + margin > r[2]):
                    return True
    return False


mat_light = bpy.data.materials["MAT_RoadEdgeStone"]
mat_dark = bpy.data.materials["MAT_RoadEdgeStoneDark"]

col = bpy.data.collections.new("COL_80_ExteriorRefine76")
bpy.context.scene.collection.children.link(col)

verts, faces, mat_idx = [], [], []
stones = 0
skipped = 0

STEP = 6.65       # 石の長さ約6.2m＋間隔約0.45m
HALF_LEN = 3.1
HALF_W = 0.3
OFFSET = 4.8


def add_stone(cx, cy, horizontal):
    global stones
    if horizontal:
        dx, dy, wx, wy = HALF_LEN, 0.0, 0.0, HALF_W
    else:
        dx, dy, wx, wy = 0.0, HALF_LEN, HALF_W, 0.0
    z_top = random.uniform(0.15, 0.21)
    base = len(verts)
    for z in (-0.05, z_top):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            verts.append((cx + sx * dx + sy * wx,
                          cy + sx * dy + sy * wy, z))
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    dark = 1 if random.random() < 0.4 else 0
    for q in quads:
        faces.append(tuple(base + i for i in q))
        mat_idx.append(dark)
    stones += 1


EW_AVENUES = [-550.0 * b for b in range(1, 8)]
NS_AVENUES = [s * x for s in (-1, 1)
              for x in (574.0, 1106.0, 1638.0, 2170.0)]
NS_SMALL = [s * (42.0 + 133.0 * k) for s in (-1, 1)
            for k in range(1, 16) if k not in (4, 8, 12)]
EW_SMALL = ([-(band * 550.0 + 18.0 + 133.0 * r)
             for band in range(7) for r in range(1, 4)]
            + [133.0 * r for r in range(1, 10)])


def stone_run(horizontal, fixed, lo, hi, crossings):
    global skipped
    t = lo + HALF_LEN
    while t + HALF_LEN <= hi:
        if any(abs(t - c) < half + HALF_LEN for c, half in crossings):
            skipped += 2
            t += STEP
            continue
        for side in (-OFFSET, OFFSET):
            if horizontal:
                cx, cy = t, fixed + side
                x0, x1 = cx - HALF_LEN, cx + HALF_LEN
                y0, y1 = cy - HALF_W, cy + HALF_W
            else:
                cx, cy = fixed + side, t
                x0, x1 = cx - HALF_W, cx + HALF_W
                y0, y1 = cy - HALF_LEN, cy + HALF_LEN
            if x1 > -600.0 and x0 < 600.0 and y1 > -10.0:
                skipped += 1
                continue
            if rect_hit(x0, x1, y0, y1) or blocked(x0, x1, y0, y1):
                skipped += 1
                continue
            add_stone(cx, cy, horizontal)
        t += STEP


for x in NS_SMALL:
    stone_run(False, x, -3844.0, 1324.0,
              [(y, 17.0) for y in EW_AVENUES]
              + [(y, 6.0) for y in EW_SMALL])
for y in EW_SMALL:
    stone_run(True, y, -2160.0, 2160.0,
              [(0.0, 48.0)] + [(x, 15.0) for x in NS_AVENUES]
              + [(x, 6.0) for x in NS_SMALL])

mesh = bpy.data.meshes.new("SmallStreetEdgeStones")
mesh.from_pydata(verts, [], faces)
mesh.update()
mesh.materials.append(mat_light)
mesh.materials.append(mat_dark)
for poly, mi in zip(mesh.polygons, mat_idx):
    poly.material_index = mi
ob = bpy.data.objects.new("ROAD_SmallStreetEdgeStones", mesh)
ob["evidence"] = "procedural_env"
col.objects.link(ob)

print("STONES=%d SKIPPED=%d VERTS=%d OBJECTS=%d"
      % (stones, skipped, len(verts), len(col.objects)), flush=True)
assert len(col.objects) == 1 and stones > 30000, "edge stones missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V103", flush=True)
