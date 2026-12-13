"""小路の路肩の草むら（部品v87、モデルv101）

使い方：
    blender --background heian_daidairi_detail_v100.blend \\
        --python build_refine_v101.py

モデルv100を開き、小路の路肩に草むらを足して
heian_daidairi_detail_v101.blend として保存する。

内容（2026-12-08）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE4「地面の微地形と質感」の「路肩の草」。朱雀大路
  （部品v65）とほかの大路（部品v84）は路肩の草まで入ったが、
  部品v86で路面が通った小路は、幅9mの路面の両側に残る
  1.5mの路肩が無地のままだった。E8・E10は未着手、E9は
  利用者の判断待ちのため対象外。北高南低の傾斜は
  全オブジェクトのZを動かす大きな変更になるため提案の
  留保どおり触れていない
- 小路の中心線は部品v86と同じ格子。南北小路は
  x=±(42+133k)（k=1〜15、k=4・8・12は坊の大路と重なる
  ため除く）、東西小路は宮の南がy=-(550・帯+18+133r)
  （帯0〜6、r=1〜3）、宮の両側がy=133r（r=1〜9）
- 草むらは10枚の葉の束（高さ0.55〜0.95m、葉幅も大路の
  束より太くし、総延長約218kmでも画に出る大きさに
  する）を、路面の縁の外側、中心から4.75〜5.35mの
  路肩に約11m間隔・採用率0.55で置く（乱数種818、
  確度D）。素材は部品v65のMAT_GrassRoadsideと部品v80の
  MAT_TsuijiGrassDryの2色を株ごとに割り当てる
- 大路・朱雀大路との交差部、小路同士の交差部（直交する
  小路の路面の上）、ランドマーク（羅城門・東市・西市・
  東寺・西寺・神泉苑）の平面範囲、建物・塀・樹木など
  既存物の平面範囲、大内裏の範囲（|x|<600、y>-10）に
  かかる位置には置かない
- 草むらは1メッシュにまとめるため新規オブジェクトは
  1件だけ。新規コレクションCOL_78_ExteriorRefine74、
  evidence=procedural_veg（部品v65・v84と同じ扱い）。
  建物ではないため、朝庭・内裏南庭・宴の松原には
  触れない。常設の景観のため日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v101.blend"

random.seed(818)


def bbox(ob):
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [v.x for v in bb]
    ys = [v.y for v in bb]
    zs = [v.z for v in bb]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


city = bpy.data.collections.get("COL_70_City")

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
# かからないようにする。地面・道路・既存の草・轍・
# 水たまり・縁石・側溝などの薄い物は障害物にしない
# （部品v86と同じ照合）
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


def blocked(x, y, margin=0.3):
    for x0, x1, y0, y1 in grid.get((int(x // CELL), int(y // CELL)), ()):
        if x0 - margin < x < x1 + margin and y0 - margin < y < y1 + margin:
            return True
    return False


mat_green = bpy.data.materials["MAT_GrassRoadside"]
mat_dry = bpy.data.materials["MAT_TsuijiGrassDry"]

col = bpy.data.collections.new("COL_78_ExteriorRefine74")
bpy.context.scene.collection.children.link(col)

verts, faces, mat_idx = [], [], []
tufts = 0
skipped = 0


def add_tuft(x, y):
    global tufts
    dry = 1 if random.random() < 0.28 else 0
    for i in range(10):
        a = random.uniform(0.0, 2.0 * math.pi)
        ca, sa = math.cos(a), math.sin(a)
        ta, tb = -sa, ca
        r0 = random.uniform(0.0, 0.5)
        bx, by = x + r0 * ca, y + r0 * sa
        h = random.uniform(0.55, 0.95)
        lean = random.uniform(0.15, 0.32) * h
        w_bot, w_top = 0.085, 0.014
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


SPACING = 11.0
ADOPT = 0.55
EW_AVENUES = [-550.0 * b for b in range(1, 8)]        # 条の大路
NS_AVENUES = [s * x for s in (-1, 1)
              for x in (574.0, 1106.0, 1638.0, 2170.0)]  # 坊の大路
NS_SMALL = [s * (42.0 + 133.0 * k) for s in (-1, 1)
            for k in range(1, 16) if k not in (4, 8, 12)]
EW_SMALL = ([-(band * 550.0 + 18.0 + 133.0 * r)
             for band in range(7) for r in range(1, 4)]
            + [133.0 * r for r in range(1, 10)])


def grass_run(horizontal, fixed, lo, hi, crossings):
    """小路1本分の路肩の草。fixedは中心線の直交座標、
    lo〜hiは小路に沿う範囲、crossingsは交差する道の
    中心座標と空ける半幅の組。"""
    global skipped
    n = int((hi - lo) // SPACING)
    for i in range(n + 1):
        t = lo + SPACING * i + random.uniform(-4.0, 4.0)
        if any(abs(t - c) < half for c, half in crossings):
            continue
        for side in (-1.0, 1.0):
            if random.random() > ADOPT:
                continue
            off = side * random.uniform(4.75, 5.35)
            if horizontal:
                x, y = t, fixed + off
            else:
                x, y = fixed + off, t
            # 大内裏の範囲には置かない
            if -600.0 < x < 600.0 and y > -10.0:
                skipped += 1
                continue
            if in_rects(x, y) or blocked(x, y):
                skipped += 1
                continue
            add_tuft(x, y)


# 南北小路（交差する東西の大路・東西小路の路面は空ける）
for x in NS_SMALL:
    crossings = ([(y, 17.0) for y in EW_AVENUES]
                 + [(y, 6.0) for y in EW_SMALL])
    grass_run(False, x, -3844.0, 1324.0, crossings)

# 東西小路（朱雀大路・南北の大路・南北小路の路面は空ける）
for y in EW_SMALL:
    crossings = ([(0.0, 48.0)] + [(x, 15.0) for x in NS_AVENUES]
                 + [(x, 6.0) for x in NS_SMALL])
    grass_run(True, y, -2160.0, 2160.0, crossings)

mesh = bpy.data.meshes.new("SmallStreetGrass")
mesh.from_pydata(verts, [], faces)
mesh.update()
mesh.materials.append(mat_green)
mesh.materials.append(mat_dry)
for poly, mi in zip(mesh.polygons, mat_idx):
    poly.material_index = mi
ob = bpy.data.objects.new("GRASS_SmallStreets", mesh)
ob["evidence"] = "procedural_veg"
col.objects.link(ob)

print("TUFTS=%d SKIPPED=%d VERTS=%d OBJECTS=%d"
      % (tufts, skipped, len(verts), len(col.objects)), flush=True)
assert len(col.objects) == 1 and tufts > 5000, "small street grass missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V101", flush=True)
