"""大路の並木（部品v91、モデルv105）

使い方：
    blender --background heian_daidairi_detail_v104.blend \\
        --python build_refine_v105.py

モデルv104を開き、朱雀大路以外の大路の両側に並木を足して
heian_daidairi_detail_v105.blend として保存する。

内容（2026-12-08）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE5「植生の作り分け」に触れる要素。朱雀大路は柳の並木
  （部品v64）が入ったが、ほかの大路（東西の大路7本・幅24m、
  南北の大路8本・幅20m）は路面・縁石・轍と水たまり・路肩の
  草・側溝と板橋（部品v82〜v85）がそろっても、樹は市街
  レイヤーの頃に一条大路と四条大路の南側へ133m間隔で置かれた
  62本だけだった。E8・E10は未着手、E9は利用者の判断待ちの
  ため対象外
- 並木は樹種を断定しない汎用の樹（幹＋樹冠2段、既存の
  MAT_TrunkBrown・MAT_PineGreen・MAT_CityLeaf2）で、東西の
  大路は中心から±17m（既存62本と同じ位置。側溝の外側）、
  南北の大路は中心から±15m（側溝の外側）に66.5m間隔で
  置く。大きさは0.85〜1.25倍、向きと2色の配分は乱数で
  ばらつかせる（乱数種818、確度D）
- 大路同士・朱雀大路・小路との交差部、ランドマーク（羅城門・
  東市・西市・東寺・西寺・神泉苑）の平面範囲、建物・塀など
  既存物の平面範囲、大内裏の範囲（|x|<600、y>-10）、既存の
  大路の樹の近く（20m以内）には置かない。京の外縁に当たる
  九条大路の南側と最外側の南北大路の外側にも置かない
- 幹・樹冠（2色）はそれぞれ1メッシュにまとめるため新規
  オブジェクトは3件だけ。新規コレクション
  COL_82_ExteriorRefine78、evidence=procedural_veg（E5の
  扱いどおり）。建物ではないため、朝庭・内裏南庭・宴の
  松原には触れない。常設の景観のため日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v105.blend"
rng = random.Random(818)


def bbox(ob):
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [v.x for v in bb]
    ys = [v.y for v in bb]
    zs = [v.z for v in bb]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


city = bpy.data.collections.get("COL_70_City")

# ランドマークの平面範囲（並木を置かない）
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
# （部品v86〜v90と同じ照合）
CELL = 20.0
grid = {}
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    if ob.name.startswith(("GRASS_", "RUT_", "PUDDLE_", "DITCH_",
                           "ROAD_")):
        continue
    x0, x1, y0, y1, z0, z1 = bbox(ob)
    if z1 < 0.35 or z0 > 1.5:
        continue
    if (x1 - x0) > 60.0 and (y1 - y0) > 60.0:
        continue
    for gx in range(int(x0 // CELL), int(x1 // CELL) + 1):
        for gy in range(int(y0 // CELL), int(y1 // CELL) + 1):
            grid.setdefault((gx, gy), []).append((x0, x1, y0, y1))


def blocked(x0, x1, y0, y1, margin=0.3):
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


# 既存の大路の樹（一条・四条大路の南側、62本）
existing = [(o.location.x, o.location.y) for o in bpy.data.objects
            if o.name.startswith("CITY_AveTree_Trunk")]

mat_trunk = bpy.data.materials["MAT_TrunkBrown"]
mat_leaf_a = bpy.data.materials["MAT_PineGreen"]
mat_leaf_b = bpy.data.materials["MAT_CityLeaf2"]

col = bpy.data.collections.new("COL_82_ExteriorRefine78")
bpy.context.scene.collection.children.link(col)

geo = {"trunk": ([], []), "leaf_a": ([], []), "leaf_b": ([], [])}
counts = {"trees": 0, "skipped": 0}


def add_trunk(x, y, s, rot):
    verts, faces = geo["trunk"]
    b = len(verts)
    r0, r1, h = 0.26 * s, 0.16 * s, 2.7 * s
    for i in range(6):
        a = rot + i * math.pi / 3.0
        verts.append((x + r0 * math.cos(a), y + r0 * math.sin(a), 0.0))
    for i in range(6):
        a = rot + i * math.pi / 3.0
        verts.append((x + r1 * math.cos(a), y + r1 * math.sin(a), h))
    for i in range(6):
        j = (i + 1) % 6
        faces.append((b + i, b + j, b + 6 + j, b + 6 + i))


def add_canopy(kind, x, y, s, rot):
    # 樹冠2段：下段は扁平な球、上段は小さくずらした球
    verts, faces = geo[kind]
    for (cx, cy, cz, r, rz) in ((0.0, 0.0, 4.1, 2.7, 1.7),
                                 (0.7, 0.4, 5.3, 1.8, 1.3)):
        b = len(verts)
        seg, rings = 8, 4
        for ri in range(rings + 1):
            phi = -math.pi / 2.0 + math.pi * ri / rings
            rr = r * s * math.cos(phi)
            zz = (cz + rz * math.sin(phi)) * s
            for si in range(seg):
                a = rot + si * 2.0 * math.pi / seg
                verts.append((x + cx * s + rr * math.cos(a),
                              y + cy * s + rr * math.sin(a), zz))
        for ri in range(rings):
            for si in range(seg):
                sj = (si + 1) % seg
                faces.append((b + ri * seg + si, b + ri * seg + sj,
                              b + (ri + 1) * seg + sj,
                              b + (ri + 1) * seg + si))


def plant(x, y):
    if x > -600.0 and x < 600.0 and y > -10.0:
        counts["skipped"] += 1
        return
    if rect_hit(x - 1.0, x + 1.0, y - 1.0, y + 1.0):
        counts["skipped"] += 1
        return
    if blocked(x - 0.4, x + 0.4, y - 0.4, y + 0.4):
        counts["skipped"] += 1
        return
    if any((x - ex) ** 2 + (y - ey) ** 2 < 20.0 ** 2
           for ex, ey in existing):
        counts["skipped"] += 1
        return
    s = rng.uniform(0.85, 1.25)
    rot = rng.uniform(0.0, math.pi)
    add_trunk(x, y, s, rot)
    add_canopy("leaf_a" if rng.random() < 0.5 else "leaf_b",
               x, y, s, rot)
    counts["trees"] += 1


EW_AVENUES = [-550.0 * b for b in range(1, 8)]
NS_AVENUES = [s * x for s in (-1, 1)
              for x in (574.0, 1106.0, 1638.0, 2170.0)]
NS_SMALL = [s * (42.0 + 133.0 * k) for s in (-1, 1)
            for k in range(1, 16) if k not in (4, 8, 12)]
EW_SMALL = ([-(band * 550.0 + 18.0 + 133.0 * r)
             for band in range(7) for r in range(1, 4)]
            + [133.0 * r for r in range(1, 10)])
STEP = 66.5

# 東西の大路：中心から±17m。九条大路（y=-3850）の南側は
# 京の外縁のため置かない
for y in EW_AVENUES:
    for side in (-17.0, 17.0):
        if y == -3850.0 and side < 0:
            continue
        x = -2130.0 + STEP / 2.0
        while x < 2130.0:
            if (abs(x) > 58.0
                    and all(abs(x - c) > 20.0 for c in NS_AVENUES)
                    and all(abs(x - c) > 9.0 for c in NS_SMALL)):
                plant(x, y + side)
            else:
                counts["skipped"] += 1
            x += STEP

# 南北の大路：中心から±15m。最外側（x=±2170）の外側は
# 京の外縁のため置かない。大内裏に接する2本（x=±574）は
# 大内裏の南端より南だけ
for x in NS_AVENUES:
    for side in (-15.0, 15.0):
        if abs(x) == 2170.0 and (x + side) * x > x * x:
            continue
        y_hi = -80.0 if abs(x) == 574.0 else 1300.0
        y = -3840.0 + STEP / 2.0
        while y < y_hi:
            if (all(abs(y - c) > 22.0 for c in EW_AVENUES)
                    and all(abs(y - c) > 9.0 for c in EW_SMALL)):
                plant(x + side, y)
            else:
                counts["skipped"] += 1
            y += STEP

for kind, name, mat in (("trunk", "AVETREE_Trunks", mat_trunk),
                        ("leaf_a", "AVETREE_CanopiesA", mat_leaf_a),
                        ("leaf_b", "AVETREE_CanopiesB", mat_leaf_b)):
    verts, faces = geo[kind]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    ob = bpy.data.objects.new(name, mesh)
    ob["evidence"] = "procedural_veg"
    col.objects.link(ob)

print("TREES=%d SKIPPED=%d OBJECTS=%d"
      % (counts["trees"], counts["skipped"], len(col.objects)),
      flush=True)
assert len(col.objects) == 3 and counts["trees"] > 800, \
    "avenue trees missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V105", flush=True)
