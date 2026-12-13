"""回廊の床板のスクリプト（部品v49、モデルv63）

使い方：
    blender --background heian_daidairi_detail_v62.blend \
        --python build_refine_v63.py

モデルv62を開き、回廊に木の床板を敷いて
heian_daidairi_detail_v63.blend として保存する。

内容（2026-12-01）：
- 回廊の歩く面は石の台の上面のままだった。回廊28区間
  （朝堂院の複廊5・内裏の単廊11・豊楽院の複廊4・
  中和院と真言院の囲いの回廊8）の台の上に、木の床板を
  敷いた。板の継ぎ目を長さ方向に約0.9m間隔の細い線で
  入れた。柱の脚は床に0.06m沈む形になる
- 床は回廊ごとに1つのメッシュにまとめた
- 新規分は専用コレクション COL_43_ExteriorRefine39、
  evidence=schematic_prop

利用者の提案 docs/proposal/01_non-building-enrichment.md の
E1〜E10 には手をつけていない。
"""
import bpy
from mathutils import Vector

def base_name(o):
    n = o.name
    return n.rsplit(".", 1)[0] if "." in n and n.rsplit(".", 1)[1].isdigit() else n

def wbbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (min(p.x for p in pts), max(p.x for p in pts),
            min(p.y for p in pts), max(p.y for p in pts),
            min(p.z for p in pts), max(p.z for p in pts))

WOOD = bpy.data.materials["MAT_WoodLight"]
DARK = bpy.data.materials["MAT_WoodDark"]

col = bpy.data.collections.new("COL_43_ExteriorRefine39")
bpy.context.scene.collection.children.link(col)

def add_box(verts, faces, mats, cx, cy, cz, sx, sy, sz, mi):
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    z0, z1 = cz - sz / 2, cz + sz / 2
    base = len(verts)
    verts.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                  (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    faces.extend([(base + 0, base + 1, base + 2, base + 3),
                  (base + 4, base + 7, base + 6, base + 5),
                  (base + 0, base + 4, base + 5, base + 1),
                  (base + 1, base + 5, base + 6, base + 2),
                  (base + 2, base + 6, base + 7, base + 3),
                  (base + 3, base + 7, base + 4, base + 0)])
    mats.extend([mi] * 6)

n_sec = 0
n_seam = 0
total_v = 0
for o in list(bpy.data.objects):
    b = base_name(o)
    if not b.endswith("_Base"):
        continue
    if "KAIRO" not in b and "_K_" not in b:
        continue
    x0, x1, y0, y1, z0, z1 = wbbox(o)
    w = x1 - x0
    d = y1 - y0
    if w < 2.0 or d < 2.0 or z1 < 0.25:
        continue
    verts = []
    faces = []
    mats = []
    # 床板（台の上面に0.06の厚み）
    add_box(verts, faces, mats, (x0 + x1) / 2, (y0 + y1) / 2, z1 + 0.03,
            w - 0.24, d - 0.24, 0.06, 0)
    # 板の継ぎ目（長さ方向に約0.9m間隔）
    if w >= d:
        n = max(1, round(w / 0.9))
        for i in range(1, n):
            add_box(verts, faces, mats, x0 + w * i / n, (y0 + y1) / 2,
                    z1 + 0.062, 0.04, d - 0.24, 0.012, 1)
            n_seam += 1
    else:
        n = max(1, round(d / 0.9))
        for i in range(1, n):
            add_box(verts, faces, mats, (x0 + x1) / 2, y0 + d * i / n,
                    z1 + 0.062, w - 0.24, 0.04, 0.012, 1)
            n_seam += 1
    mesh = bpy.data.meshes.new(b + "_Floor_mesh")
    mesh.from_pydata(verts, [], faces)
    for poly, mi in zip(mesh.polygons, mats):
        poly.material_index = mi
    mesh.update()
    mesh.materials.append(WOOD)
    mesh.materials.append(DARK)
    obj = bpy.data.objects.new(b + "_Floor", mesh)
    obj["facility_id"] = o.get("facility_id", "")
    obj["evidence"] = "schematic_prop"
    col.objects.link(obj)
    n_sec += 1
    total_v += len(verts)
print("SECTIONS %d SEAMS %d VERTS %d" % (n_sec, n_seam, total_v), flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v63.blend")
print("SAVED_V63", flush=True)
