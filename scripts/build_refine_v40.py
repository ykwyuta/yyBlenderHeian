"""付属棟の小物の作り込みスクリプト（部品v26、モデルv40）

使い方：
    blender --background heian_daidairi_detail_v39.blend \
        --python build_refine_v40.py

モデルv39を開き、部品v25で床だけ入れた官衙の区画の付属棟
123棟（_B の建物群）に、区画の用途に応じた模式の小物を
置いて heian_daidairi_detail_v40.blend として保存する。
確認画像つき。

内容（2026-11-24）：
- 利用者の指摘「小物の作り込みがなく、ただの箱なのでよく
  分からない」を受けた方向の続き。部品v21（v35）で主殿級の
  44棟に小物を入れたが、付属棟は床だけだったため、同じ部品
  で用途別の小物を入れた
- 大蔵省倉庫群：米俵の列と木箱の積み重ね
- 造酒司倉庫：酒壺の列と樽
- 左馬寮：馬槽と干し草の山
- 中務省・衛府群・中務省系の庁舎・東雅院・内裏周辺官司群：
  文机の列（紙と硯つき）と屏風と棚
- 神祇官：机の列と北端の供物の卓と壺
- 主水司：壺の列と水桶のまとまりと作業台
- 宮内省（推定）：調理の台と壺と木箱と棚
- 小さい棟は小物の数を減らし、壁を突き抜けないよう配置を
  調整した。すべて COL_90_Interior、evidence=
  schematic_interior（推定レイヤーの棟は conjectural）

利用者の提案 docs/proposal/01_non-building-enrichment.md の
E1〜E10 には手をつけていない。
"""
import bpy
import math
from mathutils import Vector

M = {k: bpy.data.materials[n] for k, n in {
    "vermilion": "MAT_Vermilion", "white": "MAT_WhiteWall",
    "wood": "MAT_WoodDark", "light": "MAT_WoodLight",
    "tatami": "MAT_Tatami", "curtain": "MAT_Curtain",
    "lacquer": "MAT_LacquerBlack", "paper": "MAT_PaperPanel",
    "gold": "MAT_Gold", "stone": "MAT_Stone", "iron": "MAT_IronDark",
}.items()}

icol = bpy.data.collections.get("COL_90_Interior")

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
        m = bpy.data.meshes.new("PropCube40_" + mat.name)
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
def cyl_mesh(mat, seg=14):
    key = mat.name + str(seg)
    if key not in _cyl:
        verts, faces = [], []
        for zz in (-0.5, 0.5):
            for k in range(seg):
                a = 2 * math.pi * k / seg
                verts.append((math.cos(a), math.sin(a), zz))
        for k in range(seg):
            k2 = (k + 1) % seg
            faces.append((k, k2, seg + k2, seg + k))
        faces.append(tuple(range(seg - 1, -1, -1)))
        faces.append(tuple(range(seg, 2 * seg)))
        m = bpy.data.meshes.new("PropCyl40_" + key)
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
    nr = len(profile)
    for i in range(nr - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            faces.append((i * seg + k, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + k))
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], faces)
    m.update()
    m.materials.append(mat)
    return m

JAR = lathe_mesh("PropJarMesh40", [
    (0.001, 0.0), (0.26, 0.0), (0.38, 0.18), (0.44, 0.45),
    (0.36, 0.72), (0.20, 0.85), (0.20, 0.95), (0.27, 1.0)], M["stone"])

CUR = {}
_counter = [0]

def _mk(mesh, loc, scale):
    _counter[0] += 1
    ob = bpy.data.objects.new("PROP40_%s_%04d" % (CUR["tag"], _counter[0]), mesh)
    ob.location = loc
    ob.scale = scale
    ob["facility_id"] = CUR["fid"]
    ob["evidence"] = CUR["ev"]
    icol.objects.link(ob)
    return ob

def place(du, dv, h, mat, u, v, z0=0.0, swap=False):
    if CUR["lx"]:
        loc = (CUR["cx"] + u, CUR["cy"] + v, CUR["fz"] + z0 + h / 2.0)
        dims = (dv, du, h) if swap else (du, dv, h)
    else:
        loc = (CUR["cx"] + v, CUR["cy"] + u, CUR["fz"] + z0 + h / 2.0)
        dims = (du, dv, h) if swap else (dv, du, h)
    return _mk(cube_mesh(M[mat]), loc, dims)

def cyl(r, h, mat, u, v, z0=0.0, seg=14):
    if CUR["lx"]:
        loc = (CUR["cx"] + u, CUR["cy"] + v, CUR["fz"] + z0 + h / 2.0)
    else:
        loc = (CUR["cx"] + v, CUR["cy"] + u, CUR["fz"] + z0 + h / 2.0)
    return _mk(cyl_mesh(M[mat], seg), loc, (r, r, h))

