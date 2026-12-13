"""田畑の作物（部品v60、モデルv74）

使い方：
    blender --background heian_daidairi_detail_v73.blend \
        --python build_refine_v74.py

モデルv73を開き、市街レイヤーの畑の区画に作物を植えて
heian_daidairi_detail_v74.blend として保存する。

内容（2026-12-04）：
- 利用者の提案 docs/proposal/01_non-building-enrichment.md
  の E5「植生の作り分け」の残件。市街レイヤーの畑（337区画）
  は地面の板と6本の畝（土の帯）だけで、作物がなく平らな
  緑に見えていた。畝の上に作物の株を並べ、稲・畑作物・
  休耕の草地に作り分ける
- 畝の位置は市街生成スクリプトと同じ定義（区画中心から
  x = cx-50+20i の6本、長さ107m、上面 z=0.14）。株は
  畝の中心線に沿って4m間隔（休耕は8m間隔）に置く小さな
  箱で、区画ごとに1つのメッシュにまとめる
- 作物の種類は畑の地面の素材で決める。MAT_FieldGreen の
  区画は稲（明るい緑・高さ0.5m）、MAT_FieldGreen2 の区画
  は畑作物（黄緑・高さ0.35m）。区画名のハッシュで6区画に
  1区画を休耕とし、まばらな枯れ草の株（高さ0.22m）にする
- 農家小屋（_Farm）のある区画では小屋のまわり 18m×14m
  の範囲に株を置かず、木（_Tree）のまわり 4m 以内にも置か
  ない。農家小屋・木そのものには手を入れない
- 色・高さ・間隔は確度Dの模式値。作物は建物ではないため
  朝庭・南庭・宴の松原には触れない
- 新規分は新規コレクション COL_51_ExteriorRefine47、
  evidence=procedural_city。新規素材は作物の3色だけ
  （MAT_CropRice / MAT_CropDry / MAT_CropFallow）
"""
import bpy

SRC = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v73.blend"
DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v74.blend"

# --- collection -------------------------------------------------------
col = bpy.data.collections.get("COL_51_ExteriorRefine47")
if col is None:
    col = bpy.data.collections.new("COL_51_ExteriorRefine47")
    bpy.context.scene.collection.children.link(col)

# --- materials ---------------------------------------------------------
def crop_mat(name, rgb):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
            bsdf.inputs["Roughness"].default_value = 0.9
    return mat

MAT_RICE = crop_mat("MAT_CropRice", (0.42, 0.58, 0.22))
MAT_DRY = crop_mat("MAT_CropDry", (0.60, 0.58, 0.28))
MAT_FALLOW = crop_mat("MAT_CropFallow", (0.52, 0.52, 0.30))

# --- parameters --------------------------------------------------------
# ridge top z = 0.14 (ridge box centre 0.09, height 0.1)
RIDGE_TOP = 0.14
RIDGE_X0 = -50.0     # first ridge offset from plot centre
RIDGE_DX = 20.0      # ridge spacing
RIDGE_HALF_LEN = 52.0  # tufts run cy-52 .. cy+52 (ridge is 107 long)

# kind -> (material, tuft size, tuft height, spacing)
KINDS = {
    "rice": (MAT_RICE, 0.8, 0.50, 4.0),
    "dry": (MAT_DRY, 0.7, 0.35, 4.0),
    "fallow": (MAT_FALLOW, 0.5, 0.22, 8.0),
}

city = bpy.data.collections.get("COL_70_City")
fields = [o for o in city.objects if o.name.endswith("_Field")] if city else []
print("FIELDS=%d" % len(fields), flush=True)
if not fields:
    raise RuntimeError("no _Field objects found in COL_70_City")

def box_into(verts, faces, cx, cy, cz, sx, sy, sz):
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

n_plots = 0
n_tufts = 0
n_verts = 0
kinds_count = {"rice": 0, "dry": 0, "fallow": 0}

for field in fields:
    p = field.name[:-len("_Field")]
    cx, cy = field.location.x, field.location.y
    fid = field.get("facility_id", p)

    # kind: fallow for 1 in 6 plots (deterministic hash of the plot tag),
    # otherwise by the field ground material.
    h = sum(ord(c) for c in p)
    if h % 6 == 0:
        kind = "fallow"
    else:
        mat_name = ""
        if field.data and field.data.materials:
            m0 = field.data.materials[0]
            mat_name = m0.name if m0 else ""
        kind = "dry" if "FieldGreen2" in mat_name else "rice"
    kinds_count[kind] += 1
    mat, size, height, spacing = KINDS[kind]

    farm = bpy.data.objects.get(p + "_Farm")
    tree = bpy.data.objects.get(p + "_Tree")
    fx, fy = (farm.location.x, farm.location.y) if farm else (None, None)
    tx, ty = (tree.location.x, tree.location.y) if tree else (None, None)

    verts, faces = [], []
    for i in range(6):
        rx = cx + RIDGE_X0 + i * RIDGE_DX
        y = cy - RIDGE_HALF_LEN
        while y <= cy + RIDGE_HALF_LEN + 0.001:
            skip = False
            if fx is not None and abs(rx - fx) < 9.0 and abs(y - fy) < 7.0:
                skip = True
            if tx is not None and abs(rx - tx) < 4.0 and abs(y - ty) < 4.0:
                skip = True
            if not skip:
                box_into(verts, faces, rx, y, RIDGE_TOP + height / 2,
                         size, size, height)
                n_tufts += 1
            y += spacing

    mesh = bpy.data.meshes.new(p + "_Crop_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    ob = bpy.data.objects.new(p + "_Crop", mesh)
    ob["facility_id"] = fid
    ob["evidence"] = "procedural_city"
    col.objects.link(ob)
    n_plots += 1
    n_verts += len(verts)

print("CROPS plots=%d tufts=%d verts=%d kinds=%s"
      % (n_plots, n_tufts, n_verts, kinds_count), flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V74", flush=True)
