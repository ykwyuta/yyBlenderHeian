"""切り妻の斜面の線を消すスクリプト（部品v44、モデルv58）

使い方：
    blender --background heian_daidairi_detail_v57.blend \
        --python build_refine_v58.py

モデルv57を開き、切り妻の斜面に見えるかすかな線を消して
heian_daidairi_detail_v58.blend として保存する。

内容（2026-11-30）：
- 切り妻の斜面では、元の屋根メッシュの面の境目（断面の
  折れ目）で葺き材の帯が面に沈み、境目に沿ってかすかな
  線が見えた（モデルv54で報告した残件。陰影はもともと
  滑らかで、原因は帯と面の折れ目の位置ずれだった）
- 切り妻5棟（大極殿・豊楽殿・紫宸殿・清涼殿・仁寿殿）に
  ついて、折れ目の位置に屋根と同じ素材の細い帯を沿わせ
  て線を隠した。折れ目の位置は切り妻メッシュの端面の
  輪郭から読み取り、高さは屋根へのレイキャストで実測
  した
- 新規分は専用コレクション COL_38_ExteriorRefine34、
  evidence=schematic_prop

利用者の提案 docs/proposal/01_non-building-enrichment.md の
E1〜E10 には手をつけていない。
"""
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def base_name(o):
    n = o.name
    return n.rsplit(".", 1)[0] if "." in n and n.rsplit(".", 1)[1].isdigit() else n

def wbbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (min(p.x for p in pts), max(p.x for p in pts),
            min(p.y for p in pts), max(p.y for p in pts),
            min(p.z for p in pts), max(p.z for p in pts))

col = bpy.data.collections.new("COL_38_ExteriorRefine34")
bpy.context.scene.collection.children.link(col)
deps = bpy.context.evaluated_depsgraph_get()

def profile_at(chain, s):
    """弧長 s における (y, z) を輪郭の折れ線から補間する。"""
    acc = 0.0
    for i in range(len(chain) - 1):
        seg = (chain[i + 1] - chain[i]).length
        if acc + seg >= s:
            t = 0.0 if seg < 1e-9 else (s - acc) / seg
            p = chain[i] + (chain[i + 1] - chain[i]) * t
            return p.y, p.z
        acc += seg
    p = chain[-1]
    return p.y, p.z

n_obj = 0
n_band = 0
total_v = 0
for o in list(bpy.data.objects):
    b = base_name(o)
    if not b.endswith("_RoofGable"):
        continue
    # この切り妻の葺き材オブジェクト（素材の参照元）
    strip = None
    for suf in ("_Tiles", "_Bark"):
        cand = bpy.data.objects.get(b + suf)
        if cand is not None:
            strip = cand
            break
    if strip is None or not strip.data.materials:
        print("KINK_SKIP_NOSTRIP", o.name, flush=True)
        continue
    mat = strip.data.materials[0]
    gx0, gx1, gy0, gy1, gz0, gz1 = wbbox(o)
    # 端面の輪郭（±Xの面）から2つの斜面の折れ線を作る
    me = o.data
    mw = o.matrix_world
    cap = None
    for poly in me.polygons:
        nrm = mw.to_3x3() @ poly.normal
        if abs(nrm.x) > 0.9:
            cap = [mw @ me.vertices[i].co for i in poly.vertices]
            break
    if cap is None:
        print("KINK_SKIP_NOCAP", o.name, flush=True)
        continue
    apex = max(cap, key=lambda p: p.z)
    chain_l = sorted([p for p in cap if p.y <= apex.y + 1e-6],
                     key=lambda p: p.y)
    chain_r = sorted([p for p in cap if p.y >= apex.y - 1e-6],
                     key=lambda p: -p.y)
    # chain_l は下端->頂点の順に直す（y昇順＝下端が小さい側とは限らないため弧長順）
    def to_arc(chain):
        pts = []
        acc = 0.0
        for i, p in enumerate(chain):
            if i > 0:
                acc += (p - chain[i - 1]).length
            pts.append((acc, p))
        return pts
    bvh = BVHTree.FromObject(o, deps)
    verts = []
    faces = []
    bands_here = 0
    for chain in (chain_l, chain_r):
        arc = to_arc(chain)
        total_len = arc[-1][0]
        for ai in range(1, len(arc) - 1):
            s_k = arc[ai][0]
            rows = []
            for s in (s_k - 0.055, s_k + 0.055):
                row = []
                nx = max(2, int((gx1 - gx0) / 1.5) + 1)
                for i in range(nx):
                    x = gx0 + 0.02 + (gx1 - gx0 - 0.04) * i / (nx - 1)
                    y, z = profile_at(chain, s)
                    hit = bvh.ray_cast(Vector((x, y, z + 2.0)),
                                       Vector((0, 0, -1)))
                    zz = (hit[0].z if hit[0] is not None else z) + 0.012
                    row.append(len(verts))
                    verts.append((x, y, zz))
                rows.append(row)
            for i in range(len(rows[0]) - 1):
                faces.append((rows[0][i], rows[0][i + 1],
                              rows[1][i + 1], rows[1][i]))
            bands_here += 1
    if not faces:
        continue
    mesh = bpy.data.meshes.new(o.name + "_KinkBand_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(o.name + "_KinkBand", mesh)
    obj["facility_id"] = o.get("facility_id", "")
    obj["evidence"] = "schematic_prop"
    col.objects.link(obj)
    n_obj += 1
    n_band += bands_here
    total_v += len(verts)
    print("KINK %s bands %d" % (o.name, bands_here), flush=True)
print("GABLES %d BANDS %d VERTS %d" % (n_obj, n_band, total_v), flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v58.blend")
print("SAVED_V58", flush=True)
