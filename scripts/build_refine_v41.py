"""朝堂院の高欄スクリプト（部品v27、モデルv41）

使い方：
    blender --background heian_daidairi_detail_v40.blend \
        --python build_refine_v41.py

モデルv40を開き、朝堂院の堂15棟に高欄と擬宝珠を足して
heian_daidairi_detail_v41.blend として保存する。確認画像つき。

内容（2026-11-25）：
- 高欄は大極殿（部品v5）と内裏の正殿3棟（部品v12・v14）と
  豊楽殿（部品v15）には付いていたが、朝堂院の堂にはなかった。
  朝堂12堂・朝集堂2棟・小安殿の基壇（高さ0.4m）の前面の縁に、
  朱の高欄（柱・地覆・中棟・笠木）と金の擬宝珠を付けた
- 向きは朝庭に面する側：東列4堂は西面、西列4堂は東面、
  南列4堂と朝集堂は北面、小安殿は南面。中央は石段の幅に
  合わせて開け、両端は3mだけ側面へ回した
- 新規分は専用コレクション COL_23_ExteriorRefine19、
  evidence=schematic_prop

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

col = bpy.data.collections.new("COL_23_ExteriorRefine19")
bpy.context.scene.collection.children.link(col)

_cubes = {}
def fbox(name, loc, dims, mat, fid=""):
    key = mat.name if mat else "None"
    mesh = _cubes.get(key)
    if mesh is None:
        mesh = bpy.data.meshes.new("Refine41Cube_" + key)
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
    ob["evidence"] = "schematic_prop"
    col.objects.link(ob)
    return ob

VERM = bpy.data.materials["MAT_Vermilion"]
GOLD = bpy.data.materials["MAT_Gold"]

# 擬宝珠の共有メッシュ（v28のものがあれば再利用）
gib_mesh = None
for m in bpy.data.meshes:
    if "Giboshi" in m.name or "giboshi" in m.name:
        gib_mesh = m
        break
if gib_mesh is None:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.11)
    tmp = bpy.context.object
    tmp.scale = (1.0, 1.0, 1.25)
    bpy.ops.object.transform_apply(scale=True)
    gib_mesh = tmp.data
    gib_mesh.materials.append(GOLD)
    bpy.data.objects.remove(tmp, do_unlink=True)

def giboshi(name, x, y, z, fid):
    ob = bpy.data.objects.new(name, gib_mesh)
    ob.location = (x, y, z)
    if fid:
        ob["facility_id"] = fid
    ob["evidence"] = "schematic_prop"
    col.objects.link(ob)

def railing_run(prefix, fid, p_from, p_to, zbase):
    """p_from→p_to の直線に高欄を1ラン作る（柱＋3段の桟＋擬宝珠）"""
    import math
    dx = p_to[0] - p_from[0]
    dy = p_to[1] - p_from[1]
    length = math.hypot(dx, dy)
    if length < 0.8:
        return 0
    n = 0
    steps = max(1, round(length / 1.85))
    for i in range(steps + 1):
        t = i / steps
        x = p_from[0] + dx * t
        y = p_from[1] + dy * t
        fbox("%s_Post%d" % (prefix, i), (x, y, zbase + 0.45),
             (0.13, 0.13, 0.9), VERM, fid)
        giboshi("%s_Gib%d" % (prefix, i), x, y, zbase + 0.98, fid)
        n += 2
    mx, my = (p_from[0] + p_to[0]) / 2.0, (p_from[1] + p_to[1]) / 2.0
    along_x = abs(dx) >= abs(dy)
    for j, (hz, th) in enumerate(((0.10, 0.09), (0.48, 0.07), (0.86, 0.10))):
        dims = (length, 0.07, th) if along_x else (0.07, length, th)
        fbox("%s_Rail%d" % (prefix, j), (mx, my, zbase + hz), dims, VERM, fid)
        n += 1
    return n

# stem -> (frame, facing) facing: W/E/N/S = 朝庭に面する側
TARGETS = {}
for i in range(1, 5):
    TARGETS["CHD_E%d" % i] = "W"
    TARGETS["CHD_W%d" % i] = "E"
for i in (5, 6):
    TARGETS["CHD_E%d" % i] = "N"
    TARGETS["CHD_W%d" % i] = "N"
TARGETS["CHD_CHOSHUDO_E"] = "N"
TARGETS["CHD_CHOSHUDO_W"] = "N"
TARGETS["CHD_KOANDEN"] = "S"

total = 0
for stem, facing in TARGETS.items():
    base = None
    for suf in ("_Kidan", "_Base"):
        for o in bpy.data.objects:
            if base_name(o) == stem + suf:
                base = o
                break
        if base:
            break
    if base is None:
        print("NO_FRAME", stem, flush=True)
        continue
    x0, x1, y0, y1, zb, zt = wbbox(base)
    fid = base.get("facility_id", "")
    inset = 0.38
    gap = 3.2  # 中央の開口の半幅
    ret = 3.0  # 両端の回し
    cnt = 0
    if facing in ("N", "S"):
        y = y1 - inset if facing == "N" else y0 + inset
        cx = (x0 + x1) / 2.0
        cnt += railing_run(stem + "_RailL", fid, (x0 + 0.35, y), (cx - gap, y), zt)
        cnt += railing_run(stem + "_RailR", fid, (cx + gap, y), (x1 - 0.35, y), zt)
        dy = -ret if facing == "N" else ret
        cnt += railing_run(stem + "_RailWL", fid, (x0 + 0.35, y), (x0 + 0.35, y + dy), zt)
        cnt += railing_run(stem + "_RailWR", fid, (x1 - 0.35, y), (x1 - 0.35, y + dy), zt)
    else:
        x = x0 + inset if facing == "W" else x1 - inset
        cy = (y0 + y1) / 2.0
        cnt += railing_run(stem + "_RailL", fid, (x, y0 + 0.35), (x, cy - gap), zt)
        cnt += railing_run(stem + "_RailR", fid, (x, cy + gap), (x, y1 - 0.35), zt)
        dx = ret if facing == "W" else -ret
        cnt += railing_run(stem + "_RailWL", fid, (x, y0 + 0.35), (x + dx, y0 + 0.35), zt)
        cnt += railing_run(stem + "_RailWR", fid, (x, y1 - 0.35), (x + dx, y1 - 0.35), zt)
    total += cnt
    print("RAIL", stem, facing, cnt, flush=True)
print("RAILING41_DONE total=%d" % total, flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v41.blend")
print("SAVED_V41", flush=True)

# ---------------------------------------------------------------- 確認描画
for c in bpy.data.collections:
    if c.name.startswith("COL_70"):
        c.hide_render = True
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
cam_data = bpy.data.cameras.new("V41Cam")
cam_data.clip_end = 3000
cam = bpy.data.objects.new("V41Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam.location = (18, 388, 2.6)
d = Vector((62, 390, 1.6)) - Vector(cam.location)
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
cam_data.lens = 32
scene.render.resolution_x = 960
scene.render.resolution_y = 540
scene.cycles.samples = 16
scene.render.filepath = "/home/hatch/workspace/heiankyo-blender/output/view_v41_chodo.png"
bpy.ops.render.render(write_still=True)
print("VIEW_DONE", flush=True)
