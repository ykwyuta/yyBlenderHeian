"""生活の気配：市街の長屋の棟に止まる鳥（部品v127、モデルv141）

使い方：
    blender --background heian_daidairi_detail_v140.blend \\
        --python build_refine_v141.py

モデルv140を開き、市街の長屋の棟に止まる鳥を
置いて heian_daidairi_detail_v141.blend として保存する。

内容（2026-12-13）：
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
  笠、部品v121で塔の各層の屋根、部品v122で貴族邸の脇家の
  棟、部品v123で貴族邸の釣殿の棟、部品v124で貴族邸の蔵の
  棟、部品v125で市街の邸宅の門の棟、部品v126で市街の厩の
  棟までで、市街の長屋の棟に止まる鳥は一羽もなかった。
  E8・E10は未着手、E9は利用者の判断待ちのため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は市街の長屋の棟（CTY_*_NagayaRoof_Ridge、102棟）
  の棟瓦の上面（z=5.01、棟は東西方向で長さ81.9m）。棟が
  長いため全棟一律だと規則的に見えるので、市街に広がる
  よう (y, x) で並べて等間隔に30棟を選び、各棟2羽を
  離して計60羽止まらせた（確度D）。棟の両端を避けて
  中心から棟長の±40%に散らし（鳥同士は10m以上離す）、
  向きは南を中心に乱数でばらつかせる（乱数種818）。
  大きさ0.85〜1.15倍
- 新規コレクション COL_120_ExteriorRefine114、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random
import re

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v141.blend"
rng = random.Random(818)

assert not any(o.name.startswith("NAGABIRD_") for o in bpy.data.objects), \
    "nagaya birds already exist"
assert "COL_120_ExteriorRefine114" not in bpy.data.collections

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

pat = re.compile(r"^CTY_(.+)_NagayaRoof_Ridge$")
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
print("NAGAYA_ROOFS=%d" % len(roofs), flush=True)
assert len(roofs) == 102
assert all(abs(r[3] - 5.01) < 0.01 and abs(r[4] - 81.9) < 0.1 for r in roofs)

TARGET = 30
step = len(roofs) / TARGET
chosen = [roofs[int(i * step)] for i in range(TARGET)]
assert len({c[0] for c in chosen}) == TARGET
print("FIRST_CHOSEN=%s %.1f %.1f" % (chosen[0][0], chosen[0][1], chosen[0][2]), flush=True)

col = bpy.data.collections.new("COL_120_ExteriorRefine114")
bpy.context.scene.collection.children.link(col)

n = 0
for tag, cx, cy, ztop, dx in chosen:
    xs = []
    for _ in range(2):
        for _try in range(50):
            x = cx + rng.uniform(-0.40, 0.40) * dx
            if all(abs(x - px) >= 10.0 for px in xs):
                break
        xs.append(x)
        y = cy + rng.uniform(-0.10, 0.10)
        ob = bpy.data.objects.new("NAGABIRD_%s_%02d" % (tag, n + 1), mesh)
        ob.location = (x, y, ztop - 0.02)
        ob.rotation_euler = (0.0, 0.0, math.pi + rng.uniform(-0.9, 0.9))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED NAGABIRD %s at (%.1f, %.1f) z=%.2f" % (tag, x, y, ztop), flush=True)

print("NAGABIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == 60 and len(col.objects) == n

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V141", flush=True)
