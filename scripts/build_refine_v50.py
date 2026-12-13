"""軽量版の瓦スクリプト（部品v36、モデルv50）

使い方：
    blender --background heian_daidairi_detail_v48.blend \
        --python build_refine_v50.py

モデルv48を開き、朝堂院の東3堂（CHD_E3）の屋根に軽量版の
瓦を実装して heian_daidairi_detail_v50.blend として保存
する。確認画像つき。

内容（2026-11-29）：
- 利用者の求め「外観は同じで、もっと軽いもの」への回答。
  部品v35の本物版（平瓦・丸瓦を1枚ずつ、頂点184,062）に
  対し、見た目を決める要素だけを残して軽くした：
  - 平瓦は段ごとに1本の帯にする（段の重なりと下端の
    垂れが作る影はそのまま残る。瓦1枚ごとの反りは捨てる）
  - 丸瓦は列ごとに1本の半円筒の帯にする（段ごとの継ぎ
    目は捨てる。筋の見え方は変わらない）
  - 帯はいずれも屋根面の式に沿って曲げる
- 対象は部品v35と同じ東3堂の東西の主斜面。重さと見た目を
  本物版（モデルv49）と比べるための試験実装
- 新規分は専用コレクション COL_31_ExteriorRefine27、
  evidence=schematic_prop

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

STEM = "CHD_E3"
roof = None
for o in bpy.data.objects:
    if base_name(o) == STEM + "_Roof":
        roof = o
        break
assert roof is not None, "roof not found"
mat = roof.data.materials[0]
assert mat.name == "MAT_RoofTile", "not a tile roof"

rx0, rx1, ry0, ry1, rz0, rz1 = wbbox(roof)
cx, cy = (rx0 + rx1) / 2.0, (ry0 + ry1) / 2.0
W, D = rx1 - rx0, ry1 - ry0
eave_z = rz0 + 0.35
roof_h = rz1 - eave_z
short = min(W, D)

def smoothstep(t):
    return t * t * (3.0 - 2.0 * t)

def surf_z(x, y):
    lx, ly = x - cx, y - cy
    t = min(W / 2.0 - abs(lx), D / 2.0 - abs(ly)) / (short / 2.0)
    t = max(0.0, min(1.0, t))
    corner = (abs(lx) / (W / 2.0)) * (abs(ly) / (D / 2.0))
    return eave_z + roof_h * smoothstep(t) + roof_h * 0.055 * corner * (1.0 - t)

col = bpy.data.collections.new("COL_31_ExteriorRefine27")
bpy.context.scene.collection.children.link(col)

verts = []
faces = []

TILE_W = 0.30
EXPO = 0.235
STEP_Y = 1.1     # 帯を屋根面に沿わせる刻み（沿軒方向）
STEP_U = 0.9     # 丸瓦の帯を屋根面に沿わせる刻み（勾配方向）

def strip_row(xc, direction, lift, u_center):
    """平瓦1段分：上端・下端・下端の垂れの3列で帯を作る。
    端は各列の勾配距離に応じた斜面の範囲に収める（隅で
    帯が隣の斜面にはみ出さないように）"""
    def span(d_row):
        return (ry0 + d_row + 0.05, ry1 - d_row - 0.05)
    lo, hi = span(u_center - 0.17)
    ys = []
    y = lo
    while y < hi:
        ys.append(y)
        y += STEP_Y
    ys.append(hi)
    rows_idx = []
    for dy, dz in ((0.17, 0.0), (-0.17, 0.0), (-0.17, -0.016)):
        l2, h2 = span(u_center - dy)
        idx = []
        for yy in ys:
            yc = max(l2, min(h2, yy))
            x = xc + direction * dy
            idx.append(len(verts))
            verts.append((x, yc, surf_z(x, yc) + lift + dz))
        rows_idx.append(idx)
    for a in range(2):
        for j in range(len(ys) - 1):
            faces.append((rows_idx[a][j], rows_idx[a][j + 1],
                          rows_idx[a + 1][j + 1], rows_idx[a + 1][j]))

def strip_round(yc, side, eave_x):
    """丸瓦1列分：半円筒の帯を勾配に沿って作る"""
    angs = [math.radians(a) for a in (12, 46, 90, 134, 168)]
    cols = []
    dye = min(yc - ry0, ry1 - yc)
    u = 0.19
    while u < W / 2.0 - 0.25 and u <= dye + 0.01:
        xc = eave_x - side * u
        r = round((u - 0.19) / EXPO)
        lift = 0.026 + r * 0.0012
        idx = []
        for th in angs:
            a = 0.062 * math.cos(th)
            h = 0.062 * math.sin(th)
            x, y = xc, yc + a
            idx.append(len(verts))
            verts.append((x, y, surf_z(x, y) + h + lift))
        cols.append(idx)
        u += STEP_U
    for c in range(len(cols) - 1):
        for i in range(len(angs) - 1):
            faces.append((cols[c][i], cols[c][i + 1],
                          cols[c + 1][i + 1], cols[c + 1][i]))

for side in (-1, 1):
    eave_x = cx + side * (W / 2.0)
    r = 0
    while True:
        u = 0.19 + r * EXPO
        if u > W / 2.0 - 0.25:
            break
        xc = eave_x - side * u
        lift = 0.02 + r * 0.0012
        strip_row(xc, side, lift, u)
        r += 1
    k = 0
    while True:
        yc = ry0 + 0.22 + k * TILE_W - TILE_W / 2.0
        if yc > ry1 - 0.07:
            break
        if yc >= ry0 + 0.07:
            strip_round(yc, side, eave_x)
        k += 1
print("LIGHT_TILES verts=%d faces=%d" % (len(verts), len(faces)), flush=True)

mesh = bpy.data.meshes.new(STEM + "_TilesLight_mesh")
mesh.from_pydata(verts, [], faces)
mesh.update()
mesh.materials.append(mat)
obj = bpy.data.objects.new(STEM + "_Tiles", mesh)
obj["facility_id"] = roof.get("facility_id", "")
obj["evidence"] = "schematic_prop"
col.objects.link(obj)
print("LIGHT_OBJ_DONE", flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v50.blend")
print("SAVED_V50", flush=True)
