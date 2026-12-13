"""門の閉扉のスクリプト（部品v55、モデルv69）

使い方：
    blender --background heian_daidairi_detail_v68.blend \
        --python build_refine_v69.py

モデルv68を開き、脇の門4門の扉を閉じて閂を掛け、
heian_daidairi_detail_v69.blend として保存する。

内容（2026-12-03）：
- 大内裏の門はすべて扉が開いた状態で画一的だったため、
  脇の門4門（安嘉門・達智門・美福門・光花門）の扉を
  閉じた。扉は蝶番の位置を支点に、金具（環・鋲・帯金）
  ごと回して閉め、内側に閂（横木）を掛けた
- 朱雀門・陽明門など正門と東西の門は開けたまま
- 回した扉は既存のオブジェクトの位置変更で、新規分
  （閂）は専用コレクション COL_49_ExteriorRefine45、
  evidence=schematic_prop。開いた状態はモデルv68に残る

利用者の提案 docs/proposal/01_non-building-enrichment.md の
E1〜E10 には手をつけていない。
"""
import bpy
import math
from mathutils import Vector, Matrix

def base_name(o):
    n = o.name
    return n.rsplit(".", 1)[0] if "." in n and n.rsplit(".", 1)[1].isdigit() else n

def wb(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (min(p.x for p in pts), max(p.x for p in pts),
            min(p.y for p in pts), max(p.y for p in pts),
            min(p.z for p in pts), max(p.z for p in pts))

def center(b):
    return Vector(((b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2))

col = bpy.data.collections.new("COL_49_ExteriorRefine45")
bpy.context.scene.collection.children.link(col)
WOOD = bpy.data.materials["MAT_WoodDark"]

PALACE = Vector((0.0, 697.0, 0.0))
GATES = ("GATE_ANKA", "GATE_TATCHI", "GATE_BIFUKU", "GATE_KOKA")

for g in GATES:
    objs = [o for o in bpy.data.objects if base_name(o).startswith(g + "_Door")]
    leaves = [o for o in bpy.data.objects if base_name(o) == g + "_DoorLeaf"]
    assert len(leaves) == 2, (g, len(leaves))
    lb = [wb(o) for o in leaves]
    # 通りの軸：扉の薄い方向と直交する方向
    thin_x = (lb[0][1] - lb[0][0]) < (lb[0][3] - lb[0][2])
    # thin_x=True → 通りはY方向、扉はXで仕切る
    if thin_x:
        gate_c = (center(lb[0]).x + center(lb[1]).x) / 2
    else:
        gate_c = (center(lb[0]).y + center(lb[1]).y) / 2
    rings = [o for o in objs if "_Ring" in base_name(o) and "Mount" not in base_name(o)]
    hinge_long = None
    for leaf, b in zip(leaves, lb):
        lc = center(b)
        side = (lc.x < gate_c) if thin_x else (lc.y < gate_c)
        group = []
        for o in objs:
            oc = center(wb(o))
            oside = (oc.x < gate_c) if thin_x else (oc.y < gate_c)
            if oside == side:
                group.append(o)
        # 蝶番は環と反対の端
        ring_c = None
        for r in rings:
            rc = center(wb(r))
            rside = (rc.x < gate_c) if thin_x else (rc.y < gate_c)
            if rside == side:
                ring_c = rc
        if thin_x:
            lo_end, hi_end = b[2], b[3]
            ring_v = ring_c.y
            hinge_v = hi_end if abs(hi_end - ring_v) > abs(lo_end - ring_v) else lo_end
            hinge = Vector((lc.x, hinge_v, 0.0))
            target = Vector((gate_c, hinge_v, 0.0))
        else:
            lo_end, hi_end = b[0], b[1]
            ring_v = ring_c.x
            hinge_v = hi_end if abs(hi_end - ring_v) > abs(lo_end - ring_v) else lo_end
            hinge = Vector((hinge_v, lc.y, 0.0))
            target = Vector((hinge_v, gate_c, 0.0))
        d0 = Vector((lc.x, lc.y, 0.0)) - hinge
        d1 = target - hinge
        ang = math.atan2(d1.y, d1.x) - math.atan2(d0.y, d0.x)
        rot = Matrix.Rotation(ang, 4, "Z")
        m = (Matrix.Translation(hinge) @ rot @ Matrix.Translation(-hinge))
        for o in group:
            o.matrix_world = m @ o.matrix_world
        hinge_long = hinge_v
        nb = wb(leaf)
        print("CLOSED %s side %s hinge (%.2f, %.2f) new leaf x %.2f..%.2f y %.2f..%.2f" % (
            g, "A" if side else "B", hinge.x, hinge.y,
            nb[0], nb[1], nb[2], nb[3]), flush=True)
    # 閂：閉じた扉の宮内側に横木を掛ける
    gb = [wb(o) for o in leaves]
    if thin_x:
        cx = gate_c
        hy = hinge_long
        inward = 1.0 if PALACE.y > hy else -1.0
        y = hy + inward * 0.22
        x0 = min(b[0] for b in gb) - 0.1
        x1 = max(b[1] for b in gb) + 0.1
        # 閉じた後の扉は hinge の y にあるので、閂はその内側
        verts = [(x0, y - 0.07, 2.05), (x1, y - 0.07, 2.05),
                 (x1, y + 0.07, 2.05), (x0, y + 0.07, 2.05),
                 (x0, y - 0.07, 2.35), (x1, y - 0.07, 2.35),
                 (x1, y + 0.07, 2.35), (x0, y + 0.07, 2.35)]
    else:
        cy = gate_c
        hx = hinge_long
        inward = 1.0 if PALACE.x > hx else -1.0
        x = hx + inward * 0.22
        y0 = min(b[2] for b in gb) - 0.1
        y1 = max(b[3] for b in gb) + 0.1
        verts = [(x - 0.07, y0, 2.05), (x + 0.07, y0, 2.05),
                 (x + 0.07, y1, 2.05), (x - 0.07, y1, 2.05),
                 (x - 0.07, y0, 2.35), (x + 0.07, y0, 2.35),
                 (x + 0.07, y1, 2.35), (x - 0.07, y1, 2.35)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
             (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    mesh = bpy.data.meshes.new(g + "_Bolt_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(WOOD)
    o = bpy.data.objects.new(g + "_Bolt", mesh)
    o["facility_id"] = leaves[0].get("facility_id", "")
    o["evidence"] = "schematic_prop"
    col.objects.link(o)
    print("BOLT", g, flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v69.blend")
print("SAVED_V69", flush=True)
