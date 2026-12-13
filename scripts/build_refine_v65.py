"""殿舎の内部の天井スクリプト（部品v51、モデルv65）

使い方：
    blender --background heian_daidairi_detail_v64.blend \
        --python build_refine_v65.py

モデルv64を開き、内部（床）を持つ殿舎に木の板天井を張り
heian_daidairi_detail_v65.blend として保存する。

内容（2026-12-03）：
- 内部のある殿舎は床と調度までできたが、天井がなく、室内から
  見上げると垂木と屋根裏がむき出しのままだった。平安宮の主要
  殿舎には板天井があったとみて、床のある殿舎に板天井を張る。
- 対象は内部の床（INT_*_Floor）188件のうち、壁の高さが
  3.2m以上の158件。壁の上端の少し下（上端-0.08m）に、床の
  平面範囲いっぱいの板（厚さ0.06m）を張り、板の継ぎ目を
  約0.9m間隔の細い帯（回廊の床板・部品v49と同じ表現）で入れる。
- 壁の高さ3.2m未満の倉庫・厩（大蔵省倉庫群・造酒司・左馬寮、
  30件）は対象外。倉庫は屋根裏まで吹き抜けがふさわしいため。
- 御帳台の天蓋や高御座など、天井より高い調度のある殿舎では
  天井を調度の上端+0.15mまで上げる（後宮12殿舎の御帳台、
  飛香舎、紫宸殿の高御座など）。ただし屋根裏の下端-0.1mを
  超える場合はその殿舎を対象外とする（今回は該当なし）。
- 天井は床ごとに1つのメッシュにまとめた
- 他の床にすっぽり含まれる副床（清涼殿の夜御殿の床）は対象外。
  同じ高さに天井を2枚張ると z-fighting で黒い斑が出るため
  （確認描画で実測し、修正した）
- 新規分は専用コレクション COL_45_ExteriorRefine41、
  evidence は床の evidence を継承する（schematic_interior /
  documented_interior、推定分は conjectural）

利用者の提案 docs/proposal/01_non-building-enrichment.md の
E1〜E10 には手をつけていない。
"""
import bpy
import re
from mathutils import Vector


def base_name(o):
    n = o.name
    return n.rsplit(".", 1)[0] if "." in n and n.rsplit(".", 1)[1].isdigit() else n


def wbbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (min(p.x for p in pts), max(p.x for p in pts),
            min(p.y for p in pts), max(p.y for p in pts),
            min(p.z for p in pts), max(p.z for p in pts))


WOOD = bpy.data.materials["MAT_WoodLight"]
DARK = bpy.data.materials["MAT_WoodDark"]

col = bpy.data.collections.new("COL_45_ExteriorRefine41")
bpy.context.scene.collection.children.link(col)

# 壁パネル（長押は除く）の上端を集める
walls = [(o.name, wbbox(o)) for o in bpy.data.objects
         if "_Wall" in o.name and "Nagaoshi" not in o.name]

# 室内の調度（天井より高いものがないか調べる用）。
# COL_90_Interior の全オブジェクトの bbox を前計算する。
# 小物は INT_ だけでなく PROP_ もあるため、名前では絞らない。
interior = []
for o in bpy.data.collections["COL_90_Interior"].objects:
    x0, x1, y0, y1, z0, z1 = wbbox(o)
    interior.append((o.name, x0, x1, y0, y1, z0, z1))

# 屋根の頂点（天井が屋根裏に当たらないか調べる用）
roof_verts = {}
for o in bpy.data.objects:
    if o.name.endswith("_Roof"):
        roof_verts[o.name] = [(o.matrix_world @ v.co) for v in o.data.vertices]

floors = [o for o in bpy.data.objects
          if o.name.startswith("INT_") and "Floor" in o.name]

SPECIAL = {
    "INT_DAIGOKU_Floor": "Daigokuden",
    "INT_CHOSHU_E_Floor": "CHD_CHOSHUDO_E",
    "INT_CHOSHU_W_Floor": "CHD_CHOSHUDO_W",
    "INT_CHUKAIN_SIDE_Floor": "CHUKAIN_Side",
    "INT_SHINGONIN_SIDE_Floor": "SHINGONIN_Side",
    "INT_SEIRYO_YoruFloor": "SEIRYO",
}


def token(flname):
    m = re.search(r"Floor", flname)
    return "_".join(flname[:m.start()].rstrip("_").split("_")[1:])


