"""小路の路面（部品v86、モデルv100）

使い方：
    blender --background heian_daidairi_detail_v99.blend \\
        --python build_refine_v100.py

モデルv99を開き、町と町の間の小路に路面を足して
heian_daidairi_detail_v100.blend として保存する。

内容（2026-12-08）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE4「地面の微地形と質感」に属する要素。大路は縁石
  （部品v82）・轍と水たまり（部品v83）・路肩の草
  （部品v84）・側溝と板橋（部品v85）までそろったが、
  条坊の骨格である小路（町ピッチ133m＝宅地121m＋小路
  12m、市街レイヤーの設計値）は路面がなく、町の間の
  12mの隙間が地面の色のままだった。E8・E10は未着手、
  E9は利用者の判断待ちのため対象外。北高南低の傾斜は
  全オブジェクトのZを動かす大きな変更になるため提案の
  留保どおり触れていない
- 小路の中心線は市街レイヤーの格子から決まる。南北小路は
  x=±(42+133k)（k=1〜15、ただしk=4・8・12は坊の大路
  x=±574・±1106・±1638と重なるため除く）、東西小路は
  宮の南がy=-(550・帯+18+133r)（帯0〜6、r=1〜3）、
  宮の両側がy=133r（r=1〜9）。路面は幅9m（12mの隙間の
  両側に1.5mの路肩を残す）、上面z=0.04で大路の路面
  （上面z=0.045）よりわずかに低くし、素材は大路と同じ
  既存MAT_CityRoad.002。確度D（小路の存在は条坊の骨格
  だが、幅・仕上げは模式）
- 26.6m区間ごとに照合し、大路・朱雀大路との交差部、
  ランドマーク（羅城門・東市・西市・東寺・西寺・神泉苑）
  の平面範囲、建物・塀・樹木など既存物の平面範囲に
  かかる区間には置かない。大内裏の範囲（|x|<600、
  y>-10）にも置かない
- 路面は1メッシュにまとめるため新規オブジェクトは1件
  だけ。新規コレクションCOL_77_ExteriorRefine73、
  evidence=procedural_env（部品v82の縁石と同じ扱い）。
  建物ではないため、朝庭・内裏南庭・宴の松原には
  触れない。常設の景観のため日常の画にも出る
"""

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v100.blend"


def bbox(ob):
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [v.x for v in bb]
    ys = [v.y for v in bb]
    zs = [v.z for v in bb]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


city = bpy.data.collections.get("COL_70_City")

# ランドマークの平面範囲（路面を置かない）
rects = []
for o in city.objects:
    if not o.name.startswith("LM_"):
        continue
    x0, x1, y0, y1, z0, z1 = bbox(o)
    rects.append((x0 - 2.0, x1 + 2.0, y0 - 2.0, y1 + 2.0))


def rect_hit(x0, x1, y0, y1, pool):
    for a0, a1, b0, b1 in pool:
        if x0 < a1 and x1 > a0 and y0 < b1 and y1 > b0:
            return True
    return False


