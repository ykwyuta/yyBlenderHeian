"""小路沿いの庭木（部品v92、モデルv106）

使い方：
    blender --background heian_daidairi_detail_v105.blend \\
        --python build_refine_v106.py

モデルv105を開き、小路沿いの敷地の縁に庭木を足して
heian_daidairi_detail_v106.blend として保存する。

内容（2026-12-08）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE5「植生の作り分け」に触れる要素。朱雀大路の柳（部品
  v64）と大路の並木（部品v91）で大路沿いは樹が並んだが、
  小路は路面・路肩の草・轍と水たまり・縁石・側溝と板橋
  （部品v86〜v90）がそろっても、塀の内側の敷地には樹が
  ほとんどなく、町並みが屋根と塀だけの姿だった。E8・E10は
  未着手、E9は利用者の判断待ちのため対象外
- 小路は町の境まで中心から6mしかなく路肩に並木を置く余地が
  ないため、樹は敷地の内側（小路中心から8〜11m、塀から
  2〜5m内側）に庭木として置く。樹種を断定しない汎用の樹
  （幹＋樹冠2段、既存のMAT_TrunkBrown・MAT_PineGreen・
  MAT_CityLeaf2）で、約66.5m間隔・採用率0.55、沿道方向に
  ±12m、大きさ0.75〜1.15倍、向きと2色の配分は乱数で
  ばらつかせる（乱数種818、確度D）。並木のように規則正しく
  並ばせず、塀越しに樹冠が見える程度の密度にする
- 大路・朱雀大路・小路同士の交差部、ランドマーク（羅城門・
  東市・西市・東寺・西寺・神泉苑）の平面範囲、建物・塀など
  既存物の平面範囲、大内裏の範囲（|x|<600、y>-10）、既に
  置いた庭木の14m以内には置かない
- 幹・樹冠（2色）はそれぞれ1メッシュにまとめるため新規
  オブジェクトは3件だけ。新規コレクション
  COL_83_ExteriorRefine79、evidence=procedural_veg（E5の
  扱いどおり）。建物ではないため、朝庭・内裏南庭・宴の
  松原には触れない。常設の景観のため日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v106.blend"
rng = random.Random(818)


def bbox(ob):
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [v.x for v in bb]
    ys = [v.y for v in bb]
    zs = [v.z for v in bb]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


city = bpy.data.collections.get("COL_70_City")

# ランドマークの平面範囲（庭木を置かない）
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
# （部品v86〜v91と同じ照合）
CELL = 20.0
grid = {}
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    if ob.name.startswith(("GRASS_", "RUT_", "PUDDLE_", "DITCH_",
                           "ROAD_", "AVETREE_")):
        continue
    x0, x1, y0, y1, z0, z1 = bbox(ob)
    if z1 < 0.35 or z0 > 1.5:
        continue
    if (x1 - x0) > 60.0 and (y1 - y0) > 60.0:
        continue
    for gx in range(int(x0 // CELL), int(x1 // CELL) + 1):
        for gy in range(int(y0 // CELL), int(y1 // CELL) + 1):
            grid.setdefault((gx, gy), []).append((x0, x1, y0, y1))


def blocked(x0, x1, y0, y1, margin=0.6):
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


mat_trunk = bpy.data.materials["MAT_TrunkBrown"]
mat_leaf_a = bpy.data.materials["MAT_PineGreen"]
mat_leaf_b = bpy.data.materials["MAT_CityLeaf2"]

col = bpy.data.collections.new("COL_83_ExteriorRefine79")
bpy.context.scene.collection.children.link(col)

geo = {"trunk": ([], []), "leaf_a": ([], []), "leaf_b": ([], [])}
counts = {"trees": 0, "skipped": 0}
planted = {}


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
    gx, gy = int(x // 14.0), int(y // 14.0)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for (px, py) in planted.get((gx + dx, gy + dy), ()):
                if (x - px) ** 2 + (y - py) ** 2 < 14.0 ** 2:
                    counts["skipped"] += 1
                    return
    planted.setdefault((gx, gy), []).append((x, y))
    s = rng.uniform(0.75, 1.15)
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
ADOPT = 0.55

# 南北小路：敷地の内側（中心から8〜11m）に庭木を置く
for x in NS_SMALL:
    for side in (-1.0, 1.0):
        y = -3844.0 + STEP / 2.0
        while y < 1324.0:
            yy = y + rng.uniform(-12.0, 12.0)
            if rng.random() < ADOPT:
                if (all(abs(yy - c) > 20.0 for c in EW_AVENUES)
                        and all(abs(yy - c) > 9.0 for c in EW_SMALL)):
                    plant(x + side * rng.uniform(8.0, 11.0), yy)
                else:
                    counts["skipped"] += 1
            y += STEP

# 東西小路：同じく敷地の内側に庭木を置く
for y in EW_SMALL:
    for side in (-1.0, 1.0):
        x = -2160.0 + STEP / 2.0
        while x < 2160.0:
            xx = x + rng.uniform(-12.0, 12.0)
            if rng.random() < ADOPT:
                if (abs(xx) > 58.0
                        and all(abs(xx - c) > 18.0 for c in NS_AVENUES)
                        and all(abs(xx - c) > 9.0 for c in NS_SMALL)):
                    plant(xx, y + side * rng.uniform(8.0, 11.0))
                else:
                    counts["skipped"] += 1
            x += STEP

for kind, name, mat in (("trunk", "GARDENTREE_Trunks", mat_trunk),
                        ("leaf_a", "GARDENTREE_CanopiesA", mat_leaf_a),
                        ("leaf_b", "GARDENTREE_CanopiesB", mat_leaf_b)):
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
    "garden trees missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V106", flush=True)
