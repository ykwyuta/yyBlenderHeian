"""儀式の装置のスクリプト（部品v57、モデルv71）

使い方：
    blender --background heian_daidairi_detail_v70.blend \
        --python build_refine_v71.py

モデルv70を開き、龍尾壇の前に儀式の幢と旗の列を立てて
heian_daidairi_detail_v71.blend として保存する。

内容（2026-12-04）：
- 利用者の提案 docs/proposal/01_non-building-enrichment.md
  の E7「儀式の装置」。元日朝賀などの儀式のときに龍尾壇
  の前に立てられた幢と旗を、後世の調度図などに基づく模式
  として作る。寸法・色・配列は確度Cの模式値
- 龍尾壇の南、朝庭の上に2列を置く。壇に近い列（y=521）
  は幢6本：中央の左右に日像幢・月像幢、その外側に宝幢
  4本。南の列は四神旗4本：東に青龍旗、南に朱雀旗、西に
  白虎旗、北に玄武旗を、儀式の場の四隅に置く
- 幢は木の竿（高さ約7.2m）に金の宝珠形の先端と横木、白い
  垂れ布（上下に朱の帯）。日像幢は垂れ布の中央に朱の円、
  月像幢は金の円を付ける。旗は竿（約6.2m）に横木と四神の
  色の布（青龍＝青、朱雀＝朱、白虎＝白、玄武＝黒）。竿の
  足元には石の台を置く
- 幢と旗は仮設の儀式の装置で建物ではないため、朝庭に建物
  を足すことにはならない。日常の姿と儀式の姿を分けるため
  専用コレクション COL_95_Ceremony に分け、日常の画では
  出さないよう hide_viewport / hide_render を付けた状態で
  保存する。儀式の場面では同コレクションの表示を入れる
- 新規分は専用コレクション COL_95_Ceremony、
  evidence=schematic_prop。青の布だけ新規素材
  MAT_BannerBlue を作り、他は既存素材を使う
- 幄舎（仮設の天幕）はこの回では作らない（残件）
"""
import bpy
import math
from mathutils import Vector

SRC = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v70.blend"
DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v71.blend"

col = bpy.data.collections.new("COL_95_Ceremony")
bpy.context.scene.collection.children.link(col)

# --- materials -------------------------------------------------------
def get_mat(name):
    return bpy.data.materials[name]

WOOD = get_mat("MAT_WoodDark")
STONE = get_mat("MAT_Stone")
WHITE = get_mat("MAT_WhiteWall")
VERMILION = get_mat("MAT_Vermilion")
GOLD = get_mat("MAT_Gold")
BLACK = get_mat("MAT_LacquerBlack")

