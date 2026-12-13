"""生活の気配：築地塀の笠に止まる鳥（部品v120、モデルv134）

使い方：
    blender --background heian_daidairi_detail_v133.blend \\
        --python build_refine_v134.py

モデルv133を開き、大内裏外郭の築地塀の笠に止まる鳥を
置いて heian_daidairi_detail_v134.blend として保存する。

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
  庶民町の家の棟、部品v119で回廊の棟までで、大内裏を
  囲む築地塀の笠に止まる鳥は一羽もなかった。E8・E10は
  未着手、E9は利用者の判断待ちのため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は築地塀16区画（東西南北各4区画）の笠の棟
  （WALL_Tsuiji_*_Seg_CapRidge、上面z=5.59）の上。各区画
  273〜556mと長いため、長さに応じて2〜4羽を不規則に
  散らし（鳥同士は20m以上離し、門の開口付近＝区画の
  端6mは避ける）、向きは塀の外側を中心に乱数で
  ばらつかせる（乱数種818、確度D）。大きさ0.85〜1.15倍
- 新規コレクション COL_113_ExteriorRefine107、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random
import re

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v134.blend"
rng = random.Random(818)

assert not any(o.name.startswith("TSUBIRD_") for o in bpy.data.objects), \
    "wall birds already exist"

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

pat = re.compile(r"^WALL_Tsuiji_(East|West|North|South)_Seg_CapRidge(\.\d+)?$")
segs = []
for ob in bpy.data.objects:
    m = pat.match(ob.name)
    if ob.type != 'MESH' or not m:
        continue
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    segs.append((m.group(1), ob.name,
                 min(c.x for c in cs), max(c.x for c in cs),
                 min(c.y for c in cs), max(c.y for c in cs),
                 max(c.z for c in cs)))
segs.sort()
print("TSUIJI_SEGS=%d" % len(segs), flush=True)
for s in segs:
    print("SEG %s x %.1f..%.1f y %.1f..%.1f z %.2f"
          % (s[1], s[2], s[3], s[4], s[5], s[6]), flush=True)
assert len(segs) == 16

OUTWARD = {"East": (1.0, 0.0), "West": (-1.0, 0.0),
           "North": (0.0, 1.0), "South": (0.0, -1.0)}

col = bpy.data.collections.new("COL_113_ExteriorRefine107")
bpy.context.scene.collection.children.link(col)

n = 0
for side, name, x0, x1, y0, y1, ztop in segs:
    dx, dy = x1 - x0, y1 - y0
    length = max(dx, dy)
    cnt = max(2, min(4, round(length / 140.0)))
    ts = []
    while len(ts) < cnt:
        cand = rng.uniform(6.0, length - 6.0)
        if all(abs(cand - t) >= 20.0 for t in ts):
            ts.append(cand)
    ts.sort()
    for t in ts:
        if dx >= dy:
            x, y = x0 + t, (y0 + y1) / 2.0
        else:
            x, y = (x0 + x1) / 2.0, y0 + t
        outward = OUTWARD[side]
        if rng.random() < 0.3:  # 3割は内側を向く
            outward = (-outward[0], -outward[1])
        yaw = math.atan2(-outward[0], outward[1]) + rng.uniform(-0.7, 0.7)
        ob = bpy.data.objects.new("TSUBIRD_%s_%02d" % (side, n + 1), mesh)
        ob.location = (x + rng.uniform(-0.08, 0.08),
                       y + rng.uniform(-0.08, 0.08), ztop - 0.02)
        ob.rotation_euler = (0.0, 0.0, yaw)
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED WBIRD %s at (%.1f, %.1f) z=%.2f"
              % (side, x, y, ztop), flush=True)

print("TSUBIRD=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert len(col.objects) == n and 32 <= n <= 64

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V134", flush=True)
