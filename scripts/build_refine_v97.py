"""大路の轍と水たまり（部品v83、モデルv97）

使い方：
    blender --background heian_daidairi_detail_v96.blend \\
        --python build_refine_v97.py

モデルv96を開き、朱雀大路以外の大路の路面に牛車の轍と
水たまりを足して heian_daidairi_detail_v97.blend として保存する。

内容（2026-12-07）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE4「地面の微地形と質感」の「轍・水たまり」。朱雀大路分は
  部品v70（モデルv84）で実施済みだが、ほかの大路（東西の大路
  7本 CITY_AveEW1〜7、幅24m／南北の大路8本 CITY_AveNS系、
  幅20m）は縁石（部品v82）が入っただけで路面は無地のまま
  だった。E8・E10は未着手、E9は利用者の判断待ちのため対象外。
  北高南低の傾斜は全オブジェクトのZを動かす大きな変更になる
  ため提案の留保どおり触れていない
- 轍は各大路に往復2車線×輪距2.16m（部品v70と同じ牛車の輪距）
  で4本。東西の大路は車線中心が路面中心から±5.5m、南北の
  大路は±4.5m。幅0.35mの暗い帯（素材は部品v70のMAT_Rut）で、
  上面z=0.065（路面の上面は東西0.045・南北0.04）
- 大路同士の交差部（朱雀大路との交差を含む）とランドマーク
  （羅城門・東市・西市・東寺・西寺・神泉苑）の平面範囲では
  轍を切って空ける。南北の大路のうち大内裏の南端に接する
  2本（x=±574）はy>-40の区間にも置かない（部品v82と同じ）
- 水たまりは楕円の薄い板（z=0.07、素材は部品v70の
  MAT_Puddle、長径1.2〜3.2m）を各大路に長さ約450mあたり
  1個、乱数種818で置く。交差部とランドマークの範囲には
  置かない。確度はD（路面の使用痕の模式）
- 轍と水たまりはそれぞれ1メッシュにまとめるため新規
  オブジェクトは2件だけ。新規コレクション
  COL_74_ExteriorRefine70、evidence=procedural_life
  （部品v70の扱いどおり）。建物ではないため、朝庭・
  内裏南庭・宴の松原には触れない。常設の景観のため
  日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v97.blend"

random.seed(818)

city = bpy.data.collections.get("COL_70_City")
ew = sorted([o for o in city.objects
             if o.name.startswith("CITY_AveEW") and "Tree" not in o.name],
            key=lambda o: o.location.y)
ns = sorted([o for o in city.objects
             if o.name.startswith("CITY_AveNS") and "Tree" not in o.name],
            key=lambda o: o.location.x)
print("EW=%d NS=%d" % (len(ew), len(ns)), flush=True)
assert len(ew) == 7 and len(ns) == 8, "avenues missing"

# ランドマークの平面範囲（轍・水たまりを置かない）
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


mat_rut = bpy.data.materials["MAT_Rut"]
mat_puddle = bpy.data.materials["MAT_Puddle"]

col = bpy.data.collections.new("COL_74_ExteriorRefine70")
bpy.context.scene.collection.children.link(col)

# ---- 轍（区間ごとに薄い直方体、1メッシュにまとめる） ----
verts, faces = [], []
segments = 0
skipped_len = 0.0


def add_rut_box(x0, x1, y0, y1):
    global segments
    base = len(verts)
    for z in (0.03, 0.065):
        verts.extend([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    for q in quads:
        faces.append(tuple(base + i for i in q))
    segments += 1


def cut_intervals(lo, hi, cuts):
    """[lo,hi] から cuts（(a,b)の列）を除いた区間の列を返す。"""
    global skipped_len
    spans = [(lo, hi)]
    for a, b in cuts:
        nxt = []
        for s, e in spans:
            if b <= s or a >= e:
                nxt.append((s, e))
                continue
            skipped_len += min(e, b) - max(s, a)
            if a > s:
                nxt.append((s, a))
            if b < e:
                nxt.append((b, e))
        spans = nxt
    return [(s, e) for s, e in spans if e - s > 3.0]


HALF_GAUGE = 1.08   # 輪距2.16mの半分（部品v70と同じ）
RUT_HALF_W = 0.175  # 轍の幅0.35mの半分

# 東西の大路（車線中心 y = 中心 ± 5.5）
for ave in ew:
    cy = ave.location.y
    x_lo = ave.location.x - ave.dimensions.x / 2.0 + 4.0
    x_hi = ave.location.x + ave.dimensions.x / 2.0 - 4.0
    cuts = [(-50.0, 50.0)]  # 朱雀大路（幅84m）との交差部
    cuts += [(a.location.x - 14.0, a.location.x + 14.0) for a in ns]
    cuts += [(x0, x1) for x0, x1, y0, y1 in rects if y0 <= cy <= y1]
    spans = cut_intervals(x_lo, x_hi, cuts)
    for lane in (-5.5, 5.5):
        for off in (-HALF_GAUGE, HALF_GAUGE):
            ry = cy + lane + off
            for s, e in spans:
                add_rut_box(s, e, ry - RUT_HALF_W, ry + RUT_HALF_W)

# 南北の大路（車線中心 x = 中心 ± 4.5）
for ave in ns:
    cx = ave.location.x
    y_lo = ave.location.y - ave.dimensions.y / 2.0 + 4.0
    y_hi = ave.location.y + ave.dimensions.y / 2.0 - 4.0
    if abs(cx) < 600.0:
        y_hi = min(y_hi, -40.0)  # 大内裏の南端の手前で止める
    cuts = [(a.location.y - 16.0, a.location.y + 16.0) for a in ew]
    cuts += [(y0, y1) for x0, x1, y0, y1 in rects if x0 <= cx <= x1]
    spans = cut_intervals(y_lo, y_hi, cuts)
    for lane in (-4.5, 4.5):
        for off in (-HALF_GAUGE, HALF_GAUGE):
            rx = cx + lane + off
            for s, e in spans:
                add_rut_box(rx - RUT_HALF_W, rx + RUT_HALF_W, s, e)

mesh = bpy.data.meshes.new("AvenueRuts")
mesh.from_pydata(verts, [], faces)
mesh.update()
mesh.materials.append(mat_rut)
ob = bpy.data.objects.new("RUT_Avenues", mesh)
ob["evidence"] = "procedural_life"
col.objects.link(ob)
print("RUT_SEGMENTS=%d SKIPPED_LEN=%.0f" % (segments, skipped_len),
      flush=True)

# ---- 水たまり（楕円の薄い板、1メッシュにまとめる） ----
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
                       0.07))
    pfaces.append(tuple(base + j for j in range(NSEG)))
    puddles += 1


def try_puddles(length, place):
    n = max(4, int(length / 450.0))
    made = 0
    for i in range(n):
        t = (i + 0.5) / n + random.uniform(-0.3, 0.3) / n
        for _ in range(12):
            if place(t):
                made += 1
                break
    return made


for ave in ew:
    cy = ave.location.y
    x_lo = ave.location.x - ave.dimensions.x / 2.0 + 30.0
    x_hi = ave.location.x + ave.dimensions.x / 2.0 - 30.0

    def place_ew(t, cy=cy, x_lo=x_lo, x_hi=x_hi):
        cx = x_lo + t * (x_hi - x_lo) + random.uniform(-60.0, 60.0)
        py = cy + random.uniform(-8.5, 8.5)
        if abs(cx) < 55.0 or blocked(cx, py):
            return False
        if any(abs(cx - a.location.x) < 18.0 for a in ns):
            return False
        add_puddle(cx, py, random.uniform(1.2, 3.2),
                   random.uniform(0.8, 2.0), random.uniform(0.0, math.pi))
        return True

    try_puddles(ave.dimensions.x, place_ew)

for ave in ns:
    cx = ave.location.x
    y_lo = ave.location.y - ave.dimensions.y / 2.0 + 30.0
    y_hi = ave.location.y + ave.dimensions.y / 2.0 - 30.0
    if abs(cx) < 600.0:
        y_hi = min(y_hi, -60.0)

    def place_ns(t, cx=cx, y_lo=y_lo, y_hi=y_hi):
        cy = y_lo + t * (y_hi - y_lo) + random.uniform(-60.0, 60.0)
        px = cx + random.uniform(-7.0, 7.0)
        if blocked(px, cy):
            return False
        if any(abs(cy - a.location.y) < 20.0 for a in ew):
            return False
        add_puddle(px, cy, random.uniform(1.2, 3.2),
                   random.uniform(0.8, 2.0), random.uniform(0.0, math.pi))
        return True

    try_puddles(y_hi - y_lo, place_ns)

pmesh = bpy.data.meshes.new("AvenuePuddles")
pmesh.from_pydata(pverts, [], pfaces)
pmesh.update()
pmesh.materials.append(mat_puddle)
pob = bpy.data.objects.new("PUDDLE_Avenues", pmesh)
pob["evidence"] = "procedural_life"
col.objects.link(pob)

print("PUDDLES=%d OBJECTS=%d" % (puddles, len(col.objects)), flush=True)
assert len(col.objects) == 2 and segments > 300 and puddles > 80, \
    "ruts/puddles missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V97", flush=True)
