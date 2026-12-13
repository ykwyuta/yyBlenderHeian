"""石敷きと大極殿の内部スクリプト（部品v24、モデルv38）

使い方：
    blender --background heian_daidairi_detail_v37.blend \
        --python build_refine_v38.py

モデルv37を開き、建物まわりの石敷き（犬走り）を全展開し、
大極殿の内部に調度を足して heian_daidairi_detail_v38.blend
として保存する。確認画像つき。

内容（2026-11-24）：
- 建物が地面に直接立つ姿が単調だったため、屋根を持つ宮殿側
  の建物すべて（殿舎・官衙の庁舎・門は除く）の周囲に、平面
  より1.15m広い石敷きの犬走りを敷いた。模式の小物として
  COL_22_ExteriorRefine18、evidence=schematic_prop（推定
  レイヤーの建物は conjectural）
- 大極殿の内部は高御座と茵だけだったため、御座の背後の帳、
  灯台2基、屏風2基を足した（COL_90_Interior、
  evidence=schematic_interior）

利用者の提案 docs/proposal/01_non-building-enrichment.md の
E1〜E10 には手をつけていない。
"""
import bpy
from mathutils import Vector

M = {k: bpy.data.materials[n] for k, n in {
    "wood": "MAT_WoodDark", "light": "MAT_WoodLight",
    "curtain": "MAT_Curtain", "paper": "MAT_PaperPanel",
    "gold": "MAT_Gold", "stone": "MAT_Stone",
}.items()}

acol = bpy.data.collections.new("COL_22_ExteriorRefine18")
bpy.context.scene.collection.children.link(acol)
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
        m = bpy.data.meshes.new("Prop38Cube_" + mat.name)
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
    if mat.name not in _cyl:
        verts, faces = [], []
        for zz in (-0.5, 0.5):
            for k in range(seg):
                a = 2 * 3.14159265 * k / seg
                verts.append((__import__("math").cos(a), __import__("math").sin(a), zz))
        for k in range(seg):
            k2 = (k + 1) % seg
            faces.append((k, k2, seg + k2, seg + k))
        faces.append(tuple(range(seg - 1, -1, -1)))
        faces.append(tuple(range(seg, 2 * seg)))
        m = bpy.data.meshes.new("Prop38Cyl_" + mat.name)
        m.from_pydata(verts, [], faces)
        m.update()
        m.materials.append(mat)
        _cyl[mat.name] = m
    return _cyl[mat.name]

_counter = [0]
def _mk(name, mesh, loc, scale, col, fid, ev):
    _counter[0] += 1
    ob = bpy.data.objects.new(name, mesh)
    ob.location = loc
    ob.scale = scale
    if fid:
        ob["facility_id"] = fid
    ob["evidence"] = ev
    col.objects.link(ob)
    return ob

# ---------------------------------------------------------------- 石敷き
from collections import defaultdict
stems = defaultdict(lambda: {"boxes": [], "roof": False, "fid": "", "city": False})
for o in bpy.data.objects:
    b = base_name(o)
    for suf in ("_Kidan", "_Base", "_WallN", "_WallS", "_WallE", "_WallW", "_Wall"):
        if b.endswith(suf):
            stem = b[: -len(suf)]
            stems[stem]["boxes"].append(wbbox(o))
            if not stems[stem]["fid"]:
                stems[stem]["fid"] = o.get("facility_id", "")
            break
for o in bpy.data.objects:
    b = base_name(o)
    if "_Roof" in b:
        stem = b.split("_Roof")[0]
        if stem in stems:
            stems[stem]["roof"] = True
            for c in o.users_collection:
                if c.name.startswith("COL_70"):
                    stems[stem]["city"] = True

