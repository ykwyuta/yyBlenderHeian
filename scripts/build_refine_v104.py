"""小路の側溝と板橋（部品v90、モデルv104）

使い方：
    blender --background heian_daidairi_detail_v103.blend \\
        --python build_refine_v104.py

モデルv103を開き、小路の両縁に側溝と板橋を足して
heian_daidairi_detail_v104.blend として保存する。

内容（2026-12-08）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE3「河川と水路」とE4「地面の微地形と質感」にまたがる
  要素。朱雀大路とほかの大路は側溝と板橋（部品v85）まで
  入ったが、小路は路面（部品v86）・路肩の草（部品v87）・
  轍と水たまり（部品v88）・縁石（部品v89）が入っても排水
  の溝がなく、路面の水の行き先がない姿だった。E8・E10は
  未着手、E9は利用者の判断待ちのため対象外。北高南低の
  傾斜は全オブジェクトのZを動かす大きな変更になるため
  提案の留保どおり触れていない
- 小路は幅9mの路面＋両側1.5mの路肩で町の境まで6mしか
  ないため、大路の側溝（幅1.6m）より細くする。中心から
  ±5.55mに幅0.9mの水面（既存MAT_Water.002、上面
  z=0.045）を通し、下に幅1.5mの湿った土の帯（部品v85の
  MAT_DitchEarth、上面z=0.025）を敷く。縁石（中心から
  ±4.8m、幅0.6m）の外縁と土の帯の内縁が接し、路肩の草
  （中心から4.75〜5.35m）は溝の脇から出る形になる。
  確度D（小路沿いの排水溝の模式。素材・高さは大路の
  側溝にそろえた）
- 板橋は長さ2.0m・幅1.8m・上面z=0.15（MAT_WoodLight.003）
  で、町ピッチ133mごとに側溝を渡す位置に置く
- 大路・朱雀大路・小路同士の交差部、ランドマーク
  （羅城門・東市・西市・東寺・西寺・神泉苑）の平面範囲、
  建物・塀・樹木など既存物の平面範囲、大内裏の範囲
  （|x|<600、y>-10）にかかる区間には置かない
- 側溝・土の帯・板橋はそれぞれ1メッシュにまとめるため
  新規オブジェクトは3件だけ。新規コレクション
  COL_81_ExteriorRefine77、evidence=procedural_env（部品
  v85と同じ扱い）。建物ではないため、朝庭・内裏南庭・
  宴の松原には触れない。常設の景観のため日常の画にも出る
"""

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v104.blend"


def bbox(ob):
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [v.x for v in bb]
    ys = [v.y for v in bb]
    zs = [v.z for v in bb]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


city = bpy.data.collections.get("COL_70_City")

# ランドマークの平面範囲（側溝を置かない）
rects = []
for o in city.objects:
    if not o.name.startswith("LM_"):
        continue
    x0, x1, y0, y1, z0, z1 = bbox(o)
    rects.append((x0 - 2.0, x1 + 2.0, y0 - 2.0, y1 + 2.0))


def rect_hit(x0, x1, y0, y1):
    for a0, a1, b0, b1 in rects:
        if x0 < a1 and x1 > a0 and y0 < b1 and y1 > b0:
            return True
    return False