def add_box(verts, faces, mats, cx, cy, cz, sx, sy, sz, mi):
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    z0, z1 = cz - sz / 2, cz + sz / 2
    base = len(verts)
    verts.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                  (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    faces.extend([(base + 0, base + 1, base + 2, base + 3),
                  (base + 4, base + 7, base + 6, base + 5),
                  (base + 0, base + 4, base + 5, base + 1),
                  (base + 1, base + 5, base + 6, base + 2),
                  (base + 2, base + 6, base + 7, base + 3),
                  (base + 3, base + 7, base + 4, base + 0)])
    mats.extend([mi] * 6)


n_ceil = 0
n_joints = 0
total_v = 0
n_skip_low = 0
n_skip_roof = 0
n_skip_sub = 0
n_raised = 0
# 床の平面範囲を前計算し、他の床にすっぽり含まれる副床を調べる。
# （清涼殿の夜御殿の床：主床と同じ高さに天井を張ると
#  z-fighting で黒い斑が出る。確認描画で見つけたため除外する）
fb = {f.name: wbbox(f) for f in floors}


def host_floor(f):
    x0, x1, y0, y1 = fb[f.name][:4]
    for g in floors:
        if g is f:
            continue
        gx0, gx1, gy0, gy1 = fb[g.name][:4]
        if (gx0 <= x0 - 0.1 and gx1 >= x1 + 0.1
                and gy0 <= y0 - 0.1 and gy1 >= y1 + 0.1):
            return g.name
    return None


for f in floors:
    host = host_floor(f)
    if host is not None:
        print("SKIP sub-floor", f.name, "inside", host, flush=True)
        n_skip_sub += 1
        continue
    tok = SPECIAL.get(f.name, token(f.name))
    cands = [w[1][5] for w in walls if tok in w[0]]
    if not cands:
        print("SKIP no-wall", f.name, flush=True)
        continue
    top = max(cands)
    if top < 3.2:
        n_skip_low += 1
        continue
    fx0, fx1, fy0, fy1, fz0, fz1 = wbbox(f)
    if fx1 - fx0 < 0.5 or fy1 - fy0 < 0.5:
        print("SKIP tiny", f.name, flush=True)
        continue
    cz = top - 0.08
    # この床の範囲内にある調度の上端（床自体を除く）
    prop_top = None
    for (nm, ix0, ix1, iy0, iy1, iz0, iz1) in interior:
        if nm == f.name:
            continue
        cx = (ix0 + ix1) / 2
        cy = (iy0 + iy1) / 2
        if fx0 - 0.3 <= cx <= fx1 + 0.3 and fy0 - 0.3 <= cy <= fy1 + 0.3 and iz1 > fz1:
            if prop_top is None or iz1 > prop_top:
                prop_top = iz1
    if prop_top is not None and prop_top > cz - 0.1:
        cz = prop_top + 0.15
        n_raised += 1
    # 屋根裏の下端（この床の範囲内の屋根頂点の最小z）
    roof_min = None
    for rn, verts in roof_verts.items():
        if tok not in rn:
            continue
        for p in verts:
            if fx0 - 0.5 <= p.x <= fx1 + 0.5 and fy0 - 0.5 <= p.y <= fy1 + 0.5:
                if roof_min is None or p.z < roof_min:
                    roof_min = p.z
    if roof_min is not None and cz > roof_min - 0.1:
        print("SKIP roof-clash", f.name, "ceil", round(cz, 2),
              "roof", round(roof_min, 2), flush=True)
        n_skip_roof += 1
        continue
    # 天井板 + 継ぎ目（長い方向に約0.9m間隔）
    verts = []
    faces = []
    mats = []
    cx = (fx0 + fx1) / 2
    cy = (fy0 + fy1) / 2
    sx = fx1 - fx0
    sy = fy1 - fy0
    add_box(verts, faces, mats, cx, cy, cz, sx, sy, 0.06, 0)
    if sx >= sy:
        n = max(1, round(sx / 0.9))
        for k in range(1, n):
            jx = fx0 + sx * k / n
            add_box(verts, faces, mats, jx, cy, cz - 0.036, 0.02, sy, 0.012, 1)
            n_joints += 1
    else:
        n = max(1, round(sy / 0.9))
        for k in range(1, n):
            jy = fy0 + sy * k / n
            add_box(verts, faces, mats, cx, jy, cz - 0.036, sx, 0.02, 0.012, 1)
            n_joints += 1
    mesh = bpy.data.meshes.new(f.name + "_Ceiling_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for p in mesh.polygons:
        p.material_index = mats[p.index]
    mesh.materials.append(WOOD)
    mesh.materials.append(DARK)
    obj = bpy.data.objects.new(f.name + "_Ceiling", mesh)
    ev = f.get("evidence", "schematic_interior")
    if "CONJ" in f.name:
        ev = "conjectural"
    obj["evidence"] = ev
    fid = f.get("facility_id", tok)
    obj["facility_id"] = fid
    col.objects.link(obj)
    total_v += len(verts)
    n_ceil += 1

print("CEILINGS %d JOINTS %d VERTS %d RAISED %d SKIP_LOW %d SKIP_ROOF %d SKIP_SUB %d"
      % (n_ceil, n_joints, total_v, n_raised, n_skip_low, n_skip_roof,
         n_skip_sub),
      flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v65.blend")
print("SAVED_V65", flush=True)
