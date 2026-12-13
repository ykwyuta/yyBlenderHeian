"""生活の気配：貴族邸の灯台（部品v95、モデルv109）

使い方：
    blender --background heian_daidairi_detail_v108.blend \\
        --python build_refine_v109.py

モデルv108を開き、貴族邸の主殿の南庭に灯台を置いて
heian_daidairi_detail_v109.blend として保存する。

内容（2026-12-09）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の残件「灯火」。提案は
  「貴族邸の灯台・寺の常夜灯・門の篝火を光源つきで置く」
  だが、部品v71（モデルv85）では門の篝火6基と東寺・
  西寺の常夜灯4基までで、貴族邸の灯台は未実施だった。
  E8・E10は未着手、E9は利用者の判断待ちのため対象外
- 灯台は部品v71の常夜灯の共有メッシュ（LanternBase／
  LanternShaft／LanternFrame／LanternRoof／LanternJewel／
  FlameConeSmall。石の台座＋軸＋四隅の柱だけの開いた
  火袋＋炎＋石の笠＋金の宝珠、高さ約2.4m）をそのまま
  流用し、新規メッシュは作らない。市街の既存の石灯籠
  （火袋が石の無垢の箱）には手を入れない
- 置き場所は貴族邸の主殿（CTY_*_Main_Roof、197棟）の
  南庭。市街に広がるよう (y, x) で並べて等間隔に30邸を
  選び、主殿の南面から7〜12m離れた候補位置を順に試して、
  既存物（建物・塀・樹木・既存の灯籠など、ワールド座標の
  2Dバウンディングボックス）と重ならない最初の場所に
  1基ずつ置く（乱数種818、確度D）。点光源は1基あたり
  1つ（40W、暖色、影なし。部品v71の常夜灯と同じ）
- 新規コレクション COL_86_ExteriorRefine82、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random
import re

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v109.blend"
rng = random.Random(818)

# 部品v71の常夜灯の共有メッシュを流用する
MESH_NAMES = ("LanternBase", "LanternShaft", "LanternFrame",
              "LanternRoof", "LanternJewel", "FlameConeSmall")
meshes = {n: bpy.data.meshes.get(n) for n in MESH_NAMES}
assert all(meshes.values()), "lantern meshes missing: %s" % meshes

# ---- 貴族邸の主殿 ----
pat = re.compile(r"^CTY_(.+)_Main_Roof$")
estates = []
for ob in bpy.data.objects:
    m = pat.match(ob.name)
    if ob.type != 'MESH' or not m:
        continue
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    estates.append((m.group(1),
                    sum(c.x for c in cs) / 8.0,
                    min(c.x for c in cs), max(c.x for c in cs),
                    min(c.y for c in cs), max(c.y for c in cs)))
estates.sort(key=lambda e: (e[4], e[1]))
print("NOBLE_MAIN_ROOFS=%d" % len(estates), flush=True)
assert len(estates) > 100

# ---- 既存物との衝突判定（部品v71と同じ方式） ----
def world_bbox(ob):
    xs, ys, zs = [], [], []
    for c in ob.bound_box:
        v = ob.matrix_world @ Vector(c)
        xs.append(v.x)
        ys.append(v.y)
        zs.append(v.z)
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)

# 50mグリッドに分けて照合を速くする
CELL = 50.0
grid = {}
n_blockers = 0
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    x0, x1, y0, y1, z0, z1 = world_bbox(ob)
    if z1 <= 0.15 or z0 > 2.6:
        continue  # 地面の薄板と、灯台の高さより上にある物は無視
    if x1 - x0 > 200.0 or y1 - y0 > 200.0:
        continue  # 地面・道路などの大きな面は台座の下になるので無視
    n_blockers += 1
    for gx in range(int(x0 // CELL), int(x1 // CELL) + 1):
        for gy in range(int(y0 // CELL), int(y1 // CELL) + 1):
            grid.setdefault((gx, gy), []).append((ob.name, x0, x1, y0, y1))
print("BLOCKERS=%d" % n_blockers, flush=True)

def overlaps(x, y, half=0.45, margin=0.5):
    gx, gy = int(x // CELL), int(y // CELL)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for nm, bx0, bx1, by0, by1 in grid.get((gx + dx, gy + dy), ()):
                if (x - half - margin < bx1 and x + half + margin > bx0 and
                        y - half - margin < by1 and y + half + margin > by0):
                    return nm
    return None

def find_spot(estate):
    """主殿の南庭の候補位置を順に試す"""
    _tag, cx, x0, x1, y0, _y1 = estate
    cands = [(cx + 10.0, y0 - 7.0), (cx - 10.0, y0 - 7.0),
             (cx + 14.0, y0 - 12.0), (cx - 14.0, y0 - 12.0),
             (cx, y0 - 9.0), (cx + 6.0, y0 - 16.0),
             (cx - 6.0, y0 - 16.0), (cx + 18.0, y0 - 7.0),
             (cx - 18.0, y0 - 7.0)]
    for x, y in cands:
        if overlaps(x, y) is None:
            return x, y
    return None

# 等間隔に30邸選ぶ。置けない邸は次の候補へ送る
TARGET = 30
stride = len(estates) / float(TARGET)
chosen = []
i = 0
while len(chosen) < TARGET and i < len(estates) * 2:
    estate = estates[int(i * stride) % len(estates)]
    i += 1
    if any(e[0] == estate[0] for e, _x, _y in chosen):
        continue
    spot = find_spot(estate)
    if spot is None:
        print("SKIP %s no free spot south of main hall" % estate[0],
              flush=True)
        continue
    chosen.append((estate, spot[0], spot[1]))
print("CHOSEN=%d" % len(chosen), flush=True)
assert len(chosen) >= 24, "too few estates placed"

col = bpy.data.collections.new("COL_86_ExteriorRefine82")
bpy.context.scene.collection.children.link(col)

def new_obj(name, mesh, loc, rot_z=0.0):
    ob = bpy.data.objects.new(name, mesh)
    ob.location = loc
    if rot_z:
        ob.rotation_euler = (0.0, 0.0, rot_z)
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    return ob

for estate, x, y in chosen:
    tag = "TODAI_" + estate[0]
    # 部品v71の常夜灯と同じ組み立て（高さ約2.4m）
    new_obj(tag + "_Base", meshes["LanternBase"], (x, y, 0.175))
    new_obj(tag + "_Shaft", meshes["LanternShaft"], (x, y, 0.85))
    new_obj(tag + "_Frame", meshes["LanternFrame"], (x, y, 1.35))
    new_obj(tag + "_Flame", meshes["FlameConeSmall"], (x, y, 1.42))
    new_obj(tag + "_Roof", meshes["LanternRoof"], (x, y, 1.97),
            rot_z=math.pi / 4.0)
    new_obj(tag + "_Jewel", meshes["LanternJewel"], (x, y, 2.32))
    ld = bpy.data.lights.new(tag + "_Light", 'POINT')
    ld.energy = 40.0
    ld.color = (1.0, 0.5, 0.18)
    ld.use_shadow = False
    lob = bpy.data.objects.new(tag + "_Light", ld)
    lob.location = (x, y, 1.65)
    lob["evidence"] = "procedural_life"
    col.objects.link(lob)
    print("PLACED %s at (%.1f, %.1f)" % (tag, x, y), flush=True)

print("TODAI=%d OBJECTS=%d" % (len(chosen), len(col.objects)), flush=True)
assert len(col.objects) == len(chosen) * 7

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V109", flush=True)
