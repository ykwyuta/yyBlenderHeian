"""生活の気配：小路沿いの庭木の樹冠に止まる鳥（部品v131、モデルv145）

使い方：
    blender --background heian_daidairi_detail_v144.blend \\
        --python build_refine_v145.py

モデルv144を開き、小路沿いの庭木の樹冠に止まる鳥を
置いて heian_daidairi_detail_v145.blend として保存する。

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
  屋根、部品v129で大路の並木の樹冠、部品v130で朱雀大路の
  柳の樹冠までで、小路沿いの庭木（部品v92、3,394本）の
  樹冠に止まる鳥は一羽もなかった。E8・E10は未着手、E9は
  利用者の判断待ちのため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は庭木の上段樹冠（部品v92の2段樹冠の上段。
  中心は幹軸から東へ0.7・北へ0.4、中心高さ5.3、半径1.8、
  鉛直半径1.3、いずれも庭木の倍率0.75〜1.15を掛ける）の
  上部。庭木は幹・樹冠とも1メッシュに統合されているため、
  幹メッシュ（GARDENTREE_Trunks、1本12頂点）から各木の
  位置と倍率（幹の高さ2.7×倍率）を読み取る。全木一律だと
  規則的に見えるため、市街に広がるよう (y, x) で並べて
  等間隔に30本を選び、各木2羽を120度以上離して計60羽
  止まらせた（確度D）。上段樹冠の中心から0.6〜1.1m
  （倍率前）外れた位置で、楕円体近似の表面高さから0.08m
  沈めて枝に止まったように見せ、向きは外向きを中心に
  乱数でばらつかせる（乱数種818）。大きさ0.85〜1.15倍
- 新規コレクション COL_124_ExteriorRefine118、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random

import bpy

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v145.blend"
rng = random.Random(818)

assert not any(o.name.startswith("GDTBIRD_") for o in bpy.data.objects), \
    "garden tree birds already exist"
assert "COL_124_ExteriorRefine118" not in bpy.data.collections

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

trunks = bpy.data.objects.get("GARDENTREE_Trunks")
assert trunks is not None, "GARDENTREE_Trunks missing"
verts = trunks.data.vertices
assert len(verts) % 12 == 0, "unexpected trunk vertex count"
trees = []
for i in range(0, len(verts), 12):
    grp = [verts[i + j].co for j in range(12)]
    cx = sum(v.x for v in grp) / 12.0
    cy = sum(v.y for v in grp) / 12.0
    s = max(v.z for v in grp) / 2.7
    trees.append((cx, cy, s))
trees.sort(key=lambda t: (t[1], t[0]))
print("GARDENTREES=%d" % len(trees), flush=True)
assert len(trees) == 3394
assert all(0.7 < t[2] < 1.2 for t in trees)

TARGET = 30
step = len(trees) / TARGET
chosen = [trees[int(i * step)] for i in range(TARGET)]
print("FIRST_CHOSEN=%.1f %.1f s=%.2f" % chosen[0], flush=True)

col = bpy.data.collections.new("COL_124_ExteriorRefine118")
bpy.context.scene.collection.children.link(col)

n = 0
for idx, (cx, cy, s_tree) in enumerate(chosen):
    # 上段樹冠の中心（部品v92: 東へ0.7・北へ0.4、倍率を掛ける）
    ux, uy = cx + 0.7 * s_tree, cy + 0.4 * s_tree
    base_ang = rng.uniform(0.0, 2.0 * math.pi)
    for k in range(2):
        ang = base_ang + k * rng.uniform(2.1, 3.6)
        r = rng.uniform(0.6, 1.1)          # 倍率前の樹冠中心からの距離
        x = ux + r * s_tree * math.cos(ang)
        y = uy + r * s_tree * math.sin(ang)
        # 上段樹冠は楕円体（中心高さ5.3、半径1.8、鉛直半径1.3）
        z = (5.3 + 1.3 * math.sqrt(1.0 - (r / 1.8) ** 2)) * s_tree - 0.08
        ob = bpy.data.objects.new("GDTBIRD_%02d_%d" % (idx + 1, k + 1), mesh)
        ob.location = (x, y, z)
        # 外向き（樹冠中心から離れる方向）を中心にばらつかせる。
        # PerchBirdは南向き（rotation z=pi）が正面のため補正する。
        ob.rotation_euler = (0.0, 0.0, ang + math.pi / 2.0 + rng.uniform(-0.9, 0.9))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED GDTBIRD tree%02d at (%.1f, %.1f) z=%.2f"
              % (idx + 1, x, y, z), flush=True)

print("GDTBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == 60 and len(col.objects) == n

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V145", flush=True)