# 既存物の平面範囲を格子に入れる。地面・道路・草・轍・
# 水たまり・縁石・側溝などの薄い物は障害物にしない
# （部品v86〜v89と同じ照合）
CELL = 20.0
grid = {}
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    if ob.name.startswith(("GRASS_", "RUT_", "PUDDLE_", "DITCH_",
                           "ROAD_")):
        continue
    x0, x1, y0, y1, z0, z1 = bbox(ob)
    if z1 < 0.35 or z0 > 1.5:
        continue
    if (x1 - x0) > 60.0 and (y1 - y0) > 60.0:
        continue
    for gx in range(int(x0 // CELL), int(x1 // CELL) + 1):
        for gy in range(int(y0 // CELL), int(y1 // CELL) + 1):
            grid.setdefault((gx, gy), []).append((x0, x1, y0, y1))


def blocked(x0, x1, y0, y1, margin=0.1):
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


mat_water = bpy.data.materials["MAT_Water.002"]
mat_plank = bpy.data.materials["MAT_WoodLight.003"]
mat_earth = bpy.data.materials["MAT_DitchEarth"]

col = bpy.data.collections.new("COL_81_ExteriorRefine77")
bpy.context.scene.collection.children.link(col)

geo = {"water": ([], []), "earth": ([], []), "plank": ([], [])}
counts = {"segments": 0, "skipped": 0, "planks": 0, "length": 0.0}


def add_box(kind, x0, x1, y0, y1, z0, z1):
    verts, faces = geo[kind]
    b = len(verts)
    verts.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                  (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    faces.extend([(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7),
                  (b, b + 1, b + 5, b + 4), (b + 1, b + 2, b + 6, b + 5),
                  (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)])


SEG = 6.65          # 照合の単位区間
OFFSET = 5.55       # 小路中心から側溝中心まで
WATER_HALF = 0.45   # 水面の半幅（幅0.9m）
EARTH_HALF = 0.75   # 土の帯の半幅（幅1.5m）

EW_AVENUES = [-550.0 * b for b in range(1, 8)]
NS_AVENUES = [s * x for s in (-1, 1)
              for x in (574.0, 1106.0, 1638.0, 2170.0)]
NS_SMALL = [s * (42.0 + 133.0 * k) for s in (-1, 1)
            for k in range(1, 16) if k not in (4, 8, 12)]
EW_SMALL = ([-(band * 550.0 + 18.0 + 133.0 * r)
             for band in range(7) for r in range(1, 4)]
            + [133.0 * r for r in range(1, 10)])


def ditch_run(horizontal, fixed, lo, hi, crossings):
    """小路1辺分の側溝。fixedは側溝中心の直交座標、
    lo〜hiは小路に沿う範囲、crossingsは交差する道の
    中心座標と空ける半幅の組。"""
    n = int((hi - lo) // SEG)
    for i in range(n):
        a, b = lo + SEG * i, lo + SEG * (i + 1)
        if any(a < c + half and b > c - half
               for c, half in crossings):
            counts["skipped"] += 1
            continue
        if horizontal:
            x0, x1 = a, b
            y0, y1 = fixed - EARTH_HALF, fixed + EARTH_HALF
        else:
            x0, x1 = fixed - EARTH_HALF, fixed + EARTH_HALF
            y0, y1 = a, b
        if x1 > -600.0 and x0 < 600.0 and y1 > -10.0:
            counts["skipped"] += 1
            continue
        if rect_hit(x0, x1, y0, y1) or blocked(x0, x1, y0, y1):
            counts["skipped"] += 1
            continue
        add_box("earth", x0, x1, y0, y1, 0.0, 0.025)
        if horizontal:
            add_box("water", a, b, fixed - WATER_HALF,
                    fixed + WATER_HALF, 0.02, 0.045)
        else:
            add_box("water", fixed - WATER_HALF, fixed + WATER_HALF,
                    a, b, 0.02, 0.045)
        counts["segments"] += 1
        counts["length"] += SEG
    # 板橋：町ピッチ133mごとに側溝を渡す
    k = int((lo - 66.5) // 133.0)
    while True:
        p = 66.5 + 133.0 * k
        k += 1
        if p < lo + 8.0:
            continue
        if p > hi - 8.0:
            break
        if any(abs(p - c) < half + 4.0 for c, half in crossings):
            continue
        if horizontal:
            x0, x1, y0, y1 = p - 0.9, p + 0.9, fixed - 1.0, fixed + 1.0
        else:
            x0, x1, y0, y1 = fixed - 1.0, fixed + 1.0, p - 0.9, p + 0.9
        if x1 > -600.0 and x0 < 600.0 and y1 > -10.0:
            continue
        if rect_hit(x0, x1, y0, y1) or blocked(x0, x1, y0, y1, 0.05):
            continue
        add_box("plank", x0, x1, y0, y1, 0.03, 0.15)
        counts["planks"] += 1


for x in NS_SMALL:
    for side in (-OFFSET, OFFSET):
        ditch_run(False, x + side, -3844.0, 1324.0,
                  [(y, 17.0) for y in EW_AVENUES]
                  + [(y, 6.5) for y in EW_SMALL])
for y in EW_SMALL:
    for side in (-OFFSET, OFFSET):
        ditch_run(True, y + side, -2160.0, 2160.0,
                  [(0.0, 48.0)] + [(x, 15.0) for x in NS_AVENUES]
                  + [(x, 6.5) for x in NS_SMALL])

for kind, name, mat in (("water", "DITCH_SmallStreets", mat_water),
                        ("earth", "DITCH_SmallStreetEarth", mat_earth),
                        ("plank", "DITCH_SmallStreetPlanks", mat_plank)):
    verts, faces = geo[kind]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    ob = bpy.data.objects.new(name, mesh)
    ob["evidence"] = "procedural_env"
    col.objects.link(ob)

print("SEGMENTS=%d SKIPPED=%d PLANKS=%d LENGTH=%.0f OBJECTS=%d"
      % (counts["segments"], counts["skipped"], counts["planks"],
         counts["length"], len(col.objects)), flush=True)
assert len(col.objects) == 3 and counts["segments"] > 10000 \
    and counts["planks"] > 100, "small street ditches missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V104", flush=True)
