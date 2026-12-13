"""生活の気配：豊楽殿・中和院・真言院の棟に止まる鳥（部品v111、モデルv125）

使い方：
    blender --background heian_daidairi_detail_v124.blend \\
        --python build_refine_v125.py

モデルv124を開き、豊楽殿・中和院・真言院の本殿と脇殿の棟に
止まる鳥を置いて heian_daidairi_detail_v125.blend として保存する。

内容（2026-12-11）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「鳥」に触れる要素。鳥は
  部品v63で遠景の群れ、部品v106で水面の水鳥、部品v107で
  寺の本堂の棟、部品v108で大門の棟、部品v109で朝堂院の
  堂の棟、部品v110で内裏の殿舎の棟までで、大内裏の残りの
  主要殿舎である豊楽殿・中和院・真言院の棟に止まる鳥は
  一羽もなかった。E8・E10は未着手、E9は利用者の判断待ちの
  ため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は5棟（豊楽殿、中和院の本殿と脇殿、真言院の本殿と
  脇殿）の最上層の棟（豊楽殿は *_RoofGable_Ridge、他は
  *_Roof_Ridge。高さは棟の笠 *_Ridge_Cap があればその上面）の
  上に、棟の長さに応じて豊楽殿5羽・本殿各4羽・脇殿各3羽、
  計19羽（確度D）。棟の端の鬼瓦を避けて中心から棟の向きに
  散らし、向きは南を中心に乱数でばらつかせる（乱数種818）。
  大きさ0.85〜1.15倍
- 新規コレクション COL_104_ExteriorRefine98、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v125.blend"
rng = random.Random(818)

assert not any(o.name.startswith("HALLBIRD_") for o in bpy.data.objects), \
    "hall birds already exist"

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

# (棟オブジェクト名, 羽数, 中心からの棟方向オフセット)
RIDGES = [
    ("BURAKUDEN_RoofGable_Ridge", [-6.0, -3.0, -0.2, 2.8, 5.8]),
    ("CHUKAIN_Main_Roof_Ridge", [-4.5, -1.5, 1.4, 4.4]),
    ("CHUKAIN_Side_Roof_Ridge", [-2.4, -0.1, 2.3]),
    ("SHINGONIN_Main_Roof_Ridge", [-4.4, -1.4, 1.5, 4.5]),
    ("SHINGONIN_Side_Roof_Ridge", [-2.3, 0.1, 2.4]),
]


def bbox(ob):
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return (min(c.x for c in cs), max(c.x for c in cs),
            min(c.y for c in cs), max(c.y for c in cs),
            max(c.z for c in cs))


col = bpy.data.collections.new("COL_104_ExteriorRefine98")
bpy.context.scene.collection.children.link(col)

n = 0
for name, offsets in RIDGES:
    ridge = bpy.data.objects.get(name)
    assert ridge is not None, "ridge missing: %s" % name
    cap = bpy.data.objects.get(ridge.name + "_Cap")
    x0, x1, y0, y1, ztop = bbox(cap or ridge)
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    along_x = (x1 - x0) >= (y1 - y0)
    offs = list(offsets)
    rng.shuffle(offs)
    for off in offs:
        off += rng.uniform(-0.4, 0.4)
        jitter = rng.uniform(-0.08, 0.08)
        x = cx + (off if along_x else jitter)
        y = cy + (jitter if along_x else off)
        ob = bpy.data.objects.new("HALLBIRD_%02d" % (n + 1), mesh)
        ob.location = (x, y, ztop - 0.02)
        # 鳥の前方（+Y）を南へ向けるZ回転は pi
        ob.rotation_euler = (0.0, 0.0,
                             math.pi + rng.uniform(-0.7, 0.7))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED HALLBIRD %s at (%.1f, %.1f) z=%.2f"
              % (name, x, y, ztop), flush=True)

print("HALLBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == 19 and len(col.objects) == 19

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V125", flush=True)
