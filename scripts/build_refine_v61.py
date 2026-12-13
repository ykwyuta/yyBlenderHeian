"""築地塀の版築の段のスクリプト（部品v47、モデルv61）

使い方：
    blender --background heian_daidairi_detail_v60.blend \
        --python build_refine_v61.py

モデルv60を開き、築地塀の両面に版築の段を入れて
heian_daidairi_detail_v61.blend として保存する。

内容（2026-11-30）：
- 外郭と官衙区画の築地塀は白い面のままだった。版築で
  積み上げた層の境目を、0.5m間隔の横の線（暖かい灰色
  の細い帯）で両面に入れた。線は壁の面から0.012だけ
  浮かせてある
- 対象は外郭の築地（WALL_Tsuiji_*_Seg、16区間・高さ
  5.0m）と推定レイヤーの官衙区画の築地（_WallN/E/W/
  S1/S2、厚さ0.7m・高さ2.4m）。門の壁や殿舎の壁は
  名前と厚さで対象外
- 新規素材 MAT_TsuijiLine（暖かい灰色）。新規分は専用
  コレクション COL_41_ExteriorRefine37、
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

mat = bpy.data.materials.get("MAT_TsuijiLine")
if mat is None:
    mat = bpy.data.materials.new("MAT_TsuijiLine")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.55, 0.52, 0.48, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.95

col = bpy.data.collections.new("COL_41_ExteriorRefine37")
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

def is_target(o):
    b = base_name(o)
    if b.endswith("_Seg") and "Tsuiji" in b:
        return "outer"
    for suf in ("_WallN", "_WallE", "_WallW", "_WallS1", "_WallS2"):
        if b.endswith(suf):
            # 市街の家屋の壁パネルも同じ形をしているため、
            # 推定レイヤーの区画壁（facility_id が CONJ_）だけを対象にする
            if not o.get("facility_id", "").startswith("CONJ_"):
                return None
            x0, x1, y0, y1, z0, z1 = wbbox(o)
            thick = min(x1 - x0, y1 - y0)
            length = max(x1 - x0, y1 - y0)
            if 0.6 <= thick <= 0.8 and 2.3 <= (z1 - z0) <= 2.5 and length >= 15:
                return "compound"
            return None
    return None

n_outer = 0
n_comp = 0
n_box = 0
total_v = 0
for o in list(bpy.data.objects):
    kind = is_target(o)
    if kind is None:
        continue
    x0, x1, y0, y1, z0, z1 = wbbox(o)
    xlong = (x1 - x0) >= (y1 - y0)
    verts = []
    faces = []
    lv = z0 + 0.5
    while lv <= z1 - 0.35:
        if xlong:
            add_box(verts, faces, (x0 + x1) / 2, y0 - 0.008, lv,
                    (x1 - x0) + 0.02, 0.04, 0.045)
            add_box(verts, faces, (x0 + x1) / 2, y1 + 0.008, lv,
                    (x1 - x0) + 0.02, 0.04, 0.045)
        else:
            add_box(verts, faces, x0 - 0.008, (y0 + y1) / 2, lv,
                    0.04, (y1 - y0) + 0.02, 0.045)
            add_box(verts, faces, x1 + 0.008, (y0 + y1) / 2, lv,
                    0.04, (y1 - y0) + 0.02, 0.045)
        n_box += 2
        lv += 0.5
    if not faces:
        continue
    mesh = bpy.data.meshes.new(o.name + "_Layers_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(o.name + "_Layers", mesh)
    obj["facility_id"] = o.get("facility_id", "")
    obj["evidence"] = "conjectural" if kind == "compound" else "schematic_prop"
    col.objects.link(obj)
    if kind == "outer":
        n_outer += 1
    else:
        n_comp += 1
    total_v += len(verts)
print("OUTER %d COMPOUND %d BOXES %d VERTS %d" % (n_outer, n_comp, n_box, total_v), flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v61.blend")
print("SAVED_V61", flush=True)
