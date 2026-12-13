"""生活の気配：大内裏外郭門の篝火（部品v103、モデルv117）

使い方：
    blender --background heian_daidairi_detail_v116.blend \\
        --python build_refine_v117.py

モデルv116を開き、大内裏の外郭門（朱雀門を除く11門）の
外側の両脇に篝火を置いて
heian_daidairi_detail_v117.blend として保存する。

内容（2026-12-10）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「灯火」に触れる要素。
  提案は「貴族邸の灯台・寺の常夜灯・門の篝火を光源つきで
  置く」。門の篝火は部品v71（モデルv85）で朱雀門・
  応天門・建礼門の南の両脇6基、部品v102（モデルv116）で
  羅城門の南北両面4基までで、大内裏の外郭門は南面正門の
  朱雀門以外（皇嘉門・美福門・達智門・安嘉門・偉鑒門・
  郁芳門・待賢門・陽明門・談天門・藻壁門・殷富門の11門）
  には一基もなく、外郭の夜の灯りが正面だけだった。
  E8・E10は未着手、E9は利用者の判断待ちのため対象外
- 篝火は部品v71の共有メッシュ（FireBase／FirePole／
  BasketCage／FlameCone。石の台＋木の柱＋鉄の火籠＋炎、
  炎の先端は約3.55m）をそのまま流用し、新規メッシュは
  作らない。点光源は1基あたり1つ（60W、暖色、影なし。
  部品v71の篝火と同じ）
- 置き場所は各門の外側（京側）の面の両脇。門の実測
  バウンディングボックス（facility_idで特定）から中心と
  外側の面を求め、面から約9.5m離れた位置に、門の中心
  から左右へ門の半幅＋4mで各門2基、計22基置く（確度D。
  羅城門の篝火と同じ面からの距離）。既存物（建物・塀・
  樹木など、ワールド座標の2Dバウンディングボックス）と
  重なる位置には置かないことを照合する
- 新規コレクション COL_96_ExteriorRefine90
  （COL_95は儀式装置が使用中のため飛ばした）、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v117.blend"

random.seed(818)

# 部品v71の篝火の共有メッシュを流用する
MESH_NAMES = ("FireBase", "FirePole", "BasketCage", "FlameCone")
meshes = {n: bpy.data.meshes.get(n) for n in MESH_NAMES}
assert all(meshes.values()), "kagaribi meshes missing: %s" % meshes

# ---- 既存物との衝突判定（部品v102と同じ方式） ----
def world_bbox(ob):
    xs, ys, zs = [], [], []
    for c in ob.bound_box:
        v = ob.matrix_world @ Vector(c)
        xs.append(v.x)
        ys.append(v.y)
        zs.append(v.z)
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)

CELL = 50.0
grid = {}
n_blockers = 0
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    if ob.name.startswith(("SMOKE_", "BIRD_")):
        continue
    x0, x1, y0, y1, z0, z1 = world_bbox(ob)
    if z1 <= 0.15 or z0 > 3.8:
        continue  # 地面の薄板と、篝火の高さより上にある物は無視
    if x1 - x0 > 200.0 or y1 - y0 > 200.0:
        continue  # 地面・道路などの大きな面は台座の下になるので無視
    n_blockers += 1
    for gx in range(int(x0 // CELL), int(x1 // CELL) + 1):
        for gy in range(int(y0 // CELL), int(y1 // CELL) + 1):
            grid.setdefault((gx, gy), []).append((ob.name, x0, x1, y0, y1))
print("BLOCKERS=%d" % n_blockers, flush=True)

def overlaps(x, y, half=0.45, margin=0.5):
    gx, gy = int(x // CELL), int(y // CELL)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for nm, bx0, bx1, by0, by1 in grid.get((gx + dx, gy + dy), ()):
                if (x - half - margin < bx1 and x + half + margin > bx0 and
                        y - half - margin < by1 and y + half + margin > by0):
                    return nm
    return None

# ---- 外郭門11門の実測範囲と外側の向き ----
# (facility_id, 外側の向き) 向きは門から京側へ出る方向
GATES = [
    ("GATE_KOKA", "S"),    # 皇嘉門（南面西）
    ("GATE_BIFUKU", "S"),  # 美福門（南面東）
    ("GATE_TATCHI", "N"),  # 達智門（北面西）
    ("GATE_ANKA", "N"),    # 安嘉門（北面中央）
    ("GATE_IKAN", "N"),    # 偉鑒門（北面東）
    ("GATE_IKUHO", "E"),   # 郁芳門（東面南）
    ("GATE_TAIKEN", "E"),  # 待賢門（東面）
    ("GATE_YOMEI", "E"),   # 陽明門（東面）
    ("GATE_DANTEN", "W"),  # 談天門（西面南）
    ("GATE_MOHEKI", "W"),  # 藻壁門（西面）
    ("GATE_INPU", "W"),    # 殷富門（西面）
]

col = bpy.data.collections.new("COL_96_ExteriorRefine90")
bpy.context.scene.collection.children.link(col)

def new_obj(name, mesh, loc, scale=1.0):
    ob = bpy.data.objects.new(name, mesh)
    ob.location = loc
    ob.scale = (scale, scale, scale)
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    return ob

placed = []
for fid, face in GATES:
    gate = [ob for ob in bpy.data.objects
            if ob.type == 'MESH' and ob.get("facility_id") == fid
            and ob.name.startswith(fid)]
    assert gate, "gate objects missing: %s" % fid
    gx0 = min(world_bbox(ob)[0] for ob in gate)
    gx1 = max(world_bbox(ob)[1] for ob in gate)
    gy0 = min(world_bbox(ob)[2] for ob in gate)
    gy1 = max(world_bbox(ob)[3] for ob in gate)
    cx, cy = (gx0 + gx1) / 2.0, (gy0 + gy1) / 2.0
    print("GATE %s x %.1f..%.1f y %.1f..%.1f objects=%d"
          % (fid, gx0, gx1, gy0, gy1, len(gate)), flush=True)
    # 面から約9.5m、中心から左右へ門の半幅＋4m
    if face in ("S", "N"):
        side = (gx1 - gx0) / 2.0 + 4.0
        y = gy0 - 9.5 if face == "S" else gy1 + 9.5
        spots = [("E", cx + side, y), ("W", cx - side, y)]
    else:
        side = (gy1 - gy0) / 2.0 + 4.0
        x = gx1 + 9.5 if face == "E" else gx0 - 9.5
        spots = [("N", x, cy + side), ("S", x, cy - side)]
    for side_tag, x, y in spots:
        hit = overlaps(x, y)
        assert hit is None, "blocked %s %s by %s" % (fid, side_tag, hit)
        placed.append((x, y))
        tag = "KAGARIBI_%s_%s" % (fid, side_tag)
        s = random.uniform(0.95, 1.05)
        # 部品v71の篝火と同じ組み立て（炎の先端は約3.55m）
        new_obj(tag + "_Base", meshes["FireBase"], (x, y, 0.15), s)
        new_obj(tag + "_Pole", meshes["FirePole"], (x, y, 1.6), s)
        new_obj(tag + "_Basket", meshes["BasketCage"], (x, y, 2.9), s)
        new_obj(tag + "_Flame", meshes["FlameCone"], (x, y, 2.95), s)
        ld = bpy.data.lights.new(tag + "_Light", 'POINT')
        ld.energy = 60.0
        ld.color = (1.0, 0.5, 0.18)
        ld.use_shadow = False
        lob = bpy.data.objects.new(tag + "_Light", ld)
        lob.location = (x, y, 3.15)
        lob["evidence"] = "procedural_life"
        col.objects.link(lob)
        print("PLACED %s at (%.1f, %.1f)" % (tag, x, y), flush=True)

print("KAGARIBI=%d OBJECTS=%d" % (len(placed), len(col.objects)), flush=True)
assert len(placed) == 22, "placed %d of 22" % len(placed)
assert len(col.objects) == len(placed) * 5

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V117", flush=True)