BLUE = bpy.data.materials.new("MAT_BannerBlue")
BLUE.use_nodes = True
bsdf = next(n for n in BLUE.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
bsdf.inputs["Base Color"].default_value = (0.08, 0.16, 0.42, 1.0)
bsdf.inputs["Roughness"].default_value = 0.85

# --- mesh helpers (from_pydata only; no bpy.ops) ---------------------
def new_obj(name, mesh, mat, fid):
    mesh.materials.append(mat)
    o = bpy.data.objects.new(name, mesh)
    o["facility_id"] = fid
    o["evidence"] = "schematic_prop"
    col.objects.link(o)
    return o

def box(name, cx, cy, cz, sx, sy, sz, mat, fid):
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    z0, z1 = cz - sz / 2, cz + sz / 2
    verts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
             (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return new_obj(name, mesh, mat, fid)

def prism(name, cx, cy, z0, r0, r1, h, sides, mat, fid):
    """Vertical cylinder/cone with `sides` faces, from z=z0 to z=z0+h."""
    verts, faces = [], []
    for (r, z) in ((r0, z0), (r1, z0 + h)):
        for i in range(sides):
            a = 2 * math.pi * i / sides
            verts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    faces.append(tuple(range(sides - 1, -1, -1)))
    faces.append(tuple(sides + i for i in range(sides)))
    for i in range(sides):
        j = (i + 1) % sides
        faces.append((i, j, sides + j, sides + i))
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return new_obj(name, mesh, mat, fid)

def prism_y(name, cx, y0, cz, r, h, sides, mat, fid):
    """Cylinder along Y, from y=y0 to y=y0+h, centred at (cx, cz)."""
    verts, faces = [], []
    for y in (y0, y0 + h):
        for i in range(sides):
            a = 2 * math.pi * i / sides
            verts.append((cx + r * math.cos(a), y, cz + r * math.sin(a)))
    faces.append(tuple(range(sides - 1, -1, -1)))
    faces.append(tuple(sides + i for i in range(sides)))
    for i in range(sides):
        j = (i + 1) % sides
        faces.append((i, j, sides + j, sides + i))
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return new_obj(name, mesh, mat, fid)

def sphere(name, cx, cy, cz, r, mat, fid, seg=10, rings=6):
    verts, faces = [], []
    for ri in range(rings + 1):
        phi = math.pi * ri / rings
        for si in range(seg):
            th = 2 * math.pi * si / seg
            verts.append((cx + r * math.sin(phi) * math.cos(th),
                          cy + r * math.sin(phi) * math.sin(th),
                          cz + r * math.cos(phi)))
    for ri in range(rings):
        for si in range(seg):
            a = ri * seg + si
            b = ri * seg + (si + 1) % seg
            c = (ri + 1) * seg + (si + 1) % seg
            d = (ri + 1) * seg + si
            faces.append((a, b, c, d))
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return new_obj(name, mesh, mat, fid)

# --- pole builders ----------------------------------------------------
def finial(name, x, y, z_top, fid):
    """Gold jewel-shaped finial: collar + ball + spike."""
    prism(name + "_Collar", x, y, z_top, 0.05, 0.05, 0.18, 8, GOLD, fid)
    sphere(name + "_Ball", x, y, z_top + 0.30, 0.13, GOLD, fid)
    prism(name + "_Spike", x, y, z_top + 0.38, 0.09, 0.0, 0.32, 8, GOLD, fid)
    return 3

def pole(name, x, y, height, fid):
    """Stone base + wooden pole + finial. Returns part count."""
    n = 0
    box(name + "_Base", x, y, 0.30, 0.62, 0.62, 0.60, STONE, fid)
    n += 1
    prism(name + "_Pole", x, y, 0.60, 0.09, 0.07, height - 0.60, 8, WOOD, fid)
    n += 1
    n += finial(name + "_Finial", x, y, height, fid)
    return n

def banner_pole(name, x, y, disc_mat, fid):
    """幢: pole 7.2m + crossbar + hanging white cloth with bands (+ disc)."""
    n = pole(name, x, y, 7.2, fid)
    box(name + "_Bar", x, y, 7.05, 1.30, 0.08, 0.08, WOOD, fid)
    n += 1
    box(name + "_Cloth", x, y, 5.65, 0.95, 0.04, 2.80, WHITE, fid)
    n += 1
    box(name + "_BandTop", x, y, 6.99, 0.99, 0.05, 0.12, VERMILION, fid)
    box(name + "_BandBottom", x, y, 4.31, 0.99, 0.05, 0.12, VERMILION, fid)
    n += 2
    if disc_mat is not None:
        prism_y(name + "_Disc", x, y - 0.03, 5.65, 0.32, 0.06, 16,
                disc_mat, fid)
        n += 1
    return n

def flag_pole(name, x, y, cloth_mat, fid):
    """旗: pole 6.2m + crossbar + coloured panel with gold top band."""
    n = pole(name, x, y, 6.2, fid)
    box(name + "_Bar", x, y, 6.05, 2.00, 0.08, 0.08, WOOD, fid)
    n += 1
    box(name + "_Cloth", x, y, 5.45, 1.70, 0.04, 1.20, cloth_mat, fid)
    n += 1
    box(name + "_BandTop", x, y, 6.00, 1.74, 0.05, 0.08, GOLD, fid)
    n += 1
    return n

# --- layout ------------------------------------------------------------
# facility_id follows the Ryubidan object it stands before.
ryubi = bpy.data.objects.get("CHD_Ryubidan")
FID = ryubi.get("facility_id", "") if ryubi is not None else ""

n_new = 0
# Row A: banners, y=521, south of the Ryubidan steps (steps end y=527.7)
row_a = [
    ("CER_Banner_Hodo_W2", -17.5, None),
    ("CER_Banner_Hodo_W1", -10.5, None),
    ("CER_Banner_Sun", -3.5, VERMILION),
    ("CER_Banner_Moon", 3.5, GOLD),
    ("CER_Banner_Hodo_E1", 10.5, None),
    ("CER_Banner_Hodo_E2", 17.5, None),
]
for name, x, disc in row_a:
    n_new += banner_pole(name, x, 521.0, disc, FID)

# Row B: four-god flags at the corners of the ritual ground
row_b = [
    ("CER_Flag_Genbu", -30.0, 524.0, BLACK),      # 玄武・北
    ("CER_Flag_Seiryu", 30.0, 524.0, BLUE),       # 青龍・東
    ("CER_Flag_Byakko", -30.0, 500.0, WHITE),     # 白虎・西
    ("CER_Flag_Suzaku", 30.0, 500.0, VERMILION),  # 朱雀・南
]
for name, x, y, mat in row_b:
    n_new += flag_pole(name, x, y, mat, FID)

print("CEREMONY new=%d poles=%d" % (n_new, len(row_a) + len(row_b)), flush=True)

# Ceremony gear is shown only for ritual scenes, not in daily views.
col.hide_viewport = True
col.hide_render = True

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V71", flush=True)
