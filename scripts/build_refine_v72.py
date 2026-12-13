"""儀式の幄舎のスクリプト（部品v58、モデルv72）

使い方：
    blender --background heian_daidairi_detail_v71.blend \
        --python build_refine_v72.py

モデルv71を開き、朝庭の儀式の場に仮設の天幕（幄舎）2棟を立てて
heian_daidairi_detail_v72.blend として保存する。

内容（2026-12-04）：
- 利用者の提案 docs/proposal/01_non-building-enrichment.md
  の E7「儀式の装置」の残件。部品v57で幢と旗を作ったとき
  「幄舎はこの回では作らない（残件）」としていたもの
- 元日朝賀などの儀式のときに、朝庭の儀式の場の両脇に立て
  られた仮設の天幕を、後世の図などに基づく模式として作る。
  幢・旗の列の外側、東西に1棟ずつ（x=±48、y=512）。寸法・
  色・形は確度Cの模式値
- 幄舎1棟：6.4m四方の布の天幕。木の柱4本（高さ3.6m、石の
  台付き、先端に金の玉）に、四角錐の白い布屋根（頂点4.9m、
  朱の軒縁）と、垂れ布の幕を南・東・西の3面に掛ける。北面
  （壇側）は開けて幕を巻き上げた形にし、内側が見えるよう
  にする。内側には木の床（高さ0.18m）と朱の円座1つ、黒漆
  の小箱1つを置く
- 幄舎は仮設の天幕で建物ではないため、朝庭に建物を足す
  ことにはならない。日常の姿と儀式の姿を分けるため、部品
  v57と同じ専用コレクション COL_95_Ceremony に入れ、日常
  の画では出さない（同コレクションは hide_viewport /
  hide_render 付きで保存する）。儀式の場面では同コレク
  ションの表示を入れる
- 新規分は専用コレクション COL_95_Ceremony、
  evidence=schematic_prop。新規素材は作らず既存素材だけ
  を使う
"""
import bpy
import math
from mathutils import Vector

SRC = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v71.blend"
DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v72.blend"

col = bpy.data.collections["COL_95_Ceremony"]

# --- materials -------------------------------------------------------
def get_mat(name):
    return bpy.data.materials[name]

WOOD = get_mat("MAT_WoodDark")
STONE = get_mat("MAT_Stone")
WHITE = get_mat("MAT_WhiteWall")
VERMILION = get_mat("MAT_Vermilion")
GOLD = get_mat("MAT_Gold")
BLACK = get_mat("MAT_LacquerBlack")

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

def prism_x(name, x0, cy, cz, r, length, sides, mat, fid):
    """Cylinder along X, from x=x0 to x=x0+length, centred at (cy, cz)."""
    verts, faces = [], []
    for x in (x0, x0 + length):
        for i in range(sides):
            a = 2 * math.pi * i / sides
            verts.append((x, cy + r * math.cos(a), cz + r * math.sin(a)))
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

def strut(name, p1, p2, r, sides, mat, fid):
    """Cylinder of radius r between two points p1 and p2."""
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    length = d.length
    z = d.normalized()
    up = Vector((0, 0, 1)) if abs(z.z) < 0.9 else Vector((0, 1, 0))
    x = z.cross(up).normalized()
    y = z.cross(x).normalized()
    verts, faces = [], []
    for p in (p1, p2):
        for i in range(sides):
            a = 2 * math.pi * i / sides
            verts.append(tuple(p + r * (math.cos(a) * x + math.sin(a) * y)))
    faces.append(tuple(range(sides - 1, -1, -1)))
    faces.append(tuple(sides + i for i in range(sides)))
    for i in range(sides):
        j = (i + 1) % sides
        faces.append((i, j, sides + j, sides + i))
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return new_obj(name, mesh, mat, fid)

def pyramid_roof(name, cx, cy, half, z_eave, z_apex, mat, fid):
    """4-triangle pyramid roof, eave square (+-half) at z_eave."""
    c = [(cx - half, cy - half), (cx + half, cy - half),
         (cx + half, cy + half), (cx - half, cy + half)]
    verts = [(x, y, z_eave) for (x, y) in c] + [(cx, cy, z_apex)]
    faces = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return new_obj(name, mesh, mat, fid)