SKIP = ("GATE_", "CHD_KAISHOMON", "CHD_OTENMON", "CHD_SHOKEMON", "LM_RAJOMON")
n_apron = 0
for stem, info in sorted(stems.items()):
    if not info["roof"] or info["city"]:
        continue
    if any(stem.startswith(s) for s in SKIP) or stem.endswith("MON"):
        continue
    if "CORRIDOR" in stem or "SURROUND" in stem:
        continue
    bs = info["boxes"]
    if not bs:
        continue
    x0 = min(b[0] for b in bs); x1 = max(b[1] for b in bs)
    y0 = min(b[2] for b in bs); y1 = max(b[3] for b in bs)
    area = (x1 - x0) * (y1 - y0)
    if area < 25 or area > 6000:
        continue
    ev = "conjectural" if stem.startswith("CONJ_") else "schematic_prop"
    _mk("APRON_" + stem, cube_mesh(M["stone"]),
        ((x0 + x1) / 2, (y0 + y1) / 2, 0.035),
        ((x1 - x0) + 2.3, (y1 - y0) + 2.3, 0.07), acol, info["fid"], ev)
    n_apron += 1
print("APRONS_DONE", n_apron, flush=True)

# ---------------------------------------------------------------- 大極殿
bs = [wbbox(o) for o in bpy.data.objects
      if base_name(o).startswith("CHD_Daigokuden_Wall")]
x0 = min(b[0] for b in bs); x1 = max(b[1] for b in bs)
y0 = min(b[2] for b in bs); y1 = max(b[3] for b in bs)
z0 = min(b[4] for b in bs)
cx, cy, fz = (x0 + x1) / 2, (y0 + y1) / 2, z0 + 0.06
hv = (y1 - y0) / 2
FID = "CHD_DAIGOKUDEN"
def ibox(name, mat, x, y, zb, dx, dy, h):
    return _mk("INT_DAIGOKU_" + name, cube_mesh(M[mat]),
               (x, y, fz + zb + h / 2.0), (dx, dy, h), icol, FID, "schematic_interior")
def icyl(name, mat, x, y, zb, r, h):
    return _mk("INT_DAIGOKU_" + name, cyl_mesh(M[mat]),
               (x, y, fz + zb + h / 2.0), (r, r, h), icol, FID, "schematic_interior")

# 御座の背後の帳（北壁沿い）と両脇の屏風、灯台
ibox("CurtainBack", "curtain", cx, cy + hv - 1.1, 0.0, 9.0, 0.06, 3.1)
ibox("CurtainTop", "wood", cx, cy + hv - 1.1, 3.1, 9.4, 0.18, 0.14)
for sx in (-4.6, 4.6):
    ibox("CurtainPost", "wood", cx + sx, cy + hv - 1.1, 0.0, 0.12, 0.12, 3.24)
for sx in (-6.4, 6.4):
    ibox("ScreenA", "paper", cx + sx, cy + hv - 2.0, 0.0, 1.5, 0.05, 1.6)
    ibox("ScreenB", "paper", cx + sx + (0.75 if sx < 0 else -0.75), cy + hv - 2.75, 0.0, 0.05, 1.5, 1.6)
for sx in (-3.4, 3.4):
    icyl("LampPost", "gold", cx + sx, cy + hv - 3.1, 0.0, 0.07, 1.55)
    icyl("LampDish", "gold", cx + sx, cy + hv - 3.1, 1.55, 0.19, 0.06)
    icyl("LampBase", "gold", cx + sx, cy + hv - 3.1, 0.0, 0.16, 0.05)
print("DAIGOKU_DONE objects=%d" % _counter[0], flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v38.blend")
print("SAVED_V38", flush=True)

# ---------------------------------------------------------------- 確認描画
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_denoising = False
cam_data = bpy.data.cameras.new("V38Cam")
cam_data.clip_end = 2000
cam = bpy.data.objects.new("V38Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

def render(path, loc, target, lens, w=960, h=540, samples=16):
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = lens
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.cycles.samples = samples
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

# 清涼殿の前面（石敷きの確認）。周辺60mだけ描く
for o in bpy.data.objects:
    dx = o.location.x - 238
    dy = o.location.y - 765
    if dx * dx + dy * dy > 60 * 60:
        o.hide_render = True
render("/home/hatch/workspace/heiankyo-blender/output/view_v38_apron.png",
       (262, 738, 4.5), (232, 772, 1.2), 32)
print("APRON_DONE", flush=True)
