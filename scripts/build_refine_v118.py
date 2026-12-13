"""生活の気配：神泉苑の灯台（部品v104、モデルv118）

使い方：
    blender --background heian_daidairi_detail_v117.blend \\
        --python build_refine_v118.py

モデルv117を開き、神泉苑の堂の南面・橋の北のたもと・
島の上・池の南岸に灯台を置いて
heian_daidairi_detail_v118.blend として保存する。

内容（2026-12-10）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「灯火」に触れる要素。
  提案は「貴族邸の灯台・寺の常夜灯・門の篝火を光源つきで
  置く」。灯火は部品v71で門の篝火と東寺・西寺の常夜灯、
  部品v95で貴族邸、v96で市街の寺、v99で官人宅、v100で
  庶民町、v101で東市・西市、v102で羅城門、v103で大内裏
  外郭門まで広がったが、ランドマークのうち神泉苑だけ
  火の見える灯りがなかった（既存の石灯籠2基は四隅の
  うち2か所に立つだけで、火袋は石の無垢の箱で火が
  見えない）。E8・E10は未着手、E9は利用者の判断待ちの
  ため対象外
- 灯台は部品v71の常夜灯の共有メッシュ（LanternBase／
  LanternShaft／LanternFrame／LanternRoof／LanternJewel／
  FlameConeSmall。石の台座＋軸＋四隅の柱だけの開いた
  火袋＋炎＋石の笠＋金の宝珠、高さ約2.4m）をそのまま
  流用し、新規メッシュは作らない。既存の石灯籠には
  手を入れていない。点光源は1基あたり1つ（40W、暖色、
  影なし。部品v71の常夜灯と同じ）
- 置き場所は実測範囲から求める。堂（基壇x 787〜813・
  y -102〜-88）の南面から6m南に中心から東西±10mで2基、
  橋（x 798.7〜801.3・y -219.5〜-205）の北のたもとの
  両脇に2基、島（上面z 0.42）の橋の南端の両脇に2基、
  池の南岸の庭（y -470〜-415）に2基、計8基置く
  （確度D）。既存物（建物・樹木など、ワールド座標の
  2Dバウンディングボックス）と重なる位置には置かない
  ことを照合する。池・庭・島の地面は台座の下になる
  ので衝突判定から除く
- 新規コレクション COL_97_ExteriorRefine91、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v118.blend"

random.seed(818)

MESH_NAMES = ("LanternBase", "LanternShaft", "LanternFrame",
              "LanternRoof", "LanternJewel", "FlameConeSmall")
meshes = {n: bpy.data.meshes.get(n) for n in MESH_NAMES}
assert all(meshes.values()), "lantern meshes missing: %s" % meshes

# ---- 既存物との衝突判定（部品v101と同じ方式） ----
def world_bbox(ob):
    xs, ys, zs = [], [], []
    for c in ob.bound_box:
        v = ob.matrix_world @ Vector(c)
        xs.append(v.x)
        ys.append(v.y)
        zs.append(v.z)
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)

GROUND = ("LM_SHINSENEN_Pond", "LM_SHINSENEN_Garden",
          "LM_SHINSENEN_Island_Hi", "LM_SHINSENEN_Island_Lo",
          "LM_SHINSENEN_Island_Edge")
CELL = 50.0
grid = {}
n_blockers = 0
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    if ob.name.startswith(("SMOKE_", "BIRD_")):
        continue
    if ob.name.startswith(GROUND):
        continue  # 池・庭・島の地面は台座の下になる
    x0, x1, y0, y1, z0, z1 = world_bbox(ob)
    if z1 <= 0.15 or z0 > 2.6:
        continue  # 地面の薄板と、灯台の高さより上にある物は無視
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

# ---- 神泉苑の実測範囲 ----
def bbox_of(name):
    ob = bpy.data.objects.get(name)
    assert ob is not None, "missing: %s" % name
    return world_bbox(ob)

hx0, hx1, hy0, hy1, _hz0, _hz1 = bbox_of("LM_SHINSENEN_Hall_Kidan")
print("HALL x %.1f..%.1f y %.1f..%.1f" % (hx0, hx1, hy0, hy1), flush=True)
bx0, bx1, by0, by1, _bz0, _bz1 = bbox_of("LM_SHINSENEN_Bridge_Deck0")
# 橋全体（甲板9枚）の範囲
decks = [world_bbox(bpy.data.objects["LM_SHINSENEN_Bridge_Deck%d" % i])
         for i in range(9)]
bx0 = min(d[0] for d in decks); bx1 = max(d[1] for d in decks)
by0 = min(d[2] for d in decks); by1 = max(d[3] for d in decks)
print("BRIDGE x %.1f..%.1f y %.1f..%.1f" % (bx0, bx1, by0, by1), flush=True)
ix0, ix1, iy0, iy1, _iz0, iz1 = bbox_of("LM_SHINSENEN_Island_Hi")
print("ISLAND x %.1f..%.1f y %.1f..%.1f top %.2f"
      % (ix0, ix1, iy0, iy1, iz1), flush=True)
gx0, gx1, gy0, gy1, _gz0, _gz1 = bbox_of("LM_SHINSENEN_Garden_S")
print("GARDEN_S x %.1f..%.1f y %.1f..%.1f" % (gx0, gx1, gy0, gy1),
      flush=True)

hcx = (hx0 + hx1) / 2.0
bcx = (bx0 + bx1) / 2.0
# (タグ, x, y, 地面の高さ)
SPOTS = [
    ("HALL_E", hcx + 10.0, hy0 - 6.0, 0.0),
    ("HALL_W", hcx - 10.0, hy0 - 6.0, 0.0),
    ("BRIDGE_N_E", bcx + 5.0, by1 + 4.0, 0.0),
    ("BRIDGE_N_W", bcx - 5.0, by1 + 4.0, 0.0),
    ("ISLAND_E", bcx + 7.0, by0 - 4.5, iz1),
    ("ISLAND_W", bcx - 7.0, by0 - 4.5, iz1),
    ("SHORE_E", (gx0 + gx1) / 2.0 + 50.0, gy1 - 5.0, 0.0),
    ("SHORE_W", (gx0 + gx1) / 2.0 - 50.0, gy1 - 5.0, 0.0),
]

col = bpy.data.collections.new("COL_97_ExteriorRefine91")
bpy.context.scene.collection.children.link(col)

def new_obj(name, mesh, loc, rot_z=0.0):
    ob = bpy.data.objects.new(name, mesh)
    ob.location = loc
    if rot_z:
        ob.rotation_euler = (0.0, 0.0, rot_z)
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    return ob

placed = []
for tag0, sx, sy, gz in SPOTS:
    hit = overlaps(sx, sy)
    assert hit is None, "blocked %s by %s" % (tag0, hit)
    placed.append((sx, sy))
    tag = "TODAI_SHINSENEN_" + tag0
    # 部品v71の常夜灯と同じ組み立て（高さ約2.4m）
    new_obj(tag + "_Base", meshes["LanternBase"], (sx, sy, gz + 0.175))
    new_obj(tag + "_Shaft", meshes["LanternShaft"], (sx, sy, gz + 0.85))
    new_obj(tag + "_Frame", meshes["LanternFrame"], (sx, sy, gz + 1.35))
    new_obj(tag + "_Flame", meshes["FlameConeSmall"], (sx, sy, gz + 1.42))
    new_obj(tag + "_Roof", meshes["LanternRoof"], (sx, sy, gz + 1.97),
            rot_z=math.pi / 4.0)
    new_obj(tag + "_Jewel", meshes["LanternJewel"], (sx, sy, gz + 2.32))
    ld = bpy.data.lights.new(tag + "_Light", 'POINT')
    ld.energy = 40.0
    ld.color = (1.0, 0.5, 0.18)
    ld.use_shadow = False
    lob = bpy.data.objects.new(tag + "_Light", ld)
    lob.location = (sx, sy, gz + 1.65)
    lob["evidence"] = "procedural_life"
    col.objects.link(lob)
    print("PLACED %s at (%.1f, %.1f, %.2f)" % (tag, sx, sy, gz), flush=True)

print("TODAI=%d OBJECTS=%d" % (len(placed), len(col.objects)), flush=True)
assert len(placed) == 8, "placed %d of 8" % len(placed)
assert len(col.objects) == len(placed) * 7

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V118", flush=True)
