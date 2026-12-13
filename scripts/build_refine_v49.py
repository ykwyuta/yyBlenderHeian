"""本物の瓦の試験実装スクリプト（部品v35、モデルv49）

使い方：
    blender --background heian_daidairi_detail_v48.blend \
        --python build_refine_v49.py

モデルv48を開き、朝堂院の東3堂（CHD_E3）の屋根に、実際に
重ねた瓦を試験的に実装して heian_daidairi_detail_v49.blend
として保存する。確認画像つき。

内容（2026-11-29）：
- 利用者の問い「瓦をモデリングして本当に重ねるのは
  できない？」への試験実装。屋根は反りのある曲面だが
  素材ひとつで塗っただけで、瓦の筋がなかった
- 平瓦（反りのある板状）と丸瓦（半円筒）を1枚ずつ作り、
  屋根面の式（生成スクリプトと同じ smoothstep の断面＋
  隅の反り）に沿って、段ごとに少しずつ持ち上げながら
  重ねた。瓦は棟ごとに1つのメッシュへ結合した（個別の
  オブジェクトにはしない）。対象は東西の主斜面のみで、
  寄棟の隅の斜面は従来の面のまま
- まずは1棟で見た目と重さ（頂点数・ファイル増分）を
  確かめるための試験実装。全棟への展開は結果を見て決める
- 新規分は専用コレクション COL_31_ExteriorRefine27、
  evidence=schematic_prop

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
print("ROOF_MAT", mat.name, flush=True)
assert mat.name == "MAT_RoofTile", "not a tile roof"

rx0, rx1, ry0, ry1, rz0, rz1 = wbbox(roof)
cx, cy = (rx0 + rx1) / 2.0, (ry0 + ry1) / 2.0
W, D = rx1 - rx0, ry1 - ry0
eave_z = rz0 + 0.35          # メッシュ下端は垂れ（-0.35）
roof_h = rz1 - eave_z
short = min(W, D)
print("ROOF", W, D, eave_z, roof_h, flush=True)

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

def add_flat_tile(xc, yc, direction, lift):
    """平瓦：幅0.30・長さ0.34（平面投影）の反った板。
    direction=+1 は西斜面（+X が上り）、-1 は東斜面。"""
    base = len(verts)
    across = (-0.15, 0.0, 0.15)
    along = (-0.17, 0.17)
    for b in along:
        for a in across:
            x = xc + direction * b
            y = yc + a
            camber = 0.022 * (1.0 - (a / 0.15) ** 2)
            verts.append((x, y, surf_z(x, y) + camber + lift))
    # 上面2面＋下端の垂れ
    faces.append((base + 0, base + 1, base + 4, base + 3))
    faces.append((base + 1, base + 2, base + 5, base + 4))
    low = len(verts)
    for a in across:
        x = xc - direction * 0.17
        y = yc + a
        camber = 0.022 * (1.0 - (a / 0.15) ** 2)
        verts.append((x, y, surf_z(x, y) + camber + lift - 0.016))
    faces.append((low + 0, low + 1, base + 1, base + 0))
    faces.append((low + 1, low + 2, base + 2, base + 1))

import math
def add_round_tile(xc, yc, direction, lift):
    """丸瓦：半径0.062の半円筒、長さ0.34。"""
    base = len(verts)
    angs = [math.radians(a) for a in (12, 43, 74, 106, 137, 168)]
    for b in (-0.17, 0.17):
        for th in angs:
            a = 0.062 * math.cos(th)
            h = 0.062 * math.sin(th)
            x = (xc + direction * b)
            y = yc + a
            verts.append((x, y, surf_z(x, y) + h + lift))
    for i in range(len(angs) - 1):
        faces.append((base + i, base + i + 1,
                      base + len(angs) + i + 1, base + len(angs) + i))

TILE_W = 0.30     # 瓦の幅（柱間隔）
EXPO = 0.235      # 葺き足（段の間隔、平面投影）
n_flat = 0
n_round = 0
for side in (-1, 1):  # -1: 東斜面（-Xが上り）, +1: 西斜面
    eave_x = cx + side * (W / 2.0)
    r = 0
    while True:
        u = 0.19 + r * EXPO
        if u > W / 2.0 - 0.25:
            break
        xc = eave_x - side * u
        lift = 0.02 + r * 0.0012
        # 平瓦の列
        k = 0
        while True:
            yc = ry0 + 0.22 + k * TILE_W
            if yc > ry1 - 0.22:
                break
            # 寄棟の隅の斜面は除く（最も近い辺が東西の辺のときだけ）
            dxe = min(xc - rx0, rx1 - xc)
            dye = min(yc - ry0, ry1 - yc)
            if dxe <= dye + 0.01:
                add_flat_tile(xc, yc, side, lift)
                n_flat += 1
            k += 1
        # 丸瓦の列（平瓦の継ぎ目）
        k = 0
        while True:
            yc = ry0 + 0.22 + k * TILE_W - TILE_W / 2.0
            if yc > ry1 - 0.07:
                break
            if yc >= ry0 + 0.07:
                dxe = min(xc - rx0, rx1 - xc)
                dye = min(yc - ry0, ry1 - yc)
                if dxe <= dye + 0.01:
                    add_round_tile(xc, yc, side, lift + 0.006)
                    n_round += 1
            k += 1
        r += 1
print("TILES flat=%d round=%d verts=%d faces=%d" % (n_flat, n_round, len(verts), len(faces)), flush=True)

mesh = bpy.data.meshes.new(STEM + "_Tiles_mesh")
mesh.from_pydata(verts, [], faces)
mesh.update()
mesh.materials.append(mat)
obj = bpy.data.objects.new(STEM + "_Tiles", mesh)
obj["facility_id"] = roof.get("facility_id", "")
obj["evidence"] = "schematic_prop"
col.objects.link(obj)
print("TILE_OBJ_DONE", flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v49.blend")
print("SAVED_V49", flush=True)
