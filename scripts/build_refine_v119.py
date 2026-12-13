"""生活の気配：東市・西市の炊煙（部品v105、モデルv119）

使い方：
    blender --background heian_daidairi_detail_v118.blend \\
        --python build_refine_v119.py

モデルv118を開き、東市・西市の屋台の屋根の上に炊煙を
立てて heian_daidairi_detail_v119.blend として保存する。

内容（2026-12-10）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」に触れる要素。炊煙は部品
  v68で庶民町、部品v94で貴族邸・官人宅まで広がったが、
  東市・西市には一本もなく、市の広場だけ煮炊きの気配が
  なかった（灯台は部品v101で実施済み）。E8・E10は
  未着手、E9は利用者の判断待ちのため対象外
- 煙は部品v68の共有メッシュ SmokeColumn（8個の煙玉を
  重ねて東へ流れる形、高さ約10m、MAT_Smoke）をそのまま
  流用し、新規メッシュは作らない。置き場所は東市・西市
  の屋台（LM_EAST_MKT_Stall*_Roof／LM_WEST_MKT_Stall*_
  Roof、各20棟）の屋根の頂上で、各市8本を選ぶ（確度D。
  食べ物を扱う屋台の煮炊きの煙という模式）。候補を
  乱数で混ぜ、既存の煙の40m以内・選択済みの煙の55m
  以内に来る候補は次の候補へ送る。屋台の煙なので大きさは0.6〜0.85倍と小さめにし、
  向きは乱数でばらつかせる（乱数種818）
- 新規コレクション COL_98_ExteriorRefine92、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import random
import re

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v119.blend"
rng = random.Random(818)

mesh_smoke = bpy.data.meshes.get("SmokeColumn")
assert mesh_smoke is not None, "SmokeColumn missing"

# 既存の煙の位置（近すぎる候補を避ける）
existing = [(ob.location.x, ob.location.y)
            for ob in bpy.data.objects
            if ob.name.startswith("SMOKE_")]
assert len(existing) == 96, "expected 96 existing smokes"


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
    """乱数で混ぜた候補から n 本選ぶ。
    既存の煙の40m以内・選択済みの55m以内は送る"""
    order = list(cands)
    rng.shuffle(order)
    picked = []
    for cand in order:
        if len(picked) >= n:
            break
        if any((cand[1] - x) ** 2 + (cand[2] - y) ** 2 < 40.0 ** 2
               for x, y in taken):
            continue
        if any((cand[1] - p[1]) ** 2 + (cand[2] - p[2]) ** 2
               < 55.0 ** 2 for p in picked):
            continue
        picked.append(cand)
    for cand in picked:
        taken.append((cand[1], cand[2]))
    return picked


east = roofs(re.compile(r"^LM_EAST_MKT_Stall\d+_\d+_Roof$"))
west = roofs(re.compile(r"^LM_WEST_MKT_Stall\d+_\d+_Roof$"))
print("EAST_STALL_ROOFS=%d WEST_STALL_ROOFS=%d"
      % (len(east), len(west)), flush=True)
assert len(east) == 20 and len(west) == 20

taken = list(existing)
chosen_east = choose(east, 8, taken)
chosen_west = choose(west, 8, taken)
print("CHOSEN_EAST=%d CHOSEN_WEST=%d"
      % (len(chosen_east), len(chosen_west)), flush=True)
assert len(chosen_east) == 8 and len(chosen_west) == 8

col = bpy.data.collections.new("COL_98_ExteriorRefine92")
bpy.context.scene.collection.children.link(col)

for name, cx, cy, ztop in chosen_east + chosen_west:
    ob = bpy.data.objects.new("SMOKE_" + name[:-5], mesh_smoke)
    ob.location = (cx, cy, ztop - 0.2)
    ob.rotation_euler = (0.0, 0.0, rng.uniform(0.0, 6.283185307))
    s = rng.uniform(0.6, 0.85)
    ob.scale = (s, s, s)
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    print("PLACED SMOKE at (%.1f, %.1f) z=%.2f from %s"
          % (cx, cy, ztop, name), flush=True)

print("SMOKES_EAST=%d SMOKES_WEST=%d OBJECTS=%d"
      % (len(chosen_east), len(chosen_west),
         len(col.objects)), flush=True)
assert len(col.objects) == 16

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V119", flush=True)
