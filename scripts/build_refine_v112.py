"""生活の気配：貴族邸の脇家の干し物（部品v98、モデルv112）

使い方：
    blender --background heian_daidairi_detail_v111.blend \
        --python build_refine_v112.py

モデルv111を開き、貴族邸の脇家の庭に洗濯物の竿と布を置いて
heian_daidairi_detail_v112.blend として保存する。

内容（2026-12-09）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」に触れる要素。干し物は
  部品v69（モデルv83）で庶民町の家24軒、部品v97
  （モデルv111）で官人宅30軒に置いたが、貴族邸には
  一組もなかった。主殿の南庭ではなく、働く人の棟である
  脇家の庭に置く。炊煙は部品v94で脇家から立て済み。
  E8・E10は未着手、E9は利用者の判断待ちのため対象外
- 竿と布は部品v69の共有メッシュ（LaundryPole／
  LaundryRod／LaundryClothWhite／LaundryClothIndigo／
  LaundryClothMadder。柱2本・竿・白／藍／茜の布、
  高さ2.2m）をそのまま流用し、新規メッシュは作らない
- 置き場所は貴族邸の脇家（CTY_*_Side_Roof、187棟）の庭。
  市街に広がるよう (y, x) で並べて等間隔に候補を選び、
  脇家の壁から約3m離れた南・北・東・西（次いで約5m）の
  候補位置を順に試して、既存物（建物・塀・樹木など、
  ワールド座標の2Dバウンディングボックス）と重なら
  ない最初の場所に24組置く（乱数種818、確度D）。
  既存・選択済みの干し物の60m以内は空ける
- 新規コレクション COL_89_ExteriorRefine85、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random
import re

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v112.blend"
N_SETS = 24

random.seed(818)

# 部品v69の干し物の共有メッシュを流用する
mesh_pole = bpy.data.meshes.get("LaundryPole")
mesh_rod = bpy.data.meshes.get("LaundryRod")
cloth_meshes = [bpy.data.meshes.get(n) for n in
                ("LaundryClothWhite", "LaundryClothIndigo",
                 "LaundryClothMadder")]
assert mesh_pole and mesh_rod and all(cloth_meshes), "laundry meshes missing"

# ---- 既存の干し物の位置（竿の位置で代表） ----
existing = [(ob.location.x, ob.location.y) for ob in bpy.data.objects
            if ob.name.startswith("LAUNDRY_") and ob.name.endswith("_Rod")]
print("EXISTING_LAUNDRY=%d" % len(existing), flush=True)

# ---- 既存物との衝突判定（部品v96と同じ方式） ----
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
        continue  # 地面の薄板と、竿の高さより上にある物は無視
    if x1 - x0 > 200.0 or y1 - y0 > 200.0:
        continue  # 地面・道路などの大きな面は柱の下になるので無視
    n_blockers += 1
    for gx in range(int(x0 // CELL), int(x1 // CELL) + 1):
        for gy in range(int(y0 // CELL), int(y1 // CELL) + 1):
            grid.setdefault((gx, gy), []).append((ob.name, x0, x1, y0, y1))
print("BLOCKERS=%d" % n_blockers, flush=True)

def overlaps(x0, x1, y0, y1, margin=0.4):
    for gx in range(int((x0 - margin) // CELL), int((x1 + margin) // CELL) + 1):
        for gy in range(int((y0 - margin) // CELL), int((y1 + margin) // CELL) + 1):
            for nm, bx0, bx1, by0, by1 in grid.get((gx, gy), ()):
                if (x0 - margin < bx1 and x1 + margin > bx0 and
                        y0 - margin < by1 and y1 + margin > by0):
                    return nm
    return None

# ---- 貴族邸の脇家の屋根（CTY_<tag>_Side_Roof） ----
pat = re.compile(r"^CTY_.+_Side_Roof$")
roofs = []
for ob in bpy.data.objects:
    if ob.type != 'MESH' or not pat.match(ob.name):
        continue
    x0, x1, y0, y1, _z0, _z1 = world_bbox(ob)
    roofs.append((ob.name, (x0 + x1) / 2.0, (y0 + y1) / 2.0,
                  x1 - x0, y1 - y0))
print("NOBLE_SIDE_ROOFS=%d" % len(roofs), flush=True)
assert len(roofs) > 100, "too few noble side roofs"

roofs.sort(key=lambda r: (r[2], r[1]))
stride = len(roofs) / N_SETS
candidates = [roofs[int(i * stride)] for i in range(N_SETS)]
extra = [r for r in roofs if r not in candidates]
candidates = candidates + extra

col = bpy.data.collections.new("COL_89_ExteriorRefine85")
bpy.context.scene.collection.children.link(col)

def new_obj(name, mesh, loc, rot=(0.0, 0.0, 0.0)):
    ob = bpy.data.objects.new(name, mesh)
    ob.location = loc
    ob.rotation_euler = rot
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    return ob

placed = []
skipped = 0
for (name, cx, cy, rdx, rdy) in candidates:
    if len(placed) >= N_SETS:
        break
    hx, hy = rdx / 2.0, rdy / 2.0
    trials = []
    for d in (3.2, 5.0):
        trials += [(cx, cy - (hy + d), 1.0, 0.0),
                   (cx, cy + (hy + d), 1.0, 0.0),
                   (cx + (hx + d), cy, 0.0, 1.0),
                   (cx - (hx + d), cy, 0.0, 1.0)]
    chosen = None
    for (sx, sy, ddx, ddy) in trials:
        if any((sx - px) ** 2 + (sy - py) ** 2 < 60.0 ** 2
               for (px, py) in existing + placed):
            continue
        if ddx > 0:
            rect = (sx - 1.8, sx + 1.8, sy - 0.4, sy + 0.4)
        else:
            rect = (sx - 0.4, sx + 0.4, sy - 1.8, sy + 1.8)
        if overlaps(*rect) is None:
            chosen = (sx, sy, ddx, ddy)
            break
    if chosen is None:
        skipped += 1
        continue
    sx, sy, ddx, ddy = chosen
    placed.append((sx, sy))
    base = "LAUNDRY_" + name[4:-5]  # "CTY_" と "_Roof" を除く
    for tag, off in (("PoleA", -1.6), ("PoleB", 1.6)):
        new_obj(base + "_" + tag, mesh_pole,
                (sx + off * ddx, sy + off * ddy, 0.0))
    new_obj(base + "_Rod", mesh_rod, (sx, sy, 2.0),
            rot=(0.0, 0.0, 0.0 if ddx > 0 else math.pi / 2.0))
    n_cloth = random.choice((2, 3))
    offs = random.sample((-1.05, 0.0, 1.05), n_cloth)
    for i, off in enumerate(offs):
        tilt = random.uniform(-0.08, 0.08)
        yaw = random.uniform(-0.05, 0.05)
        rot = (tilt, 0.0, yaw) if ddx > 0 else (0.0, tilt, math.pi / 2.0 + yaw)
        new_obj(base + "_Cloth%d" % (i + 1), random.choice(cloth_meshes),
                (sx + off * ddx, sy + off * ddy, 2.0), rot=rot)
    print("PLACED LAUNDRY at (%.1f, %.1f) dir=(%.0f,%.0f) cloths=%d from %s"
          % (sx, sy, ddx, ddy, n_cloth, name), flush=True)

print("LAUNDRY_SETS=%d OBJECTS=%d SKIPPED=%d"
      % (len(placed), len(col.objects), skipped), flush=True)
assert len(placed) == N_SETS, "placed %d of %d" % (len(placed), N_SETS)
xs = [p[0] for p in placed]
ys = [p[1] for p in placed]
print("PLACED X %.1f..%.1f Y %.1f..%.1f" % (min(xs), max(xs), min(ys), max(ys)),
      flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V112", flush=True)
