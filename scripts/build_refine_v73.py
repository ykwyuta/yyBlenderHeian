"""御溝水のスクリプト（部品v59、モデルv73）

使い方：
    blender --background heian_daidairi_detail_v72.blend \
        --python build_refine_v73.py

モデルv72を開き、大内裏の外郭の築地の外側を一周する御溝水を作って
heian_daidairi_detail_v73.blend として保存する。

内容（2026-12-04）：
- 利用者の提案 docs/proposal/01_non-building-enrichment.md
  の E3「河川と水路」の残件。御溝水は提案書01・02・03とE3に
  名前があるが未実装だった（利用者の環境レイヤー E1〜E3 では
  鴨川・桂川・巨椋池・堀川・湿地が作られたが、御溝水は含まれて
  いなかった）
- 築地の外側を一周する水路。外郭の寸法は東西約1,164m×南北
  約1,394m（壁の中心線 x=±582、y=0／1394、壁厚3.0m）。水路は
  壁の外面から7m離れた中心線（東西 x=±590.5、南 y=-8.5、
  北 y=1402.5）に、幅5mの水面（MAT_Water.002、既存の側溝・
  池と同じ薄い板）として置く。水面の下に幅8mの土の帯
  （MAT_EarthGround）を敷き、水路の縁が読めるようにした
- 門の前では水路を12m開け、石の橋（12m四方・厚さ0.2m、
  MAT_Stone、両側に低い石の縁石付き）を架ける。橋を架ける
  門は基準年に含まれる外郭の門12門（南3・北3・東3・西3）。
  上東門・上西門は基準年では未設置のため橋なし・水路は
  通し。橋は門の石の基壇に接する位置に置く
- 寸法・幅・橋の形は確度Cの模式値。位置（壁の外面のすぐ外側）
  は確度B。御溝水は建物ではないため、朝庭・南庭・宴の松原
  には触れない
- 新規分は利用者の環境レイヤーと同じ名前の新規コレクション
  COL_91_Environment、evidence=procedural_env。日常の画にも
  出る常設の景観のため hide は付けない
"""
import bpy

SRC = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v72.blend"
DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v73.blend"

# --- collection -------------------------------------------------------
col = bpy.data.collections.get("COL_91_Environment")
if col is None:
    col = bpy.data.collections.new("COL_91_Environment")
    bpy.context.scene.collection.children.link(col)

# --- materials ---------------------------------------------------------
WATER = bpy.data.materials["MAT_Water.002"]
EARTH = bpy.data.materials["MAT_EarthGround"]
STONE = bpy.data.materials["MAT_Stone"]

wall_obj = bpy.data.objects.get("GATE_Sujakumon_Wall")
FID = wall_obj.get("facility_id", "") if wall_obj is not None else ""

# --- mesh helpers (from_pydata only; no bpy.ops) -----------------------
def new_obj(name, mesh, mat):
    mesh.materials.append(mat)
    o = bpy.data.objects.new(name, mesh)
    o["facility_id"] = FID
    o["evidence"] = "procedural_env"
    col.objects.link(o)
    return o

