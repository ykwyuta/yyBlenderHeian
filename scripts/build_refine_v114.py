"""生活の気配：庶民町の灯台（部品v100、モデルv114）

使い方：
    blender --background heian_daidairi_detail_v113.blend \\
        --python build_refine_v114.py

モデルv113を開き、庶民町の家の庭に灯台を置いて
heian_daidairi_detail_v114.blend として保存する。

内容（2026-12-09）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「灯火」に触れる要素。
  灯火は部品v71（モデルv85）で門の篝火と東寺・西寺の
  常夜灯、部品v95（モデルv109）で貴族邸の灯台、部品v96
  （モデルv110）で市街の寺の常夜灯、部品v99（モデル
  v113）で官人宅の灯台まで広げたが、庶民町には一基も
  なく、庶民町の帯だけ夜の灯りが薄かった。E8・E10は
  未着手、E9は利用者の判断待ちのため対象外
- 灯台は部品v71の常夜灯の共有メッシュ（LanternBase／
  LanternShaft／LanternFrame／LanternRoof／LanternJewel／
  FlameConeSmall。石の台座＋軸＋四隅の柱だけの開いた
  火袋＋炎＋石の笠＋金の宝珠、高さ約2.4m）をそのまま
  流用し、新規メッシュは作らない。市街の既存の石灯籠
  （火袋が石の無垢の箱）には手を入れない。点光源は
  1基あたり1つ（40W、暖色、影なし。部品v71と同じ）
- 置き場所は庶民町の家（CTY_*_S<数字>_Roof）の庭。
  市街に広がるよう (y, x) で並べて等間隔に候補を選び、
  家の南側（約3〜9m）を優先し、次いで北・東・西
  （約3m、次いで約5m）の候補位置を順に試して、
  既存物（建物・塀・樹木など、
  ワールド座標の2Dバウンディングボックス）と重なら
  ない最初の場所に30基置く（乱数種818、確度D）。
  既存・選択済みの灯り（灯台・常夜灯・篝火）の60m以内
  は空ける
- 新規コレクション COL_92_ExteriorRefine87（COL_91は
  利用者の環境レイヤーが使用中のため飛ばす）、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random
import re

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v114.blend"
N_LANTERNS = 30

random.seed(818)

# 部品v71の常夜灯の共有メッシュを流用する
MESH_NAMES = ("LanternBase", "LanternShaft", "LanternFrame",
              "LanternRoof", "LanternJewel", "FlameConeSmall")
meshes = {n: bpy.data.meshes.get(n) for n in MESH_NAMES}
assert all(meshes.values()), "lantern meshes missing: %s" % meshes

# ---- 既存の灯りの位置（台座の位置で代表） ----
existing = [(ob.location.x, ob.location.y) for ob in bpy.data.objects
            if ob.name.startswith(("TODAI_", "JOYATO_", "KAGARIBI_"))
            and ob.name.endswith("_Base")]
print("EXISTING_LIGHTS=%d" % len(existing), flush=True)

# ---- 既存物との衝突判定（部品v97と同じ方式） ----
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

# ---- 庶民町の家の屋根（CTY_<tag>_S<数字>_Roof） ----
pat = re.compile(r"^CTY_.+_S\d+_Roof$")
roofs = []
for ob in bpy.data.objects:
    if ob.type != 'MESH' or not pat.match(ob.name):
        continue
    x0, x1, y0, y1, _z0, _z1 = world_bbox(ob)
    roofs.append((ob.name, (x0 + x1) / 2.0, (y0 + y1) / 2.0,
                  x1 - x0, y1 - y0))
print("COMMONER_ROOFS=%d" % len(roofs), flush=True)
assert len(roofs) > 100, "too few commoner roofs"

roofs.sort(key=lambda r: (r[2], r[1]))
stride = len(roofs) / N_LANTERNS
candidates = [roofs[int(i * stride)] for i in range(N_LANTERNS)]
extra = [r for r in roofs if r not in candidates]
candidates = candidates + extra

col = bpy.data.collections.new("COL_92_ExteriorRefine87")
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
skipped = 0
sides = {}
for (name, cx, cy, rdx, rdy) in candidates:
    if len(placed) >= N_LANTERNS:
        break
    hx, hy = rdx / 2.0, rdy / 2.0
    trials = [("S", cx, cy - (hy + d)) for d in (3.2, 5.0, 7.0, 9.0)]
    for d in (3.2, 5.0):
        trials += [("N", cx, cy + (hy + d)),
                   ("E", cx + (hx + d), cy),
                   ("W", cx - (hx + d), cy)]
    chosen = None
    for (side, sx, sy) in trials:
        if any((sx - px) ** 2 + (sy - py) ** 2 < 60.0 ** 2
               for (px, py) in existing + placed):
            continue
        if overlaps(sx, sy) is None:
            chosen = (side, sx, sy)
            break
    if chosen is None:
        skipped += 1
        continue
    side, sx, sy = chosen
    sides[side] = sides.get(side, 0) + 1
    placed.append((sx, sy))
    tag = "TODAI_" + name[4:-5]  # "CTY_" と "_Roof" を除く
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
    print("PLACED %s side=%s at (%.1f, %.1f)" % (tag, side, sx, sy),
          flush=True)

print("TODAI=%d OBJECTS=%d SKIPPED=%d SIDES=%s"
      % (len(placed), len(col.objects), skipped, sides), flush=True)
assert len(placed) == N_LANTERNS, "placed %d of %d" % (len(placed),
                                                        N_LANTERNS)
assert len(col.objects) == len(placed) * 7
xs = [p[0] for p in placed]
ys = [p[1] for p in placed]
print("PLACED X %.1f..%.1f Y %.1f..%.1f" % (min(xs), max(xs), min(ys), max(ys)),
      flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V114", flush=True)
