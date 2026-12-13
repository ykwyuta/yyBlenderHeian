"""棟のキャップスクリプト（部品v41、モデルv55）

使い方：
    blender --background heian_daidairi_detail_v54.blend \
        --python build_refine_v55.py

モデルv54を開き、屋根の棟に瓦のキャップを載せて
heian_daidairi_detail_v55.blend として保存する。

内容（2026-11-29）：
- 棟はこれまで生成時の細い棒のままだった（檜皮葺の屋根
  では灰色の棒が茶色の屋根の上に見えていた）。瓦と檜皮
  の作り込みが入った屋根の棟すべてに、屋根と同じ素材の
  丸いキャップ（半円筒）を載せ、あわせて棟の棒そのもの
  の素材も屋根の素材に付け替えた（キャップの下から棒の
  側面が見えても色が浮かないように）
- 棟の位置と長さは既存の棟オブジェクト（_Ridge）の
  実測から決めた。長さ1m未満の棟は飾りに隠れるため
  対象外
- 新規分は専用コレクション COL_35_ExteriorRefine31、
  evidence=schematic_prop（推定分はconjectural）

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

col = bpy.data.collections.new("COL_35_ExteriorRefine31")
bpy.context.scene.collection.children.link(col)

# 瓦か檜皮の作り込みが入った屋根の対応表（屋根 -> 素材）
roof_mat = {}
roofs = {}
for o in bpy.data.objects:
    b = base_name(o)
    for suf in ("_RoofGable", "_Roof1", "_Roof2", "_Roof"):
        if b.endswith(suf):
            roofs[b] = o
            break
for o in bpy.data.objects:
    b = base_name(o)
    for tail in ("_Tiles", "_Bark"):
        if b.endswith(tail):
            rb = b[:-len(tail)]
            if rb in roofs and roofs[rb].data.materials:
                roof_mat[rb] = roofs[rb].data.materials[0]
            break
print("ROOFS_WITH_SURFACE", len(roof_mat), flush=True)

ANGS = [math.radians(a) for a in (8, 48, 90, 132, 172)]
R = 0.20

n_ok = 0
total = 0
skipped = 0
for o in bpy.data.objects:
    b = base_name(o)
    if not b.endswith("_Ridge"):
        continue
    rb = b[:-len("_Ridge")]
    if rb not in roof_mat:
        continue
    x0, x1, y0, y1, z0, z1 = wbbox(o)
    if (x1 - x0) >= (y1 - y0):
        axis = "x"
        L = x1 - x0
        c_line = (y0 + y1) / 2.0
        start = x0
    else:
        axis = "y"
        L = y1 - y0
        c_line = (x0 + x1) / 2.0
        start = y0
    if L < 1.0:
        skipped += 1
        continue
    # 棟の棒の素材を屋根の素材に付け替える
    if o.data.materials:
        o.data.materials[0] = roof_mat[rb]
    else:
        o.data.materials.append(roof_mat[rb])
    cz = z1 - 0.06
    verts = []
    faces = []
    n = max(2, int(L / 1.0) + 1)
    cols = []
    for i in range(n):
        s = start + L * i / (n - 1)
        idx = []
        for th in ANGS:
            off = R * math.cos(th)
            h = R * math.sin(th)
            if axis == "x":
                p = (s, c_line + off, cz + h)
            else:
                p = (c_line + off, s, cz + h)
            idx.append(len(verts))
            verts.append(p)
        cols.append(idx)
    for c in range(n - 1):
        for i in range(len(ANGS) - 1):
            faces.append((cols[c][i], cols[c][i + 1],
                          cols[c + 1][i + 1], cols[c + 1][i]))
    mesh = bpy.data.meshes.new(o.name + "_Cap_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(roof_mat[rb])
    obj = bpy.data.objects.new(o.name + "_Cap", mesh)
    roof = roofs[rb]
    obj["facility_id"] = roof.get("facility_id", "")
    stem = rb
    for suf in ("_RoofGable", "_Roof1", "_Roof2", "_Roof"):
        if stem.endswith(suf):
            stem = stem[:-len(suf)]
            break
    obj["evidence"] = "conjectural" if stem.startswith("CONJ_") else "schematic_prop"
    col.objects.link(obj)
    n_ok += 1
    total += len(verts)
print("CAPPED %d SKIPPED %d VERTS %d" % (n_ok, skipped, total), flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v55.blend")
print("SAVED_V55", flush=True)
