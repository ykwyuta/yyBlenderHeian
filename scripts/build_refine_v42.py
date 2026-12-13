"""門の通り抜けの木組みスクリプト（部品v28、モデルv42）

使い方：
    blender --background heian_daidairi_detail_v41.blend \
        --python build_refine_v42.py

モデルv41を開き、通り抜けのある門26門の通り抜け内部の壁面に
木組み（柱と貫）を足して heian_daidairi_detail_v42.blend として
保存する。確認画像つき。

内容（2026-11-25）：
- 門の通り抜けは、門扉・扁額・石段は付いていたが、通り抜け
  内部の壁面は白い漆喰のままだった。両側の壁の通り抜けに
  面する側に、朱塗りの柱と貫（横木2段）を付けた。真壁造の
  門の内側が読めるようになる
- 門は26門（朝堂院3門・内裏10門・宮城12門・羅城門）。壁は
  門ごとに2枚（z 1.0..4.4）。柱は通り抜け方向に約1.6m間隔、
  貫は z 2.3 と 3.75 の2段。扁額の掛かる梁の帯（z 3.9..4.4）
  には触れない
- 新規分は専用コレクション COL_24_ExteriorRefine20、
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

col = bpy.data.collections.new("COL_24_ExteriorRefine20")
bpy.context.scene.collection.children.link(col)

_cubes = {}
def fbox(name, loc, dims, mat, fid=""):
    key = mat.name if mat else "None"
    mesh = _cubes.get(key)
    if mesh is None:
        mesh = bpy.data.meshes.new("Refine42Cube_" + key)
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

VERM = bpy.data.materials["MAT_Vermilion"]

gates = {}
for o in list(bpy.data.objects):
    b = base_name(o)
    if b.endswith("_Wall") and (b.startswith(("CHD_", "DAIRI_", "GATE_")) or b.startswith("LM_RAJOMON")):
        stem = b[:-5]
        if "MON" in stem or "mon" in stem or stem.startswith("GATE_") or stem == "LM_RAJOMON":
            gates.setdefault(stem, []).append(o)

total = 0
for stem, walls in sorted(gates.items()):
    if len(walls) != 2:
        print("SKIP_GATE", stem, len(walls), flush=True)
        continue
    frames = [wbbox(w) for w in walls]
    fid = walls[0].get("facility_id", "")
    # 2枚の壁の中心の隔たりが大きい軸が通り抜けに直交する軸
    cx = [(f[0] + f[1]) / 2.0 for f in frames]
    cy = [(f[2] + f[3]) / 2.0 for f in frames]
    along_x = abs(cx[0] - cx[1]) < abs(cy[0] - cy[1])
    cnt = 0
    for k, f in enumerate(frames):
        x0, x1, y0, y1, z0, z1 = f
        other = frames[1 - k]
        if along_x:
            # 通り抜けはX方向。壁の内側はY方向の他方へ向く面
            ocy = (other[2] + other[3]) / 2.0
            yface = y1 if ocy > (y0 + y1) / 2.0 else y0
            ypost = yface + (0.05 if ocy > (y0 + y1) / 2.0 else -0.05)
            length = x1 - x0
            n = max(2, round(length / 1.6))
            for i in range(n + 1):
                x = x0 + length * i / n
                fbox("%s_TimberP%d_%d" % (stem, k, i), (x, ypost, 2.45),
                     (0.16, 0.10, 2.9), VERM, fid)
                cnt += 1
            for j, hz in enumerate((2.3, 3.75)):
                fbox("%s_TimberB%d_%d" % (stem, k, j), ((x0 + x1) / 2.0, ypost, hz),
                     (length, 0.08, 0.12), VERM, fid)
                cnt += 1
        else:
            ocx = (other[0] + other[1]) / 2.0
            xface = x1 if ocx > (x0 + x1) / 2.0 else x0
            xpost = xface + (0.05 if ocx > (x0 + x1) / 2.0 else -0.05)
            length = y1 - y0
            n = max(2, round(length / 1.6))
            for i in range(n + 1):
                y = y0 + length * i / n
                fbox("%s_TimberP%d_%d" % (stem, k, i), (xpost, y, 2.45),
                     (0.10, 0.16, 2.9), VERM, fid)
                cnt += 1
            for j, hz in enumerate((2.3, 3.75)):
                fbox("%s_TimberB%d_%d" % (stem, k, j), (xpost, (y0 + y1) / 2.0, hz),
                     (0.08, length, 0.12), VERM, fid)
                cnt += 1
    total += cnt
    print("TIMBER", stem, cnt, flush=True)
print("TIMBER42_DONE total=%d gates=%d" % (total, len(gates)), flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v42.blend")
print("SAVED_V42", flush=True)
