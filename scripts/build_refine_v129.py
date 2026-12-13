"""生活の気配：東市・西市の屋台の屋根に止まる鳥（部品v115、モデルv129）

使い方：
    blender --background heian_daidairi_detail_v128.blend \\
        --python build_refine_v129.py

モデルv128を開き、東市・西市の屋台の屋根に止まる鳥を
置いて heian_daidairi_detail_v129.blend として保存する。

内容（2026-12-11）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「鳥」に触れる要素。鳥は
  部品v63で遠景の群れ、部品v106で水面の水鳥、部品v107で
  寺の本堂の棟、部品v108で羅城門・大内裏外郭門の棟、
  部品v109で朝堂院の堂の棟、部品v110で内裏の殿舎の棟、
  部品v111で豊楽殿・中和院・真言院の棟、部品v112で内裏の
  門の棟、部品v113で朝堂院の門・楼・小安殿の棟、部品v114で
  官衙・東雅院・内酒殿の棟までで、市街のランドマークのうち
  東市・西市の屋台の屋根に止まる鳥は一羽もなかった
  （灯台は部品v101、炊煙は部品v105で実施済み）。
  E8・E10は未着手、E9は利用者の判断待ちのため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は東市・西市の屋台（LM_EAST_MKT_Stall*_Roof／
  LM_WEST_MKT_Stall*_Roof、各20棟）の屋根の上面。炊煙の
  立つ屋台（各市8棟、SMOKE_LM_*）は避け、残り各12棟から
  乱数で各10棟を選び、各棟に2羽、計40羽止まらせた
  （確度D）。屋根の東西方向に中心から散らし、向きは
  南を中心に乱数でばらつかせる（乱数種818）。
  大きさ0.85〜1.15倍
- 新規コレクション COL_108_ExteriorRefine102、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random
import re

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v129.blend"
rng = random.Random(818)

assert not any(o.name.startswith("MKTBIRD_") for o in bpy.data.objects), \
    "market birds already exist"

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

# 炊煙の立つ屋台は避ける
smoke_stalls = set()
for ob in bpy.data.objects:
    if ob.name.startswith("SMOKE_LM_"):
        smoke_stalls.add(ob.name[len("SMOKE_"):])
assert len(smoke_stalls) == 16, "expected 16 smoke stalls"


def roofs(pat):
    out = []
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or not pat.match(ob.name):
            continue
        if ob.name[:-5] in smoke_stalls:
            continue
        cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        out.append((ob.name,
                    (min(c.x for c in cs) + max(c.x for c in cs)) / 2.0,
                    (min(c.y for c in cs) + max(c.y for c in cs)) / 2.0,
                    max(c.z for c in cs)))
    out.sort(key=lambda r: (r[2], r[1]))
    return out


east = roofs(re.compile(r"^LM_EAST_MKT_Stall\d+_\d+_Roof$"))
west = roofs(re.compile(r"^LM_WEST_MKT_Stall\d+_\d+_Roof$"))
print("EAST_CANDIDATES=%d WEST_CANDIDATES=%d" % (len(east), len(west)),
      flush=True)
assert len(east) == 12 and len(west) == 12

rng.shuffle(east)
rng.shuffle(west)
chosen = east[:10] + west[:10]

col = bpy.data.collections.new("COL_108_ExteriorRefine102")
bpy.context.scene.collection.children.link(col)

n = 0
for name, cx, cy, ztop in chosen:
    offsets = [-1.9, 1.7]
    rng.shuffle(offsets)
    for off in offsets:
        x = cx + off + rng.uniform(-0.5, 0.5)
        y = cy + rng.uniform(-1.2, 1.2)
        ob = bpy.data.objects.new("MKTBIRD_%s_%02d" % (name[:-5], n + 1),
                                  mesh)
        ob.location = (x, y, ztop - 0.02)
        # 鳥の前方（+Y）を南へ向ける
        ob.rotation_euler = (0.0, 0.0, math.pi + rng.uniform(-0.9, 0.9))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED MKTBIRD %s at (%.1f, %.1f) z=%.2f"
              % (name, x, y, ztop), flush=True)

print("MKTBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == 40 and len(col.objects) == 40

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V129", flush=True)
