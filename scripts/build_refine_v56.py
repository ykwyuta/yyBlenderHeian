"""隅棟のキャップスクリプト（部品v42、モデルv56）

使い方：
    blender --background heian_daidairi_detail_v55.blend \
        --python build_refine_v56.py

モデルv55を開き、寄棟屋根の隅棟に瓦のキャップを載せて
heian_daidairi_detail_v56.blend として保存する。

内容（2026-11-29）：
- 部品v41で大棟にキャップを載せたのに続き、寄棟の隅の
  棟（_HipRidge）にも屋根と同じ素材の丸いキャップ
  （半円筒）を載せた。隅棟は軒の隅から棟の端へ斜めに
  伸びる棒なので、棟ごとに屋根の隅と棟端を結ぶ線を
  実測して、その線に沿ってキャップを作った
- 隅棟の棒そのものの素材も屋根の素材に付け替えた
  （部品v41の棟と同じ扱い）
- 新規分は専用コレクション COL_36_ExteriorRefine32、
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

col = bpy.data.collections.new("COL_36_ExteriorRefine32")
bpy.context.scene.collection.children.link(col)

# 屋根の対応表（屋根 -> オブジェクト）
roofs = {}
for o in bpy.data.objects:
    b = base_name(o)
    for suf in ("_RoofGable", "_Roof1", "_Roof2", "_Roof"):
        if b.endswith(suf):
            roofs[b] = o
            break
# 瓦か檜皮の作り込みが入った屋根だけ対象
surfaced = set()
for o in bpy.data.objects:
    b = base_name(o)
    for tail in ("_Tiles", "_Bark"):
        if b.endswith(tail):
            surfaced.add(b[:-len(tail)])
            break

ANGS = [math.radians(a) for a in (8, 48, 90, 132, 172)]
R = 0.13

n_ok = 0
total = 0
skipped = 0
for o in bpy.data.objects:
    b = base_name(o)
    if not b.endswith("_HipRidge"):
        continue
    rb = b[:-len("_HipRidge")]
    if rb not in roofs or rb not in surfaced:
        skipped += 1
        continue
    roof = roofs[rb]
    mat = roof.data.materials[0]
    rx0, rx1, ry0, ry1, rz0, rz1 = wbbox(roof)
    cx, cy = (rx0 + rx1) / 2.0, (ry0 + ry1) / 2.0
    W, D = rx1 - rx0, ry1 - ry0
    # 棟端（寄棟の棟は長軸に沿う線分。方形なら点）
    if W >= D:
        ridge_half = (W - D) / 2.0
        ridge_ends = [(cx - ridge_half, cy), (cx + ridge_half, cy)]
    else:
        ridge_half = (D - W) / 2.0
        ridge_ends = [(cx, cy - ridge_half), (cx, cy + ridge_half)]
    x0, x1, y0, y1, z0, z1 = wbbox(o)
    seg_cx, seg_cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    # この区間が属する隅（最も近い屋根の隅）と、その隅に近い棟端
    corners = [(rx0, ry0), (rx1, ry0), (rx0, ry1), (rx1, ry1)]
    corner = min(corners, key=lambda c: (c[0] - seg_cx) ** 2 + (c[1] - seg_cy) ** 2)
    rend = min(ridge_ends, key=lambda c: (c[0] - corner[0]) ** 2 + (c[1] - corner[1]) ** 2)
    dx, dy = rend[0] - corner[0], rend[1] - corner[1]
    hip_len = math.hypot(dx, dy)
    if hip_len < 0.5:
        skipped += 1
        continue
    ux, uy = dx / hip_len, dy / hip_len
    px, py = -uy, ux  # 隅棟に直交する水平方向
    # 区間の両端を隅棟の方向への射影で決める
    corners8 = [(x0, y0), (x1, y0), (x0, y1), (x1, y1)]
    proj = [((cx_ - corner[0]) * ux + (cy_ - corner[1]) * uy) for cx_, cy_ in corners8]
    s0, s1 = min(proj), max(proj)
    if s1 - s0 < 0.8:
        skipped += 1
        continue
    # 棟の棒の素材を屋根の素材に付け替える
    if o.data.materials:
        o.data.materials[0] = mat
    else:
        o.data.materials.append(mat)
    n = max(2, int((s1 - s0) / 0.8) + 1)
    verts = []
    faces = []
    cols = []
    for i in range(n):
        s = s0 + (s1 - s0) * i / (n - 1)
        zc = z0 + (z1 - z0) * (s - s0) / (s1 - s0) + 0.02
        bx = corner[0] + ux * s
        by = corner[1] + uy * s
        idx = []
        for th in ANGS:
            off = R * math.cos(th)
            h = R * math.sin(th)
            idx.append(len(verts))
            verts.append((bx + px * off, by + py * off, zc + h))
        cols.append(idx)
    for c in range(n - 1):
        for i in range(len(ANGS) - 1):
            faces.append((cols[c][i], cols[c][i + 1],
                          cols[c + 1][i + 1], cols[c + 1][i]))
    mesh = bpy.data.meshes.new(o.name + "_Cap_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(o.name + "_Cap", mesh)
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
print("HIP_CAPPED %d SKIPPED %d VERTS %d" % (n_ok, skipped, total), flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v56.blend")
print("SAVED_V56", flush=True)
