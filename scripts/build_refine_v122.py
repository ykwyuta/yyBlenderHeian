"""生活の気配：大門の棟に止まる鳥（部品v108、モデルv122）

使い方：
    blender --background heian_daidairi_detail_v121.blend \\
        --python build_refine_v122.py

モデルv121を開き、羅城門と大内裏外郭12門の棟に
止まる鳥を置いて heian_daidairi_detail_v122.blend として
保存する。

内容（2026-12-10）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「鳥」に触れる要素。鳥は
  部品v63で遠景の群れ、部品v106で水面の水鳥、部品v107で
  寺の本堂の棟に止まる鳥までで、大門の棟に止まる鳥は
  一羽もなかった。門は篝火（部品v71・v102・v103）まで
  そろったが、棟の上は無地のままだった。
  E8・E10は未着手、E9は利用者の判断待ちのため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは
  作らない
- 置き場所は羅城門と大内裏外郭12門（朱雀門・皇嘉門・
  美福門・達智門・安嘉門・偉鑒門・郁芳門・待賢門・
  陽明門・談天門・藻壁門・殷富門）の最上層の棟
  （*_Roof2_Ridge があればそれ、なければ *_Roof1_Ridge。
  高さは棟の笠 *_Ridge_Cap があればその上面）の上に
  各3羽、計39羽（確度D）。棟の端の鬼瓦を避けて中心から
  棟の向きに±3.5m以内に散らし、向きは門の外側
  （京側）を中心に乱数でばらつかせる（乱数種818）。
  大きさ0.85〜1.15倍
- 新規コレクション COL_101_ExteriorRefine95、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v122.blend"
rng = random.Random(818)

assert not any(o.name.startswith("GBIRD_") for o in bpy.data.objects), \
    "gate birds already exist"

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

# (棟オブジェクト名の接頭辞, 門の外側の向き)
# 向きは門から京側へ出る方向。鳥はそちらを向く
GATES = [
    ("LM_RAJOMON", "S"),        # 羅城門
    ("GATE_Sujakumon", "S"),    # 朱雀門（南面中央）
    ("GATE_KOKA", "S"),         # 皇嘉門（南面西）
    ("GATE_BIFUKU", "S"),       # 美福門（南面東）
    ("GATE_TATCHI", "N"),       # 達智門（北面西）
    ("GATE_ANKA", "N"),         # 安嘉門（北面中央）
    ("GATE_IKAN", "N"),         # 偉鑒門（北面東）
    ("GATE_IKUHO", "E"),        # 郁芳門（東面南）
    ("GATE_TAIKEN", "E"),       # 待賢門（東面）
    ("GATE_YOMEI", "E"),        # 陽明門（東面）
    ("GATE_DANTEN", "W"),       # 談天門（西面南）
    ("GATE_MOHEKI", "W"),       # 藻壁門（西面）
    ("GATE_INPU", "W"),         # 殷富門（西面）
]
# 鳥の前方（+Y）を外側へ向けるZ回転
FACE = {"S": math.pi, "N": 0.0, "E": -math.pi / 2.0, "W": math.pi / 2.0}


def bbox(ob):
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return (min(c.x for c in cs), max(c.x for c in cs),
            min(c.y for c in cs), max(c.y for c in cs),
            max(c.z for c in cs))


col = bpy.data.collections.new("COL_101_ExteriorRefine95")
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
    offsets = [-3.2, -0.3, 2.9]
    rng.shuffle(offsets)
    for off in offsets:
        off += rng.uniform(-0.5, 0.5)
        jitter = rng.uniform(-0.08, 0.08)
        x = cx + (off if along_x else jitter)
        y = cy + (jitter if along_x else off)
        ob = bpy.data.objects.new("GBIRD_%s_%02d" % (prefix, n + 1), mesh)
        ob.location = (x, y, ztop - 0.02)
        ob.rotation_euler = (0.0, 0.0,
                             FACE[face] + rng.uniform(-0.7, 0.7))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED GBIRD %s at (%.1f, %.1f) z=%.2f"
              % (prefix, x, y, ztop), flush=True)

print("GBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == 39 and len(col.objects) == 39

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V122", flush=True)
