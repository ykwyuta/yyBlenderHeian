"""生活の気配：官衙・東雅院・内酒殿の棟に止まる鳥（部品v114、モデルv128）

使い方：
    blender --background heian_daidairi_detail_v127.blend \\
        --python build_refine_v128.py

モデルv127を開き、官衙・東雅院・内酒殿の棟に止まる鳥を置いて
heian_daidairi_detail_v128.blend として保存する。

内容（2026-12-11）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「鳥」に触れる要素。鳥は
  部品v63で遠景の群れ、部品v106で水面の水鳥、部品v107で
  寺の本堂の棟、部品v108で羅城門・大内裏外郭門の棟、
  部品v109で朝堂院の堂の棟、部品v110で内裏の殿舎の棟、
  部品v111で豊楽殿・中和院・真言院の棟、部品v112で内裏の
  門の棟、部品v113で朝堂院の門・楼・小安殿の棟までで、
  大内裏の官衙（東南・西南官衙群、東西の衛府群、神祇官、
  中務省、主水司、推定の宮内省、大蔵省倉庫群、左馬寮、
  造酒司倉庫）と東雅院・内酒殿の棟に止まる鳥は一羽も
  なかった。E8・E10は未着手、E9は利用者の判断待ちのため
  対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は主殿9棟と内酒殿の棟（*_Roof_Ridge。高さは
  棟の笠 *_Ridge_Cap があればその上面）の上に各3羽、
  脇殿・倉庫12棟に各2羽、計22棟54羽（確度D）。棟の端の
  鬼瓦を避けて、棟の長さに応じて中心から棟の向きに散らし、
  向きは南を中心に乱数でばらつかせる（乱数種818）。
  大きさ0.85〜1.15倍
- 新規コレクション COL_107_ExteriorRefine101、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v128.blend"
rng = random.Random(818)

assert not any(o.name.startswith("GOVBIRD_") for o in bpy.data.objects), \
    "government office birds already exist"

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

# (棟オブジェクト名の接頭辞, 羽数)
TARGETS = [
    ("GOV_SE_ADMIN_Main", 3),    # 東南官衙群 主殿
    ("GOV_SW_POLICE_Main", 3),   # 西南官衙群 主殿
    ("GOV_E_GUARD_Main", 3),     # 東 衛府群 主殿
    ("GOV_W_GUARD_Main", 3),     # 西 衛府群 主殿
    ("JINGIKAN_Main", 3),        # 神祇官 主殿
    ("CHUMUSHO_Main", 3),        # 中務省 主殿
    ("SHUISUSHI_Main", 3),       # 主水司 主殿
    ("TOGU_GAIN_Main", 3),       # 東雅院 主殿
    ("CONJ_KUNAISHŌ_Main", 3),   # 宮内省（推定）主殿
    ("UCHISAKEDONO", 3),         # 内酒殿
    ("GOV_SE_ADMIN_B", 2),       # 東南官衙群 脇殿
    ("GOV_SW_POLICE_B", 2),      # 西南官衙群 脇殿
    ("GOV_E_GUARD_B", 2),        # 東 衛府群 脇殿
    ("GOV_W_GUARD_B", 2),        # 西 衛府群 脇殿
    ("JINGIKAN_B", 2),           # 神祇官 脇殿
    ("CHUMUSHO_B", 2),           # 中務省 脇殿
    ("SHUISUSHI_B", 2),          # 主水司 脇殿
    ("TOGU_GAIN_B", 2),          # 東雅院 脇殿
    ("CONJ_KUNAISHŌ_B", 2),      # 宮内省（推定）脇殿
    ("GOV_N_OKURA_B", 2),        # 大蔵省倉庫群
    ("SAMARYO_B", 2),            # 左馬寮
    ("ZOSHUSHI_B", 2),           # 造酒司倉庫
]


def bbox(ob):
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return (min(c.x for c in cs), max(c.x for c in cs),
            min(c.y for c in cs), max(c.y for c in cs),
            max(c.z for c in cs))


col = bpy.data.collections.new("COL_107_ExteriorRefine101")
bpy.context.scene.collection.children.link(col)

n = 0
for prefix, count in TARGETS:
    ridge = bpy.data.objects.get(prefix + "_Roof_Ridge")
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
        ob = bpy.data.objects.new("GOVBIRD_%s_%02d" % (prefix, n + 1), mesh)
        ob.location = (x, y, ztop - 0.02)
        # 鳥の前方（+Y）を南へ向ける
        ob.rotation_euler = (0.0, 0.0, math.pi + rng.uniform(-0.7, 0.7))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED GOVBIRD %s at (%.1f, %.1f) z=%.2f"
              % (prefix, x, y, ztop), flush=True)

print("GOVBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == 54 and len(col.objects) == 54

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V128", flush=True)
