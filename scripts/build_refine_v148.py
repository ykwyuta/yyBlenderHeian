"""E9 人と動物：遠景シルエットの人物（部品v134、モデルv148）

使い方：
    blender --background heian_daidairi_detail_v147.blend \
        --python build_refine_v148.py

モデルv147を開き、朱雀大路・朱雀門前・東市・西市・牛車の周囲に
遠景専用の簡略な人物を置いて heian_daidairi_detail_v148.blend
として保存する。

方針（2026-12-13、利用者がE9の遠景シルエットを選択）：
- 顔や装束の細部が見える近景人物は作らない。概ね50m以上離れて
  見ることを前提に、色と姿勢で読める低ポリゴンの立体シルエットにする
- 官人、庶民、女性、僧、荷運び、牛飼いなど数種の原型を共有メッシュで
  置き、向き・大きさ・色・姿勢をばらつかせる（確度D、乱数種818）
- 専用コレクション COL_127_Figures_E9 に分け、日常の画にも出すが
  コレクション単位で非表示にできる。evidence=figures
- 朝庭・内裏南庭・宴の松原には置かない。儀式の列立は今回入れない
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v148.blend"
COLLECTION = "COL_127_Figures_E9"


def srgb(hex_color):
    """#rrggbb を頂点カラー用の線形RGBへ変換する。"""
    vals = [int(hex_color[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
    return tuple(v ** 2.2 for v in vals) + (1.0,)


SKIN = srgb("#b98a68")
HAIR = srgb("#211a16")
DARK = srgb("#2d2926")


class FigureBuilder:
    """色付きの簡略立体を1メッシュに組み立てる小さなビルダー。"""

    def __init__(self):
        self.verts = []
        self.faces = []
        self.colors = []

    def face(self, indices, color):
        self.faces.append(tuple(indices))
        self.colors.append(color)

    def tapered_box(self, center, bottom_size, top_size, height, color,
                    top_offset=(0.0, 0.0)):
        cx, cy, cz = center
        bx, by = bottom_size[0] / 2, bottom_size[1] / 2
        tx, ty = top_size[0] / 2, top_size[1] / 2
        ox, oy = top_offset
        z0, z1 = cz - height / 2, cz + height / 2
        pts = [
            (cx - bx, cy - by, z0), (cx + bx, cy - by, z0),
            (cx + bx, cy + by, z0), (cx - bx, cy + by, z0),
            (cx + ox - tx, cy + oy - ty, z1),
            (cx + ox + tx, cy + oy - ty, z1),
            (cx + ox + tx, cy + oy + ty, z1),
            (cx + ox - tx, cy + oy + ty, z1),
        ]
        base = len(self.verts)
        self.verts.extend(pts)
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                  (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.face([base + i for i in f], color)

    def box(self, center, size, color):
        self.tapered_box(center, (size[0], size[1]),
                         (size[0], size[1]), size[2], color)

    def ellipsoid(self, center, radii, color, segments=10, rings=7):
        cx, cy, cz = center
        rx, ry, rz = radii
        base = len(self.verts)
        self.verts.append((cx, cy, cz + rz))
        ring_starts = []
        for r in range(1, rings):
            phi = math.pi * r / rings
            ring_starts.append(len(self.verts))
            for s in range(segments):
                theta = 2 * math.pi * s / segments
                self.verts.append((
                    cx + rx * math.sin(phi) * math.cos(theta),
                    cy + ry * math.sin(phi) * math.sin(theta),
                    cz + rz * math.cos(phi),
                ))
        bottom = len(self.verts)
        self.verts.append((cx, cy, cz - rz))
        first = ring_starts[0]
        for s in range(segments):
            self.face((base, first + (s + 1) % segments, first + s), color)
        for r in range(len(ring_starts) - 1):
            a, b = ring_starts[r], ring_starts[r + 1]
            for s in range(segments):
                n = (s + 1) % segments
                self.face((a + s, a + n, b + n, b + s), color)
        last = ring_starts[-1]
        for s in range(segments):
            self.face((last + s, last + (s + 1) % segments, bottom), color)

    def beam(self, p1, p2, width1, depth1, width2=None, depth2=None,
             color=DARK):
        """2点を結ぶ角柱。袖・脚・杖・烏帽子などに使う。"""
        if width2 is None:
            width2 = width1
        if depth2 is None:
            depth2 = depth1
        a, b = Vector(p1), Vector(p2)
        axis = (b - a).normalized()
        ref = Vector((0, 0, 1))
        if abs(axis.dot(ref)) > 0.92:
            ref = Vector((1, 0, 0))
        side = axis.cross(ref).normalized()
        up = side.cross(axis).normalized()
        pts = []
        for center, width, depth in ((a, width1, depth1),
                                     (b, width2, depth2)):
            for sw, sd in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = center + side * (sw * width / 2) + up * (sd * depth / 2)
                pts.append(tuple(p))
        base = len(self.verts)
        self.verts.extend(pts)
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                  (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.face([base + i for i in f], color)

    def cylinder(self, p1, p2, radius1, radius2=None, color=DARK,
                 segments=8):
        if radius2 is None:
            radius2 = radius1
        a, b = Vector(p1), Vector(p2)
        axis = (b - a).normalized()
        ref = Vector((0, 0, 1))
        if abs(axis.dot(ref)) > 0.92:
            ref = Vector((1, 0, 0))
        side = axis.cross(ref).normalized()
        up = side.cross(axis).normalized()
        starts = []
        for center, radius in ((a, radius1), (b, radius2)):
            starts.append(len(self.verts))
            for s in range(segments):
                theta = 2 * math.pi * s / segments
                p = center + (side * math.cos(theta) +
                              up * math.sin(theta)) * radius
                self.verts.append(tuple(p))
        for s in range(segments):
            n = (s + 1) % segments
            self.face((starts[0] + s, starts[0] + n,
                       starts[1] + n, starts[1] + s), color)
        self.face([starts[0] + s for s in reversed(range(segments))], color)
        self.face([starts[1] + s for s in range(segments)], color)

    def cone(self, center, radius, height, color, segments=12):
        cx, cy, cz = center
        base = len(self.verts)
        for s in range(segments):
            theta = 2 * math.pi * s / segments
            self.verts.append((cx + radius * math.cos(theta),
                               cy + radius * math.sin(theta), cz))
        apex = len(self.verts)
        self.verts.append((cx, cy, cz + height))
        center_i = len(self.verts)
        self.verts.append((cx, cy, cz))
        for s in range(segments):
            n = (s + 1) % segments
            self.face((base + s, base + n, apex), color)
            self.face((base + n, base + s, center_i), color)

    def build(self, name, material):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.update()
        layer = mesh.color_attributes.new(
            name="Col", type="FLOAT_COLOR", domain="CORNER")
        for poly, color in zip(mesh.polygons, self.colors):
            for loop_index in poly.loop_indices:
                layer.data[loop_index].color = color
        mesh.materials.append(material)
        return mesh


def figure_material():
    mat = bpy.data.materials.get("MAT_FigureSilhouette")
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("MAT_FigureSilhouette")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    principled = nodes.get("Principled BSDF")
    vertex_color = nodes.new("ShaderNodeVertexColor")
    vertex_color.layer_name = "Col"
    links.new(vertex_color.outputs["Color"],
              principled.inputs["Base Color"])
    principled.inputs["Roughness"].default_value = 0.88
    principled.inputs["Specular IOR Level"].default_value = 0.18
    return mat


PALETTES = {
    "courtier": [
        ("#34495e", "#20242a"), ("#4b3a5a", "#2a2430"),
        ("#5d4037", "#2d2926"), ("#40513f", "#263026"),
    ],
    "official": [
        ("#46586a", "#2d3438"), ("#6a5540", "#38302a"),
        ("#5d6b73", "#343a3e"), ("#71504a", "#3a2e2b"),
    ],
    "commoner": [
        ("#68785a", "#4a4236"), ("#7a6a4f", "#4c4438"),
        ("#5d6b73", "#45413a"), ("#8a7355", "#55483a"),
    ],
    "woman": [
        ("#7a3b35", "#a99a7d"), ("#5d5a73", "#b7a98f"),
        ("#68785a", "#c0b49a"), ("#8a6a4a", "#a99a7d"),
    ],
    "monk": [
        ("#8a642f", "#5d4a2f"), ("#5a5a52", "#3d3d38"),
        ("#71563a", "#4a3b2c"),
    ],
    "carrier": [
        ("#6b5138", "#4a4236"), ("#5d6b5a", "#45413a"),
        ("#7a6248", "#55483a"),
    ],
    "attendant": [
        ("#5d6b73", "#45413a"), ("#68785a", "#4a4236"),
        ("#7a6a4f", "#4c4438"),
    ],
}


def make_figure_mesh(kind, palette_index, pose, material):
    robe_hex, accent_hex = PALETTES[kind][palette_index % len(PALETTES[kind])]
    robe = srgb(robe_hex)
    accent = srgb(accent_hex)
    b = FigureBuilder()
    walking = pose in ("walk", "carry", "staff")
    lean = 0.045 if walking else 0.0

    # 脚と足。長い衣の下でも歩幅が読める程度に出す。
    stride = 0.17 if walking else 0.035
    for side, phase in ((-1, 1), (1, -1)):
        hip = (0.0, side * 0.12, 0.78)
        ankle = (phase * stride, side * 0.13, 0.10)
        leg_color = accent if kind in ("commoner", "carrier", "attendant") else robe
        b.cylinder(hip, ankle, 0.085, 0.065, leg_color, segments=7)
        b.box((phase * stride + 0.055, side * 0.13, 0.035),
              (0.25, 0.10, 0.07), DARK)

    if kind in ("commoner", "carrier", "attendant"):
        # 短い上衣と腰布。裾を短くして脚の動きを見せる。
        b.tapered_box((0, 0, 0.88), (0.34, 0.54), (0.27, 0.47),
                      0.48, robe, top_offset=(lean, 0))
        b.tapered_box((lean * 0.6, 0, 1.22), (0.28, 0.48),
                      (0.24, 0.44), 0.42, robe, top_offset=(lean, 0))
    else:
        # 長い衣／袴。遠景で最も効く大きな台形の輪郭。
        hem_width = 0.72 if kind == "woman" else 0.64
        b.tapered_box((0, 0, 0.43), (0.40, hem_width), (0.31, 0.53),
                      0.78, robe, top_offset=(lean * 0.4, 0))
        b.tapered_box((lean * 0.5, 0, 1.10), (0.31, 0.53),
                      (0.25, 0.45), 0.68, robe, top_offset=(lean, 0))
    b.box((lean * 0.75, 0, 1.02), (0.34, 0.56, 0.10), accent)
    # 袖。官人は広く長く、庶民は短くする。
    sleeve_w = 0.36 if kind in ("courtier", "woman") else 0.25
    sleeve_d = 0.21 if kind in ("courtier", "woman") else 0.17
    hand_z = 0.72 if kind in ("courtier", "woman") else 0.88
    for side in (-1, 1):
        shoulder = (lean, side * 0.24, 1.38)
        if pose == "carry":
            hand = (0.03, side * 0.34, 1.34)
        elif pose == "staff" and side > 0:
            hand = (0.20, side * 0.34, 0.98)
        elif walking:
            hand = ((0.10 if side > 0 else -0.08), side * 0.38, hand_z)
        else:
            hand = (0.04, side * 0.37, hand_z)
        b.beam(shoulder, hand, sleeve_w, sleeve_d,
               sleeve_w * 0.58, sleeve_d * 0.78, robe)
        b.ellipsoid(hand, (0.055, 0.05, 0.065), SKIN, segments=7, rings=5)

    # 首と頭。顔は作らない。
    b.cylinder((lean, 0, 1.38), (lean + 0.01, 0, 1.50),
               0.055, 0.05, SKIN, segments=7)
    b.ellipsoid((lean + 0.015, 0, 1.58), (0.105, 0.095, 0.125),
                SKIN, segments=10, rings=7)

    if kind in ("courtier", "official"):
        # 烏帽子状の高い被り物。後ろへわずかに倒す。
        b.beam((lean - 0.01, 0, 1.66), (lean - 0.08, 0, 1.90),
               0.19, 0.16, 0.13, 0.12, HAIR)
        b.box((lean, 0, 1.66), (0.22, 0.22, 0.07), HAIR)
    elif kind == "woman":
        b.ellipsoid((lean - 0.045, 0, 1.64), (0.115, 0.105, 0.105),
                    HAIR, segments=10, rings=6)
        b.ellipsoid((lean - 0.12, 0, 1.48), (0.075, 0.09, 0.20),
                    HAIR, segments=8, rings=6)
    elif kind == "monk":
        b.ellipsoid((lean - 0.01, 0, 1.66), (0.10, 0.09, 0.075),
                    srgb("#8f7460"), segments=10, rings=5)
        if pose == "staff":
            b.cylinder((0.24, 0.38, 0.02), (0.16, 0.34, 1.55),
                       0.025, 0.02, srgb("#5d4630"), segments=6)
        b.ellipsoid((-0.24, 0, 1.12), (0.14, 0.20, 0.25),
                    accent, segments=8, rings=6)
    else:
        # 髷／鉢巻と、場合により笠。
        b.ellipsoid((lean - 0.035, 0, 1.67), (0.10, 0.095, 0.075),
                    HAIR, segments=9, rings=5)
        b.ellipsoid((lean - 0.045, 0, 1.76), (0.045, 0.045, 0.055),
                    HAIR, segments=7, rings=5)
        if pose == "hat":
            b.cone((lean, 0, 1.68), 0.34, 0.11,
                   srgb("#b39b68"), segments=14)

    if pose == "carry":
        # 肩の天秤棒と両端の籠。
        b.cylinder((0, -0.82, 1.50), (0, 0.82, 1.50),
                   0.025, 0.025, srgb("#5d4630"), segments=6)
        for side in (-1, 1):
            b.cylinder((0, side * 0.72, 1.50), (0, side * 0.72, 1.22),
                       0.012, 0.012, DARK, segments=5)
            b.tapered_box((0, side * 0.72, 1.04), (0.27, 0.27),
                          (0.35, 0.35), 0.34, srgb("#9a7d4f"))
    elif kind == "carrier":
        b.ellipsoid((-0.25, 0, 1.14), (0.16, 0.23, 0.30),
                    srgb("#9a7d4f"), segments=8, rings=6)
    elif kind == "attendant":
        # 牛を引くための短い杖／綱の手がかり。
        b.cylinder((0.20, 0.34, 0.05), (0.16, 0.32, 1.18),
                   0.022, 0.018, srgb("#5d4630"), segments=6)

    name = "Figure_%s_%d_%s" % (kind, palette_index, pose)
    return b.build(name, material)


def placement_records(rng):
    """(kind, pose, x, y, yaw, group) の配置表を作る。"""
    records = []

    def add(kind, pose, x, y, yaw, group):
        records.append((kind, pose, x, y, yaw, group))

    # 朱雀大路：南北へ歩く小集団と単独の往来。中央を空け、左右の
    # 車線に寄せて軸線の見通しを塞がない。
    kinds = ["official", "commoner", "woman", "monk", "carrier",
             "commoner", "official", "woman"]
    y = -260.0
    i = 0
    while y > -3550:
        direction = 1 if i % 2 == 0 else -1  # +1 北向き、-1 南向き
        lane = direction * rng.uniform(9.0, 29.0)
        group_size = rng.choice((2, 2, 3, 3, 4))
        for j in range(group_size):
            kind = kinds[(i + j) % len(kinds)]
            pose = "carry" if kind == "carrier" else (
                "staff" if kind == "monk" else "walk")
            add(kind, pose,
                lane + rng.uniform(-2.2, 2.2) + (j % 2) * 1.1,
                y + rng.uniform(-3.0, 3.0) - j * direction * 1.5,
                direction * math.pi / 2 + rng.uniform(-0.10, 0.10),
                "Suzaku")
        y -= rng.uniform(105.0, 185.0)
        i += 1

    # 朱雀門前：門を出入りする官人と従者。門の中央開口は塞がない。
    for x, y, yaw, kind in [
            (-15, -58, math.pi / 2, "courtier"),
            (-13.2, -61, math.pi / 2, "attendant"),
            (14, -82, -math.pi / 2, "official"),
            (16, -85, -math.pi / 2, "attendant"),
            (-22, -118, math.pi / 2, "official"),
            (23, -132, -math.pi / 2, "commoner"),
            (-27, -168, math.pi / 2, "monk"),
            (28, -190, -math.pi / 2, "carrier")]:
        pose = "carry" if kind == "carrier" else (
            "staff" if kind in ("monk", "attendant") else "walk")
        add(kind, pose, x, y, yaw, "Suzakumon")

    # 東市・西市：屋台列の間の通路に、店を見る人と歩く人を置く。
    for side, center_x in (("EastMarket", 840.0), ("WestMarket", -840.0)):
        # 各屋台に売り手と客を付け、通路を歩く人も混ぜる。屋台は
        # 南側に暖簾があるため、売り手は北側、客は南側に置く。
        for stall_y in (-2000.0, -1956.0, -1912.0, -1868.0):
            for dx in (-88.0, -44.0, 0.0, 44.0, 88.0):
                stall_x = center_x + dx
                if rng.random() < 0.82:
                    add(rng.choice(("commoner", "woman")), "stand",
                        stall_x + rng.uniform(-1.2, 1.2),
                        stall_y + 1.15,
                        -math.pi / 2 + rng.uniform(-0.15, 0.15), side)
                for _ in range(rng.choice((1, 2, 2, 3))):
                    kind = rng.choice(
                        ("commoner", "woman", "commoner", "woman",
                         "official", "carrier"))
                    add(kind, "carry" if kind == "carrier" else "stand",
                        stall_x + rng.uniform(-3.4, 3.4),
                        stall_y - rng.uniform(4.2, 6.8),
                        math.pi / 2 + rng.uniform(-0.25, 0.25), side)
            for dx in (-72.0, -24.0, 24.0, 72.0):
                if rng.random() < 0.25:
                    continue
                kind = rng.choice(("commoner", "woman", "carrier"))
                add(kind, "carry" if kind == "carrier" else "walk",
                    center_x + dx + rng.uniform(-5.0, 5.0),
                    stall_y - rng.uniform(13.0, 19.0),
                    rng.choice((0.0, math.pi)) + rng.uniform(-0.12, 0.12),
                    side)
        # 市の入口付近の小さな人だかり。
        for dx, dy in ((-102, -38), (-98, -34), (100, 42), (104, 38)):
            add(rng.choice(("commoner", "woman")), "stand",
                center_x + dx, -1934 + dy,
                rng.uniform(0, 2 * math.pi), side)

    # 既存の牛車4台に牛飼いを付ける。牛の横、進行方向を向く。
    for bed_name, ox_name in [
            ("CITY_Cart1_Bed", "CITY_Cart1_OxBody"),
            ("CITY_Cart2_Bed", "CITY_Cart2_OxBody"),
            ("CITY_Cart3_Bed", "CITY_Cart3_OxBody"),
            ("CITY_Cart4_Bed", "CITY_Cart4_OxBody")]:
        bed = bpy.data.objects[bed_name]
        ox = bpy.data.objects[ox_name]
        direction = 1 if ox.location.y > bed.location.y else -1
        add("attendant", "staff", ox.location.x + 1.15,
            ox.location.y - direction * 0.4,
            direction * math.pi / 2, "OxCart")

    return records


def main():
    rng = random.Random(818)
    assert not any(o.name.startswith("FIG_") for o in bpy.data.objects), \
        "figures already exist"
    assert COLLECTION not in bpy.data.collections

    material = figure_material()
    meshes = {}
    collection = bpy.data.collections.new(COLLECTION)
    bpy.context.scene.collection.children.link(collection)

    records = placement_records(rng)
    for index, (kind, pose, x, y, yaw, group) in enumerate(records, 1):
        palette_index = rng.randrange(len(PALETTES[kind]))
        key = (kind, palette_index, pose)
        if key not in meshes:
            meshes[key] = make_figure_mesh(
                kind, palette_index, pose, material)
        ob = bpy.data.objects.new(
            "FIG_%s_%03d" % (group, index), meshes[key])
        ob.location = (x, y, 0.08)
        # 原型は局所+Xを正面とし、yawは世界座標での進行方向。
        ob.rotation_euler = (0.0, 0.0, yaw)
        scale = rng.uniform(0.94, 1.04)
        ob.scale = (scale, scale, scale)
        ob["evidence"] = "figures"
        ob["certainty"] = "D"
        ob["figure_kind"] = kind
        ob["figure_pose"] = pose
        ob["source_note"] = (
            "E9 distant silhouette only; no facial or costume detail")
        collection.objects.link(ob)

    print("FIGURES=%d MESHES=%d OBJECTS=%d" %
          (len(records), len(meshes), len(collection.objects)), flush=True)
    assert len(collection.objects) == len(records)
    bpy.ops.wm.save_as_mainfile(filepath=DST)
    print("SAVED_V148", flush=True)


if __name__ == "__main__":
    main()
