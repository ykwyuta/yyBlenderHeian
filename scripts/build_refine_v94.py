"""植生の作り分け：築地塀の足元の草むら（部品v80、モデルv94）

使い方：
    blender --background heian_daidairi_detail_v93.blend \\
        --python build_refine_v94.py

モデルv93を開き、築地塀の足元に草むらを足して
heian_daidairi_detail_v94.blend として保存する。

内容（2026-12-07）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E5「植生の作り分け」の残件「下草・路傍：空地・塀の
  足元・河原に草むら」。路傍は部品v65、河原は部品v79で
  実施済みだが、塀の足元は汚れ帯（部品v77）だけで
  草がなかった。E8・E10は未着手、E9は利用者の判断待ち
  のため対象外
- 対象は版築の層線を持つ築地塀66区画すべて（外郭16・
  推定の官衙区画50、部品v77と同じ対象）。塀の両側の
  足元（壁面から約0.55〜0.95m）に、14枚の葉の束
  （高さ0.5〜0.85m）の草むらを約3.5m間隔・採用率0.85で
  置く（乱数種818、確度D）。区画の端2m（門の近く）と、
  建物・門・樹木など既存物の平面範囲にかかる位置には
  置かない
- 初版は葉10枚・高さ0.35〜0.65m・約5m間隔で、塀の
  長さに対して小さく疎らで画に出なかったため、葉を
  増やして株を大きくし密度も上げて作り直した
  （初版のv94ファイルは削除済み）
- 素材は新規 MAT_TsuijiGrass（緑）と MAT_TsuijiGrassDry
  （枯れ色）の2色を株ごとに割り当てる
- 草むらは外郭分と推定分で1メッシュずつにまとめるため
  新規オブジェクトは2件だけ。新規コレクション
  COL_71_ExteriorRefine67。evidence は外郭分
  procedural_veg、推定分 conjectural（推定レイヤーと
  混ざらないよう分ける）。建物ではないため、朝庭・
  内裏南庭・宴の松原には触れない。常設の景観のため
  日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v94.blend"

random.seed(818)


def grass_material(name, color):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = 1.0
    return mat


def bbox(ob):
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [v.x for v in bb]
    ys = [v.y for v in bb]
    zs = [v.z for v in bb]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


layers = [o for o in bpy.data.objects if o.type == 'MESH'
          and any(m and m.name == "MAT_TsuijiLine" for m in o.data.materials)]
assert len(layers) == 66, "tsuiji walls: %d" % len(layers)
walls = [bpy.data.objects[lay.name[:-len("_Layers")]] for lay in layers]
wall_names = {w.name for w in walls}

# 既存物の平面範囲を格子に入れ、草が建物・門・樹木に
# かからないようにする。地面・道路・塀自体・汚れ帯・
# 既存の草は障害物にしない
CELL = 20.0
grid = {}
for ob in bpy.data.objects:
    if ob.type != 'MESH' or ob.name in wall_names:
        continue
    if ob.name.endswith(("_Layers", "_SplashHi", "_SplashLo")):
        continue
    if ob.name.startswith("GRASS_"):
        continue
    x0, x1, y0, y1, z0, z1 = bbox(ob)
    if z1 < 0.35 or z0 > 1.5:
        continue
    if (x1 - x0) > 60.0 and (y1 - y0) > 60.0:
        continue
    for gx in range(int(x0 // CELL), int(x1 // CELL) + 1):
        for gy in range(int(y0 // CELL), int(y1 // CELL) + 1):
            grid.setdefault((gx, gy), []).append((x0, x1, y0, y1))


def blocked(x, y, margin=0.45):
    for x0, x1, y0, y1 in grid.get((int(x // CELL), int(y // CELL)), ()):
        if x0 - margin < x < x1 + margin and y0 - margin < y < y1 + margin:
            return True
    return False


mat_green = grass_material("MAT_TsuijiGrass", (0.18, 0.32, 0.10))
mat_dry = grass_material("MAT_TsuijiGrassDry", (0.45, 0.37, 0.18))

col = bpy.data.collections.new("COL_71_ExteriorRefine67")
bpy.context.scene.collection.children.link(col)

groups = {"Outer": ([], [], [], 0), "Conj": ([], [], [], 0)}
skipped = 0
for wall in walls:
    x0, x1, y0, y1, z0, z1 = bbox(wall)
    key = "Conj" if wall.get("evidence") == "conjectural" else "Outer"
    verts, faces, mat_idx, tufts = groups[key]
    if (x1 - x0) >= (y1 - y0):  # 東西に長い塀
        along = [(x, (y0 + y1) / 2.0, 0.0, (y1 - y0) / 2.0)
                 for x in [x0 + 2.0 + 3.5 * i
                           for i in range(int((x1 - x0 - 4.0) // 3.5) + 1)]]
    else:  # 南北に長い塀
        along = [((x0 + x1) / 2.0, y, (x1 - x0) / 2.0, 0.0)
                 for y in [y0 + 2.0 + 3.5 * i
                           for i in range(int((y1 - y0 - 4.0) // 3.5) + 1)]]
    for cx, cy, hx, hy in along:
        for side in (-1.0, 1.0):
            if random.random() > 0.85:
                continue
            off = random.uniform(0.55, 0.95)
            jitter = random.uniform(-1.6, 1.6)
            if hx:
                x, y = cx + side * (hx + off), cy + jitter
            else:
                x, y = cx + jitter, cy + side * (hy + off)
            if blocked(x, y):
                skipped += 1
                continue
            dry = 1 if random.random() < 0.28 else 0
            for i in range(14):
                a = random.uniform(0.0, 2.0 * math.pi)
                ca, sa = math.cos(a), math.sin(a)
                ta, tb = -sa, ca
                r0 = random.uniform(0.0, 0.55)
                bx, by = x + r0 * ca, y + r0 * sa
                h = random.uniform(0.5, 0.85)
                lean = random.uniform(0.15, 0.32) * h
                w_bot, w_top = 0.055, 0.010
                base = len(verts)
                verts.append((bx - w_bot * ta, by - w_bot * tb, 0.01))
                verts.append((bx + w_bot * ta, by + w_bot * tb, 0.01))
                verts.append((bx + lean * ca + w_top * ta,
                              by + lean * sa + w_top * tb, 0.01 + h))
                verts.append((bx + lean * ca - w_top * ta,
                              by + lean * sa - w_top * tb, 0.01 + h))
                faces.append((base, base + 1, base + 2))
                faces.append((base, base + 2, base + 3))
                mat_idx.extend((dry, dry))
            tufts += 1
    groups[key] = (verts, faces, mat_idx, tufts)

total = 0
for key, evidence in (("Outer", "procedural_veg"),
                      ("Conj", "conjectural")):
    verts, faces, mat_idx, tufts = groups[key]
    mesh = bpy.data.meshes.new("TsuijiGrass" + key)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat_green)
    mesh.materials.append(mat_dry)
    for poly, mi in zip(mesh.polygons, mat_idx):
        poly.material_index = mi
    ob = bpy.data.objects.new("GRASS_Tsuiji" + key, mesh)
    ob["evidence"] = evidence
    col.objects.link(ob)
    total += tufts
    print("WALLGRASS_%s tufts=%d verts=%d" % (key, tufts, len(verts)),
          flush=True)

print("TUFTS=%d SKIPPED=%d OBJECTS=%d" % (total, skipped, len(col.objects)),
      flush=True)
assert len(col.objects) == 2 and total > 1500, "wall grass missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V94", flush=True)
