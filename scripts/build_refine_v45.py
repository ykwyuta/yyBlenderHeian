"""殿舎の簾スクリプト（部品v31、モデルv45）

使い方：
    blender --background heian_daidairi_detail_v44.blend \
        --python build_refine_v45.py

モデルv44を開き、内裏と後宮の殿舎15棟の南面に簾を足して
heian_daidairi_detail_v45.blend として保存する。確認画像つき。

内容（2026-11-26）：
- 内裏の正殿3棟（紫宸殿・清涼殿・仁寿殿）と後宮12殿舎の
  南面は、扉と窓のある壁面のままだった。縁側の外側の縁に
  沿って、柱間ごとに簾を掛けた。簾は細い横桟8段で組み、
  上に掛け桟、下に重し桟を付けた
- 中央の扉の間は出入りのため開けた（紫宸殿は南面に扉が
  ないため全面に掛けた）
- 新規分は専用コレクション COL_27_ExteriorRefine23、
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

col = bpy.data.collections.new("COL_27_ExteriorRefine23")
bpy.context.scene.collection.children.link(col)

_cubes = {}
def fbox(name, loc, dims, mat, fid=""):
    key = mat.name if mat else "None"
    mesh = _cubes.get(key)
    if mesh is None:
        mesh = bpy.data.meshes.new("Refine45Cube_" + key)
        mesh.from_pydata(
            [(-.5, -.5, -.5), (.5, -.5, -.5), (.5, .5, -.5), (-.5, .5, -.5),
             (-.5, -.5, .5), (.5, -.5, .5), (.5, .5, .5), (-.5, .5, .5)],
            [],
            [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2),
             (2, 6, 7, 3), (3, 7, 4, 0)])
        mesh.update()
        if mat:
            mesh.materials.append(mat)
        _cubes[key] = mesh
    ob = bpy.data.objects.new(name, mesh)
    ob.location = loc
    ob.scale = dims
    if fid:
        ob["facility_id"] = fid
    ob["evidence"] = "schematic_prop"
    col.objects.link(ob)
    return ob

# 簾の素材は竹の色で新規に作る（既存の MAT_Curtain は帳用の
# 桃色で、簾には合わないため使わない）
CURTAIN = bpy.data.materials.get("MAT_Bamboo")
if CURTAIN is None:
    CURTAIN = bpy.data.materials.new("MAT_Bamboo")
    CURTAIN.use_nodes = True
    bsdf = CURTAIN.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.72, 0.60, 0.38, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.9
WOOD = bpy.data.materials["MAT_WoodDark"]

HALLS = ["DAIRI_SHISHINDEN", "DAIRI_SEIRYODEN", "DAIRI_JIJU_JOKYO",
         "DAIRI_GYOKASHA", "DAIRI_HIGYOSHA", "DAIRI_JOGANDEN",
         "DAIRI_JONEIDEN", "DAIRI_KOKIDEN", "DAIRI_REIKEIDEN",
         "DAIRI_SENYODEN", "DAIRI_SHOKADEN", "DAIRI_SHOYOSHA",
         "DAIRI_SHUHOSHA", "DAIRI_SHUKUKEISHA", "DAIRI_TOKADEN"]

total = 0
for stem in HALLS:
    wall = None
    doors = []
    for o in bpy.data.objects:
        b = base_name(o)
        if b == stem + "_WallS":
            wall = o
        elif b.startswith(stem + "_OpenDoor"):
            bb = wbbox(o)
            if bb[3] - bb[2] < 1.0:  # 南壁に沿った扉だけ
                doors.append((bb[0], bb[1]))
    if wall is None:
        print("NO_WALLS", stem, flush=True)
        continue
    x0, x1, y0, y1, wz0, wz1 = wbbox(wall)
    fid = wall.get("facility_id", "")
    base_top = wz0 - 0.0 if stem in ("DAIRI_SEIRYODEN", "DAIRI_JIJU_JOKYO") else None
    # 床面の高さは壁の下端から推定（基壇上面＝壁下端）
    floor_z = wz0
    hang_y = y0 - 1.02  # 縁側の外側の縁
    bottom = floor_z + 0.45
    top = min(wz1 - 0.1, bottom + 2.8)
    height = top - bottom
    width = x1 - x0
    nbays = max(3, round(width / 2.6))
    bay = width / nbays
    cnt = 0
    for i in range(nbays):
        cx = x0 + bay * (i + 0.5)
        if any(cx > d0 - 0.5 and cx < d1 + 0.5 for d0, d1 in doors):
            continue
        pw = bay - 0.18
        slats = 8
        for j in range(slats):
            sz = bottom + height * (j + 0.5) / slats
            fbox("%s_Sudare%d_%d" % (stem, i, j), (cx, hang_y, sz),
                 (pw, 0.035, height / slats - 0.03), CURTAIN, fid)
            cnt += 1
        fbox("%s_Sudare%d_Top" % (stem, i), (cx, hang_y, top + 0.03),
             (pw, 0.06, 0.06), WOOD, fid)
        fbox("%s_Sudare%d_Bot" % (stem, i), (cx, hang_y, bottom - 0.03),
             (pw, 0.05, 0.05), WOOD, fid)
        cnt += 2
    total += cnt
    print("SUDARE", stem, cnt, flush=True)
print("SUDARE45_DONE total=%d" % total, flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v45.blend")
print("SAVED_V45", flush=True)
