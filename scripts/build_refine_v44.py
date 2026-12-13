"""殿舎の縁側スクリプト（部品v30、モデルv44）

使い方：
    blender --background heian_daidairi_detail_v43.blend \
        --python build_refine_v44.py

モデルv43を開き、縁側のない殿舎51棟に縁側を足して
heian_daidairi_detail_v44.blend として保存する。確認画像つき。

内容（2026-11-26）：
- 縁側は内裏の正殿3棟（部品v6）だけに付いていた。後宮12殿舎・
  朝堂12堂・朝集堂・小安殿・豊楽殿・大極殿・中和院・真言院の
  主殿・官衙の庁舎・内酒殿・東寺／西寺／神泉苑の堂・推定の
  殿舎など51棟の壁のまわりに、壁の平面より1.1m広い木の
  縁側（厚さ0.08m）を敷いた。外観は変わらず、建物の足元に
  床面の縁が読めるようになる
- 門・回廊・囲い・付属棟（_B）・市街は対象外。脇殿や区画全体を
  ひとつの枠で包んでしまうもの（中和院・真言院の脇殿、
  宮内省の推定区画、東寺・西寺の境内）は外した
- 新規分は専用コレクション COL_26_ExteriorRefine22、
  evidence=schematic_prop（推定レイヤーの棟は conjectural）

利用者の提案 docs/proposal/01_non-building-enrichment.md の
E1〜E10 には手をつけていない。
"""
import bpy
from collections import defaultdict
from mathutils import Vector

def base_name(o):
    n = o.name
    return n.rsplit(".", 1)[0] if "." in n and n.rsplit(".", 1)[1].isdigit() else n

def wbbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

col = bpy.data.collections.new("COL_26_ExteriorRefine22")
bpy.context.scene.collection.children.link(col)

_cubes = {}
def fbox(name, loc, dims, mat, fid="", evidence="schematic_prop"):
    key = mat.name if mat else "None"
    mesh = _cubes.get(key)
    if mesh is None:
        mesh = bpy.data.meshes.new("Refine44Cube_" + key)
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
    ob["evidence"] = evidence
    col.objects.link(ob)
    return ob

WOOD = bpy.data.materials["MAT_WoodLight"]

# 枠が区画全体を包んでしまうものは外す
EXCLUDE = {"CHUKAIN_Side", "SHINGONIN_Side", "CONJ_KUNAISHŌ",
           "LM_TOJI", "LM_SAIJI"}
SKIP = ("MON", "GATE_", "SURROUND", "WALL", "ROKA", "KAIDO",
        "CORRIDOR", "_B")

panels = defaultdict(list)
have_ver = set()
for o in bpy.data.objects:
    b = base_name(o)
    if b.endswith(("_WallN", "_WallS", "_WallE", "_WallW")):
        panels[b[:-6]].append(o)
    if "_Veranda" in b or "_Engawa" in b:
        have_ver.add(b.split("_Veranda")[0].split("_Engawa")[0])

n = 0
for stem in sorted(panels):
    if stem in EXCLUDE or stem in have_ver:
        continue
    if stem.startswith(("CTY_", "CONJ_WALL")):
        continue
    if any(k in stem for k in SKIP):
        continue
    vs = panels[stem]
    x0 = min(wbbox(o)[0] for o in vs)
    x1 = max(wbbox(o)[1] for o in vs)
    y0 = min(wbbox(o)[2] for o in vs)
    y1 = max(wbbox(o)[3] for o in vs)
    z0 = min(wbbox(o)[4] for o in vs)
    if (x1 - x0) < 4 or (y1 - y0) < 4:
        continue
    fid = vs[0].get("facility_id", "")
    ev = "conjectural" if stem.startswith("CONJ_") else "schematic_prop"
    fbox(stem + "_Veranda",
         ((x0 + x1) / 2.0, (y0 + y1) / 2.0, z0 + 0.04),
         ((x1 - x0) + 2.2, (y1 - y0) + 2.2, 0.08), WOOD, fid, ev)
    n += 1
print("VERANDA44_DONE buildings=%d" % n, flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v44.blend")
print("SAVED_V44", flush=True)
