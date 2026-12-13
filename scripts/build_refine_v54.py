"""檜皮葺の層スクリプト（部品v40、モデルv54）

使い方：
    blender --background heian_daidairi_detail_v53.blend \
        --python build_refine_v54.py

モデルv53を開き、檜皮葺の屋根に檜皮の層の帯を展開して
heian_daidairi_detail_v54.blend として保存する。

内容（2026-11-29）：
- 瓦屋根に瓦の筋を入れたのに続き、檜皮葺の屋根（内裏の
  殿舎など）にも表面の作り込みをした。檜皮は薄い皮を
  段々に重ねる葺き方なので、段ごとの帯を屋根面に沿って
  敷き、段の境目に影が出るようにした
- 帯は1段おきに少し濃い色の檜皮素材を当て、層の重なり
  が見分けられるようにした（新規素材 MAT_HiwadaBarkDark）
- 配置と高さの決め方は瓦と同じ（生成式で配置し、高さは
  屋根メッシュへのレイキャストで実測。帯の端は寄棟の隅
  に合わせる）
- 新規分は専用コレクション COL_34_ExteriorRefine30、
  evidence=schematic_prop（推定分はconjectural）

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

def smoothstep(t):
    return t * t * (3.0 - 2.0 * t)

def make_mat(name, rgb, roughness=0.95):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
    return m

MAT_DARK = make_mat("MAT_HiwadaBarkDark", (0.33, 0.22, 0.12))

col = bpy.data.collections.new("COL_34_ExteriorRefine30")
bpy.context.scene.collection.children.link(col)

EXPO_H = 0.26

def bark_roof(roof, stem):
    mat = roof.data.materials[0]
    rx0, rx1, ry0, ry1, rz0, rz1 = wbbox(roof)
    cx, cy = (rx0 + rx1) / 2.0, (ry0 + ry1) / 2.0
    W, D = rx1 - rx0, ry1 - ry0
    if min(W, D) < 3.6:
        return None
    verts_w = [roof.matrix_world @ v.co for v in roof.data.vertices]
    stride = max(1, len(verts_w) // 80)
    sample = verts_w[::stride]
    eave_z_h = rz0 + 0.35
    rh_h = rz1 - eave_z_h
    sh_h = min(W, D)

    def hip_base(x, y):
        lx, ly = x - cx, y - cy
        t = min(W / 2.0 - abs(lx), D / 2.0 - abs(ly)) / (sh_h / 2.0)
        t = max(0.0, min(1.0, t))
        return eave_z_h + rh_h * smoothstep(t), t, lx, ly

    num = 0.0
    den = 0.0
    for v in sample:
        if v.z > eave_z_h + 0.1:
            b, t, lx, ly = hip_base(v.x, v.y)
            k = rh_h * (abs(lx) / (W / 2.0)) * (abs(ly) / (D / 2.0)) * (1.0 - t)
            num += (v.z - b) * k
            den += k * k
    cf = num / den if den > 1e-9 else 0.055

    def hip_z(x, y):
        b, t, lx, ly = hip_base(x, y)
        return b + rh_h * cf * (abs(lx) / (W / 2.0)) * (abs(ly) / (D / 2.0)) * (1.0 - t)

    def gable_z(axis):
        eave_z = rz0
        rh = rz1 - eave_z
        def f(x, y):
            ly = (y - cy) if axis == "x" else (x - cx)
            dd = D if axis == "x" else W
            t = 1.0 - abs(ly) / (dd / 2.0)
            t = max(0.0, min(1.0, t))
            return eave_z + rh * smoothstep(t)
        return f

    def p95_err(f, zmin):
        errs = []
        for v in sample:
            if v.z > zmin:
                errs.append(abs(f(v.x, v.y) - v.z))
        if len(errs) < 5:
            return 999.0
        errs.sort()
        return errs[int(len(errs) * 0.95)]

    model = None
    if p95_err(hip_z, rz0 + 0.45) < 0.20:
        model = ("hip", hip_z)
    elif p95_err(gable_z("x"), rz0 + 0.1) < 0.20:
        model = ("gx", gable_z("x"))
    elif p95_err(gable_z("y"), rz0 + 0.1) < 0.20:
        model = ("gy", gable_z("y"))
    if model is None:
        return None
    kind, analytic = model

    polys = [tuple(p.vertices) for p in roof.data.polygons]
    tree = BVHTree.FromPolygons([tuple(v) for v in verts_w], polys)
    ztop = rz1 + 5.0

    def surf(x, y):
        loc, nrm, idx, dist = tree.ray_cast((x, y, ztop), (0.0, 0.0, -1.0))
        if loc is not None:
            return loc.z
        return analytic(x, y)

    verts = []
    faces = []
    face_mat = []   # 面ごとの素材番号（帯の段の偶奇）

    def strip_row(P, lift, ss, clamp_s, parity):
        rows_idx = []
        for du, dz in ((0.13, 0.0), (-0.13, 0.0), (-0.13, -0.010)):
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
                face_mat.append(parity)

    def build_slope(axis, side):
        if axis == "x":
            eave = cx + side * (W / 2.0)
            run = W
            smin, smax = ry0, ry1
            def P(s, u, eave=eave, side=side):
                return (eave - side * u, s)
        else:
            eave = cy + side * (D / 2.0)
            run = D
            smin, smax = rx0, rx1
            def P(s, u, eave=eave, side=side):
                return (s, eave - side * u)
        step_y = 1.5 if (smax - smin) > 34 else 1.1
        r = 0
        while True:
            u = 0.16 + r * EXPO_H
            if u > run / 2.0 - 0.22:
                break
            lift = 0.006 + r * 0.0004
            if kind == "hip":
                def span_at(uu):
                    return (smin + uu + 0.05, smax - uu - 0.05)
            else:
                def span_at(uu):
                    return (smin + 0.05, smax - 0.05)
            s0, s1 = span_at(u - 0.13)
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
                strip_row(Prow, lift, ss, clamp_s, r % 2)
            r += 1

    if kind == "hip":
        if W < D - 0.5:
            axes = ("x",)
        elif D < W - 0.5:
            axes = ("y",)
        else:
            axes = ("x", "y")
    elif kind == "gx":
        axes = ("y",)
    else:
        axes = ("x",)
    for axis in axes:
        for side in (-1, 1):
            build_slope(axis, side)

    if not faces:
        return None
    mesh = bpy.data.meshes.new(roof.name + "_Bark_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    mesh.materials.append(MAT_DARK)
    for i, p in enumerate(mesh.polygons):
        p.material_index = face_mat[i]
    obj = bpy.data.objects.new(roof.name + "_Bark", mesh)
    obj["facility_id"] = roof.get("facility_id", "")
    obj["evidence"] = "conjectural" if stem.startswith("CONJ_") else "schematic_prop"
    col.objects.link(obj)
    return len(verts)

done = set()
for o in bpy.data.objects:
    b = base_name(o)
    if b.endswith("_Bark"):
        done.add(b[:-5])

targets = []
for o in bpy.data.objects:
    b = base_name(o)
    stem = None
    for suf in ("_RoofGable", "_Roof1", "_Roof2", "_Roof"):
        if b.endswith(suf):
            stem = b[:-len(suf)]
            break
    if stem is None or "KAIRO" in b:
        continue
    if o.users_collection and o.users_collection[0].name.startswith("COL_70"):
        continue
    if b in done:
        continue
    if not hasattr(o.data, "materials") or not o.data.materials:
        continue
    if o.data.materials[0].name != "MAT_HiwadaBark":
        continue
    targets.append((stem, o))
print("TARGETS", len(targets), flush=True)

n_ok = 0
total = 0
skipped = []
for stem, roof in targets:
    v = bark_roof(roof, stem)
    if v is None:
        skipped.append(base_name(roof))
    else:
        n_ok += 1
        total += v
print("DONE %d SKIPPED %d VERTS %d" % (n_ok, len(skipped), total), flush=True)
print("SKIPPED_LIST", skipped[:20], flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v54.blend")
print("SAVED_V54", flush=True)
