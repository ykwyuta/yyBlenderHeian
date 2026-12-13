"""生活の気配：内裏の門の棟に止まる鳥（部品v112、モデルv126）

使い方：
    blender --background heian_daidairi_detail_v125.blend \\
        --python build_refine_v126.py

モデルv125を開き、内裏の門10門の棟に止まる鳥を置いて
heian_daidairi_detail_v126.blend として保存する。

内容（2026-12-11）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「鳥」に触れる要素。鳥は
  部品v63で遠景の群れ、部品v106で水面の水鳥、部品v107で
  寺の本堂の棟、部品v108で羅城門・大内裏外郭門の棟、
  部品v109で朝堂院の堂の棟、部品v110で内裏の殿舎の棟、
  部品v111で豊楽殿・中和院・真言院の棟までで、内裏の門
  （外郭4門・内郭6門）の棟に止まる鳥は一羽もなかった。
  E8・E10は未着手、E9は利用者の判断待ちのため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は内裏の10門（建礼門・朔平門・建春門・宜秋門・
  承明門・玄輝門・宣陽門・陰明門・長楽門・永安門）の
  最上層の棟（*_Roof2_Ridge があればそれ、なければ
  *_Roof1_Ridge。高さは棟の笠 *_Ridge_Cap があれば
  その上面）の上に各3羽、計30羽（確度D）。棟の端の
  鬼瓦を避けて、棟の長さに応じて中心から棟の向きに
  散らし、向きは門の外側を中心に乱数でばらつかせる
  （乱数種818）。大きさ0.85〜1.15倍
- 新規コレクション COL_105_ExteriorRefine99、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v126.blend"
rng = random.Random(818)

assert not any(o.name.startswith("IBIRD_") for o in bpy.data.objects), \
    "inner gate birds already exist"

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

# (棟オブジェクト名の接頭辞, 門の外側の向き)
GATES = [
    ("DAIRI_KENREIMON", "S"),    # 建礼門（外郭南門）
    ("DAIRI_SAKUHEIMON", "N"),   # 朔平門（外郭北門）
    ("DAIRI_KENSHUNMON", "E"),   # 建春門（外郭東門）
    ("DAIRI_GISHUMON", "W"),     # 宜秋門（外郭西門）
    ("DAIRI_SHOMEIMON", "S"),    # 承明門（内郭南中央門）
    ("DAIRI_GENKIMON", "N"),     # 玄輝門（内郭北中央門）
    ("DAIRI_SENYOMON", "E"),     # 宣陽門（内郭東中央門）
    ("DAIRI_INMEIMON", "W"),     # 陰明門（内郭西中央門）
    ("DAIRI_CHORAKUMON", "S"),   # 長楽門（内郭南辺・東の廂門）
    ("DAIRI_EIANMON", "S"),      # 永安門（内郭南辺・西の廂門）
]
# 鳥の前方（+Y）を外側へ向けるZ回転
FACE = {"S": math.pi, "N": 0.0, "E": -math.pi / 2.0, "W": math.pi / 2.0}


def bbox(ob):
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return (min(c.x for c in cs), max(c.x for c in cs),
            min(c.y for c in cs), max(c.y for c in cs),
            max(c.z for c in cs))


col = bpy.data.collections.new("COL_105_ExteriorRefine99")
bpy.context.scene.collection.children.link(col)

n = 0
for prefix, face in GATES:
    ridge = (bpy.data.objects.get(prefix + "_Roof2_Ridge")
             or bpy.data.objects.get(prefix + "_Roof1_Ridge"))
    assert ridge is not None, "ridge missing for %s" % prefix
    cap = bpy.data.objects.get(ridge.name + "_Cap")
    x0, x1, y0, y1, ztop = bbox(cap or ridge)
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    along_x = (x1 - x0) >= (y1 - y0)
    half = max((x1 - x0), (y1 - y0)) / 2.0
    # 鬼瓦を避け、棟の長さに応じて散らす
    span = max(0.6, half - 0.6)
    offsets = [-0.72 * span, -0.05 * span, 0.68 * span]
    rng.shuffle(offsets)
    for off in offsets:
        off += rng.uniform(-0.25, 0.25)
        off = max(-span, min(span, off))
        jitter = rng.uniform(-0.08, 0.08)
        x = cx + (off if along_x else jitter)
        y = cy + (jitter if along_x else off)
        ob = bpy.data.objects.new("IBIRD_%s_%02d" % (prefix, n + 1), mesh)
        ob.location = (x, y, ztop - 0.02)
        ob.rotation_euler = (0.0, 0.0,
                             FACE[face] + rng.uniform(-0.7, 0.7))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED IBIRD %s at (%.1f, %.1f) z=%.2f"
              % (prefix, x, y, ztop), flush=True)

print("IBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == 30 and len(col.objects) == 30

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V126", flush=True)
