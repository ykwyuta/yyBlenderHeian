"""生活の気配：朝堂院の堂の棟に止まる鳥（部品v109、モデルv123）

使い方：
    blender --background heian_daidairi_detail_v122.blend \\
        --python build_refine_v123.py

モデルv122を開き、朝堂院の堂の棟に止まる鳥を置いて
heian_daidairi_detail_v123.blend として保存する。

内容（2026-12-10）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「鳥」に触れる要素。鳥は
  部品v63で遠景の群れ、部品v106で水面の水鳥、部品v107で
  寺の本堂の棟、部品v108で大門の棟までで、大内裏の殿舎の
  棟に止まる鳥は一羽もなかった。朝堂院は軸線の画の中心
  だが、堂の棟の上は無地のままだった。
  E8・E10は未着手、E9は利用者の判断待ちのため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は朝堂院の15棟（大極殿、朝集堂の東西2棟、
  朝堂の東6堂・西6堂）の最上層の棟（大極殿は
  *_RoofGable_Ridge、他は *_Roof_Ridge。高さは棟の笠
  *_Ridge_Cap があればその上面）の上に各3羽、計45羽
  （確度D）。棟の端の鬼瓦を避けて中心から棟の向きに
  ±3.5m以内に散らし、向きは南（朝庭側）を中心に乱数で
  ばらつかせる（乱数種818）。大きさ0.85〜1.15倍
- 新規コレクション COL_102_ExteriorRefine96、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v123.blend"
rng = random.Random(818)

assert not any(o.name.startswith("CHDBIRD_") for o in bpy.data.objects), \
    "chodoin birds already exist"

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

# 棟オブジェクト名。最上層の棟だけを挙げる
RIDGES = (
    ["CHD_Daigokuden_RoofGable_Ridge",
     "CHD_CHOSHUDO_E_Roof_Ridge", "CHD_CHOSHUDO_W_Roof_Ridge"]
    + ["CHD_E%d_Roof_Ridge" % i for i in range(1, 7)]
    + ["CHD_W%d_Roof_Ridge" % i for i in range(1, 7)]
)


def bbox(ob):
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return (min(c.x for c in cs), max(c.x for c in cs),
            min(c.y for c in cs), max(c.y for c in cs),
            max(c.z for c in cs))


col = bpy.data.collections.new("COL_102_ExteriorRefine96")
bpy.context.scene.collection.children.link(col)

n = 0
for name in RIDGES:
    ridge = bpy.data.objects.get(name)
    assert ridge is not None, "ridge missing: %s" % name
    cap = bpy.data.objects.get(ridge.name + "_Cap")
    x0, x1, y0, y1, ztop = bbox(cap or ridge)
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    along_x = (x1 - x0) >= (y1 - y0)
    offsets = [-3.2, -0.3, 2.9]
    rng.shuffle(offsets)
    for off in offsets:
        off += rng.uniform(-0.5, 0.5)
        jitter = rng.uniform(-0.08, 0.08)
        x = cx + (off if along_x else jitter)
        y = cy + (jitter if along_x else off)
        ob = bpy.data.objects.new("CHDBIRD_%02d" % (n + 1), mesh)
        ob.location = (x, y, ztop - 0.02)
        # 鳥の前方（+Y）を南（朝庭側）へ向けるZ回転は pi
        ob.rotation_euler = (0.0, 0.0,
                             math.pi + rng.uniform(-0.7, 0.7))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED CHDBIRD %s at (%.1f, %.1f) z=%.2f"
              % (name, x, y, ztop), flush=True)

print("CHDBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == 45 and len(col.objects) == 45

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V123", flush=True)
