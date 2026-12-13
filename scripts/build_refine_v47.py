"""回廊の桁と貫スクリプト（部品v33、モデルv47）

使い方：
    blender --background heian_daidairi_detail_v46.blend \
        --python build_refine_v47.py

モデルv46を開き、大内裏の回廊20区間に桁と貫を足して
heian_daidairi_detail_v47.blend として保存する。確認画像つき。

内容（2026-11-28）：
- 回廊は石の台と朱柱と屋根でできていたが、柱と柱の間は
  空いていて、軒下が棒の列に見えた。各区間の柱列に沿って、
  柱頭の高さに桁（朱）、その下に貫（朱）を通した
- 対象は朝堂院の複廊5区間、内裏の単廊11区間、豊楽院の
  複廊4区間の計20区間。区間の位置と幅は各区間の台
  （_Base）の実測から決めた
- 新規分は専用コレクション COL_29_ExteriorRefine25、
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

col = bpy.data.collections.new("COL_29_ExteriorRefine25")
bpy.context.scene.collection.children.link(col)

_cubes = {}
def fbox(name, loc, dims, mat, fid=""):
    key = mat.name if mat else "None"
    mesh = _cubes.get(key)
    if mesh is None:
        mesh = bpy.data.meshes.new("Refine47Cube_" + key)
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

runs = []
for o in bpy.data.objects:
    b = base_name(o)
    if "KAIRO" in b and b.endswith("_Base"):
        runs.append((b[:-5], o))
print("RUNS", len(runs), flush=True)

total = 0
for prefix, base in runs:
    x0, x1, y0, y1, z0, z1 = wbbox(base)
    fid = base.get("facility_id", "")
    dx, dy = x1 - x0, y1 - y0
    horizontal = dx >= dy
    length = max(dx, dy)
    width = min(dx, dy)
    off = width / 2.0 - 0.25
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    cnt = 0
    for si, s in enumerate((-1, 1)):
        for kind, zc, th, ht in (("Keta", 3.02, 0.15, 0.20), ("Nuki", 2.15, 0.10, 0.13)):
            if horizontal:
                loc = (cx, cy + s * off, zc)
                dims = (length, th, ht)
            else:
                loc = (cx + s * off, cy, zc)
                dims = (th, length, ht)
            fbox("%s_%s%d" % (prefix, kind, si), loc, dims, VERM, fid)
            cnt += 1
    total += cnt
    print("BEAM", prefix, cnt, flush=True)
print("BEAM47_DONE total=%d" % total, flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v47.blend")
print("SAVED_V47", flush=True)
