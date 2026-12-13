"""小物の全展開スクリプト（部品v23、モデルv37）

使い方：
    blender --background heian_daidairi_detail_v36.blend \
        --python build_refine_v37.py

モデルv36を開き、大内裏の各区画（ゾーン）に用途に合わせた
屋外の小物を展開して heian_daidairi_detail_v37.blend として
保存する。確認画像つき。

内容（2026-11-24）：
- 部品v22では井戸などを15棟の庭に置いたが、官衙群や倉庫群
  などの区画全体はまだ空っぽだった。配置データ（v3.1）の
  区画ごとに、建物と重ならず他の小物から離れた場所を自動で
  選び、用途に合う小物を置いた
- 官衙群（東南・西南・衛府群・内裏周辺官司群）：井戸と荷車
- 大蔵省倉庫群：木箱の積み重ねと米俵、荷車
- 造酒司倉庫：壺のまとまりと樽
- 左馬寮：馬槽と干し草の山、井戸
- 後宮の区画：井戸、神祇官・中務省・東雅院：荷車と井戸
- 豊楽院：壺と木箱
- すべて模式の小物で、新規分は専用コレクション
  COL_21_ExteriorRefine17、evidence=schematic_prop

利用者の提案 docs/proposal/01_non-building-enrichment.md の
E1〜E10 には手をつけていない。
"""
import bpy
import math
from mathutils import Vector

M = {k: bpy.data.materials[n] for k, n in {
    "wood": "MAT_WoodDark", "light": "MAT_WoodLight",
    "tatami": "MAT_Tatami", "lacquer": "MAT_LacquerBlack",
    "stone": "MAT_Stone", "iron": "MAT_IronDark",
}.items()}

pcol = bpy.data.collections.new("COL_21_ExteriorRefine17")
bpy.context.scene.collection.children.link(pcol)

def base_name(o):
    n = o.name
    return n.rsplit(".", 1)[0] if "." in n and n.rsplit(".", 1)[1].isdigit() else n

def wbbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

_cube = {}
def cube_mesh(mat):
    if mat.name not in _cube:
        m = bpy.data.meshes.new("Prop37Cube_" + mat.name)
        m.from_pydata(
            [(-.5, -.5, -.5), (.5, -.5, -.5), (.5, .5, -.5), (-.5, .5, -.5),
             (-.5, -.5, .5), (.5, -.5, .5), (.5, .5, .5), (-.5, .5, .5)],
            [],
            [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2),
             (2, 6, 7, 3), (3, 7, 4, 0)])
        m.update()
        m.materials.append(mat)
        _cube[mat.name] = m
    return _cube[mat.name]

_cyl = {}
def cyl_mesh(mat, axis="Z", seg=14):
    key = mat.name + axis + str(seg)
    if key not in _cyl:
        verts, faces = [], []
        for t in (-0.5, 0.5):
            for k in range(seg):
                a = 2 * math.pi * k / seg
                c, s = math.cos(a), math.sin(a)
                if axis == "Z":
                    verts.append((c, s, t))
                elif axis == "X":
                    verts.append((t, c, s))
                else:
                    verts.append((c, t, s))
        for k in range(seg):
            k2 = (k + 1) % seg
            faces.append((k, k2, seg + k2, seg + k))
        faces.append(tuple(range(seg - 1, -1, -1)))
        faces.append(tuple(range(seg, 2 * seg)))
        m = bpy.data.meshes.new("Prop37Cyl_" + key)
        m.from_pydata(verts, [], faces)
        m.update()
        m.materials.append(mat)
        _cyl[key] = m
    return _cyl[key]

def lathe_mesh(name, profile, mat, seg=14):
    verts, faces = [], []
    for (r, z) in profile:
        for k in range(seg):
            a = 2 * math.pi * k / seg
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(len(profile) - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            faces.append((i * seg + k, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + k))
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], faces)
    m.update()
    m.materials.append(mat)
    return m

JAR = lathe_mesh("Prop37JarMesh", [
    (0.001, 0.0), (0.26, 0.0), (0.38, 0.18), (0.44, 0.45),
    (0.36, 0.72), (0.20, 0.85), (0.20, 0.95), (0.27, 1.0)], M["stone"])

CUR = {"tag": "", "fid": ""}
_counter = [0]

def _mk(mesh, loc, scale):
    _counter[0] += 1
    ob = bpy.data.objects.new("PROP37_%s_%04d" % (CUR["tag"], _counter[0]), mesh)
    ob.location = loc
    ob.scale = scale
    if CUR["fid"]:
        ob["facility_id"] = CUR["fid"]
    ob["evidence"] = "schematic_prop"
    pcol.objects.link(ob)
    return ob

