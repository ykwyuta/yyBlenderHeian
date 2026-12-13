"""生活の気配：大路の並木の樹冠に止まる鳥（部品v129、モデルv143）

使い方：
    blender --background heian_daidairi_detail_v142.blend \\
        --python build_refine_v143.py

モデルv142を開き、大路の並木の樹冠に止まる鳥を
置いて heian_daidairi_detail_v143.blend として保存する。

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
  棟、部品v127で市街の長屋の棟、部品v128で市街の井戸の
  屋根までで、樹木の樹冠に止まる鳥は一羽もなかった。
  E8・E10は未着手、E9は利用者の判断待ちのため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は大路の並木（CITY_AveTree、62本）の主樹冠
  （半径4m、上面z=5.04）の上部。全木一律だと規則的に
  見えるため、大路沿いに広がるよう (y, x) で並べて等間隔に
  30本を選び、各木2羽を120度以上離して計60羽止まらせた
  （確度D）。樹冠中心から1.0〜2.0m外れた位置で、楕円体
  近似の表面高さから0.10m沈めて枝に止まったように見せ、
  向きは外向きを中心に乱数でばらつかせる（乱数種818）。
  大きさ0.85〜1.15倍
- 新規コレクション COL_122_ExteriorRefine116、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random
import re

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v143.blend"
rng = random.Random(818)

assert not any(o.name.startswith("AVETREEBIRD_") for o in bpy.data.objects), \
    "avenue tree birds already exist"
assert "COL_122_ExteriorRefine116" not in bpy.data.collections

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

pat = re.compile(r"^CITY_AveTree_Canopy(\.\d+)?$")
trees = []
for ob in bpy.data.objects:
    if ob.type != 'MESH' or not pat.match(ob.name):
        continue
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    trees.append((ob.name,
                  (min(c.x for c in cs) + max(c.x for c in cs)) / 2.0,
                  (min(c.y for c in cs) + max(c.y for c in cs)) / 2.0,
                  (min(c.z for c in cs) + max(c.z for c in cs)) / 2.0,
                  (max(c.x for c in cs) - min(c.x for c in cs)) / 2.0,
                  (max(c.z for c in cs) - min(c.z for c in cs)) / 2.0))
trees.sort(key=lambda t: (t[2], t[1]))
print("AVE_TREES=%d" % len(trees), flush=True)
assert len(trees) == 62
assert all(abs(t[3] + t[5] - 5.04) < 0.01 and abs(t[4] - 4.0) < 0.01
           for t in trees)

TARGET = 30
step = len(trees) / TARGET
chosen = [trees[int(i * step)] for i in range(TARGET)]
assert len({c[0] for c in chosen}) == TARGET
print("FIRST_CHOSEN=%s %.1f %.1f" % (chosen[0][0], chosen[0][1], chosen[0][2]), flush=True)

col = bpy.data.collections.new("COL_122_ExteriorRefine116")
bpy.context.scene.collection.children.link(col)

n = 0
for idx, (name, cx, cy, cz, r_xy, r_z) in enumerate(chosen):
    base_ang = rng.uniform(0.0, 2.0 * math.pi)
    for k in range(2):
        ang = base_ang + k * rng.uniform(2.1, 3.6)
        r = rng.uniform(1.0, 2.0)
        x = cx + r * math.cos(ang)
        y = cy + r * math.sin(ang)
        z = cz + r_z * math.sqrt(max(0.0, 1.0 - (r / r_xy) ** 2)) - 0.10
        ob = bpy.data.objects.new("AVETREEBIRD_%02d_%d" % (idx + 1, k + 1), mesh)
        ob.location = (x, y, z)
        # 外向き（樹冠中心から離れる方向）を中心にばらつかせる。
        # PerchBirdは南向き（rotation z=pi）が正面のため補正する。
        ob.rotation_euler = (0.0, 0.0, ang + math.pi / 2.0 + rng.uniform(-0.9, 0.9))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED AVETREEBIRD %s at (%.1f, %.1f) z=%.2f" % (name, x, y, z), flush=True)

print("AVETREEBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == 60 and len(col.objects) == n

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V143", flush=True)
