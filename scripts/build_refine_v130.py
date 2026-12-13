"""生活の気配：貴族邸の主殿の棟に止まる鳥（部品v116、モデルv130）

使い方：
    blender --background heian_daidairi_detail_v129.blend \\
        --python build_refine_v130.py

モデルv129を開き、貴族邸の主殿の棟に止まる鳥を
置いて heian_daidairi_detail_v130.blend として保存する。

内容（2026-12-11）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「鳥」に触れる要素。鳥は
  部品v63で遠景の群れ、部品v106で水面の水鳥、部品v107で
  寺の本堂の棟、部品v108で羅城門・大内裏外郭門の棟、
  部品v109で朝堂院の堂の棟、部品v110で内裏の殿舎の棟、
  部品v111で豊楽殿・中和院・真言院の棟、部品v112で内裏の
  門の棟、部品v113で朝堂院の門・楼・小安殿の棟、部品v114で
  官衙・東雅院・内酒殿の棟、部品v115で東市・西市の屋台の
  屋根までで、市街の住まいである貴族邸の主殿の棟に止まる
  鳥は一羽もなかった（灯台は部品v95、炊煙は部品v94で
  実施済み）。E8・E10は未着手、E9は利用者の判断待ちの
  ため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は貴族邸の主殿（CTY_*_Main_RoofTop_Ridge、
  187棟）の最上層の棟の上面（z=10.05、棟は東西方向で
  中心から±約6.6m。初版は下層屋根の上面z=9.0に置いて
  上層屋根に埋まったため作り直した）。全棟に
  一律に置くと規則的に見えるため、市街に広がるよう
  (y, x) で並べて等間隔に30邸を選び、各邸1〜3羽を
  ばらつかせて止まらせた（確度D）。棟の東西方向に中心
  から散らし、向きは南を中心に乱数でばらつかせる
  （乱数種818）。大きさ0.85〜1.15倍
- 新規コレクション COL_109_ExteriorRefine103、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random
import re

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v130.blend"
rng = random.Random(818)

assert not any(o.name.startswith("NBIRD_") for o in bpy.data.objects), \
    "noble-estate birds already exist"

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

pat = re.compile(r"^CTY_(.+)_Main_RoofTop_Ridge$")
roofs = []
for ob in bpy.data.objects:
    m = pat.match(ob.name)
    if ob.type != 'MESH' or not m:
        continue
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    roofs.append((m.group(1),
                  (min(c.x for c in cs) + max(c.x for c in cs)) / 2.0,
                  (min(c.y for c in cs) + max(c.y for c in cs)) / 2.0,
                  max(c.z for c in cs)))
roofs.sort(key=lambda r: (r[2], r[1]))
print("NOBLE_MAIN_ROOFS=%d" % len(roofs), flush=True)
assert len(roofs) == 187

# 市街に広がるよう等間隔に30邸選ぶ
TARGET = 30
step = len(roofs) / TARGET
chosen = [roofs[int(i * step)] for i in range(TARGET)]
assert len({c[0] for c in chosen}) == TARGET

# 羽数は1〜3羽でばらつかせる（規則的に見えないように）
counts = [1, 2, 3] * (TARGET // 3)
rng.shuffle(counts)

col = bpy.data.collections.new("COL_109_ExteriorRefine103")
bpy.context.scene.collection.children.link(col)

n = 0
for (tag, cx, cy, ztop), cnt in zip(chosen, counts):
    # 棟（中心±約6.6m、両端の鬼瓦を避ける）の範囲に、1.2m以上離して散らす
    offsets = []
    while len(offsets) < cnt:
        cand = rng.uniform(-5.2, 5.2)
        if all(abs(cand - o) >= 1.2 for o in offsets):
            offsets.append(cand)
    offsets.sort()
    for off in offsets:
        x = cx + off
        y = cy + rng.uniform(-0.15, 0.15)
        ob = bpy.data.objects.new("NBIRD_%s_%02d" % (tag, n + 1), mesh)
        ob.location = (x, y, ztop - 0.02)
        # 鳥の前方（+Y）を南へ向ける
        ob.rotation_euler = (0.0, 0.0, math.pi + rng.uniform(-0.9, 0.9))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED NBIRD %s at (%.1f, %.1f) z=%.2f"
              % (tag, x, y, ztop), flush=True)

print("NBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == sum(counts) and len(col.objects) == n

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V130", flush=True)