def lathe(mesh, s, u, v, z0=0.0):
    if CUR["lx"]:
        loc = (CUR["cx"] + u, CUR["cy"] + v, CUR["fz"] + z0)
    else:
        loc = (CUR["cx"] + v, CUR["cy"] + u, CUR["fz"] + z0)
    return _mk(mesh, loc, (s, s, s))

# ---------------------------------------------------------------- 小物
def desk(u, v):
    place(1.3, 0.65, 0.05, "lacquer", u, v, 0.31)
    place(0.08, 0.6, 0.31, "lacquer", u - 0.55, v)
    place(0.08, 0.6, 0.31, "lacquer", u + 0.55, v)
    place(0.55, 0.38, 0.025, "paper", u - 0.2, v, 0.335)
    place(0.16, 0.11, 0.03, "stone", u + 0.35, v + 0.1, 0.335)

def screen(u, v):
    for i, s in enumerate((-0.74, 0.74)):
        place(1.44, 0.04, 1.45, "paper", u + s, v + (0.16 if i == 0 else -0.16), 0.0)
        place(1.44, 0.07, 0.07, "wood", u + s, v + (0.16 if i == 0 else -0.16), 1.45)

def jar(u, v, s=1.0):
    lathe(JAR, s, u, v)

def barrel(u, v):
    cyl(0.34, 0.8, "light", u, v)
    cyl(0.355, 0.06, "iron", u, v, 0.15)
    cyl(0.355, 0.06, "iron", u, v, 0.59)

def bale(u, v):
    cyl(0.33, 0.62, "tatami", u, v)
    cyl(0.34, 0.05, "wood", u, v, 0.14)
    cyl(0.34, 0.05, "wood", u, v, 0.43)

def crate(u, v, z0=0.0):
    place(0.85, 0.85, 0.6, "light", u, v, z0)
    place(0.9, 0.9, 0.07, "wood", u, v, z0 + 0.6)

def worktable(u, v):
    place(1.8, 0.9, 0.06, "light", u, v, 0.52)
    for su in (-0.8, 0.8):
        for sv in (-0.35, 0.35):
            place(0.08, 0.08, 0.52, "wood", u + su, v + sv)

def shelf(u, v, swap=False):
    place(0.04, 0.4, 1.5, "wood", u - 1.18, v, 0.0, swap)
    place(0.04, 0.4, 1.5, "wood", u + 1.18, v, 0.0, swap)
    for z in (0.08, 0.73, 1.38):
        place(2.4, 0.4, 0.04, "wood", u, v, z, swap)
    place(0.5, 0.3, 0.35, "light", u - 0.7, v, 0.12, swap)
    place(0.45, 0.28, 0.3, "lacquer", u + 0.6, v, 0.77, swap)
    place(0.4, 0.26, 0.28, "light", u - 0.5, v, 0.77, swap)

def trough(u, v):
    place(2.2, 0.5, 0.28, "wood", u, v, 0.35)
    place(0.08, 0.08, 0.35, "wood", u - 0.95, v)
    place(0.08, 0.08, 0.35, "wood", u + 0.95, v)
    place(1.9, 0.34, 0.08, "tatami", u, v, 0.63)

def hay(u, v):
    cyl(0.75, 0.5, "tatami", u, v)
    cyl(0.5, 0.5, "tatami", u, v, 0.5)
    cyl(0.2, 0.5, "tatami", u, v, 1.0)

def bucket(u, v):
    cyl(0.24, 0.34, "light", u, v)
    cyl(0.25, 0.05, "iron", u, v, 0.05)

def feast(u, v):
    place(1.5, 0.8, 0.05, "lacquer", u, v, 0.28)
    place(0.07, 0.7, 0.28, "lacquer", u - 0.62, v)
    place(0.07, 0.7, 0.28, "lacquer", u + 0.62, v)
    cyl(0.10, 0.035, "white", u - 0.4, v, 0.33)
    cyl(0.10, 0.035, "gold", u, v + 0.15, 0.33)
    cyl(0.10, 0.035, "white", u + 0.4, v - 0.1, 0.33)

# ---------------------------------------------------------------- 配置
def row(u0, u1, step):
    out, u = [], u0
    while u <= u1 + 0.01:
        out.append(u)
        u += step
    return out

def lay_office():
    hu, hv = CUR["hu"], CUR["hv"]
    vs = [-hv * 0.42, hv * 0.42] if hv >= 3.2 else [0.0]
    for v in vs:
        for u in row(-hu + 1.2, hu - 1.2, 2.3):
            desk(u, v)
    if hv >= 3.0:
        screen(0, hv - 0.8)
    if hu >= 3.5:
        shelf(-hu + 0.45, 0, swap=True)

def lay_office_ritual():
    lay_office()
    hu, hv = CUR["hu"], CUR["hv"]
    if hv >= 3.0:
        feast(0, hv - 1.9)
        jar(-1.2, hv - 1.9, 0.7)
        jar(1.2, hv - 1.9, 0.7)

