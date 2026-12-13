"""市場の屋台の商品のスクリプト（部品v56、モデルv70）

使い方：
    blender --background heian_daidairi_detail_v69.blend \
        --python build_refine_v70.py

モデルv69を開き、東市・西市の屋台の商品をそろえて
heian_daidairi_detail_v70.blend として保存する。

内容（2026-12-03）：
- 東市・西市の屋台は40軒あるが、22軒にしか商品がなく
  18軒は台と暖簾と屋根だけだった。商品のない屋台に、
  既存の屋台と同じ品揃え（木箱・樽・布を掛けた山）を
  足し、品の少ない屋台にも足りない分を補った
- 木箱は台の上の一端、布の山は台の上の中央、樽は台の
  背後の地面に置く。布の色は朱・白・砂色の3通り
- 新規分は専用コレクション COL_50_ExteriorRefine46、
  evidence=procedural_city

利用者の提案 docs/proposal/01_non-building-enrichment.md の
E1〜E10 には手をつけていない。
"""
import bpy
import math
import collections
from mathutils import Vector

def base_name(o):
    n = o.name
    return n.rsplit(".", 1)[0] if "." in n and n.rsplit(".", 1)[1].isdigit() else n

def wb(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (min(p.x for p in pts), max(p.x for p in pts),
            min(p.y for p in pts), max(p.y for p in pts),
            min(p.z for p in pts), max(p.z for p in pts))

col = bpy.data.collections.new("COL_50_ExteriorRefine46")
bpy.context.scene.collection.children.link(col)
CRATE_MAT = bpy.data.materials["MAT_WoodLight.003"]
BARREL_MAT = bpy.data.materials["MAT_TrunkBrown"]
CLOTHS = [bpy.data.materials["MAT_Vermilion"],
          bpy.data.materials["MAT_WhiteWall"],
          bpy.data.materials["MAT_SandGround"]]

stalls = collections.defaultdict(dict)
for o in bpy.data.objects:
    s = base_name(o)
    if "_MKT_Stall" in s:
        stem = s.rsplit("_", 1)[0]
        kind = s.rsplit("_", 1)[1]
        stalls[stem][kind] = o

def mk(name, mesh, mat, fid):
    mesh.materials.append(mat)
    o = bpy.data.objects.new(name, mesh)
    o["facility_id"] = fid
    o["evidence"] = "procedural_city"
    col.objects.link(o)
    return o

def box(name, cx, cy, z0, sx, sy, sz, mat, fid):
    verts = [(cx - sx / 2, cy - sy / 2, z0),
             (cx + sx / 2, cy - sy / 2, z0),
             (cx + sx / 2, cy + sy / 2, z0),
             (cx - sx / 2, cy + sy / 2, z0),
             (cx - sx / 2, cy - sy / 2, z0 + sz),
             (cx + sx / 2, cy - sy / 2, z0 + sz),
             (cx + sx / 2, cy + sy / 2, z0 + sz),
             (cx - sx / 2, cy + sy / 2, z0 + sz)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
             (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return mk(name, mesh, mat, fid)

def barrel(name, cx, cy, r, h, mat, fid):
    verts = []
    for i in range(8):
        a = 2 * math.pi * i / 8
        verts.append((cx + r * math.cos(a), cy + r * math.sin(a), 0.0))
    for i in range(8):
        a = 2 * math.pi * i / 8
        verts.append((cx + r * 0.9 * math.cos(a), cy + r * 0.9 * math.sin(a), h))
    faces = [(0, 1, 2, 3, 4, 5, 6, 7), (15, 14, 13, 12, 11, 10, 9, 8)]
    for i in range(8):
        j = (i + 1) % 8
        faces.append((i, j, 8 + j, 8 + i))
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return mk(name, mesh, mat, fid)

n_new = 0
for idx, stem in enumerate(sorted(stalls)):
    parts = stalls[stem]
    counter = parts.get("Counter")
    if counter is None:
        continue
    b = wb(counter)
    fid = counter.get("facility_id", "")
    # 台の長軸（u）と短軸（v）
    long_x = (b[1] - b[0]) >= (b[3] - b[2])
    u0, u1 = (b[0], b[1]) if long_x else (b[2], b[3])
    v0, v1 = (b[2], b[3]) if long_x else (b[0], b[1])
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    top = b[5]
    def uv2xy(u, v):
        return (u, v) if long_x else (v, u)
    # 暖簾の側が正面。樽は背後（暖簾と反対側）の角に置く
    noren = parts.get("Noren")
    front_is_vmin = True
    if noren is not None:
        nb = wb(noren)
        nc = (nb[2] + nb[3]) / 2 if long_x else (nb[0] + nb[1]) / 2
        front_is_vmin = nc < vc
    back_v = v1 + 0.55 if front_is_vmin else v0 - 0.55
    if "Crate" not in parts:
        cu = u0 + 0.75
        cx, cy = uv2xy(cu, vc)
        box(stem + "_Crate", cx, cy, top, 0.85, 0.85, 0.70, CRATE_MAT, fid)
        n_new += 1
    if "Goods" not in parts:
        gu = uc + 0.55
        gx, gy = uv2xy(gu, vc)
        ls, ss = (1.6, 1.3) if long_x else (1.3, 1.6)
        box(stem + "_Goods", gx, gy, top, ls, ss, 0.50,
            CLOTHS[idx % 3], fid)
        n_new += 1
    if "Barrel" not in parts:
        bu = u0 + 0.6
        bx, by = uv2xy(bu, back_v)
        barrel(stem + "_Barrel", bx, by, 0.36, 0.80, BARREL_MAT, fid)
        n_new += 1
print("MARKET_GOODS new=%d stalls=%d" % (n_new, len(stalls)), flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v70.blend")
print("SAVED_V70", flush=True)
