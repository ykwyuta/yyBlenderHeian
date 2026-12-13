"""朝堂院の堂の簾スクリプト（部品v34、モデルv48）

使い方：
    blender --background heian_daidairi_detail_v47.blend \
        --python build_refine_v48.py

モデルv47を開き、朝堂院の堂15棟の朝庭に面する側に簾を足して
heian_daidairi_detail_v48.blend として保存する。確認画像つき。

内容（2026-11-28）：
- 内裏と後宮の殿舎の簾（部品v31）に続き、朝堂12堂・朝集堂
  2棟・小安殿の朝庭に面する側にも同じ竹の簾を掛けた。
  簾は細い横桟8段で組み、上に掛け桟、下に重し桟を付けた
- 簾は壁の面から0.35mの位置に掛ける（柱の外側を越えず、
  基壇の縁の高欄の内側に収まる）。中央の扉の間は開けた
- 新規分は専用コレクション COL_30_ExteriorRefine26、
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

col = bpy.data.collections.new("COL_30_ExteriorRefine26")
bpy.context.scene.collection.children.link(col)

_cubes = {}
def fbox(name, loc, dims, mat, fid=""):
    key = mat.name if mat else "None"
    mesh = _cubes.get(key)
    if mesh is None:
        mesh = bpy.data.meshes.new("Refine48Cube_" + key)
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

BAMBOO = bpy.data.materials["MAT_Bamboo"]
WOOD = bpy.data.materials["MAT_WoodDark"]

# stem -> (panel suffix, facing) facing: 朝庭に面する側
TARGETS = {}
for i in range(1, 5):
    TARGETS["CHD_E%d" % i] = ("_WallW", "W")
    TARGETS["CHD_W%d" % i] = ("_WallE", "E")
for i in (5, 6):
    TARGETS["CHD_E%d" % i] = ("_WallN", "N")
    TARGETS["CHD_W%d" % i] = ("_WallN", "N")
TARGETS["CHD_CHOSHUDO_E"] = ("_WallN", "N")
TARGETS["CHD_CHOSHUDO_W"] = ("_WallN", "N")
TARGETS["CHD_KOANDEN"] = ("_WallS", "S")

total = 0
for stem, (suf, facing) in TARGETS.items():
    panel = None
    doors = []
    for o in bpy.data.objects:
        b = base_name(o)
        if b == stem + suf:
            panel = o
        elif b.startswith(stem + "_OpenDoor"):
            doors.append(wbbox(o))
    if panel is None:
        print("NO_PANEL", stem, flush=True)
        continue
    x0, x1, y0, y1, wz0, wz1 = wbbox(panel)
    fid = panel.get("facility_id", "")
    along_x = facing in ("N", "S")
    if along_x:
        run0, run1 = x0, x1
        hang = (y1 + 0.35) if facing == "N" else (y0 - 0.35)
        door_ranges = [(d[0], d[1]) for d in doors
                       if abs(d[2] - y0) < 2.0 or abs(d[3] - y0) < 2.0]
    else:
        run0, run1 = y0, y1
        hang = (x0 - 0.35) if facing == "W" else (x1 + 0.35)
        door_ranges = [(d[2], d[3]) for d in doors
                       if abs(d[0] - x0) < 2.0 or abs(d[1] - x0) < 2.0]
    bottom = wz0 + 0.45
    top = min(wz1 - 0.1, bottom + 2.8)
    height = top - bottom
    width = run1 - run0
    nbays = max(3, round(width / 2.6))
    bay = width / nbays
    cnt = 0
    for i in range(nbays):
        c = run0 + bay * (i + 0.5)
        if any(c > d0 - 0.5 and c < d1 + 0.5 for d0, d1 in door_ranges):
            continue
        pw = bay - 0.18
        slats = 8
        for j in range(slats):
            sz = bottom + height * (j + 0.5) / slats
            if along_x:
                loc = (c, hang, sz)
                dims = (pw, 0.035, height / slats - 0.03)
            else:
                loc = (hang, c, sz)
                dims = (0.035, pw, height / slats - 0.03)
            fbox("%s_Sudare%d_%d" % (stem, i, j), loc, dims, BAMBOO, fid)
            cnt += 1
        if along_x:
            fbox("%s_Sudare%d_Top" % (stem, i), (c, hang, top + 0.03),
                 (pw, 0.06, 0.06), WOOD, fid)
            fbox("%s_Sudare%d_Bot" % (stem, i), (c, hang, bottom - 0.03),
                 (pw, 0.05, 0.05), WOOD, fid)
        else:
            fbox("%s_Sudare%d_Top" % (stem, i), (hang, c, top + 0.03),
                 (0.06, pw, 0.06), WOOD, fid)
            fbox("%s_Sudare%d_Bot" % (stem, i), (hang, c, bottom - 0.03),
                 (0.05, pw, 0.05), WOOD, fid)
        cnt += 2
    total += cnt
    print("SUDARE", stem, facing, cnt, flush=True)
print("SUDARE48_DONE total=%d" % total, flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v48.blend")
print("SAVED_V48", flush=True)