def lay_store():
    hu, hv = CUR["hu"], CUR["hv"]
    vs = [-hv * 0.5, 0.0, hv * 0.5] if hv >= 3.2 else ([-hv * 0.4, hv * 0.4] if hv >= 2.2 else [0.0])
    for v in vs:
        for u in row(-hu + 1.0, hu - 1.6, 1.15):
            bale(u, v)
    if hv >= 2.0:
        for u in row(-hu + 1.0, hu - 1.0, 2.2):
            crate(u, -hv + 0.7)
            crate(u, -hv + 0.7, 0.67)

def lay_sake():
    hu, hv = CUR["hu"], CUR["hv"]
    vs = [-(hv - 0.75), hv - 0.75] if hv >= 2.4 else [0.0]
    for v in vs:
        for u in row(-hu + 0.8, hu - 0.8, 1.25):
            jar(u, v, 1.05)
    if hu >= 4.0:
        for u in row(-hu + 1.4, hu - 1.4, 1.7):
            barrel(u, -0.55)
            barrel(u + 0.85, 0.55)

def lay_stable():
    hu, hv = CUR["hu"], CUR["hv"]
    for v in ([-(hv - 0.6), hv - 0.6] if hv >= 3.0 else [0.0]):
        for u in row(-hu + 1.5, hu - 1.5, 2.6):
            trough(u, v)
    if hu >= 4.0 and hv >= 2.6:
        hay(hu - 1.2, -hv + 1.0)

def lay_water():
    hu, hv = CUR["hu"], CUR["hv"]
    for v in ([-(hv - 0.75), hv - 0.75] if hv >= 2.4 else [0.0]):
        for u in row(-hu + 0.8, hu - 0.8, 1.5):
            jar(u, v, 0.95)
    for su in (-0.5, 0.0, 0.5):
        for sv in (-0.5, 0.5):
            bucket(su, sv)
    if hu >= 4.0:
        worktable(0, 0)

def lay_kitchen():
    hu, hv = CUR["hu"], CUR["hv"]
    vs = [-hv * 0.4, hv * 0.4] if hv >= 3.0 else [0.0]
    for v in vs:
        for u in row(-hu + 1.6, hu - 1.6, 2.6):
            worktable(u, v)
    if hv >= 2.0:
        for u in row(-hu + 0.8, hu - 0.8, 1.6):
            jar(u, -hv + 0.75, 0.95)
    if hu >= 3.5:
        crate(-hu + 1.0, hv - 0.8)
        crate(-hu + 1.0, hv - 0.8, 0.67)
        shelf(hu - 0.45, 0, swap=True)

LAYOUTS = {
    "GOV_N_OKURA_B": lay_store,
    "ZOSHUSHI_B": lay_sake,
    "SAMARYO_B": lay_stable,
    "SHUISUSHI_B": lay_water,
    "CONJ_KUNAISHŌ_B": lay_kitchen,
    "JINGIKAN_B": lay_office_ritual,
}
DEFAULT_LAYOUT = lay_office

# v39で入れた床（INT_<stem>_Wall.NNN_Floor）から棟の枠を取る。
# 名前に _Wall がない床は v11・v19・v21・v33・v34 の内部の床で、
# すでに v35 で小物が入っているため対象外（二重に入れない）
floors = [o for o in bpy.data.objects
          if base_name(o).startswith("INT_") and base_name(o).endswith("_Floor")
          and "_Wall" in base_name(o)]
print("FLOORS40", len(floors), flush=True)

done = 0
skipped = 0
first = None
for fl in floors:
    nm = base_name(fl)
    stem = nm[4:].split("_Wall")[0]
    x0, x1, y0, y1, z0, z1 = wbbox(fl)
    ex, ey = x1 - x0, y1 - y0
    hu = max(ex, ey) / 2 - 0.4
    hv = min(ex, ey) / 2 - 0.4
    if hu < 1.2 or hv < 1.0:
        skipped += 1
        continue
    CUR.clear()
    CUR.update({"cx": (x0 + x1) / 2, "cy": (y0 + y1) / 2, "fz": z1 + 0.005,
                "lx": ex >= ey, "hu": hu, "hv": hv,
                "fid": fl.get("facility_id", ""),
                "tag": stem.replace("Ō", "O"),
                "ev": "conjectural" if stem.startswith("CONJ_") else "schematic_interior"})
    before = _counter[0]
    LAYOUTS.get(stem, DEFAULT_LAYOUT)()
    done += 1
    if first is None and stem == "GOV_N_OKURA_B":
        first = (CUR["cx"], CUR["cy"], hu, hv, CUR["lx"], z1, stem)
    print("PROPS40", stem, _counter[0] - before, flush=True)
print("PROPS40_DONE buildings=%d skipped=%d objects=%d" % (done, skipped, _counter[0]), flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v40.blend")
print("SAVED_V40", flush=True)

# ---------------------------------------------------------------- 確認描画
# 描画は別プロセスで実施する（生成直後のプロセスではメモリが
# 逼迫し、描画でメモリ不足になることがある）。対象棟の情報を
# 出力しておく
if first:
    print("STORE_TARGET", first, flush=True)
