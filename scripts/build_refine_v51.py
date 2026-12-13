"""軽量版の瓦の全棟展開スクリプト（部品v37、モデルv51）

使い方：
    blender --background heian_daidairi_detail_v50.blend \
        --python build_refine_v51.py

モデルv50を開き、大内裏とランドマークの瓦屋根すべてに
軽量版の瓦（部品v36）を展開して
heian_daidairi_detail_v51.blend として保存する。確認画像
つき。

内容（2026-11-29）：
- 利用者が「軽量版を全棟に広げる」を選択したため、部品v36
  の軽量版（平瓦は段ごとの帯、丸瓦は列ごとの帯）を、瓦素材
  （MAT_RoofTile）と緑釉瓦（MAT_RoofGreenGlaze）の屋根
  すべてに展開した。市街の屋根と回廊の屋根は対象外
- 屋根ごとに、生成時の面の式で配置（段と列の位置）を
  決め、高さは屋根メッシュへのレイキャストで実測した
  （生成時期により断面の式が少し違う屋根があるため）。
  寄棟か切妻かの判定は式の当てはまりで⾏い、どちらにも
  合わない屋根は飛ばして数を報告する
- 東3堂（CHD_E3）は部品v36で実施済みのため対象外
- 新規分は専用コレクション COL_32_ExteriorRefine28、
  evidence=schematic_prop（推定レイヤーの建物は
  conjectural）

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

col = bpy.data.collections.new("COL_32_ExteriorRefine28")
bpy.context.scene.collection.children.link(col)

TILE_W = 0.30
EXPO = 0.235

def tile_roof(roof, stem):
    """1つの屋根に軽量版の瓦を作り、頂点数を返す。式に合わ
    なければ None。"""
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

    # 隅の反りの係数を屋根ごとに最小二乗で合わせる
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

    # 高さは屋根メッシュへのレイキャストで実測する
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

    def strip_row(P, lift, ss, clamp_s):
        rows_idx = []
        for du, dz in ((0.17, 0.0), (-0.17, 0.0), (-0.17, -0.016)):
            idx = []
            for s in ss:
                idx.append(len(verts))
                px, py = P(clamp_s(s, du), du)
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

    def build_slope(axis, side):
        # axis="x": 斜面は ±X を向く。P(s, u) -> (x, y)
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
            u = 0.19 + r * EXPO
            if u > run / 2.0 - 0.25:
                break
            lift = 0.02 + r * 0.0012
            if kind == "hip":
                def span_at(uu):
                    return (smin + uu + 0.05, smax - uu - 0.05)
            else:
                def span_at(uu):
                    return (smin + 0.05, smax - 0.05)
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
                if kind == "hip":
                    dye = min(s_fix - smin, smax - s_fix)
                    u_max = min(run / 2.0 - 0.25, dye + 0.01)
                else:
                    u_max = run / 2.0 - 0.25
                if u_max > 0.3:
                    def Pr(s, u, P=P):
                        return P(s, u)
                    strip_round(Pr, s_fix, u_max)
            k += 1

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
    mesh = bpy.data.meshes.new(roof.name + "_Tiles_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(roof.name + "_Tiles", mesh)
    obj["facility_id"] = roof.get("facility_id", "")
    obj["evidence"] = "conjectural" if stem.startswith("CONJ_") else "schematic_prop"
    col.objects.link(obj)
    return len(verts)

# ------------------------------------------------------------ 対象の抽出
done_stems = set()
for o in bpy.data.objects:
    b = base_name(o)
    if b.endswith("_Tiles"):
        done_stems.add(b[:-6])

targets = []
skipped_names = []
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
    if not hasattr(o.data, "materials") or not o.data.materials:
        continue
    if o.data.materials[0].name not in ("MAT_RoofTile", "MAT_RoofGreenGlaze"):
        continue
    if stem in done_stems:
        continue
    targets.append((stem, o))
print("TARGETS", len(targets), flush=True)

n_ok = 0
total_verts = 0
for stem, roof in targets:
    v = tile_roof(roof, stem)
    if v is None:
        skipped_names.append(base_name(roof))
    else:
        n_ok += 1
        total_verts += v
print("TILED %d SKIPPED %d VERTS %d" % (n_ok, len(skipped_names), total_verts), flush=True)
print("SKIPPED_LIST", skipped_names[:20], flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v51.blend")
print("SAVED_V51", flush=True)
