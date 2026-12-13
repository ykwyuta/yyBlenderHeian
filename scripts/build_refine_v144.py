"""生活の気配：朱雀大路の柳の樹冠に止まる鳥（部品v130、モデルv144）

使い方：
    blender --background heian_daidairi_detail_v143.blend \\
        --python build_refine_v144.py

モデルv143を開き、朱雀大路の柳の樹冠に止まる鳥を
置いて heian_daidairi_detail_v144.blend として保存する。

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
  屋根、部品v129で大路の並木の樹冠までで、朱雀大路の柳
  （部品v64、71本）の樹冠に止まる鳥は一羽もなかった。
  E8・E10は未着手、E9は利用者の判断待ちのため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は柳（WLW_Suzaku_*、71本）の上の小丘（円錐、
  底z=5.0・半径1.5m、頂点z=6.4、いずれも柳の倍率0.9〜1.3
  を掛ける）の斜面。全木一律だと規則的に見えるため、
  大路沿いに広がるよう (y, x) で並べて等間隔に30本を
  選び、各木2羽を120度以上離して計60羽止まらせた
  （確度D）。幹軸から0.45〜1.05m（倍率前）外れた位置で、
  円錐の表面高さから0.08m沈めて枝に止まったように見せ、
  向きは外向きを中心に乱数でばらつかせる（乱数種818）。
  大きさ0.85〜1.15倍
- 新規コレクション COL_123_ExteriorRefine117、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random
import re

import bpy

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v144.blend"
rng = random.Random(818)

assert not any(o.name.startswith("WLWBIRD_") for o in bpy.data.objects), \
    "willow birds already exist"
assert "COL_123_ExteriorRefine117" not in bpy.data.collections

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

pat = re.compile(r"^WLW_Suzaku_[EW]_\d+$")
trees = []
for ob in bpy.data.objects:
    if ob.type != 'MESH' or not pat.match(ob.name):
        continue
    trees.append((ob.name, ob.location.x, ob.location.y, ob.scale.x))
trees.sort(key=lambda t: (t[2], t[1]))
print("WILLOWS=%d" % len(trees), flush=True)
assert len(trees) == 71
assert all(0.85 < t[3] < 1.35 and abs(abs(t[1]) - 50.0) < 0.01
           for t in trees)

TARGET = 30
step = len(trees) / TARGET
chosen = [trees[int(i * step)] for i in range(TARGET)]
assert len({c[0] for c in chosen}) == TARGET
print("FIRST_CHOSEN=%s %.1f %.1f s=%.2f" % chosen[0], flush=True)

col = bpy.data.collections.new("COL_123_ExteriorRefine117")
bpy.context.scene.collection.children.link(col)

n = 0
for idx, (name, cx, cy, s_tree) in enumerate(chosen):
    base_ang = rng.uniform(0.0, 2.0 * math.pi)
    for k in range(2):
        ang = base_ang + k * rng.uniform(2.1, 3.6)
        r = rng.uniform(0.45, 1.05)          # 倍率前の幹軸からの距離
        x = cx + r * s_tree * math.cos(ang)
        y = cy + r * s_tree * math.sin(ang)
        # 小丘は円錐（頂点z=6.4、底z=5.0・半径1.5）
        z = (6.4 - (6.4 - 5.0) / 1.5 * r) * s_tree - 0.08
        ob = bpy.data.objects.new("WLWBIRD_%02d_%d" % (idx + 1, k + 1), mesh)
        ob.location = (x, y, z)
        # 外向き（幹軸から離れる方向）を中心にばらつかせる。
        # PerchBirdは南向き（rotation z=pi）が正面のため補正する。
        ob.rotation_euler = (0.0, 0.0, ang + math.pi / 2.0 + rng.uniform(-0.9, 0.9))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED WLWBIRD %s at (%.1f, %.1f) z=%.2f" % (name, x, y, z), flush=True)

print("WLWBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == 60 and len(col.objects) == n

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V144", flush=True)
