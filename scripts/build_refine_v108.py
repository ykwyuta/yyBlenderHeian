"""生活の気配：貴族邸・官人宅の炊煙（部品v94、モデルv108）

使い方：
    blender --background heian_daidairi_detail_v107.blend \\
        --python build_refine_v108.py

モデルv107を開き、貴族邸の脇家と官人宅の家の屋根の上に
炊煙を立てて heian_daidairi_detail_v108.blend として保存する。

内容（2026-12-09）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」に触れる要素。炊煙は部品v68
  で庶民町の家に36本立てたが、貴族邸・官人宅には一本も
  なく、左京北部の邸宅の帯だけ生活の気配が薄かった。
  E8・E10は未着手、E9は利用者の判断待ちのため対象外
- 煙は部品v68の共有メッシュ SmokeColumn（8個の煙玉を
  重ねて東へ流れる形、高さ約10m、MAT_Smoke）をそのまま
  流用し、新規メッシュは作らない。置き場所は貴族邸の
  脇家（CTY_*_Side_Roof、187棟。主殿ではなく脇の棟から
  立ち上る形）と官人宅の家（CTY_*_H<数字>_Roof、741棟）
  の屋根の頂上で、市街に広がるよう (y, x) で並べて
  等間隔に貴族邸24本・官人宅36本を選ぶ。既存の庶民町の
  煙の80m以内に来る候補は次の候補へ送る（乱数種818、
  確度D）。大きさ0.85〜1.25倍、向きは乱数でばらつかせる
- 新規コレクション COL_85_ExteriorRefine81、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import random
import re

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v108.blend"
rng = random.Random(818)

mesh_smoke = bpy.data.meshes.get("SmokeColumn")
assert mesh_smoke is not None, "SmokeColumn missing"

# 既存の庶民町の煙の位置（近すぎる候補を避ける）
existing = [(ob.location.x, ob.location.y)
            for ob in bpy.data.objects
            if ob.name.startswith("SMOKE_")]
assert len(existing) == 36, "expected 36 existing smokes"


def roofs(pat):
    out = []
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or not pat.match(ob.name):
            continue
        cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        out.append((ob.name,
                    sum(c.x for c in cs) / 8.0,
                    sum(c.y for c in cs) / 8.0,
                    max(c.z for c in cs)))
    out.sort(key=lambda r: (r[2], r[1]))
    return out


def choose(cands, n, taken):
    """等間隔に n 本選ぶ。既存・選択済みの煙の80m以内は送る"""
    picked = []
    stride = len(cands) / float(n)
    i = 0
    while len(picked) < n and i < len(cands) * 2:
        cand = cands[int(i * stride) % len(cands)]
        i += 1
        if cand in picked:
            continue
        if any((cand[1] - x) ** 2 + (cand[2] - y) ** 2 < 80.0 ** 2
               for x, y in taken):
            continue
        picked.append(cand)
        taken.append((cand[1], cand[2]))
    return picked


noble = roofs(re.compile(r"^CTY_.+_Side_Roof$"))
official = roofs(re.compile(r"^CTY_.+_H\d+_Roof$"))
print("NOBLE_SIDE_ROOFS=%d OFFICIAL_ROOFS=%d"
      % (len(noble), len(official)), flush=True)
assert len(noble) > 100 and len(official) > 300

taken = list(existing)
chosen_noble = choose(noble, 24, taken)
chosen_official = choose(official, 36, taken)
assert len(chosen_noble) == 24 and len(chosen_official) == 36

col = bpy.data.collections.new("COL_85_ExteriorRefine81")
bpy.context.scene.collection.children.link(col)

for name, cx, cy, ztop in chosen_noble + chosen_official:
    ob = bpy.data.objects.new("SMOKE_" + name[:-5], mesh_smoke)
    ob.location = (cx, cy, ztop - 0.2)
    ob.rotation_euler = (0.0, 0.0, rng.uniform(0.0, 6.283185307))
    s = rng.uniform(0.85, 1.25)
    ob.scale = (s, s, s)
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    print("PLACED SMOKE at (%.1f, %.1f) z=%.2f from %s"
          % (cx, cy, ztop, name), flush=True)

print("SMOKES_NOBLE=%d SMOKES_OFFICIAL=%d OBJECTS=%d"
      % (len(chosen_noble), len(chosen_official),
         len(col.objects)), flush=True)
assert len(col.objects) == 60

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V108", flush=True)