# --- akuya builder ----------------------------------------------------
def akuya(name, cx, cy, fid):
    """One ritual tent, 6.4m square, open to the north (+Y, the dais)."""
    n = 0
    half = 3.0      # corner poles at +-3.0
    over = 3.2      # roof overhang
    z_top = 3.6     # pole top / eave height
    z_apex = 4.9
    # corner poles: stone base + wood pole + gold ball finial
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = cx + sx * half, cy + sy * half
            box(name + "_Base_%+d%+d" % (sx, sy), x, y, 0.15,
                0.5, 0.5, 0.3, STONE, fid)
            n += 1
            box(name + "_Pole_%+d%+d" % (sx, sy), x, y, z_top / 2,
                0.14, 0.14, z_top, WOOD, fid)
            n += 1
            sphere(name + "_Ball_%+d%+d" % (sx, sy), x, y, z_top + 0.10,
                   0.09, GOLD, fid)
            n += 1
            # diagonal rafter from pole top to just under the apex
            # (ending at the apex itself pokes through the cloth)
            strut(name + "_Rafter_%+d%+d" % (sx, sy),
                  (x, y, z_top), (cx, cy, z_apex - 0.25), 0.06, 6,
                  WOOD, fid)
            n += 1
    # pyramid cloth roof + gold ball at the apex
    pyramid_roof(name + "_Roof", cx, cy, over, z_top, z_apex, WHITE, fid)
    n += 1
    sphere(name + "_ApexBall", cx, cy, z_apex + 0.08, 0.10, GOLD, fid)
    n += 1
    # vermilion eave trim: square frame at the eave line
    for (tx, ty, sx, sy) in ((cx, cy - over, 2 * over + 0.1, 0.12),
                             (cx, cy + over, 2 * over + 0.1, 0.12),
                             (cx - over, cy, 0.12, 2 * over + 0.1),
                             (cx + over, cy, 0.12, 2 * over + 0.1)):
        box(name + "_Eave", tx, ty, z_top - 0.05, sx, sy, 0.1,
            VERMILION, fid)
        n += 1
    # hanging curtains on south, east and west sides (north stays open)
    # south side (y = cy - half), east/west sides (x = cx +- half)
    box(name + "_Curtain_S", cx, cy - half, 2.10, 5.6, 0.04, 2.8,
        WHITE, fid)
    n += 1
    box(name + "_Band_S", cx, cy - half, 3.44, 5.64, 0.05, 0.12,
        VERMILION, fid)
    n += 1
    box(name + "_Curtain_E", cx + half, cy, 2.10, 0.04, 5.6, 2.8,
        WHITE, fid)
    n += 1
    box(name + "_Band_E", cx + half, cy, 3.44, 0.05, 5.64, 0.12,
        VERMILION, fid)
    n += 1
    box(name + "_Curtain_W", cx - half, cy, 2.10, 0.04, 5.6, 2.8,
        WHITE, fid)
    n += 1
    box(name + "_Band_W", cx - half, cy, 3.44, 0.05, 5.64, 0.12,
        VERMILION, fid)
    n += 1
    # north curtain rolled up under the eave
    prism_x(name + "_Roll_N", cx - 2.8, cy + half, 3.42, 0.12, 5.6,
            8, WHITE, fid)
    n += 1
    # interior: wooden floor, vermilion round cushion, lacquer box
    box(name + "_Floor", cx, cy, 0.09, 4.6, 4.6, 0.18, WOOD, fid)
    n += 1
    prism(name + "_Cushion", cx, cy + 0.3, 0.18, 0.55, 0.55, 0.12,
          16, VERMILION, fid)
    n += 1
    box(name + "_Box", cx + 1.3, cy - 1.0, 0.33, 0.6, 0.4, 0.3,
        BLACK, fid)
    n += 1
    return n

# --- layout ------------------------------------------------------------
ryubi = bpy.data.objects.get("CHD_Ryubidan")
FID = ryubi.get("facility_id", "") if ryubi is not None else ""

n_new = 0
# Flanking the ceremony ground, outside the four-god flags (x=+-30)
# and clear of the Chodoin halls (x about +-59).
n_new += akuya("CER_Akuya_W", -48.0, 512.0, FID)
n_new += akuya("CER_Akuya_E", 48.0, 512.0, FID)

print("AKUYA new=%d tents=2" % n_new, flush=True)

# Ceremony gear is shown only for ritual scenes, not in daily views.
col.hide_viewport = True
col.hide_render = True

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V72", flush=True)
