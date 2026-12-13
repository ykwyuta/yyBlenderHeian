"""生活の気配：羅城門の篝火（部品v102、モデルv116）

使い方：
    blender --background heian_daidairi_detail_v115.blend \\
        --python build_refine_v116.py

モデルv115を開き、羅城門の南北両面の両脇に篝火を置いて
heian_daidairi_detail_v116.blend として保存する。

内容（2026-12-10）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「灯火」に触れる要素。
  提案は「貴族邸の灯台・寺の常夜灯・門の篝火を光源つきで
  置く」。門の篝火は部品v71（モデルv85）で朱雀門・応天門・
  建礼門の南の両脇6基までで、京の南の正面玄関である
  羅城門には一基もなかった。その後の灯火は貴族邸（部品
  v95）・市街の寺（v96）・官人宅（v99）・庶民町（v100）・
  東市・西市（v101）まで広がったが、羅城門だけ夜の灯りが
  なかった。E8・E10は未着手、E9は利用者の判断待ちのため
  対象外
- 篝火は部品v71の共有メッシュ（FireBase／FirePole／
  BasketCage／FlameCone。石の台＋木の柱＋鉄の火籠＋炎、
  炎の先端は約3.55m）をそのまま流用し、新規メッシュは
  作らない。点光源は1基あたり1つ（60W、暖色、影なし。
  部品v71の篝火と同じ）
- 置き場所は羅城門（LM_RAJOMON_*）の南北両面の両脇。
  門の実測バウンディングボックスから中心と南北の面を
  求め、面から約9.5m離れた位置に中心から東西±22mで
  各面2基、計4基置く（確度D。朱雀門の篝火と同じ
  ±22m）。既存物（建物・塀・樹木など、ワールド座標の
  2Dバウンディングボックス）と重なる位置には置かない
  ことを照合する
- 新規コレクション COL_94_ExteriorRefine89、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v116.blend"

random.seed(818)

# 部品v71の篝火の共有メッシュを流用する
MESH_NAMES = ("FireBase", "FirePole", "BasketCage", "FlameCone")
meshes = {n: bpy.data.meshes.get(n) for n in MESH_NAMES}
assert all(meshes.values()), "kagaribi meshes missing: %s" % meshes

# ---- 既存物との衝突判定（部品v101と同じ方式） ----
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

# ---- 羅城門の実測範囲 ----
gate = [ob for ob in bpy.data.objects
        if ob.type == 'MESH' and ob.name.startswith("LM_RAJOMON")]
assert gate, "rajomon objects missing"
gx0 = min(world_bbox(ob)[0] for ob in gate)
gx1 = max(world_bbox(ob)[1] for ob in gate)
gy0 = min(world_bbox(ob)[2] for ob in gate)
gy1 = max(world_bbox(ob)[3] for ob in gate)
cx = (gx0 + gx1) / 2.0
print("RAJOMON x %.1f..%.1f y %.1f..%.1f objects=%d"
      % (gx0, gx1, gy0, gy1, len(gate)), flush=True)

col = bpy.data.collections.new("COL_94_ExteriorRefine89")
bpy.context.scene.collection.children.link(col)

def new_obj(name, mesh, loc, scale=1.0):
    ob = bpy.data.objects.new(name, mesh)
    ob.location = loc
    ob.scale = (scale, scale, scale)
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    return ob

placed = []
# 南面（京の外側）と北面（京の内側）の両脇。面から約9.5m、
# 中心から東西±22m（朱雀門の篝火と同じ間隔）
for face, sy in (("S", gy0 - 9.5), ("N", gy1 + 9.5)):
    for side, dx in (("E", 22.0), ("W", -22.0)):
        x, y = cx + dx, sy
        hit = overlaps(x, y)
        assert hit is None, "blocked %s%s by %s" % (face, side, hit)
        placed.append((x, y))
        tag = "KAGARIBI_RAJOMON_%s%s" % (face, side)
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
assert len(placed) == 4, "placed %d of 4" % len(placed)
assert len(col.objects) == len(placed) * 5

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V116", flush=True)
