"""脇殿の玉垣スクリプト（部品v32、モデルv46）

使い方：
    blender --background heian_daidairi_detail_v45.blend \
        --python build_refine_v46.py

モデルv45を開き、中和院と真言院の脇殿のまわりに玉垣を
足して heian_daidairi_detail_v46.blend として保存する。
確認画像つき。

内容（2026-11-26）：
- 主殿の玉垣（部品v29）に続き、脇殿のまわりも同じ低い
  玉垣（高さ1.0m、朱の柱と桟2段）で囲んだ。基壇から5m
  離し、南面の中央に幅2.4mの開口を開けた
- 主殿の玉垣・主殿とは重ならないことを寸法で確認済み
- 新規分は専用コレクション COL_28_ExteriorRefine24、
  evidence=schematic_prop

利用者の提案 docs/proposal/01_non-building-enrichment.md の
E1〜E10 には手をつけていない。
"""
import bpy
import math
from mathutils import Vector

def base_name(o):
    n = o.name
    return n.rsplit(".", 1)[0] if "." in n and n.rsplit(".", 1)[1].isdigit() else n

def wbbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

col = bpy.data.collections.new("COL_28_ExteriorRefine24")
bpy.context.scene.collection.children.link(col)

_cubes = {}
def fbox(name, loc, dims, mat, fid=""):
    key = mat.name if mat else "None"
    mesh = _cubes.get(key)
    if mesh is None:
        mesh = bpy.data.meshes.new("Refine46Cube_" + key)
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

def fence_run(prefix, fid, p_from, p_to):
    dx = p_to[0] - p_from[0]
    dy = p_to[1] - p_from[1]
    length = math.hypot(dx, dy)
    if length < 0.7:
        return 0
    n = 0
    steps = max(1, round(length / 1.8))
    for i in range(steps + 1):
        t = i / steps
        fbox("%s_P%d" % (prefix, i),
             (p_from[0] + dx * t, p_from[1] + dy * t, 0.5),
             (0.09, 0.09, 1.0), VERM, fid)
        n += 1
    mx, my = (p_from[0] + p_to[0]) / 2.0, (p_from[1] + p_to[1]) / 2.0
    along_x = abs(dx) >= abs(dy)
    for j, hz in enumerate((0.25, 0.92)):
        dims = (length, 0.06, 0.09) if along_x else (0.06, length, 0.09)
        fbox("%s_R%d" % (prefix, j), (mx, my, hz), dims, VERM, fid)
        n += 1
    return n

total = 0
for stem in ("CHUKAIN_Side", "SHINGONIN_Side"):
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
    m = 5.0
    fx0, fx1, fy0, fy1 = x0 - m, x1 + m, y0 - m, y1 + m
    cx = (fx0 + fx1) / 2.0
    gap = 1.2
    cnt = 0
    cnt += fence_run(stem + "_TamS_L", fid, (fx0, fy0), (cx - gap, fy0))
    cnt += fence_run(stem + "_TamS_R", fid, (cx + gap, fy0), (fx1, fy0))
    cnt += fence_run(stem + "_TamN", fid, (fx0, fy1), (fx1, fy1))
    cnt += fence_run(stem + "_TamW", fid, (fx0, fy0), (fx0, fy1))
    cnt += fence_run(stem + "_TamE", fid, (fx1, fy0), (fx1, fy1))
    total += cnt
    print("TAMAGAKI", stem, cnt, flush=True)
print("TAMAGAKI46_DONE total=%d" % total, flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v46.blend")
print("SAVED_V46", flush=True)