def box(mat, x, y, zbase, dx, dy, h):
    return _mk(cube_mesh(M[mat]), (x, y, zbase + h / 2.0), (dx, dy, h))

def cyl(mat, x, y, zc, r, h, axis="Z"):
    dims = {"Z": (r, r, h), "X": (h, r, r), "Y": (r, h, r)}[axis]
    z = zc + h / 2.0 if axis == "Z" else zc
    return _mk(cyl_mesh(M[mat], axis), (x, y, z), dims)

def jar(x, y, s=1.0):
    return _mk(JAR, (x, y, 0.0), (s, s, s))

# ---------------------------------------------------------------- 小物
def well(x, y):
    cyl("stone", x, y, 0.0, 0.78, 0.55)
    cyl("iron", x, y, 0.38, 0.62, 0.06)
    box("wood", x - 0.68, y, 0.0, 0.1, 0.1, 1.5)
    box("wood", x + 0.68, y, 0.0, 0.1, 0.1, 1.5)
    box("wood", x, y, 1.42, 1.55, 0.1, 0.09)
    box("iron", x, y, 0.62, 0.03, 0.03, 0.8)
    cyl("light", x + 0.95, y + 0.3, 0.0, 0.17, 0.26)

def cart(x, y):
    box("light", x, y, 0.72, 2.0, 1.15, 0.1)
    box("wood", x, y - 0.55, 0.82, 2.0, 0.05, 0.3)
    box("wood", x, y + 0.55, 0.82, 2.0, 0.05, 0.3)
    cyl("wood", x, y - 0.68, 0.55, 0.55, 0.09, axis="Y")
    cyl("wood", x, y + 0.68, 0.55, 0.55, 0.09, axis="Y")
    cyl("iron", x, y - 0.68, 0.55, 0.14, 0.12, axis="Y")
    cyl("iron", x, y + 0.68, 0.55, 0.14, 0.12, axis="Y")
    box("wood", x + 1.55, y - 0.35, 0.18, 1.3, 0.07, 0.07)
    box("wood", x + 1.55, y + 0.35, 0.18, 1.3, 0.07, 0.07)
    cyl("tatami", x - 0.45, y, 0.82, 0.33, 0.62)
    cyl("tatami", x + 0.45, y, 0.82, 0.33, 0.62)

def firewood(x, y):
    for row_i, cnt in enumerate((4, 3, 2)):
        for i in range(cnt):
            cyl("wood", x - 0.7 + i * 0.24 + row_i * 0.12, y,
                0.11 + row_i * 0.21, 0.105, 1.1, axis="Y")
    box("light", x, y - 0.62, 0.0, 1.3, 0.08, 0.1)
    box("light", x, y + 0.62, 0.0, 1.3, 0.08, 0.1)

def barrel(x, y):
    cyl("light", x, y, 0.0, 0.34, 0.8)
    cyl("iron", x, y, 0.15, 0.355, 0.06)
    cyl("iron", x, y, 0.59, 0.355, 0.06)

def barrels(x, y):
    for (ox, oy) in ((0, 0), (0.85, 0.2), (0.3, 0.85), (1.1, 0.9)):
        barrel(x + ox, y + oy)

def bale(x, y):
    cyl("tatami", x, y, 0.0, 0.33, 0.62)
    cyl("wood", x, y, 0.14, 0.34, 0.05)
    cyl("wood", x, y, 0.43, 0.34, 0.05)

def crate(x, y, z0=0.0):
    box("light", x, y, z0, 0.85, 0.85, 0.6)
    box("wood", x, y, z0 + 0.6, 0.9, 0.9, 0.07)

def store_cluster(x, y):
    crate(x - 0.8, y)
    crate(x - 0.8, y, 0.67)
    crate(x + 0.15, y + 0.3)
    bale(x + 1.1, y - 0.4)
    bale(x + 1.1, y + 0.45)
    bale(x + 0.35, y - 0.9)

def jar_cluster(x, y):
    jar(x - 0.8, y - 0.5, 1.05)
    jar(x + 0.15, y - 0.55, 1.05)
    jar(x + 1.05, y - 0.45, 1.05)
    jar(x - 0.35, y + 0.55, 1.05)
    jar(x + 0.6, y + 0.5, 1.05)

def trough(x, y):
    box("wood", x, y, 0.45, 2.3, 0.6, 0.12)
    box("wood", x, y - 0.27, 0.18, 2.3, 0.06, 0.3)
    box("wood", x, y + 0.27, 0.18, 2.3, 0.06, 0.3)
    box("tatami", x, y, 0.4, 2.1, 0.44, 0.06)
    for sx in (-1.0, 1.0):
        for sy in (-0.22, 0.22):
            box("wood", x + sx, y + sy, 0.0, 0.09, 0.09, 0.45)