# 既存物の平面範囲を格子に入れ、路面が建物・塀・樹木に
# かからないようにする。地面・道路・草・轍・水たまり・
# 縁石・側溝などの薄い物は障害物にしない（部品v85と同じ照合）
CELL = 20.0
grid = {}
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    if ob.name.startswith(("GRASS_", "RUT_", "PUDDLE_", "DITCH_")):
        continue
    x0, x1, y0, y1, z0, z1 = bbox(ob)
    if z1 < 0.35 or z0 > 1.5:
        continue
    if (x1 - x0) > 60.0 and (y1 - y0) > 60.0:
        continue
    for gx in range(int(x0 // CELL), int(x1 // CELL) + 1):
        for gy in range(int(y0 // CELL), int(y1 // CELL) + 1):
            grid.setdefault((gx, gy), []).append((x0, x1, y0, y1))


def blocked(x0, x1, y0, y1, margin=0.2):
    seen = set()
    for gx in range(int(x0 // CELL), int(x1 // CELL) + 1):
        for gy in range(int(y0 // CELL), int(y1 // CELL) + 1):
            for r in grid.get((gx, gy), ()):
                if r in seen:
                    continue
                seen.add(r)
                if (x0 - margin < r[1] and x1 + margin > r[0]
                        and y0 - margin < r[3] and y1 + margin > r[2]):
                    return True
    return False


mat_road = bpy.data.materials["MAT_CityRoad.002"]

col = bpy.data.collections.new("COL_77_ExteriorRefine73")
bpy.context.scene.collection.children.link(col)

verts, faces = [], []
counts = {"segments": 0, "skipped": 0, "length": 0.0}


def add_box(x0, x1, y0, y1, z0, z1):
    b = len(verts)
    verts.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                  (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    faces.extend([(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7),
                  (b, b + 1, b + 5, b + 4), (b + 1, b + 2, b + 6, b + 5),
                  (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)])


SEG = 26.6          # 照合の単位区間
HALF = 4.5          # 路面の半幅（幅9m）
EW_AVENUES = [-550.0 * b for b in range(1, 8)]       # 条の大路
NS_AVENUES = [s * x for s in (-1, 1)
              for x in (574.0, 1106.0, 1638.0, 2170.0)]  # 坊の大路


def road_run(horizontal, fixed, lo, hi, crossings):
    """小路1本分の路面。fixedは中心線の直交座標、lo〜hiは
    小路に沿う範囲、crossingsは交差する大路の中心座標と
    空ける半幅の組。"""
    n = int((hi - lo) // SEG)
    for i in range(n):
        a0, b0 = lo + SEG * i, lo + SEG * (i + 1)
        # 交差する大路の範囲で区間を切り取り、大路の縁まで
        # 路面を通す（区間ごと空けると手前で途切れ過ぎる）
        pieces = [(a0, b0)]
        for c, half in crossings:
            nxt = []
            for a, b in pieces:
                if b <= c - half or a >= c + half:
                    nxt.append((a, b))
                    continue
                if a < c - half:
                    nxt.append((a, c - half))
                if b > c + half:
                    nxt.append((c + half, b))
            pieces = nxt
        if not pieces:
            counts["skipped"] += 1
            continue
        for a, b in pieces:
            if b - a < 1.0:
                continue
            if horizontal:
                x0, x1, y0, y1 = a, b, fixed - HALF, fixed + HALF
            else:
                x0, x1, y0, y1 = fixed - HALF, fixed + HALF, a, b
            # 大内裏の範囲には置かない
            if x1 > -600.0 and x0 < 600.0 and y1 > -10.0:
                counts["skipped"] += 1
                continue
            if rect_hit(x0, x1, y0, y1, rects) or blocked(x0, x1, y0, y1):
                counts["skipped"] += 1
                continue
            # 交差部で南北・東西の路面が重なるため、東西小路の
            # 上面を3mm下げて面の重なり（黒い四角）を避ける
            add_box(x0, x1, y0, y1, 0.0, 0.037 if horizontal else 0.04)
            counts["segments"] += 1
            counts["length"] += b - a


# 南北小路（大路と重なるk=4・8・12を除く）
for side in (-1, 1):
    for k in range(1, 16):
        if k in (4, 8, 12):
            continue
        x = side * (42.0 + 133.0 * k)
        crossings = [(y, 17.0) for y in EW_AVENUES]
        road_run(False, x, -3844.0, 1324.0, crossings)

# 東西小路：宮の南（帯0〜6のr=1〜3）
for band in range(7):
    for r in range(1, 4):
        y = -(band * 550.0 + 18.0 + 133.0 * r)
        crossings = [(0.0, 48.0)] + [(x, 15.0) for x in NS_AVENUES]
        road_run(True, y, -2160.0, 2160.0, crossings)

# 東西小路：宮の両側（r=1〜9、大内裏の範囲はroad_runで空ける）
for r in range(1, 10):
    y = 133.0 * r
    crossings = [(0.0, 48.0)] + [(x, 15.0) for x in NS_AVENUES]
    road_run(True, y, -2160.0, 2160.0, crossings)

mesh = bpy.data.meshes.new("ROAD_SmallStreets")
mesh.from_pydata(verts, [], faces)
mesh.update()
mesh.materials.append(mat_road)
ob = bpy.data.objects.new("ROAD_SmallStreets", mesh)
ob["evidence"] = "procedural_env"
col.objects.link(ob)

print("SEGMENTS=%d SKIPPED=%d LENGTH=%.0f OBJECTS=%d"
      % (counts["segments"], counts["skipped"], counts["length"],
         len(col.objects)), flush=True)
assert len(col.objects) == 1 and counts["segments"] > 3000, \
    "small streets missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V100", flush=True)
