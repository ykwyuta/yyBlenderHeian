"""大路の側溝と板橋（部品v85、モデルv99）

使い方：
    blender --background heian_daidairi_detail_v98.blend \\
        --python build_refine_v99.py

モデルv98を開き、朱雀大路以外の大路の両縁に側溝と板橋を
足して heian_daidairi_detail_v99.blend として保存する。

内容（2026-12-07）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE3「河川と水路」とE4「地面の微地形と質感」にまたがる
  要素。朱雀大路には市街レイヤーの頃から側溝（幅1.6mの
  水面の帯）と町への出入りの板橋52枚があるが、ほかの大路
  （東西の大路7本、幅24m／南北の大路8本、幅20m）は縁石
  （部品v82）・轍と水たまり（部品v83）・路肩の草（部品v84）
  が入っても排水の溝がなく、路面の水の行き先がない姿だった。
  E8・E10は未着手、E9は利用者の判断待ちのため対象外。
  北高南低の傾斜は全オブジェクトのZを動かす大きな変更に
  なるため提案の留保どおり触れていない
- 側溝は朱雀大路と同じ幅1.6mの水面（既存MAT_Water.002、
  上面z=0.045）を、縁石と路肩の草の外側、路面の縁から
  中心まで3.0mの位置に通す。下に幅2.6mの湿った土の帯
  （新規MAT_DitchEarth、上面z=0.025）を敷き、水面の両側に
  土の縁が見える形にする。確度D（大路沿いの排水溝の模式。
  位置・幅は朱雀大路の既存側溝にそろえた）
- 板橋は朱雀大路の板（長さ3.4m・幅2.2m・上面z=0.15、
  MAT_WoodLight.003）と同じ寸法で、町ピッチ133mごとに
  側溝を渡す位置に置く
- 大路同士の交差部（朱雀大路との交差を含む）とランドマーク
  （羅城門・東市・西市・東寺・西寺・神泉苑）の平面範囲、
  建物・塀・樹木など既存物の平面範囲にかかる区間には
  置かない。南北の大路のうち大内裏の南端に接する2本
  （x=±574）はy>-60の区間にも置かない（部品v82〜v84と同じ）
- 側溝・土の帯・板橋はそれぞれ1メッシュにまとめるため
  新規オブジェクトは3件だけ。新規コレクション
  COL_76_ExteriorRefine72、evidence=procedural_env（E3の
  御溝水と同じ扱い）。建物ではないため、朝庭・内裏南庭・
  宴の松原には触れない。常設の景観のため日常の画にも出る
"""

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v99.blend"


def bbox(ob):
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [v.x for v in bb]
    ys = [v.y for v in bb]
    zs = [v.z for v in bb]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


city = bpy.data.collections.get("COL_70_City")
ew = sorted([o for o in city.objects
             if o.name.startswith("CITY_AveEW") and "Tree" not in o.name],
            key=lambda o: o.location.y)
ns = sorted([o for o in city.objects
             if o.name.startswith("CITY_AveNS") and "Tree" not in o.name],
            key=lambda o: o.location.x)
print("EW=%d NS=%d" % (len(ew), len(ns)), flush=True)
assert len(ew) == 7 and len(ns) == 8, "avenues missing"

# ランドマークの平面範囲（側溝を置かない）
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