def hay(x, y):
    cyl("tatami", x, y, 0.0, 1.15, 1.25)
    cyl("tatami", x, y, 1.25, 0.7, 0.75)
    cyl("wood", x, y, 0.55, 1.17, 0.06)

PROPS = {"well": well, "cart": cart, "firewood": firewood,
         "barrels": barrels, "store": store_cluster,
         "jars": jar_cluster, "trough": trough, "hay": hay}

# ---------------------------------------------------------------- 配置
SOLID = []
for o in bpy.data.objects:
    b = base_name(o)
    if ("_Wall" in b or "_Kidan" in b or "_Base" in b) and not b.startswith("PROP"):
        SOLID.append(wbbox(o))

def free(x, y, r=2.0):
    for (x0, x1, y0, y1, z0, z1) in SOLID:
        if x0 - r < x < x1 + r and y0 - r < y < y1 + r:
            return False
    return True

ZONES = [
    ("GOV_SE_ADMIN", 330, 120, 380, 180, ["well", "cart", "well", "cart"]),
    ("GOV_SW_POLICE", -330, 115, 380, 170, ["well", "cart", "trough", "well"]),
    ("GOV_N_OKURA", 0, 1290, 700, 140, ["store", "cart", "store"]),
    ("GOV_E_GUARD", 490, 980, 140, 300, ["well", "cart", "well"]),
    ("GOV_W_GUARD", -120, 900, 180, 300, ["well", "cart", "well"]),
    ("DAIRI_SURROUND", 280, 1030, 260, 120, ["well", "firewood", "barrels", "well"]),
    ("ZOSHUSHI", -450, 630, 110, 100, ["jars", "barrels", "jars"]),
    ("SAMARYO", -490, 500, 130, 120, ["trough", "hay", "well", "trough"]),
    ("JINGIKAN", 450, 310, 130, 200, ["cart", "well"]),
    ("CHUMUSHO", 300, 330, 160, 180, ["cart"]),
    ("DAIRI_KOKYO", 280, 845, 165, 105, ["well", "well", "well"]),
    ("TOGU_GAIN", 450, 700, 110, 140, ["cart"]),
    ("BURAKUIN_ENCLOSURE", -280, 380, 200, 360, ["jars", "store"]),
]

placed = []
first_samaryo = None
for fid, cx, cy, sx, sy, kinds in ZONES:
    CUR["tag"] = fid
    CUR["fid"] = fid
    todo = list(kinds)
    xs = []
    x = cx - sx / 2 + 16
    while x <= cx + sx / 2 - 16:
        xs.append(x)
        x += 26
    ys = []
    y = cy - sy / 2 + 16
    while y <= cy + sy / 2 - 16:
        ys.append(y)
        y += 26
    for yy in ys:
        if not todo:
            break
        for xx in xs:
            if not todo:
                break
            if not free(xx, yy):
                continue
            if any((xx - px) ** 2 + (yy - py) ** 2 < 24 ** 2 for (px, py) in placed):
                continue
            kind = todo.pop(0)
            PROPS[kind](xx, yy)
            placed.append((xx, yy))
            if fid == "SAMARYO" and first_samaryo is None:
                first_samaryo = (xx, yy)
            print("PLACED", fid, kind, int(xx), int(yy), flush=True)
    if todo:
        print("ZONE_LEFTOVER", fid, todo, flush=True)
print("PROPS37_DONE objects=%d points=%d" % (_counter[0], len(placed)), flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v37.blend")
print("SAVED_V37", flush=True)

# ---------------------------------------------------------------- 確認描画
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_denoising = False
if first_samaryo:
    wx, wy = first_samaryo
    for o in bpy.data.objects:
        dx = o.location.x - wx
        dy = o.location.y - wy
        if dx * dx + dy * dy > 90 * 90:
            o.hide_render = True
    cam_data = bpy.data.cameras.new("V37Cam")
    cam_data.clip_end = 2000
    cam = bpy.data.objects.new("V37Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = (wx + 7.5, wy - 8.5, 3.4)
    d = Vector((wx - 1, wy + 2, 0.7)) - Vector(cam.location)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = 32
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.cycles.samples = 16
    scene.render.filepath = "/home/hatch/workspace/heiankyo-blender/output/view_v37_samaryo.png"
    bpy.ops.render.render(write_still=True)
    print("SAMARYO_DONE", flush=True)
