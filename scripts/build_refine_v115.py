"""生活の気配：東市・西市の灯台（部品v101、モデルv115）

使い方：
    blender --background heian_daidairi_detail_v114.blend \\
        --python build_refine_v115.py

モデルv114を開き、東市・西市の広場に灯台を置いて
heian_daidairi_detail_v115.blend として保存する。

内容（2026-12-09）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「灯火」に触れる要素。
  灯火は部品v71（モデルv85）で門の篝火と東寺・西寺の
  常夜灯、部品v95（モデルv109）で貴族邸の灯台、部品v96
  （モデルv110）で市街の寺の常夜灯、部品v99（モデル
  v113）で官人宅の灯台、部品v100（モデルv114）で庶民町
  の灯台まで広げたが、東市・西市には一基もなく、市の
  広場だけ夜の灯りがなかった。E8・E10は未着手、E9は
  利用者の判断待ちのため対象外
- 灯台は部品v71の常夜灯の共有メッシュ（LanternBase／
  LanternShaft／LanternFrame／LanternRoof／LanternJewel／
  FlameConeSmall。石の台座＋軸＋四隅の柱だけの開いた
  火袋＋炎＋石の笠＋金の宝珠、高さ約2.4m）をそのまま
  流用し、新規メッシュは作らない。市街の既存の石灯籠
  （火袋が石の無垢の箱）には手を入れていない。点光源は
  1基あたり1つ（40W、暖色、影なし。部品v71と同じ）
- 置き場所は東市・西市の広場（LM_EAST_MKT_Plaza／
  LM_WEST_MKT_Plaza、各250m四方）の屋台列の間。屋台は
  4列×5棟が44m間隔で並ぶため、棟と棟の中間
  （中心から±22m・±66m）と列と列の中間
  （中心から-44m・0m・+44m）の交点に各市12基、計24基
  置く（確度D）。既存物（建物・塀・樹木など、
  ワールド座標の2Dバウンディングボックス）と重なる
  位置には置かないことを照合する
- 新規コレクション COL_93_ExteriorRefine88、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random
import re

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v115.blend"

random.seed(818)

# 部品v71の常夜灯の共有メッシュを流用する
MESH_NAMES = ("LanternBase", "LanternShaft", "LanternFrame",
              "LanternRoof", "LanternJewel", "FlameConeSmall")
meshes = {n: bpy.data.meshes.get(n) for n in MESH_NAMES}
assert all(meshes.values()), "lantern meshes missing: %s" % meshes

# ---- 既存物との衝突判定（部品v100と同じ方式） ----
def world_bbox(ob):
    xs, ys, zs = [], [], []
    for c in ob.bound_box:
        v = ob.matrix_world @ Vector(c)
        xs.append(v.x)
        ys.append(v.y)
        zs.append(v.z)
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)

CELL = 50.0
grid = {}
n_blockers = 0
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    if ob.name.startswith(("SMOKE_", "BIRD_")):
        continue
    x0, x1, y0, y1, z0, z1 = world_bbox(ob)
    if z1 <= 0.15 or z0 > 2.6:
        continue  # 地面の薄板と、灯台の高さより上にある物は無視
    if x1 - x0 > 200.0 or y1 - y0 > 200.0:
        continue  # 広場・地面・道路などの大きな面は台座の下になるので無視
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

# ---- 東市・西市の広場と屋台列 ----
markets = []
for side in ("EAST", "WEST"):
    plaza = bpy.data.objects.get("LM_%s_MKT_Plaza" % side)
    assert plaza is not None, "plaza missing: %s" % side
    x0, x1, y0, y1, _z0, _z1 = world_bbox(plaza)
    pat = re.compile(r"^LM_%s_MKT_Stall\d+_\d+_Roof$" % side)
    stalls = [ob for ob in bpy.data.objects if pat.match(ob.name)]
    print("MARKET %s plaza x %.1f..%.1f y %.1f..%.1f stalls=%d"
          % (side, x0, x1, y0, y1, len(stalls)), flush=True)
    assert len(stalls) == 20, "stalls %d" % len(stalls)
    markets.append((side, (x0 + x1) / 2.0, (y0 + y1) / 2.0))

col = bpy.data.collections.new("COL_93_ExteriorRefine88")
bpy.context.scene.collection.children.link(col)

def new_obj(name, mesh, loc, rot_z=0.0):
    ob = bpy.data.objects.new(name, mesh)
    ob.location = loc
    if rot_z:
        ob.rotation_euler = (0.0, 0.0, rot_z)
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    return ob

placed = []
for (side, cx, cy) in markets:
    # 屋台は中心からx=0・±44・±88、y=-66・-22・+22・+66に並ぶ。
    # 灯台は棟と棟の中間（x=±22・±66）と列と列の中間
    # （y=-44・0・+44）の交点に置く
    for iy, dy in enumerate((-44.0, 0.0, 44.0)):
        for ix, dx in enumerate((-66.0, -22.0, 22.0, 66.0)):
            sx, sy = cx + dx, cy + dy
            hit = overlaps(sx, sy)
            assert hit is None, "blocked %s (%d,%d) by %s" % (side, ix, iy, hit)
            placed.append((sx, sy))
            tag = "TODAI_%s_MKT_%d_%d" % (side, iy, ix)
            # 部品v71の常夜灯と同じ組み立て（高さ約2.4m）
            new_obj(tag + "_Base", meshes["LanternBase"], (sx, sy, 0.175))
            new_obj(tag + "_Shaft", meshes["LanternShaft"], (sx, sy, 0.85))
            new_obj(tag + "_Frame", meshes["LanternFrame"], (sx, sy, 1.35))
            new_obj(tag + "_Flame", meshes["FlameConeSmall"], (sx, sy, 1.42))
            new_obj(tag + "_Roof", meshes["LanternRoof"], (sx, sy, 1.97),
                    rot_z=math.pi / 4.0)
            new_obj(tag + "_Jewel", meshes["LanternJewel"], (sx, sy, 2.32))
            ld = bpy.data.lights.new(tag + "_Light", 'POINT')
            ld.energy = 40.0
            ld.color = (1.0, 0.5, 0.18)
            ld.use_shadow = False
            lob = bpy.data.objects.new(tag + "_Light", ld)
            lob.location = (sx, sy, 1.65)
            lob["evidence"] = "procedural_life"
            col.objects.link(lob)
            print("PLACED %s at (%.1f, %.1f)" % (tag, sx, sy), flush=True)

print("TODAI=%d OBJECTS=%d" % (len(placed), len(col.objects)), flush=True)
assert len(placed) == 24, "placed %d of 24" % len(placed)
assert len(col.objects) == len(placed) * 7

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V115", flush=True)
