"""犬走りの石畳目地のスクリプト（部品v48、モデルv62）

使い方：
    blender --background heian_daidairi_detail_v61.blend \
        --python build_refine_v62.py

モデルv61を開き、建物まわりの犬走りに石畳の目地を入れて
heian_daidairi_detail_v62.blend として保存する。

内容（2026-12-01）：
- 犬走り（部品v24で敷いた石敷き）は平らな石の面だった。
  犬走り89件の上面に、約1.35m間隔の格子状の目地を
  濃い石色の細い帯で入れた。基壇の目地（部品v45）と
  同じ素材で、建物の足元の石の表情をそろえた
- 目地は犬走りごとに1つのメッシュにまとめた
- 新規分は専用コレクション COL_42_ExteriorRefine38、
  evidence は犬走り本体の属性を引き継ぐ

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

joint_mat = bpy.data.materials.get("MAT_StoneJoint")
if joint_mat is None:
    joint_mat = bpy.data.materials.new("MAT_StoneJoint")
    joint_mat.use_nodes = True
    bsdf = joint_mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.16, 0.16, 0.17, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.95

col = bpy.data.collections.new("COL_42_ExteriorRefine38")
bpy.context.scene.collection.children.link(col)

def add_box(verts, faces, cx, cy, cz, sx, sy, sz):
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

n_apron = 0
n_line = 0
total_v = 0
for o in list(bpy.data.objects):
    b = base_name(o)
    if not b.startswith("APRON_"):
        continue
    x0, x1, y0, y1, z0, z1 = wbbox(o)
    w = x1 - x0
    d = y1 - y0
    if w < 2.5 or d < 2.5:
        continue
    verts = []
    faces = []
    zc = z1 + 0.002
    nx = max(1, round(w / 1.35))
    for i in range(1, nx):
        add_box(verts, faces, x0 + w * i / nx, (y0 + y1) / 2, zc,
                0.045, d, 0.018)
        n_line += 1
    ny = max(1, round(d / 1.35))
    for i in range(1, ny):
        add_box(verts, faces, (x0 + x1) / 2, y0 + d * i / ny, zc,
                w, 0.045, 0.018)
        n_line += 1
    if not faces:
        continue
    mesh = bpy.data.meshes.new(b + "_Joints_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(joint_mat)
    obj = bpy.data.objects.new(b + "_Joints", mesh)
    obj["facility_id"] = o.get("facility_id", "")
    obj["evidence"] = o.get("evidence", "schematic_prop")
    col.objects.link(obj)
    n_apron += 1
    total_v += len(verts)
print("APRONS %d LINES %d VERTS %d" % (n_apron, n_line, total_v), flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v62.blend")
print("SAVED_V62", flush=True)
