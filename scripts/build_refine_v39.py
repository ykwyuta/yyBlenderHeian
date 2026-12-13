"""残りの庁舎の内部スクリプト（部品v25、モデルv39）

使い方：
    blender --background heian_daidairi_detail_v38.blend \
        --python build_refine_v39.py

モデルv38を開き、官衙の区画の付属棟（_B の建物群）を空洞化
して床を入れ、heian_daidairi_detail_v39.blend として保存
する。確認画像つき。

内容（2026-11-24）：
- 内部の作り込みは主殿級まで進んでいたが、官衙の区画の
  付属棟123棟（中務省・大蔵省倉庫群・衛府群・神祇官・左馬寮・
  造酒司・主水司・東雅院・内裏周辺官司群・宮内省の付属棟）は
  壁が実体の箱のままだった。各棟の壁の箱を部品v20と同じ方式
  で厚さ0.35mの4枚パネルに置き換えて空洞化し、床を入れた
  （調度なし）。外観は変わらない
- 床は COL_90_Interior、evidence=schematic_interior（推定
  レイヤーの棟は conjectural）。壁パネルは元の壁の素材・
  所属・属性を引き継ぐ
- 門（通り抜けの両壁）と内裏の囲いは部屋ではないため対象外。
  これで大内裏の建物はすべて内部（床）を持つ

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
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

icol = bpy.data.collections.get("COL_90_Interior")

_cubes = {}
def fbox(name, loc, dims, mat, col, fid="", evidence=None):
    key = (mat.name if mat else "None") + "@" + col.name
    mesh = _cubes.get(key)
    if mesh is None:
        mesh = bpy.data.meshes.new("Refine39Cube_" + key)
        mesh.from_pydata(
            [(-.5, -.5, -.5), (.5, -.5, -.5), (.5, .5, -.5), (-.5, .5, -.5),
             (-.5, -.5, .5), (.5, -.5, .5), (.5, .5, .5), (-.5, .5, .5)],
            [],
            [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2),
             (2, 6, 7, 3), (3, 7, 4, 0)])
        mesh.update()
        if mat:
            mesh.materials.append(mat)
        _cubes[key] = mesh
    ob = bpy.data.objects.new(name, mesh)
    ob.location = loc
    ob.scale = dims
    if fid:
        ob["facility_id"] = fid
    if evidence:
        ob["evidence"] = evidence
    col.objects.link(ob)
    return ob

WOOD = bpy.data.materials["MAT_WoodDark"]

STEMS = ["CHUMUSHO_B", "CONJ_KUNAISHŌ_B", "DAIRI_SURROUND_B",
         "GOV_E_GUARD_B", "GOV_N_OKURA_B", "GOV_SE_ADMIN_B",
         "GOV_SW_POLICE_B", "GOV_W_GUARD_B", "JINGIKAN_B",
         "SAMARYO_B", "SHUISUSHI_B", "TOGU_GAIN_B", "ZOSHUSHI_B"]

targets = []
for o in list(bpy.data.objects):
    if base_name(o)[:-5] in STEMS and base_name(o).endswith("_Wall"):
        targets.append(o)
print("TARGET_WALLS", len(targets), flush=True)

n = 0
skipped = 0
first_frame = None
for wall in targets:
    x0, x1, y0, y1, z0, z1 = wbbox(wall)
    if (x1 - x0) < 2.6 or (y1 - y0) < 2.6:
        skipped += 1
        continue
    hcol = wall.users_collection[0]
    fid = wall.get("facility_id", "")
    wev = wall.get("evidence")
    mat = wall.data.materials[0] if wall.data.materials else None
    prefix = wall.name
    bpy.data.objects.remove(wall, do_unlink=True)
    t = 0.35
    cz = (z0 + z1) / 2.0
    hh = z1 - z0
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    panels = [
        ("_pN", (cx, y1 - t / 2.0, cz), (x1 - x0, t, hh)),
        ("_pS", (cx, y0 + t / 2.0, cz), (x1 - x0, t, hh)),
        ("_pE", (x1 - t / 2.0, cy, cz), (t, (y1 - y0) - 2 * t, hh)),
        ("_pW", (x0 + t / 2.0, cy, cz), (t, (y1 - y0) - 2 * t, hh)),
    ]
    for suffix, loc, dims in panels:
        fbox(prefix + suffix, loc, dims, mat, hcol, fid, wev)
    ev = "conjectural" if prefix.startswith("CONJ_") else "schematic_interior"
    fbox("INT_" + prefix + "_Floor", (cx, cy, z0 + 0.03),
         ((x1 - x0) - 0.8, (y1 - y0) - 0.8, 0.06), WOOD, icol, fid, ev)
    n += 1
    if first_frame is None and (x1 - x0) >= 7 and (y1 - y0) >= 5:
        first_frame = (cx, cy, (y1 - y0) / 2.0, z0, prefix)
print("HOLLOW39_DONE buildings=%d skipped=%d" % (n, skipped), flush=True)
print("FIRST_FRAME", first_frame, flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v39.blend")
print("SAVED_V39", flush=True)

# ---------------------------------------------------------------- 確認描画
for c in bpy.data.collections:
    if c.name.startswith("COL_70"):
        c.hide_render = True
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
cam_data = bpy.data.cameras.new("V39Cam")
cam_data.clip_end = 3000
cam = bpy.data.objects.new("V39Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

def render(path, loc, target, lens, samples=24):
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = lens
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.cycles.samples = samples
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

if first_frame:
    cx, cy, hv, fz, pname = first_frame
    stem = pname.split("_Wall")[0]
    for o in bpy.data.objects:
        if base_name(o).startswith(stem + "_Roof"):
            bx = wbbox(o)
            if abs((bx[0] + bx[1]) / 2 - cx) < 4 and abs((bx[2] + bx[3]) / 2 - cy) < 4:
                o.hide_render = True
    render("/home/hatch/workspace/heiankyo-blender/output/view_v39_room.png",
           (cx, cy - hv * 0.45, fz + 1.6), (cx, cy + hv, fz + 1.0), 30)
    print("ROOM_DONE", pname, flush=True)
