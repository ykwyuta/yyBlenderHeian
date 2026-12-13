"""破風板と妻壁のスクリプト（部品v43、モデルv57）

使い方：
    blender --background heian_daidairi_detail_v56.blend \
        --python build_refine_v57.py

モデルv56を開き、切り妻の屋根の妻面を作り込んで
heian_daidairi_detail_v57.blend として保存する。

内容（2026-11-29）：
- 切り妻の妻面（三角形の面）はこれまで屋根と同じ素材の
  平らな面のままだった。妻面に白壁のパネルを張り、斜面
  の縁に沿って木の破風板を付けた
- 妻面の輪郭は既存の切り妻メッシュの端面（棟の軸に
  向いた面）の頂点からそのまま写し取った。破風板は
  輪郭の点を結ぶ角材で、屋根の反りの曲線に沿う
- 新規分は専用コレクション COL_37_ExteriorRefine33、
  evidence=schematic_prop（推定分はconjectural）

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
    return (min(p.x for p in pts), max(p.x for p in pts),
            min(p.y for p in pts), max(p.y for p in pts),
            min(p.z for p in pts), max(p.z for p in pts))

WOOD = bpy.data.materials["MAT_WoodDark"]
WHITE = bpy.data.materials["MAT_WhiteWall"]

col = bpy.data.collections.new("COL_37_ExteriorRefine33")
bpy.context.scene.collection.children.link(col)

def beam(verts_out, faces_out, p1, p2, axis_out, half_h=0.11, half_t=0.055):
    """YZ平面内の線分 p1->p2 に沿う角材（面外方向 axis_out に厚み）。"""
    d = p2 - p1
    L = d.length
    if L < 1e-6:
        return
    d.normalize()
    # 面内法線（YZ平面で d に直交）
    n = Vector((0.0, -d.z, d.y))
    if n.length < 1e-6:
        n = Vector((0.0, 1.0, 0.0))
    n.normalize()
    a = Vector((1.0, 0.0, 0.0)) if axis_out == "x" else Vector((0.0, 1.0, 0.0))
    idx = []
    for s in (p1, p2):
        for sn in (-1, 1):
            for sa in (-1, 1):
                v = s + n * (half_h * sn) + a * (half_t * sa)
                idx.append(len(verts_out))
                verts_out.append(tuple(v))
    faces_out.append((idx[0], idx[1], idx[3], idx[2]))
    faces_out.append((idx[4], idx[6], idx[7], idx[5]))
    faces_out.append((idx[0], idx[2], idx[6], idx[4]))
    faces_out.append((idx[1], idx[5], idx[7], idx[3]))
    faces_out.append((idx[2], idx[3], idx[7], idx[6]))
    faces_out.append((idx[0], idx[4], idx[5], idx[1]))

n_gable = 0
n_board = 0
n_panel = 0
total_v = 0
for o in list(bpy.data.objects):
    b = base_name(o)
    if not b.endswith("_RoofGable"):
        continue
    gx0, gx1, gy0, gy1, gz0, gz1 = wbbox(o)
    axis_x = (gx1 - gx0) >= (gy1 - gy0)  # 棟がX方向か
    if not axis_x:
        # 棟がY方向の切り妻は今回の対象外（生成器はX方向のみ）
        print("GABLE_SKIP_AXIS", o.name, flush=True)
        continue
    n_gable += 1
    stem = b[:-len("_RoofGable")]
    ev = "conjectural" if stem.startswith("CONJ_") else "schematic_prop"
    # 端面ポリゴン（法線が±X）を探す
    me = o.data
    mw = o.matrix_world
    caps = []
    for poly in me.polygons:
        nrm = mw.to_3x3() @ poly.normal
        if abs(nrm.x) > 0.9 and abs(nrm.y) < 0.3 and abs(nrm.z) < 0.3:
            pts = [mw @ me.vertices[i].co for i in poly.vertices]
            caps.append((nrm.x, pts))
    print("GABLE", o.name, "caps", len(caps), flush=True)
    for sgn, pts in caps:
        out = 1.0 if sgn > 0 else -1.0
        ex = (gx1 if out > 0 else gx0) + out * 0.045
        # 妻壁パネル（輪郭をそのまま使う）
        verts = [(ex, p.y, p.z) for p in pts]
        mesh = bpy.data.meshes.new(o.name + "_GableWall_mesh")
        mesh.from_pydata(verts, [], [tuple(range(len(verts)))])
        mesh.update()
        mesh.materials.append(WHITE)
        po = bpy.data.objects.new(o.name + "_GableWall", mesh)
        po["facility_id"] = o.get("facility_id", "")
        po["evidence"] = ev
        col.objects.link(po)
        n_panel += 1
        total_v += len(verts)
        # 破風板: 輪郭を最下点->頂点->最下点の2つの斜面に分けて角材を並べる
        apex = max(pts, key=lambda p: p.z)
        low_l = min(pts, key=lambda p: (p.y, p.z))
        low_r = max(pts, key=lambda p: (p.y, -p.z))
        chain_l = sorted([p for p in pts if p.y <= apex.y + 1e-6],
                         key=lambda p: p.y)
        chain_r = sorted([p for p in pts if p.y >= apex.y - 1e-6],
                         key=lambda p: -p.y)
        bv = []
        bf = []
        bx = ex + out * 0.05
        for chain in (chain_l, chain_r):
            # 各点を面内法線の逆向きに少し沈め、板の上端が
            # 屋根面から大きくはみ出さないようにする
            shifted = []
            for i, p in enumerate(chain):
                pa = chain[max(0, i - 1)]
                pb = chain[min(len(chain) - 1, i + 1)]
                d = Vector((0.0, pb.y - pa.y, pb.z - pa.z))
                if d.length < 1e-6:
                    d = Vector((0.0, 1.0, 0.0))
                d.normalize()
                n = Vector((0.0, -d.z, d.y))
                if n.z < 0:
                    n = -n
                shifted.append(Vector((bx, p.y, p.z)) - n * 0.05)
            for i in range(len(shifted) - 1):
                beam(bv, bf, shifted[i], shifted[i + 1], "x")
                n_board += 1
        if bv:
            bm = bpy.data.meshes.new(o.name + "_Barge_mesh")
            bm.from_pydata(bv, [], bf)
            bm.update()
            bm.materials.append(WOOD)
            bo = bpy.data.objects.new(o.name + "_Barge", bm)
            bo["facility_id"] = o.get("facility_id", "")
            bo["evidence"] = ev
            col.objects.link(bo)
            total_v += len(bv)
print("GABLES %d PANELS %d BOARD_SEGS %d VERTS %d"
      % (n_gable, n_panel, n_board, total_v), flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v57.blend")
print("SAVED_V57", flush=True)
