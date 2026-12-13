"""植生の作り分け：鴨川・桂川の河原の樹木（部品v93、モデルv107）

使い方：
    blender --background heian_daidairi_detail_v106.blend \\
        --python build_refine_v107.py

モデルv106を開き、鴨川・桂川の河原に樹木を足して
heian_daidairi_detail_v107.blend として保存する。

内容（2026-12-08）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE5「植生の作り分け」に触れる要素。大路の並木（部品
  v91）と小路沿いの庭木（部品v92）で市街の樹はそろって
  きたが、鴨川・桂川（部品v72）は河原の草むら（部品v79）
  までで、幅140mの砂礫の帯に樹が一本もなく、京の東西の
  縁が平らな帯のままだった。E8・E10は未着手、E9は利用者
  の判断待ちのため対象外
- 樹は樹種を断定しない汎用の樹（幹＋樹冠2段、既存の
  MAT_TrunkBrown・MAT_PineGreen・MAT_CityLeaf2）で、流れの
  蛇行（部品v72の中心線）に沿って両岸に置く。水際から
  16m・30m・45mの3列を目安に、水際から離れるほど疎らに
  し（採用率0.50・0.35・0.20）、河原（|x|=2210〜2350）の
  内側に収める。沿川方向は約55m間隔で±15m、大きさ
  0.9〜1.4倍、向きと2色の配分は乱数でばらつかせる
  （乱数種818、確度D）
- 流れの中、小舟・筏（部品v73）の近く、建物・塀など
  既存物の平面範囲、既に置いた樹の18m以内には置かない
- 幹・樹冠（2色）はそれぞれ1メッシュにまとめるため新規
  オブジェクトは3件だけ。新規コレクション
  COL_84_ExteriorRefine80、evidence=procedural_veg（E5の
  扱いどおり）。建物ではないため、朝庭・内裏南庭・宴の
  松原には触れない。常設の景観のため日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v107.blend"
rng = random.Random(818)


def bbox(ob):
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [v.x for v in bb]
    ys = [v.y for v in bb]
    zs = [v.z for v in bb]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


assert bpy.data.objects.get("KAMO_RiverBed") is not None
assert bpy.data.objects.get("KATSURA_RiverBed") is not None

# 既存物の平面範囲を格子に入れる。地面・道路・草・轍・
# 水たまり・縁石・側溝などの薄い物は障害物にしない
# （部品v92と同じ照合）
CELL = 20.0
grid = {}
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    if ob.name.startswith(("GRASS_", "RUT_", "PUDDLE_", "DITCH_",
                           "ROAD_", "AVETREE_", "GARDENTREE_")):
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


# 部品v72の流れの中心（蛇行）。Y0=-4050、波長1600m
def kamo_center(y):
    return 2290.0 + 20.0 * math.sin(2.0 * math.pi * (y + 4050.0) / 1600.0 + 0.3)


def katsura_center(y):
    return -2290.0 + 20.0 * math.sin(2.0 * math.pi * (y + 4050.0) / 1600.0 + 1.9)


mat_trunk = bpy.data.materials["MAT_TrunkBrown"]
mat_leaf_a = bpy.data.materials["MAT_PineGreen"]
mat_leaf_b = bpy.data.materials["MAT_CityLeaf2"]

col = bpy.data.collections.new("COL_84_ExteriorRefine80")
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
    if not 2215.0 < abs(x) < 2345.0:
        counts["skipped"] += 1
        return
    if blocked(x - 0.4, x + 0.4, y - 0.4, y + 0.4):
        counts["skipped"] += 1
        return
    gx, gy = int(x // 18.0), int(y // 18.0)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for (px, py) in planted.get((gx + dx, gy + dy), ()):
                if (x - px) ** 2 + (y - py) ** 2 < 18.0 ** 2:
                    counts["skipped"] += 1
                    return
    planted.setdefault((gx, gy), []).append((x, y))
    s = rng.uniform(0.9, 1.4)
    rot = rng.uniform(0.0, math.pi)
    add_trunk(x, y, s, rot)
    add_canopy("leaf_a" if rng.random() < 0.5 else "leaf_b",
               x, y, s, rot)
    counts["trees"] += 1


# 水際からの距離と、その距離での採用率（離れるほど疎ら）
OFFSETS = ((16.0, 0.50), (30.0, 0.35), (45.0, 0.20))
STEP = 55.0

for center_fn, half_width in ((kamo_center, 12.0),
                              (katsura_center, 15.0)):
    y = -4020.0
    while y < 1820.0:
        y += STEP
        for side in (-1.0, 1.0):
            for dist, prob in OFFSETS:
                if rng.random() > prob:
                    continue
                yy = y + rng.uniform(-15.0, 15.0)
                cx = center_fn(yy)
                x = cx + side * (half_width + dist) \
                    + rng.uniform(-3.0, 3.0)
                plant(x, yy)

for kind, name, mat in (("trunk", "RIVERTREE_Trunks", mat_trunk),
                        ("leaf_a", "RIVERTREE_CanopiesA", mat_leaf_a),
                        ("leaf_b", "RIVERTREE_CanopiesB", mat_leaf_b)):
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
assert len(col.objects) == 3 and counts["trees"] > 200, \
    "river trees missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V107", flush=True)
