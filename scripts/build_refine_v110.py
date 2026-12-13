"""生活の気配：市街の寺の常夜灯（部品v96、モデルv110）

使い方：
    blender --background heian_daidairi_detail_v109.blend \\
        --python build_refine_v110.py

モデルv109を開き、市街の寺の本堂の南面に常夜灯を置いて
heian_daidairi_detail_v110.blend として保存する。

内容（2026-12-09）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「灯火」に触れる要素。
  提案は「貴族邸の灯台・寺の常夜灯・門の篝火を光源つきで
  置く」だが、寺の常夜灯は部品v71（モデルv85）で東寺・
  西寺の各2基までで、市街に模式配置された寺（鐘楼と塔を
  持つ10か所）には一基もなかった。貴族邸の灯台は部品v95
  で実施済み。E8・E10は未着手、E9は利用者の判断待ちの
  ため対象外
- 常夜灯は部品v71の共有メッシュ（LanternBase／
  LanternShaft／LanternFrame／LanternRoof／LanternJewel／
  FlameConeSmall。石の台座＋軸＋四隅の柱だけの開いた
  火袋＋炎＋石の笠＋金の宝珠、高さ約2.4m）をそのまま
  流用し、新規メッシュは作らない
- 置き場所は市街の寺10か所（CTY_*_Belfry_Bell で特定）の
  本堂（同接頭辞の Main_Roof）の南面の両脇に各2基、
  計20基。東寺・西寺の常夜灯と同じ置き方で、本堂の南面
  から7〜16m離れた候補位置を順に試して、既存物（建物・
  塀・樹木・既存の灯籠など、ワールド座標の2Dバウン
  ディングボックス）と重ならない最初の場所に置く
  （確度D）。点光源は1基あたり1つ（40W、暖色、影なし。
  部品v71の常夜灯と同じ）
- 新規コレクション COL_87_ExteriorRefine83、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v110.blend"

# 部品v71の常夜灯の共有メッシュを流用する
MESH_NAMES = ("LanternBase", "LanternShaft", "LanternFrame",
              "LanternRoof", "LanternJewel", "FlameConeSmall")
meshes = {n: bpy.data.meshes.get(n) for n in MESH_NAMES}
assert all(meshes.values()), "lantern meshes missing: %s" % meshes

# ---- 市街の寺（鐘楼を持つ区画）とその本堂 ----
temples = []
for ob in bpy.data.objects:
    if not (ob.name.startswith("CTY_") and
            ob.name.endswith("_Belfry_Bell")):
        continue
    prefix = ob.name[:-len("Belfry_Bell")]
    roof = bpy.data.objects.get(prefix + "Main_Roof")
    assert roof is not None, "main roof missing for %s" % prefix
    cs = [roof.matrix_world @ Vector(c) for c in roof.bound_box]
    temples.append((prefix.rstrip("_"),
                    sum(c.x for c in cs) / 8.0,
                    min(c.x for c in cs), max(c.x for c in cs),
                    min(c.y for c in cs), max(c.y for c in cs)))
temples.sort(key=lambda e: (e[4], e[1]))
print("CITY_TEMPLES=%d" % len(temples), flush=True)
assert len(temples) == 10, "unexpected temple count"

# ---- 既存物との衝突判定（部品v95と同じ方式） ----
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
        continue  # 地面の薄板と、常夜灯の高さより上にある物は無視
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

def find_spot(temple, side):
    """本堂の南面の片脇（side=+1東／-1西）の候補位置を順に試す"""
    _tag, cx, _x0, _x1, y0, _y1 = temple
    cands = [(cx + side * 10.0, y0 - 7.0),
             (cx + side * 14.0, y0 - 12.0),
             (cx + side * 6.0, y0 - 16.0),
             (cx + side * 18.0, y0 - 7.0),
             (cx + side * 10.0, y0 - 20.0),
             (cx + side * 22.0, y0 - 14.0)]
    for x, y in cands:
        if overlaps(x, y) is None:
            return x, y
    return None

chosen = []
for temple in temples:
    for side, suffix in ((1, "E"), (-1, "W")):
        spot = find_spot(temple, side)
        if spot is None:
            print("SKIP %s_%s no free spot south of main hall"
                  % (temple[0], suffix), flush=True)
            continue
        chosen.append((temple, suffix, spot[0], spot[1]))
print("CHOSEN=%d" % len(chosen), flush=True)
assert len(chosen) >= 16, "too few lanterns placed"

col = bpy.data.collections.new("COL_87_ExteriorRefine83")
bpy.context.scene.collection.children.link(col)

def new_obj(name, mesh, loc, rot_z=0.0):
    ob = bpy.data.objects.new(name, mesh)
    ob.location = loc
    if rot_z:
        ob.rotation_euler = (0.0, 0.0, rot_z)
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    return ob

for temple, suffix, x, y in chosen:
    tag = "JOYATO_%s_%s" % (temple[0], suffix)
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

print("JOYATO=%d OBJECTS=%d" % (len(chosen), len(col.objects)), flush=True)
assert len(col.objects) == len(chosen) * 7

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V110", flush=True)
