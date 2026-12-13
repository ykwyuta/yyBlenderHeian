"""小路の轍と水たまり（部品v88、モデルv102）

使い方：
    blender --background heian_daidairi_detail_v101.blend \\
        --python build_refine_v102.py

モデルv101を開き、小路の路面に牛車の轍と水たまりを足して
heian_daidairi_detail_v102.blend として保存する。

内容（2026-12-08）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE4「地面の微地形と質感」の「轍・水たまり」。朱雀大路
  （部品v70）とほかの大路（部品v83）は実施済みで、小路も
  路面（部品v86）と路肩の草（部品v87）が入ったが、幅9mの
  路面そのものは無地のままだった。E8・E10は未着手、E9は
  利用者の判断待ちのため対象外。北高南低の傾斜は
  全オブジェクトのZを動かす大きな変更になるため提案の
  留保どおり触れていない
- 轍は各小路に往復2車線×輪距2.16m（部品v70と同じ牛車の
  輪距）で4本。車線中心は路面中心から±2.2m、轍は中心から
  ±1.12m・±3.28m。幅0.35mの暗い帯（素材は部品v70の
  MAT_Rut）で、上面z=0.06（小路の路面の上面は南北0.04・
  東西0.037）。部品v86と同じ26.6m区間ごとに照合し、
  大路・朱雀大路・小路同士の交差部では区間を切り取り、ランド
  マーク（羅城門・東市・西市・東寺・西寺・神泉苑）の
  平面範囲、建物・塀・樹木など既存物の平面範囲、
  大内裏の範囲（|x|<600、y>-10）にかかる区間には置かない
  （路面が空いた区間に轍だけ残らないようにする）
- 水たまりは楕円の薄い板（z=0.065、素材は部品v70の
  MAT_Puddle、長径1.0〜2.6m）を各小路に長さ約700mあたり
  1個、乱数種818で置く。交差部・ランドマーク範囲・
  既存物・大内裏の範囲には置かない。確度はD
  （路面の使用痕の模式）
- 轍と水たまりはそれぞれ1メッシュにまとめるため新規
  オブジェクトは2件だけ。新規コレクション
  COL_79_ExteriorRefine75、evidence=procedural_life
  （部品v70・v83と同じ扱い）。建物ではないため、朝庭・
  内裏南庭・宴の松原には触れない。常設の景観のため
  日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v102.blend"

random.seed(818)


def bbox(ob):
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [v.x for v in bb]
    ys = [v.y for v in bb]
    zs = [v.z for v in bb]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


city = bpy.data.collections.get("COL_70_City")

# ランドマークの平面範囲（轍・水たまりを置かない）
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
# （部品v86・v87と同じ照合）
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


mat_rut = bpy.data.materials["MAT_Rut"]
mat_puddle = bpy.data.materials["MAT_Puddle"]

col = bpy.data.collections.new("COL_79_ExteriorRefine75")
bpy.context.scene.collection.children.link(col)

# ---- 轍（26.6m区間ごとに薄い直方体、1メッシュ） ----
verts, faces = [], []
counts = {"segments": 0, "skipped": 0, "length": 0.0}


def add_rut_box(x0, x1, y0, y1):
    base = len(verts)
    for z in (0.02, 0.06):
        verts.extend([(x0, y0, z), (x1, y0, z),
                      (x1, y1, z), (x0, y1, z)])
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    for q in quads:
        faces.append(tuple(base + i for i in q))


SEG = 26.6
HALF = 4.5
RUT_OFFSETS = (-3.28, -1.12, 1.12, 3.28)
RUT_HALF_W = 0.175
EW_AVENUES = [-550.0 * b for b in range(1, 8)]
NS_AVENUES = [s * x for s in (-1, 1)
              for x in (574.0, 1106.0, 1638.0, 2170.0)]
NS_SMALL = [s * (42.0 + 133.0 * k) for s in (-1, 1)
            for k in range(1, 16) if k not in (4, 8, 12)]
EW_SMALL = ([-(band * 550.0 + 18.0 + 133.0 * r)
             for band in range(7) for r in range(1, 4)]
            + [133.0 * r for r in range(1, 10)])


def rut_run(horizontal, fixed, lo, hi, crossings):
    n = int((hi - lo) // SEG)
    for i in range(n):
        a0, b0 = lo + SEG * i, lo + SEG * (i + 1)
        pieces = [(a0, b0)]
        for c, half in crossings:
            nxt = []
            for a, b in pieces:
                if b <= c - half or a >= c + half:
                    nxt.append((a, b))
                    continue
                if a < c - half:
                    nxt.append((a, c - half))
                if b > c + half:
                    nxt.append((c + half, b))
            pieces = nxt
        for a, b in pieces:
            if b - a < 1.0:
                continue
            if horizontal:
                x0, x1, y0, y1 = a, b, fixed - HALF, fixed + HALF
            else:
                x0, x1, y0, y1 = fixed - HALF, fixed + HALF, a, b
            if x1 > -600.0 and x0 < 600.0 and y1 > -10.0:
                counts["skipped"] += 1
                continue
            if rect_hit(x0, x1, y0, y1) or blocked(x0, x1, y0, y1):
                counts["skipped"] += 1
                continue
            for off in RUT_OFFSETS:
                if horizontal:
                    add_rut_box(a, b, fixed + off - RUT_HALF_W,
                                fixed + off + RUT_HALF_W)
                else:
                    add_rut_box(fixed + off - RUT_HALF_W,
                                fixed + off + RUT_HALF_W, a, b)
                counts["segments"] += 1
            counts["length"] += b - a


for x in NS_SMALL:
    rut_run(False, x, -3844.0, 1324.0,
            [(y, 17.0) for y in EW_AVENUES]
            + [(y, 6.0) for y in EW_SMALL])
for y in EW_SMALL:
    rut_run(True, y, -2160.0, 2160.0,
            [(0.0, 48.0)] + [(x, 15.0) for x in NS_AVENUES]
            + [(x, 6.0) for x in NS_SMALL])

mesh = bpy.data.meshes.new("SmallStreetRuts")
mesh.from_pydata(verts, [], faces)
mesh.update()
mesh.materials.append(mat_rut)
ob = bpy.data.objects.new("RUT_SmallStreets", mesh)
ob["evidence"] = "procedural_life"
col.objects.link(ob)
print("RUT_SEGMENTS=%d SKIPPED=%d LENGTH=%.0f"
      % (counts["segments"], counts["skipped"], counts["length"]),
      flush=True)

# ---- 水たまり（楕円の薄い板、1メッシュ） ----
pverts, pfaces = [], []
puddles = 0
NSEG = 16


def add_puddle(cx, cy, rx, ry, rot):
    global puddles
    base = len(pverts)
    for j in range(NSEG):
        a = 2.0 * math.pi * j / NSEG
        lx, ly = rx * math.cos(a), ry * math.sin(a)
        pverts.append((cx + lx * math.cos(rot) - ly * math.sin(rot),
                       cy + lx * math.sin(rot) + ly * math.cos(rot),
                       0.065))
    pfaces.append(tuple(base + j for j in range(NSEG)))
    puddles += 1


def puddle_run(horizontal, fixed, lo, hi, crossings):
    length = hi - lo
    n = max(2, int(length / 700.0))
    for i in range(n):
        for _ in range(16):
            t = lo + (i + random.random()) / n * length
            off = random.uniform(-3.0, 3.0)
            if horizontal:
                x, y = t, fixed + off
            else:
                x, y = fixed + off, t
            if any(abs(t - c) < half + 4.0 for c, half in crossings):
                continue
            if -600.0 < x < 600.0 and y > -10.0:
                continue
            if rect_hit(x - 3, x + 3, y - 3, y + 3):
                continue
            if blocked(x - 2, x + 2, y - 2, y + 2):
                continue
            add_puddle(x, y, random.uniform(1.0, 2.6),
                       random.uniform(0.7, 1.6),
                       random.uniform(0.0, math.pi))
            break


for x in NS_SMALL:
    puddle_run(False, x, -3844.0, 1324.0,
               [(y, 17.0) for y in EW_AVENUES]
               + [(y, 6.0) for y in EW_SMALL])
for y in EW_SMALL:
    puddle_run(True, y, -2160.0, 2160.0,
               [(0.0, 48.0)] + [(x, 15.0) for x in NS_AVENUES]
               + [(x, 6.0) for x in NS_SMALL])

pmesh = bpy.data.meshes.new("SmallStreetPuddles")
pmesh.from_pydata(pverts, [], pfaces)
pmesh.update()
pmesh.materials.append(mat_puddle)
pob = bpy.data.objects.new("PUDDLE_SmallStreets", pmesh)
pob["evidence"] = "procedural_life"
col.objects.link(pob)

print("PUDDLES=%d OBJECTS=%d" % (puddles, len(col.objects)),
      flush=True)
assert len(col.objects) == 2 and counts["segments"] > 10000 \
    and puddles > 100, "small street ruts/puddles missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V102", flush=True)