def box(name, cx, cy, cz, sx, sy, sz, mat):
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    z0, z1 = cz - sz / 2, cz + sz / 2
    verts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
             (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return new_obj(name, mesh, mat)

# --- geometry ----------------------------------------------------------
# Outer wall: centre lines x=+-582, y=0/1394, thickness 3.0
# (outer faces x=+-583.5, y=-1.5/1395.5).
# Channel centre lines 7m outside the outer faces.
CX_EW = 590.5     # east/west channel centre x
CY_S = -8.5       # south channel centre y
CY_N = 1402.5     # north channel centre y
CH_W = 5.0        # water width
BANK_W = 8.0      # earth bank width under the water
GAP_HALF = 6.0    # half of the 12m opening at each gate

# Gate centres on each side (baseline-year outer gates only).
GATES_S = [("Koka", -291.0), ("Suzaku", 0.0), ("Bifuku", 291.0)]
GATES_N = [("Tatchi", -291.0), ("Anka", 0.0), ("Ikan", 291.0)]
GATES_E = [("Ikuho", 279.0), ("Taiken", 558.0), ("Yomei", 836.0)]
GATES_W = [("Danten", 279.0), ("Moheki", 558.0), ("Infu", 836.0)]

def segments(lo, hi, gates):
    """Split [lo, hi] into runs, leaving a GAP_HALF opening at each gate."""
    segs = []
    cur = lo
    for _, g in sorted(gates, key=lambda t: t[1]):
        segs.append((cur, g - GAP_HALF))
        cur = g + GAP_HALF
    segs.append((cur, hi))
    return [(a, b) for (a, b) in segs if b - a > 0.01]

n_new = 0

# Water strips + earth banks, south and north (run along X).
for side, cy in (("S", CY_S), ("N", CY_N)):
    gates = GATES_S if side == "S" else GATES_N
    for i, (a, b) in enumerate(segments(-593.0, 593.0, gates)):
        cx = (a + b) / 2
        ln = b - a
        box("ENV_Mizubori_%s_%d" % (side, i + 1), cx, cy, 0.03,
            ln, CH_W, 0.05, WATER)
        n_new += 1
        box("ENV_MizuboriBank_%s_%d" % (side, i + 1), cx, cy, 0.0,
            ln, BANK_W, 0.04, EARTH)
        n_new += 1

# Water strips + earth banks, east and west (run along Y).
# Y range stops at the inner edges of the S/N strips (-6.0 / 1400.0)
# so the corner squares do not overlap; banks stop at the inner
# edges of the S/N banks (-4.5 / 1398.5) for the same reason.
for side, cx in (("E", CX_EW), ("W", -CX_EW)):
    gates = GATES_E if side == "E" else GATES_W
    for i, (a, b) in enumerate(segments(-6.0, 1400.0, gates)):
        cy = (a + b) / 2
        ln = b - a
        box("ENV_Mizubori_%s_%d" % (side, i + 1), cx, cy, 0.03,
            CH_W, ln, 0.05, WATER)
        n_new += 1
        # bank runs between the S/N bank edges
        ba = max(a, -4.5)
        bb = min(b, 1398.5)
        if bb - ba > 0.01:
            box("ENV_MizuboriBank_%s_%d" % (side, i + 1), cx, (ba + bb) / 2,
                0.0, BANK_W, bb - ba, 0.04, EARTH)
            n_new += 1

# Stone bridges at the 12 gates.
def bridge(name, gx, gy, along_x):
    """12m x 12m stone slab + low curbs on the road sides."""
    global n_new
    box("ENV_MizuboriBridge_" + name, gx, gy, 0.10,
        12.0, 12.0, 0.2, STONE)
    n_new += 1
    if along_x:
        # road runs east-west; curbs at y = gy +- 5.8
        for s, sy in (("S", gy - 5.8), ("N", gy + 5.8)):
            box("ENV_MizuboriBridge_%s_Curb%s" % (name, s), gx, sy, 0.375,
                12.0, 0.4, 0.35, STONE)
            n_new += 1
    else:
        # road runs north-south; curbs at x = gx +- 5.8
        for s, sx in (("W", gx - 5.8), ("E", gx + 5.8)):
            box("ENV_MizuboriBridge_%s_Curb%s" % (name, s), sx, gy, 0.375,
                0.4, 12.0, 0.35, STONE)
            n_new += 1

for name, gx in GATES_S:
    bridge(name, gx, CY_S, along_x=False)
for name, gx in GATES_N:
    bridge(name, gx, CY_N, along_x=False)
for name, gy in GATES_E:
    bridge(name, CX_EW, gy, along_x=True)
for name, gy in GATES_W:
    bridge(name, -CX_EW, gy, along_x=True)

print("MIZUBORI new=%d water=16 bank=16 bridge=36" % n_new, flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V73", flush=True)
