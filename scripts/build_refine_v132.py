"""生活の気配：庶民町の家の棟に止まる鳥（部品v118、モデルv132）

使い方：
    blender --background heian_daidairi_detail_v131.blend \\
        --python build_refine_v132.py

モデルv131を開き、庶民町の家の棟に止まる鳥を
置いて heian_daidairi_detail_v132.blend として保存する。

内容（2026-12-12）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「鳥」に触れる要素。鳥は
  部品v63で遠景の群れ、部品v106で水面の水鳥、部品v107で
  寺の本堂の棟、部品v108で大門の棟、部品v109で朝堂院の
  堂の棟、部品v110で内裏の殿舎の棟、部品v111で豊楽殿・
  中和院・真言院の棟、部品v112で内裏の門の棟、部品v113で
  朝堂院の門・楼・小安殿の棟、部品v114で官衙・東雅院・
  内酒殿の棟、部品v115で東市・西市の屋台の屋根、部品v116で
  貴族邸の主殿の棟、部品v117で官人宅の主屋の棟までで、
  市街の住まいのうち庶民町の家の棟に止まる鳥は一羽も
  なかった（炊煙は部品v68、干し物は部品v69、灯台は
  部品v100で実施済み）。E8・E10は未着手、E9は利用者の
  判断待ちのため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は庶民町の家（CTY_*_S<数字>_Roof_Ridge、2,347棟）の
  棟瓦の上面（棟は東西方向で屋根中心の南北位置、上面
  z=4.61。屋根面の上面z=4.3〜4.4に置くと棟瓦に埋まる）。
  炊煙の立つ家は避ける。全棟に一律に置くと規則的に見える
  ため、市街に広がるよう (y, x) で並べて等間隔に40棟を
  選び、各棟1〜2羽をばらつかせて止まらせた（確度D）。
  棟の長さに応じて中心から散らし（鳥同士は1.2m以上離す）、
  向きは南を中心に乱数でばらつかせる（乱数種818）。
  大きさ0.85〜1.15倍
- 新規コレクション COL_111_ExteriorRefine105、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random
import re

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v132.blend"
rng = random.Random(818)

assert not any(o.name.startswith("SBIRD_") for o in bpy.data.objects), \
    "commoner-house birds already exist"

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

# 炊煙の立つ家（SMOKE_<tag>）は避ける
smoke_tags = {o.name[len("SMOKE_"):] for o in bpy.data.objects
              if o.name.startswith("SMOKE_")}

pat = re.compile(r"^CTY_(.+_S\d+)_Roof_Ridge$")
roofs = []
for ob in bpy.data.objects:
    m = pat.match(ob.name)
    if ob.type != 'MESH' or not m:
        continue
    tag = "CTY_" + m.group(1)
    if tag in smoke_tags:
        continue
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    roofs.append((m.group(1),
                  (min(c.x for c in cs) + max(c.x for c in cs)) / 2.0,
                  (min(c.y for c in cs) + max(c.y for c in cs)) / 2.0,
                  max(c.z for c in cs),
                  max(c.x for c in cs) - min(c.x for c in cs)))
roofs.sort(key=lambda r: (r[2], r[1]))
print("COMMONER_RIDGES=%d" % len(roofs), flush=True)
assert len(roofs) > 2000

# 市街に広がるよう等間隔に40棟選ぶ
TARGET = 40
step = len(roofs) / TARGET
chosen = [roofs[int(i * step)] for i in range(TARGET)]
assert len({c[0] for c in chosen}) == TARGET

# 羽数は1〜2羽でばらつかせる（規則的に見えないように）
counts = [1, 2] * (TARGET // 2)
rng.shuffle(counts)

col = bpy.data.collections.new("COL_111_ExteriorRefine105")
bpy.context.scene.collection.children.link(col)

n = 0
for (tag, cx, cy, ztop, ridge_dx), cnt in zip(chosen, counts):
    # 棟瓦の端を避けた範囲に、1.2m以上離して散らす
    lim = min(4.0, ridge_dx / 2.0 - 0.8)
    assert lim > 1.0
    offsets = []
    while len(offsets) < cnt:
        cand = rng.uniform(-lim, lim)
        if all(abs(cand - o) >= 1.2 for o in offsets):
            offsets.append(cand)
    offsets.sort()
    for off in offsets:
        x = cx + off
        y = cy + rng.uniform(-0.15, 0.15)
        ob = bpy.data.objects.new("SBIRD_%s_%02d" % (tag, n + 1), mesh)
        ob.location = (x, y, ztop - 0.02)
        # 鳥の前方（+Y）を南へ向ける
        ob.rotation_euler = (0.0, 0.0, math.pi + rng.uniform(-0.9, 0.9))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED SBIRD %s at (%.1f, %.1f) z=%.2f"
              % (tag, x, y, ztop), flush=True)

print("SBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == sum(counts) and len(col.objects) == n

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V132", flush=True)
