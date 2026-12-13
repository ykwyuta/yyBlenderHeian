"""生活の気配：塔の各層の屋根に止まる鳥（部品v121、モデルv135）

使い方：
    blender --background heian_daidairi_detail_v134.blend \\
        --python build_refine_v135.py

モデルv134を開き、東寺・西寺の五重塔と市街の寺の三重塔の
各層の屋根に止まる鳥を置いて
heian_daidairi_detail_v135.blend として保存する。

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
  笠までで、塔（東寺・西寺の五重塔と市街の寺10基の三重塔）
  の各層の屋根に止まる鳥は一羽もなかった。E8・E10は
  未着手、E9は利用者の判断待ちのため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は塔12基の各層の屋根（*_Pagoda_Tier<数字>、
  厚さ約0.56mの平らな屋根板）の上面の縁寄り。全40層に
  各1羽、計40羽止まらせた（確度D）。辺は南を中心に
  東・西にも散らし、辺に沿う位置と向きは乱数で
  ばらつかせる（乱数種818）。大きさ0.85〜1.15倍
- 新規コレクション COL_114_ExteriorRefine108、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random
import re

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v135.blend"
rng = random.Random(818)

assert not any(o.name.startswith("PAGBIRD_") for o in bpy.data.objects), \
    "pagoda birds already exist"

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

pat = re.compile(r"^(.*_Pagoda)_Tier(\d)(\.\d+)?$")
tiers = []
for ob in bpy.data.objects:
    m = pat.match(ob.name)
    if ob.type != 'MESH' or not m:
        continue
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    tiers.append((m.group(1), int(m.group(2)), ob.name,
                  min(c.x for c in cs), max(c.x for c in cs),
                  min(c.y for c in cs), max(c.y for c in cs),
                  max(c.z for c in cs)))
tiers.sort()
print("PAGODA_TIERS=%d PAGODAS=%d"
      % (len(tiers), len(set(t[0] for t in tiers))), flush=True)
assert len(tiers) == 40 and len(set(t[0] for t in tiers)) == 12

col = bpy.data.collections.new("COL_114_ExteriorRefine108")
bpy.context.scene.collection.children.link(col)

n = 0
for base, tier, name, x0, x1, y0, y1, ztop in tiers:
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    hx, hy = (x1 - x0) / 2.0, (y1 - y0) / 2.0
    r = rng.random()
    if r < 0.6:      # 南辺
        outward = (0.0, -1.0)
        x = cx + rng.uniform(-0.6, 0.6) * hx
        y = y0 + 0.35
    elif r < 0.8:    # 東辺
        outward = (1.0, 0.0)
        x = x1 - 0.35
        y = cy + rng.uniform(-0.6, 0.6) * hy
    else:            # 西辺
        outward = (-1.0, 0.0)
        x = x0 + 0.35
        y = cy + rng.uniform(-0.6, 0.6) * hy
    yaw = math.atan2(-outward[0], outward[1]) + rng.uniform(-0.7, 0.7)
    ob = bpy.data.objects.new("PAGBIRD_%02d" % (n + 1), mesh)
    ob.location = (x, y, ztop - 0.02)
    ob.rotation_euler = (0.0, 0.0, yaw)
    s = rng.uniform(0.85, 1.15)
    ob.scale = (s, s, s)
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    n += 1
    print("PLACED PAGBIRD %s tier%d at (%.1f, %.1f) z=%.2f"
          % (base, tier, x, y, ztop), flush=True)

print("PAGBIRD=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert len(col.objects) == n == 40

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V135", flush=True)
