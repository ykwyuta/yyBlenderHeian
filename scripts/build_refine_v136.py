"""生活の気配：貴族邸の脇家の棟に止まる鳥（部品v122、モデルv136）

使い方：
    blender --background heian_daidairi_detail_v135.blend \\
        --python build_refine_v136.py

モデルv135を開き、貴族邸の脇家の棟に止まる鳥を
置いて heian_daidairi_detail_v136.blend として保存する。

内容（2026-12-12）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「鳥」に触れる要素。鳥は
  部品v63で遠景の群れ、部品v106で水面の水鳥、部品v107で
  寺の本堂の棟、部品v108で大門の棟、部品v109で朝堂院の
  堂の棟、部品v110で内裏の殿舎の棟、部品v111で豊楽殿・
  中和院・真言院の棟、部品v112で内裏の門の棟、部品v113で
  朝堂院の門・楼・小安殿の棟、部品v114で官衙・東雅院・
  内酒殿の棟、部品v115で東市・西市の屋台の屋根、部品v116で
  貴族邸の主殿の棟、部品v117で官人宅の主屋の棟、部品v118で
  庶民町の家の棟、部品v119で回廊の棟、部品v120で築地塀の
  笠、部品v121で塔の各層の屋根までで、市街の住まいのうち
  貴族邸の脇家の棟に止まる鳥は一羽もなかった（干し物は
  部品v112で実施済み）。E8・E10は未着手、E9は利用者の
  判断待ちのため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は貴族邸の脇家（CTY_*_Side_Roof_Ridge、187棟）の
  棟瓦の上面（z=4.60、棟は東西方向で長さ7.8m）。全棟に
  一律に置くと規則的に見えるため、市街に広がるよう
  (y, x) で並べて等間隔に40棟を選び、各棟1〜2羽を
  ばらつかせて計60羽止まらせた（確度D）。棟の両端を
  避けて東西方向に中心から散らし（鳥同士は1.2m以上
  離す）、向きは南を中心に乱数でばらつかせる
  （乱数種818）。大きさ0.85〜1.15倍
- 新規コレクション COL_115_ExteriorRefine109、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random
import re

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v136.blend"
rng = random.Random(818)

assert not any(o.name.startswith("NSBIRD_") for o in bpy.data.objects), \
    "noble side-house birds already exist"
assert "COL_115_ExteriorRefine109" not in bpy.data.collections

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

pat = re.compile(r"^CTY_(.+)_Side_Roof_Ridge$")
roofs = []
for ob in bpy.data.objects:
    m = pat.match(ob.name)
    if ob.type != 'MESH' or not m:
        continue
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    roofs.append((m.group(1),
                  (min(c.x for c in cs) + max(c.x for c in cs)) / 2.0,
                  (min(c.y for c in cs) + max(c.y for c in cs)) / 2.0,
                  max(c.z for c in cs),
                  max(c.x for c in cs) - min(c.x for c in cs)))
roofs.sort(key=lambda r: (r[2], r[1]))
print("NOBLE_SIDE_ROOFS=%d" % len(roofs), flush=True)
assert len(roofs) == 187
assert all(abs(r[3] - 4.60) < 0.01 and abs(r[4] - 7.8) < 0.01 for r in roofs)

# 市街に広がるよう等間隔に40棟選ぶ
TARGET = 40
step = len(roofs) / TARGET
chosen = [roofs[int(i * step)] for i in range(TARGET)]
assert len({c[0] for c in chosen}) == TARGET

# 羽数は1〜2羽でばらつかせる（計60羽、規則的に見えないように）
counts = [1, 2] * (TARGET // 2)
rng.shuffle(counts)
assert sum(counts) == 60

col = bpy.data.collections.new("COL_115_ExteriorRefine109")
bpy.context.scene.collection.children.link(col)

n = 0
for (tag, cx, cy, ztop, _dx), cnt in zip(chosen, counts):
    # 棟（中心±3.9m、両端を避ける）の範囲に、1.2m以上離して散らす
    offsets = []
    while len(offsets) < cnt:
        cand = rng.uniform(-3.0, 3.0)
        if all(abs(cand - o) >= 1.2 for o in offsets):
            offsets.append(cand)
    offsets.sort()
    for off in offsets:
        x = cx + off
        y = cy + rng.uniform(-0.12, 0.12)
        ob = bpy.data.objects.new("NSBIRD_%s_%02d" % (tag, n + 1), mesh)
        ob.location = (x, y, ztop - 0.02)
        # 鳥の前方（+Y）を南へ向ける
        ob.rotation_euler = (0.0, 0.0, math.pi + rng.uniform(-0.9, 0.9))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED NSBIRD %s at (%.1f, %.1f) z=%.2f"
              % (tag, x, y, ztop), flush=True)

print("NSBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == 60 and len(col.objects) == n

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V136", flush=True)
