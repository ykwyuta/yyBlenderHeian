"""壁の長押のスクリプト（部品v46、モデルv60）

使い方：
    blender --background heian_daidairi_detail_v59.blend \
        --python build_refine_v60.py

モデルv59を開き、殿舎の壁に長押を付けて
heian_daidairi_detail_v60.blend として保存する。

内容（2026-11-30）：
- 殿舎の壁は白い面のままだった。空洞化済みの殿舎の
  壁パネル（_WallN/_WallS/_WallE/_WallW）の外側に、
  壁の上端から少し下がった位置へ木の長押（高さ0.14m）
  を通した。壁の白い面に横の線が入り、柱との区切りが
  はっきりする
- 壁の高さが3.2mに満たない付属棟は対象外。門の壁や
  回廊の中央壁は名前で対象外
- 新規分は専用コレクション COL_40_ExteriorRefine36、
  evidence=schematic_prop（推定分はconjectural）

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
    return (min(p.x for p in pts), max(p.x for p in pts),
            min(p.y for p in pts), max(p.y for p in pts),
            min(p.z for p in pts), max(p.z for p in pts))

WOOD = bpy.data.materials["MAT_WoodDark"]

col = bpy.data.collections.new("COL_40_ExteriorRefine36")
bpy.context.scene.collection.children.link(col)

n_rail = 0
total_v = 0
for o in list(bpy.data.objects):
    b = base_name(o)
    side = None
    for suf in ("_WallN", "_WallS", "_WallE", "_WallW"):
        if b.endswith(suf):
            side = suf
            break
    if side is None:
        continue
    x0, x1, y0, y1, z0, z1 = wbbox(o)
    h = z1 - z0
    if h < 3.2:
        continue
    zc = z1 - 0.35
    # 壁の外側の面に0.03だけ出す角材
    if side == "_WallS":
        cx, cy = (x0 + x1) / 2, y0 - 0.03
        sx, sy = (x1 - x0) - 0.3, 0.07
    elif side == "_WallN":
        cx, cy = (x0 + x1) / 2, y1 + 0.03
        sx, sy = (x1 - x0) - 0.3, 0.07
    elif side == "_WallE":
        cx, cy = x1 + 0.03, (y0 + y1) / 2
        sx, sy = 0.07, (y1 - y0) - 0.3
    else:
        cx, cy = x0 - 0.03, (y0 + y1) / 2
        sx, sy = 0.07, (y1 - y0) - 0.3
    long = sx if side in ("_WallS", "_WallN") else sy
    if long <= 0.5:
        continue
    verts = []
    faces = []
    hx, hy, hz = sx / 2, sy / 2, 0.07
    for dx in (-hx, hx):
        for dy in (-hy, hy):
            for dz in (-hz, hz):
                verts.append((cx + dx, cy + dy, zc + dz))
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
             (1, 5, 7, 3), (3, 7, 6, 2), (2, 6, 4, 0)]
    mesh = bpy.data.meshes.new(o.name + "_Nagaoshi_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(WOOD)
    obj = bpy.data.objects.new(o.name + "_Nagaoshi", mesh)
    obj["facility_id"] = o.get("facility_id", "")
    stem = b[:-len(side)]
    obj["evidence"] = "conjectural" if stem.startswith("CONJ_") else "schematic_prop"
    col.objects.link(obj)
    n_rail += 1
    total_v += len(verts)
print("RAILS %d VERTS %d" % (n_rail, total_v), flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v60.blend")
print("SAVED_V60", flush=True)
