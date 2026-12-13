"""五重塔の高欄と扉のスクリプト（部品v54、モデルv68）

使い方：
    blender --background heian_daidairi_detail_v67.blend \
        --python build_refine_v68.py

モデルv67を開き、東寺・西寺の五重塔に高欄と扉を付けて
heian_daidairi_detail_v68.blend として保存する。

内容（2026-12-03）：
- 五重塔は白い芯柱の箱に屋根の板を5段重ねただけの姿で、
  各層の縁に高欄がなく、扉もなかった。各層の屋根の板
  の上に、芯柱のまわりを朱の高欄で囲んだ（地上の層を
  除く4層）。地上の層の南面には木の扉を付けた
- 寸法は塔の実測から決めた（芯柱の断面、高欄の位置は
  屋根の板の上面）。東寺・西寺の両塔に同じ作り
- 新規分は専用コレクション COL_48_ExteriorRefine44、
  evidence=procedural_city

利用者の提案 docs/proposal/01_non-building-enrichment.md の
E1〜E10 には手をつけていない。
"""
import bpy
from mathutils import Vector

col = bpy.data.collections.new("COL_48_ExteriorRefine44")
bpy.context.scene.collection.children.link(col)

VERM = bpy.data.materials["MAT_Vermilion"]
WOOD = bpy.data.materials["MAT_WoodDark"]

def base_name(o):
    n = o.name
    return n.rsplit(".", 1)[0] if "." in n and n.rsplit(".", 1)[1].isdigit() else n

def wbbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (min(p.x for p in pts), max(p.x for p in pts),
            min(p.y for p in pts), max(p.y for p in pts),
            min(p.z for p in pts), max(p.z for p in pts))

def mk_box(name, cx, cy, cz, sx, sy, sz, mat, fid):
    verts = [(cx - sx / 2, cy - sy / 2, cz - sz / 2),
             (cx + sx / 2, cy - sy / 2, cz - sz / 2),
             (cx + sx / 2, cy + sy / 2, cz - sz / 2),
             (cx - sx / 2, cy + sy / 2, cz - sz / 2),
             (cx - sx / 2, cy - sy / 2, cz + sz / 2),
             (cx + sx / 2, cy - sy / 2, cz + sz / 2),
             (cx + sx / 2, cy + sy / 2, cz + sz / 2),
             (cx - sx / 2, cy + sy / 2, cz + sz / 2)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
             (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    o = bpy.data.objects.new(name, mesh)
    o["facility_id"] = fid
    o["evidence"] = "procedural_city"
    col.objects.link(o)
    return o

n_rail = 0
n_door = 0
for core in list(bpy.data.objects):
    b = base_name(core)
    if not b.startswith("LM_") or not b.endswith("_Pagoda_Core"):
        continue
    stem = b[: -len("_Pagoda_Core")]
    fid = core.get("facility_id", "")
    cx0, cx1, cy0, cy1, cz0, cz1 = wbbox(core)
    # 各層の屋根の板の上面
    slabs = []
    for o in bpy.data.objects:
        ob = base_name(o)
        if ob.startswith(stem + "_Pagoda_Tier") and "_Tiles" not in ob:
            slabs.append(wbbox(o))
    slabs.sort(key=lambda s: s[4])
    # 地上の層を除く4層に高欄（屋根の板の上に、芯柱のまわりを囲む）
    # 高欄の輪は芯柱の外側に回す（内側にすると芯柱の箱に埋もれて
    # 見えなくなる。初版は内側で作ってしまい、描画で確認して直した）
    out = 0.15
    for k, s in enumerate(slabs[:-1]):
        ztop = s[5]
        x0, x1 = cx0 - out, cx1 + out
        y0, y1 = cy0 - out, cy1 + out
        # 柱（四辺、約1.15m間隔）
        def posts(xa, ya, xb, yb):
            n = max(2, int(((xb - xa) + (yb - ya)) / 1.15) + 1)
            for i in range(n):
                t = i / (n - 1)
                px = xa + (xb - xa) * t
                py = ya + (yb - ya) * t
                mk_box("%s_Pagoda_Rail%d_Post" % (stem, k),
                       px, py, ztop + 0.38, 0.09, 0.09, 0.76, VERM, fid)
        posts(x0, y0, x1, y0)
        posts(x0, y1, x1, y1)
        posts(x0, y0, x0, y1)
        posts(x1, y0, x1, y1)
        # 上桟と中桟
        for zz, hh in ((ztop + 0.78, 0.09), (ztop + 0.42, 0.07)):
            mk_box("%s_Pagoda_Rail%d_Top" % (stem, k),
                   (x0 + x1) / 2, y0, zz, (x1 - x0) + 0.09, 0.09, hh, VERM, fid)
            mk_box("%s_Pagoda_Rail%d_Top" % (stem, k),
                   (x0 + x1) / 2, y1, zz, (x1 - x0) + 0.09, 0.09, hh, VERM, fid)
            mk_box("%s_Pagoda_Rail%d_Top" % (stem, k),
                   x0, (y0 + y1) / 2, zz, 0.09, (y1 - y0) + 0.09, hh, VERM, fid)
            mk_box("%s_Pagoda_Rail%d_Top" % (stem, k),
                   x1, (y0 + y1) / 2, zz, 0.09, (y1 - y0) + 0.09, hh, VERM, fid)
        n_rail += 1
    # 地上の層の南面に扉（南は y が小さい側）
    cy_mid = (cy0 + cy1) / 2
    mk_box("%s_Pagoda_Door" % stem, (cx0 + cx1) / 2, cy0 - 0.05, 1.35,
           1.5, 0.10, 2.7, WOOD, fid)
    mk_box("%s_Pagoda_DoorFrame" % stem, (cx0 + cx1) / 2, cy0 - 0.06, 2.85,
           1.8, 0.08, 0.12, WOOD, fid)
    n_door += 1
    print("PAGODA %s slabs %d core %.1fx%.1f" % (stem, len(slabs), cx1 - cx0, cy1 - cy0), flush=True)
print("RAILS %d DOORS %d" % (n_rail, n_door), flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v68.blend")
print("SAVED_V68", flush=True)
