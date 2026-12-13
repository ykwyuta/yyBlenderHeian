"""生活の気配：回廊の棟に止まる鳥（部品v119、モデルv133）

使い方：
    blender --background heian_daidairi_detail_v132.blend \\
        --python build_refine_v133.py

モデルv132を開き、回廊の棟に止まる鳥を置いて
heian_daidairi_detail_v133.blend として保存する。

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
  庶民町の家の棟までで、大内裏の回廊（朝堂院・内裏の
  外郭／内郭・豊楽院側）の長い棟に止まる鳥は一羽も
  なかった。E8・E10は未着手、E9は利用者の判断待ちの
  ため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は回廊20区画（KAIRO_* 5区画、D_KAIRO_G_* 6区画、
  D_KAIRO_N_* 5区画、B_KAIRO_* 4区画）の棟
  （*_Roof_Ridge、高さは棟の笠 *_Ridge_Cap の上面）の上。
  棟が50〜390mと長いため、長さに応じて1〜5羽を
  不規則に散らし（鳥同士は8m以上離し、隅の鬼瓦付近は
  避ける）、向きは回廊の外側を中心に乱数でばらつかせる
  （乱数種818、確度D）。大きさ0.85〜1.15倍
- 新規コレクション COL_112_ExteriorRefine106、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random
import re

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v133.blend"
rng = random.Random(818)

assert not any(o.name.startswith("KBIRDC_") for o in bpy.data.objects), \
    "corridor birds already exist"

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

# 回廊の棟（笠 *_Ridge_Cap は高さだけ使う）
pat = re.compile(r"^((?:B_|D_)?KAIRO(?:_[GN])?_[EWNS](?:_[EW])?)_Roof_Ridge$")
ridges = []
for ob in bpy.data.objects:
    m = pat.match(ob.name)
    if ob.type != 'MESH' or not m:
        continue
    cap = bpy.data.objects.get(ob.name + "_Cap")
    assert cap is not None, ob.name
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    ccap = [cap.matrix_world @ Vector(c) for c in cap.bound_box]
    ridges.append((m.group(1),
                   min(c.x for c in cs), max(c.x for c in cs),
                   min(c.y for c in cs), max(c.y for c in cs),
                   max(c.z for c in ccap)))
ridges.sort()
print("KAIRO_RIDGES=%d" % len(ridges), flush=True)
for r in ridges:
    print("RIDGE %s x %.1f..%.1f y %.1f..%.1f z %.2f" % r, flush=True)
assert len(ridges) == 20

# 区画ごとの囲いの中心（向きを外側へ寄せるため）
CENTRES = {"KAIRO": (0.0, 385.0), "D_KAIRO": (280.0, 820.0),
           "B_KAIRO": (-280.0, 380.0)}

col = bpy.data.collections.new("COL_112_ExteriorRefine106")
bpy.context.scene.collection.children.link(col)

n = 0
for tag, x0, x1, y0, y1, ztop in ridges:
    dx, dy = x1 - x0, y1 - y0
    length = max(dx, dy)
    cnt = max(1, min(5, round(length / 70.0)))
    # 隅を6m避けた範囲に、8m以上離して不規則に散らす
    ts = []
    while len(ts) < cnt:
        cand = rng.uniform(6.0, length - 6.0)
        if all(abs(cand - t) >= 8.0 for t in ts):
            ts.append(cand)
    ts.sort()
    centre = next(v for k, v in CENTRES.items() if tag.startswith(k))
    for t in ts:
        if dx >= dy:  # 棟は東西方向
            x, y = x0 + t, (y0 + y1) / 2.0
            outward = (0.0, 1.0 if y >= centre[1] else -1.0)
        else:         # 棟は南北方向
            x, y = (x0 + x1) / 2.0, y0 + t
            outward = (1.0 if x >= centre[0] else -1.0, 0.0)
        if rng.random() < 0.3:  # 3割は内側を向く
            outward = (-outward[0], -outward[1])
        # 鳥の前方（+Y）を outward へ向ける
        yaw = math.atan2(-outward[0], outward[1]) + rng.uniform(-0.7, 0.7)
        ob = bpy.data.objects.new("KBIRDC_%s_%02d" % (tag, n + 1), mesh)
        ob.location = (x + rng.uniform(-0.1, 0.1),
                       y + rng.uniform(-0.1, 0.1), ztop - 0.02)
        ob.rotation_euler = (0.0, 0.0, yaw)
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED KBIRDC %s at (%.1f, %.1f) z=%.2f"
              % (tag, x, y, ztop), flush=True)

print("KBIRDC=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert len(col.objects) == n and 40 <= n <= 70

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V133", flush=True)
