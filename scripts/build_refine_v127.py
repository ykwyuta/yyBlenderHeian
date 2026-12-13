"""生活の気配：朝堂院の門・楼・小安殿の棟に止まる鳥（部品v113、モデルv127）

使い方：
    blender --background heian_daidairi_detail_v126.blend \\
        --python build_refine_v127.py

モデルv126を開き、朝堂院の門・楼・小安殿の棟に止まる鳥を置いて
heian_daidairi_detail_v127.blend として保存する。

内容（2026-12-11）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「鳥」に触れる要素。鳥は
  部品v63で遠景の群れ、部品v106で水面の水鳥、部品v107で
  寺の本堂の棟、部品v108で羅城門・大内裏外郭門の棟、
  部品v109で朝堂院の堂の棟、部品v110で内裏の殿舎の棟、
  部品v111で豊楽殿・中和院・真言院の棟、部品v112で内裏の
  門の棟までで、朝堂院の門（応天門・会昌門・昭慶門）と
  楼（栖鳳楼・翔鸞楼）、小安殿の棟に止まる鳥は一羽も
  なかった。E8・E10は未着手、E9は利用者の判断待ちのため
  対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は応天門・会昌門・昭慶門・小安殿の最上層の棟
  （*_Roof2_Ridge があればそれ、なければ *_Roof_Ridge。
  高さは棟の笠 *_Ridge_Cap があればその上面）の上に各3羽、
  栖鳳楼・翔鸞楼は棟が短い（約2.6m）ため各2羽、計16羽
  （確度D）。棟の端の鬼瓦を避けて、棟の長さに応じて
  中心から棟の向きに散らし、向きは南（昭慶門・小安殿は
  北）を中心に乱数でばらつかせる（乱数種818）。
  大きさ0.85〜1.15倍
- 新規コレクション COL_106_ExteriorRefine100、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v127.blend"
rng = random.Random(818)

assert not any(o.name.startswith("CBIRD_") for o in bpy.data.objects), \
    "chodoin gate birds already exist"

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

# (棟オブジェクト名の接頭辞, 向き, 羽数)
TARGETS = [
    ("CHD_Otenmon", "S", 3),     # 応天門
    ("CHD_KAISHOMON", "S", 3),   # 会昌門
    ("CHD_SHOKEMON", "N", 3),    # 昭慶門
    ("CHD_SEIHO", "S", 2),       # 栖鳳楼
    ("CHD_SHORAN", "S", 2),      # 翔鸞楼
    ("CHD_KOANDEN", "N", 3),     # 小安殿
]
# 鳥の前方（+Y）を向けるZ回転
FACE = {"S": math.pi, "N": 0.0}


def bbox(ob):
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return (min(c.x for c in cs), max(c.x for c in cs),
            min(c.y for c in cs), max(c.y for c in cs),
            max(c.z for c in cs))


col = bpy.data.collections.new("COL_106_ExteriorRefine100")
bpy.context.scene.collection.children.link(col)

n = 0
for prefix, face, count in TARGETS:
    ridge = (bpy.data.objects.get(prefix + "_Roof2_Ridge")
             or bpy.data.objects.get(prefix + "_Roof_Ridge"))
    assert ridge is not None, "ridge missing for %s" % prefix
    cap = bpy.data.objects.get(ridge.name + "_Cap")
    x0, x1, y0, y1, ztop = bbox(cap or ridge)
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    along_x = (x1 - x0) >= (y1 - y0)
    half = max((x1 - x0), (y1 - y0)) / 2.0
    # 鬼瓦を避け、棟の長さに応じて散らす
    span = max(0.4, half - 0.6)
    if count == 3:
        offsets = [-0.72 * span, -0.05 * span, 0.68 * span]
    else:
        offsets = [-0.55 * span, 0.55 * span]
    rng.shuffle(offsets)
    for off in offsets:
        off += rng.uniform(-0.2, 0.2)
        off = max(-span, min(span, off))
        jitter = rng.uniform(-0.08, 0.08)
        x = cx + (off if along_x else jitter)
        y = cy + (jitter if along_x else off)
        ob = bpy.data.objects.new("CBIRD_%s_%02d" % (prefix, n + 1), mesh)
        ob.location = (x, y, ztop - 0.02)
        ob.rotation_euler = (0.0, 0.0,
                             FACE[face] + rng.uniform(-0.7, 0.7))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED CBIRD %s at (%.1f, %.1f) z=%.2f"
              % (prefix, x, y, ztop), flush=True)

print("CBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == 16 and len(col.objects) == 16

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V127", flush=True)
