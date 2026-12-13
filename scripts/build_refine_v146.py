"""生活の気配：鴨川・桂川の河原の樹木の樹冠に止まる鳥（部品v132、モデルv146）

使い方：
    blender --background heian_daidairi_detail_v145.blend \\
        --python build_refine_v146.py

モデルv145を開き、鴨川・桂川の河原の樹木の樹冠に止まる
鳥を置いて heian_daidairi_detail_v146.blend として保存する。

内容（2026-12-13）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「鳥」に触れる要素。鳥は
  部品v63で遠景の群れ、部品v106で水面の水鳥、部品v107〜
  v128で寺・門・朝堂院・内裏・官衙・市・市街の住まい・
  回廊・築地塀・塔・井戸など各所の棟／屋根、部品v129で
  大路の並木の樹冠、部品v130で朱雀大路の柳の樹冠、部品
  v131で小路沿いの庭木の樹冠までで、鴨川・桂川の河原の
  樹木（部品v93）の樹冠に止まる鳥は一羽もなかった。
  E8・E10は未着手、E9は利用者の判断待ちのため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は河原の樹の上段樹冠（部品v93の2段樹冠の上段。
  中心は幹軸から東へ0.7・北へ0.4、中心高さ5.3、半径1.8、
  鉛直半径1.3、いずれも樹の倍率0.9〜1.4を掛ける）の上部。
  樹は幹・樹冠とも1メッシュに統合されているため、幹
  メッシュ（RIVERTREE_Trunks、1本12頂点）から各木の位置と
  倍率（幹の高さ2.7×倍率）を読み取る。全木一律だと
  規則的に見えるため、鴨川・桂川それぞれ沿川に広がるよう
  (y, x) で並べて等間隔に15本ずつ計30本を選び、各木2羽を
  120度以上離して計60羽止まらせた（確度D）。上段樹冠の
  中心から0.6〜1.1m（倍率前）外れた位置で、楕円体近似の
  表面高さから0.08m沈めて枝に止まったように見せ、向きは
  外向きを中心に乱数でばらつかせる（乱数種818）。
  大きさ0.85〜1.15倍
- 新規コレクション COL_125_ExteriorRefine119、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random

import bpy

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v146.blend"
rng = random.Random(818)

assert not any(o.name.startswith("RTBIRD_") for o in bpy.data.objects), \
    "river tree birds already exist"
assert "COL_125_ExteriorRefine119" not in bpy.data.collections

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

trunks = bpy.data.objects.get("RIVERTREE_Trunks")
assert trunks is not None, "RIVERTREE_Trunks missing"
verts = trunks.data.vertices
assert len(verts) % 12 == 0, "unexpected trunk vertex count"
trees = []
for i in range(0, len(verts), 12):
    grp = [verts[i + j].co for j in range(12)]
    cx = sum(v.x for v in grp) / 12.0
    cy = sum(v.y for v in grp) / 12.0
    s = max(v.z for v in grp) / 2.7
    trees.append((cx, cy, s))
print("RIVERTREES=%d" % len(trees), flush=True)
assert len(trees) > 200
assert all(0.85 < t[2] < 1.45 for t in trees)

# 鴨川（東、x>0）と桂川（西、x<0）で15本ずつ
chosen = []
for river in ([t for t in trees if t[0] > 0],
              [t for t in trees if t[0] < 0]):
    river.sort(key=lambda t: (t[1], t[0]))
    step = len(river) / 15
    chosen += [river[int(i * step)] for i in range(15)]
    print("RIVER trees=%d" % len(river), flush=True)
print("FIRST_CHOSEN=%.1f %.1f s=%.2f" % chosen[0], flush=True)

col = bpy.data.collections.new("COL_125_ExteriorRefine119")
bpy.context.scene.collection.children.link(col)

n = 0
for idx, (cx, cy, s_tree) in enumerate(chosen):
    # 上段樹冠の中心（部品v93: 東へ0.7・北へ0.4、倍率を掛ける）
    ux, uy = cx + 0.7 * s_tree, cy + 0.4 * s_tree
    base_ang = rng.uniform(0.0, 2.0 * math.pi)
    for k in range(2):
        ang = base_ang + k * rng.uniform(2.1, 3.6)
        r = rng.uniform(0.6, 1.1)          # 倍率前の樹冠中心からの距離
        x = ux + r * s_tree * math.cos(ang)
        y = uy + r * s_tree * math.sin(ang)
        # 上段樹冠は楕円体（中心高さ5.3、半径1.8、鉛直半径1.3）
        z = (5.3 + 1.3 * math.sqrt(1.0 - (r / 1.8) ** 2)) * s_tree - 0.08
        ob = bpy.data.objects.new("RTBIRD_%02d_%d" % (idx + 1, k + 1), mesh)
        ob.location = (x, y, z)
        # 外向き（樹冠中心から離れる方向）を中心にばらつかせる。
        # PerchBirdは南向き（rotation z=pi）が正面のため補正する。
        ob.rotation_euler = (0.0, 0.0, ang + math.pi / 2.0 + rng.uniform(-0.9, 0.9))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED RTBIRD tree%02d at (%.1f, %.1f) z=%.2f"
              % (idx + 1, x, y, z), flush=True)

print("RTBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == 60 and len(col.objects) == n

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V146", flush=True)