# 既存物の平面範囲を格子に入れ、側溝が建物・塀・樹木に
# かからないようにする。地面・道路・草・轍・水たまり・縁石
# などの薄い物は障害物にしない（部品v84と同じ照合）
CELL = 20.0
grid = {}
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    if ob.name.startswith(("GRASS_", "RUT_", "PUDDLE_")):
        continue
    x0, x1, y0, y1, z0, z1 = bbox(ob)
    if z1 < 0.35 or z0 > 1.5:
        continue
    if (x1 - x0) > 60.0 and (y1 - y0) > 60.0:
        continue
    for gx in range(int(x0 // CELL), int(x1 // CELL) + 1):
        for gy in range(int(y0 // CELL), int(y1 // CELL) + 1):
            grid.setdefault((gx, gy), []).append((x0, x1, y0, y1))


def blocked(x0, x1, y0, y1, margin=0.3):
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
mat_earth = bpy.data.materials.new("MAT_DitchEarth")
mat_earth.use_nodes = True
bsdf = mat_earth.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.16, 0.12, 0.08, 1.0)
bsdf.inputs["Roughness"].default_value = 1.0

col = bpy.data.collections.new("COL_76_ExteriorRefine72")
bpy.context.scene.collection.children.link(col)

# 3種のジオメトリをそれぞれ1メッシュにためる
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


SEG = 13.3          # 照合の単位区間
DITCH_OFF = 3.0     # 路面の縁から側溝中心まで
WATER_HALF = 0.8    # 水面の半幅（朱雀大路の側溝と同じ幅1.6m）
EARTH_HALF = 1.3    # 土の帯の半幅


def ditch_run(horizontal, fixed, lo, hi, crossings):
    """大路1辺分の側溝。fixedは側溝中心の直交座標、
    lo〜hiは大路に沿う範囲、crossingsは交差する大路の
    中心座標と空ける半幅の組。板橋の候補位置を返す。"""
    planks = []
    n = int((hi - lo) // SEG)
    for i in range(n):
        a, b = lo + SEG * i, lo + SEG * (i + 1)
        mid = (a + b) / 2.0
        if any(abs(mid - c) < half for c, half in crossings):
            counts["skipped"] += 1
            continue
        if horizontal:
            x0, x1 = a, b
            y0, y1 = fixed - EARTH_HALF, fixed + EARTH_HALF
        else:
            x0, x1 = fixed - EARTH_HALF, fixed + EARTH_HALF
            y0, y1 = a, b
        if rect_hit(x0, x1, y0, y1, rects) or blocked(x0, x1, y0, y1):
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
    # 板橋：町ピッチ133mごと、区間の境目付近に置く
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
            x0, x1, y0, y1 = p - 1.1, p + 1.1, fixed - 1.7, fixed + 1.7
        else:
            x0, x1, y0, y1 = fixed - 1.7, fixed + 1.7, p - 1.1, p + 1.1
        if rect_hit(x0, x1, y0, y1, rects) or blocked(x0, x1, y0, y1, 0.1):
            continue
        add_box("plank", x0, x1, y0, y1, 0.03, 0.15)
        counts["planks"] += 1
        planks.append(p)
    return planks


# 東西の大路（幅24m、側溝中心は中心から±15.0m）
for ave in ew:
    cy = ave.location.y
    x_lo = ave.location.x - ave.dimensions.x / 2.0 + 6.0
    x_hi = ave.location.x + ave.dimensions.x / 2.0 - 6.0
    crossings = [(0.0, 52.0)] + [(a.location.x, 15.5) for a in ns]
    for side in (-1.0, 1.0):
        ditch_run(True, cy + side * (12.0 + DITCH_OFF), x_lo, x_hi,
                  crossings)

# 南北の大路（幅20m、側溝中心は中心から±13.0m）
for ave in ns:
    cx = ave.location.x
    y_lo = ave.location.y - ave.dimensions.y / 2.0 + 6.0
    y_hi = ave.location.y + ave.dimensions.y / 2.0 - 6.0
    if abs(cx) < 600.0:
        y_hi = min(y_hi, -60.0)  # 大内裏の南端の手前で止める
    crossings = [(a.location.y, 18.0) for a in ew]
    for side in (-1.0, 1.0):
        ditch_run(False, cx + side * (10.0 + DITCH_OFF), y_lo, y_hi,
                  crossings)

for kind, name, mat in (("water", "DITCH_Avenues", mat_water),
                        ("earth", "DITCH_AvenueEarth", mat_earth),
                        ("plank", "DITCH_AvenuePlanks", mat_plank)):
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
assert len(col.objects) == 3 and counts["segments"] > 3000 \
    and counts["planks"] > 100, "avenue ditches missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V99", flush=True)
