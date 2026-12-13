"""基壇の石積み目地のスクリプト（部品v45、モデルv59）

使い方：
    blender --background heian_daidairi_detail_v58.blend \
        --python build_refine_v59.py

モデルv58を開き、基壇の側面に石積みの目地を入れて
heian_daidairi_detail_v59.blend として保存する。

内容（2026-11-30）：
- 基壇の側面は石の素材ひとつで塗った平らな面だった。
  基壇の側面に、横の目地（高さの1/3と2/3、低い基壇は
  中央に1本）と、段ごとに互い違いにずらした縦の目地を
  濃い石色の細い帯で入れた
- 目地は基壇ごとに1つのメッシュにまとめた
- 新規素材 MAT_StoneJoint（濃い灰色）。新規分は専用
  コレクション COL_39_ExteriorRefine35、
  evidence=schematic_prop（推定分はconjectural）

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

col = bpy.data.collections.new("COL_39_ExteriorRefine35")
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

n_plat = 0
n_box = 0
total_v = 0
for o in list(bpy.data.objects):
    b = base_name(o)
    if not b.endswith("_Kidan"):
        continue
    x0, x1, y0, y1, z0, z1 = wbbox(o)
    h = z1 - z0
    if h < 0.45 or (x1 - x0) < 2.0 or (y1 - y0) < 2.0:
        continue
    if h >= 0.9:
        levels = [z0 + h / 3.0, z0 + 2.0 * h / 3.0]
        bands = [(z0, z0 + h / 3.0), (z0 + h / 3.0, z0 + 2.0 * h / 3.0),
                 (z0 + 2.0 * h / 3.0, z1)]
    else:
        levels = [z0 + h / 2.0]
        bands = [(z0, z0 + h / 2.0), (z0 + h / 2.0, z1)]
    verts = []
    faces = []
    # 横の目地（4面）
    for lv in levels:
        add_box(verts, faces, (x0 + x1) / 2, y0 - 0.005, lv,
                (x1 - x0) + 0.03, 0.04, 0.05)
        add_box(verts, faces, (x0 + x1) / 2, y1 + 0.005, lv,
                (x1 - x0) + 0.03, 0.04, 0.05)
        add_box(verts, faces, x0 - 0.005, (y0 + y1) / 2, lv,
                0.04, (y1 - y0) + 0.03, 0.05)
        add_box(verts, faces, x1 + 0.005, (y0 + y1) / 2, lv,
                0.04, (y1 - y0) + 0.03, 0.05)
        n_box += 4
    # 縦の目地（段ごとに互い違い）
    for bi, (bz0, bz1) in enumerate(bands):
        zc = (bz0 + bz1) / 2
        zh = bz1 - bz0
        for side in range(4):
            if side in (0, 1):
                length = x1 - x0
                fixed = y0 - 0.005 if side == 0 else y1 + 0.005
            else:
                length = y1 - y0
                fixed = x0 - 0.005 if side == 2 else x1 + 0.005
            n = max(1, round(length / 2.3))
            for i in range(1, n + 1):
                t = (i - 0.5 * (bi % 2)) / n
                if t <= 0.02 or t >= 0.98:
                    continue
                if side in (0, 1):
                    add_box(verts, faces, x0 + length * t, fixed, zc,
                            0.05, 0.04, zh)
                else:
                    add_box(verts, faces, fixed, y0 + length * t, zc,
                            0.04, 0.05, zh)
                n_box += 1
    if not faces:
        continue
    mesh = bpy.data.meshes.new(o.name + "_Joints_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(joint_mat)
    obj = bpy.data.objects.new(o.name + "_Joints", mesh)
    stem = b[:-len("_Kidan")]
    obj["facility_id"] = o.get("facility_id", "")
    obj["evidence"] = "conjectural" if stem.startswith("CONJ_") else "schematic_prop"
    col.objects.link(obj)
    n_plat += 1
    total_v += len(verts)
print("PLATFORMS %d BOXES %d VERTS %d" % (n_plat, n_box, total_v), flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v59.blend")
print("SAVED_V59", flush=True)
