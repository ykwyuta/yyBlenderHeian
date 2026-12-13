"""生活の気配：市街の井戸の屋根に止まる鳥（部品v128、モデルv142）

使い方：
    blender --background heian_daidairi_detail_v141.blend \\
        --python build_refine_v142.py

モデルv141を開き、市街の井戸の屋根に止まる鳥を
置いて heian_daidairi_detail_v142.blend として保存する。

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
  棟、部品v127で市街の長屋の棟までで、市街の井戸の屋根に
  止まる鳥は一羽もなかった。
  E8・E10は未着手、E9は利用者の判断待ちのため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は市街の井戸の屋根（CTY_*_Well_WellRoof、138基）
  の棟の上面（z=2.90、屋根は2.6m×2.2m）。屋根が小さいため
  各基1羽とし、全基一律だと規則的に見えるので、市街に
  広がるよう (y, x) で並べて等間隔に50基を選び、計50羽
  止まらせた（確度D）。棟の両端を避けて中心から東西に
  ±0.6mに散らし、向きは南を中心に乱数でばらつかせる
  （乱数種818）。大きさ0.85〜1.15倍
- 新規コレクション COL_121_ExteriorRefine115、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random
import re

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v142.blend"
rng = random.Random(818)

assert not any(o.name.startswith("WELLBIRD_") for o in bpy.data.objects), \
    "well birds already exist"
assert "COL_121_ExteriorRefine115" not in bpy.data.collections

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

pat = re.compile(r"^CTY_(.+)_Well_WellRoof$")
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
                  max(c.x for c in cs) - min(c.x for c in cs),
                  max(c.y for c in cs) - min(c.y for c in cs)))
roofs.sort(key=lambda r: (r[2], r[1]))
print("WELL_ROOFS=%d" % len(roofs), flush=True)
assert len(roofs) == 138
assert all(abs(r[3] - 2.90) < 0.01 and abs(r[4] - 2.6) < 0.1
           and abs(r[5] - 2.2) < 0.1 for r in roofs)

TARGET = 50
step = len(roofs) / TARGET
chosen = [roofs[int(i * step)] for i in range(TARGET)]
assert len({c[0] for c in chosen}) == TARGET
print("FIRST_CHOSEN=%s %.1f %.1f" % (chosen[0][0], chosen[0][1], chosen[0][2]), flush=True)

col = bpy.data.collections.new("COL_121_ExteriorRefine115")
bpy.context.scene.collection.children.link(col)

n = 0
for tag, cx, cy, ztop, dx, dy in chosen:
    x = cx + rng.uniform(-0.6, 0.6)
    y = cy + rng.uniform(-0.10, 0.10)
    ob = bpy.data.objects.new("WELLBIRD_%s_%02d" % (tag, n + 1), mesh)
    ob.location = (x, y, ztop - 0.02)
    ob.rotation_euler = (0.0, 0.0, math.pi + rng.uniform(-0.9, 0.9))
    s = rng.uniform(0.85, 1.15)
    ob.scale = (s, s, s)
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    n += 1
    print("PLACED WELLBIRD %s at (%.1f, %.1f) z=%.2f" % (tag, x, y, ztop), flush=True)

print("WELLBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == 50 and len(col.objects) == n

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V142", flush=True)
