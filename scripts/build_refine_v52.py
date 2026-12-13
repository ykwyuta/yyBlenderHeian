"""大極殿の下層屋根への瓦追加スクリプト（部品v38、モデルv52）

使い方：
    blender --background heian_daidairi_detail_v51.blend \
        --python build_refine_v52.py

モデルv51を開き、部品v37で唯一残った大極殿の下層屋根
（CHD_Daigokuden_Roof）に軽量版の瓦を追加して
heian_daidairi_detail_v52.blend として保存する。

経緯（2026-11-29）：
- 大極殿の下層屋根は隅の反りの形が生成式と違い、部品v37
  の判定で外れた。配置（段と列）は寄棟として決め、高さは
  屋根メッシュへのレイキャストで実測する方式は同じ
- 斜面は南北（棟は東西）。瓦は緑釉瓦の素材を引き継ぐ
- 追加分は部品v37と同じコレクション COL_32_ExteriorRefine28、
  evidence=schematic_prop

利用者の提案 docs/proposal/01_non-building-enrichment.md の
E1〜E10 には手をつけていない。
"""
import bpy
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def base_name(o):
    n = o.name
    return n.rsplit(".", 1)[0] if "." in n and n.rsplit(".", 1)[1].isdigit() else n

def wbbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

roof = None
for o in bpy.data.objects:
    if base_name(o) == "CHD_Daigokuden_Roof":
        roof = o
        break
assert roof is not None
mat = roof.data.materials[0]
rx0, rx1, ry0, ry1, rz0, rz1 = wbbox(roof)
cx, cy = (rx0 + rx1) / 2.0, (ry0 + ry1) / 2.0
W, D = rx1 - rx0, ry1 - ry0

verts_w = [roof.matrix_world @ v.co for v in roof.data.vertices]
polys = [tuple(p.vertices) for p in roof.data.polygons]
tree = BVHTree.FromPolygons([tuple(v) for v in verts_w], polys)
ztop = rz1 + 5.0

def surf(x, y):
    loc, nrm, idx, dist = tree.ray_cast((x, y, ztop), (0.0, 0.0, -1.0))
    assert loc is not None, "ray missed at %s %s" % (x, y)
    return loc.z

col = None
for c in bpy.data.collections:
    if c.name == "COL_32_ExteriorRefine28":
        col = c
        break
if col is None:
    col = bpy.data.collections.new("COL_32_ExteriorRefine28")
    bpy.context.scene.collection.children.link(col)

TILE_W = 0.30
EXPO = 0.235
verts = []
faces = []

def strip_row(P, lift, ss, clamp_s):
    rows_idx = []
    for du, dz in ((0.17, 0.0), (-0.17, 0.0), (-0.17, -0.016)):
        idx = []
        for s in ss:
            px, py = P(clamp_s(s, du), du)
            idx.append(len(verts))
            verts.append((px, py, surf(px, py) + lift + dz))
        rows_idx.append(idx)
    for a in range(2):
        for j in range(len(ss) - 1):
            faces.append((rows_idx[a][j], rows_idx[a][j + 1],
                          rows_idx[a + 1][j + 1], rows_idx[a + 1][j]))

def strip_round(P, s_fix, u_max):
    angs = [math.radians(a) for a in (12, 46, 90, 134, 168)]
    cols = []
    u = 0.19
    while u <= u_max:
        r = round((u - 0.19) / EXPO)
        lift = 0.026 + r * 0.0012
        idx = []
        for th in angs:
            a = 0.062 * math.cos(th)
            h = 0.062 * math.sin(th)
            px, py = P(s_fix + a, u)
            idx.append(len(verts))
            verts.append((px, py, surf(px, py) + h + lift))
        cols.append(idx)
        u += 0.9
    for c in range(len(cols) - 1):
        for i in range(len(angs) - 1):
            faces.append((cols[c][i], cols[c][i + 1],
                          cols[c + 1][i + 1], cols[c + 1][i]))

# 斜面は南北を向く（axis="y"）
for side in (-1, 1):
    eave = cy + side * (D / 2.0)
    run = D
    smin, smax = rx0, rx1
    def P(s, u, eave=eave, side=side):
        return (s, eave - side * u)
    step_y = 1.5
    r = 0
    while True:
        u = 0.19 + r * EXPO
        if u > run / 2.0 - 0.25:
            break
        lift = 0.02 + r * 0.0012
        def span_at(uu):
            return (smin + uu + 0.05, smax - uu - 0.05)
        s0, s1 = span_at(u - 0.17)
        if s1 - s0 > 0.4:
            ss = []
            s = s0
            while s < s1:
                ss.append(s)
                s += step_y
            ss.append(s1)
            def clamp_s(s, du, span_at=span_at, u=u):
                lo, hi = span_at(u + du)
                return max(lo, min(hi, s))
            def Prow(s, du, P=P, u=u):
                return P(s, u + du)
            strip_row(Prow, lift, ss, clamp_s)
        r += 1
    k = 0
    while True:
        s_fix = smin + 0.22 + k * TILE_W - TILE_W / 2.0
        if s_fix > smax - 0.07:
            break
        if s_fix >= smin + 0.07:
            dye = min(s_fix - smin, smax - s_fix)
            u_max = min(run / 2.0 - 0.25, dye + 0.01)
            if u_max > 0.3:
                def Pr(s, u, P=P):
                    return P(s, u)
                strip_round(Pr, s_fix, u_max)
        k += 1
print("DAIGOKUDEN_TILES verts=%d faces=%d" % (len(verts), len(faces)), flush=True)

mesh = bpy.data.meshes.new(roof.name + "_Tiles_mesh")
mesh.from_pydata(verts, [], faces)
mesh.update()
mesh.materials.append(mat)
obj = bpy.data.objects.new(roof.name + "_Tiles", mesh)
obj["facility_id"] = roof.get("facility_id", "")
obj["evidence"] = "schematic_prop"
col.objects.link(obj)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v52.blend")
print("SAVED_V52", flush=True)
