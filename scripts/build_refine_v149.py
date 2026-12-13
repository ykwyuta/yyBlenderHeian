"""E9 人と動物：大路の遠景シルエット人物（部品v135、モデルv149）

使い方：
    blender --background heian_daidairi_detail_v148.blend \\
        --python build_refine_v149.py

モデルv148を開き、朱雀大路以外の東西大路（二条〜九条）と南北の大路に
遠景専用の簡略な人物を置いて heian_daidairi_detail_v149.blend
として保存する。人物メッシュは部品v134の共有メッシュ（Figure_*）を
そのまま流用し、新規メッシュは作らない。

方針（2026-12-13、利用者がE9の遠景シルエットを選択）：
- 顔や装束の細部が見える近景人物は作らない。概ね50m以上離れて
  見ることを前提の低ポリゴン・シルエット（確度D、乱数種818）
- 朱雀大路より疎に置く。左京（東）ほど密、右京（西）ほど疎にし、
  南へ行くほど疎にする。市（東市・西市）の既存配置とは重ねない
- 専用コレクション COL_128_Figures_E9_Avenues に分け、
  evidence=figures。朝庭・内裏南庭・宴の松原には置かない
"""

import math
import random

import bpy

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v149.blend"
COLLECTION = "COL_128_Figures_E9_Avenues"

# 部品v134で作られた共有メッシュ（kind, pose）→ 利用可能な色違い数
MESH_VARIANTS = {
    ("courtier", "walk"): [2],
    ("official", "walk"): [0, 1, 2, 3],
    ("official", "stand"): [0, 1, 2, 3],
    ("commoner", "walk"): [0, 1, 2, 3],
    ("commoner", "stand"): [0, 1, 2, 3],
    ("woman", "walk"): [0, 1, 2, 3],
    ("woman", "stand"): [0, 1, 2, 3],
    ("monk", "staff"): [0, 1, 2],
    ("carrier", "carry"): [0, 1, 2],
    ("attendant", "staff"): [0, 1, 2],
}

KINDS = ["official", "commoner", "woman", "commoner", "carrier",
         "woman", "monk", "commoner", "official", "woman"]


def pose_for(kind):
    return {"carrier": "carry", "monk": "staff",
            "attendant": "staff"}.get(kind, "walk")


def placement_records(rng):
    """(kind, pose, x, y, yaw, group) の配置表を作る。"""
    records = []

    def add(kind, x, y, yaw, group):
        records.append((kind, pose_for(kind), x, y, yaw, group))

    def group_along(cx, cy, yaw, group, n_kinds_offset):
        """進行方向 yaw の小集団を (cx, cy) 付近に置く。"""
        size = rng.choice((1, 2, 2, 3, 3))
        dx, dy = math.cos(yaw), math.sin(yaw)
        px, py = -dy, dx  # 横方向
        for j in range(size):
            kind = KINDS[(n_kinds_offset + j) % len(KINDS)]
            back = j * rng.uniform(1.2, 2.0)
            side = rng.uniform(-1.6, 1.6)
            add(kind,
                cx - dx * back + px * side,
                cy - dy * back + py * side,
                yaw + rng.uniform(-0.10, 0.10), group)
        return size

    counter = 0

    # 東西大路：二条（y=-550）〜九条（y=-3850）、幅24m。
    # 朱雀大路との交差部（|x|<70）は既存配置があるので空ける。
    for ave_i, ave_y in enumerate(
            (-550.0, -1100.0, -1650.0, -2200.0, -2750.0, -3300.0, -3850.0)):
        group = "AveEW%d" % (ave_i + 1)
        # 南の大路ほど疎に
        spacing = (190.0, 300.0) if ave_i < 3 else (260.0, 420.0)
        x = -2050.0 + rng.uniform(0, 120)
        while x < 2050.0:
            x += rng.uniform(*spacing)
            if abs(x) < 80.0:
                continue
            # 右京（西）は低湿で疎、左京（東）は密
            keep = 0.45 if x < -600 else (0.75 if x < 600 else 1.0)
            if rng.random() > keep:
                continue
            direction = 1 if counter % 2 == 0 else -1  # +1 東向き
            lane = direction * rng.uniform(3.0, 8.5)
            yaw = 0.0 if direction > 0 else math.pi
            group_along(x, ave_y + lane, yaw, group, counter)
            counter += 1
        # 交差点の角で立ち話をする二人組を各大路に1〜2組
        for cx in rng.sample((-1106.0, -574.0, 574.0, 1106.0, 1638.0),
                             2 if ave_i < 4 else 1):
            for j in range(2):
                kind = rng.choice(("commoner", "woman", "official"))
                records.append((
                    kind, "stand" if kind != "official" or j == 0 else "walk",
                    cx + rng.uniform(13.0, 17.0) * rng.choice((-1, 1)),
                    ave_y + rng.uniform(13.0, 17.0) * rng.choice((-1, 1)),
                    rng.uniform(0, 2 * math.pi), group))

    # 南北の大路：x=±574（宮の南のみ）、±1106、±1638、±2170、幅20m。
    for ave_x, y_top in ((-574.0, -80.0), (574.0, -80.0),
                         (-1106.0, 500.0), (1106.0, 500.0),
                         (-1638.0, 500.0), (1638.0, 500.0),
                         (-2170.0, 500.0), (2170.0, 500.0)):
        group = "AveNS%s%d" % ("E" if ave_x > 0 else "W", abs(int(ave_x)))
        spacing = (240.0, 380.0) if ave_x > 0 else (340.0, 540.0)
        y = -3780.0 + rng.uniform(0, 150)
        while y < y_top:
            y += rng.uniform(*spacing)
            if y > y_top:
                break
            # 東西大路との交差部は少し避ける（角の二人組と重ねない）
            if any(abs(y - ay) < 26.0 for ay in
                   (-550.0, -1100.0, -1650.0, -2200.0, -2750.0,
                    -3300.0, -3850.0)):
                continue
            direction = 1 if counter % 2 == 0 else -1  # +1 北向き
            lane = direction * rng.uniform(2.5, 7.5)
            yaw = direction * math.pi / 2
            group_along(ave_x + lane, y, yaw, group, counter + 3)
            counter += 1

    return records


def main():
    rng = random.Random(818)
    assert COLLECTION not in bpy.data.collections
    assert not any(o.name.startswith("FIG2_") for o in bpy.data.objects)

    meshes = {}
    for (kind, pose), variants in MESH_VARIANTS.items():
        for v in variants:
            name = "Figure_%s_%d_%s" % (kind, v, pose)
            mesh = bpy.data.meshes.get(name)
            assert mesh is not None, "missing shared mesh " + name
            meshes[(kind, pose, v)] = mesh

    collection = bpy.data.collections.new(COLLECTION)
    bpy.context.scene.collection.children.link(collection)

    records = placement_records(rng)
    by_group = {}
    for index, (kind, pose, x, y, yaw, group) in enumerate(records, 1):
        variant = rng.choice(MESH_VARIANTS[(kind, pose)])
        ob = bpy.data.objects.new(
            "FIG2_%s_%03d" % (group, index), meshes[(kind, pose, variant)])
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
        by_group[group] = by_group.get(group, 0) + 1

    print("FIGURES=%d OBJECTS=%d" % (len(records), len(collection.objects)),
          flush=True)
    for group in sorted(by_group):
        print("GROUP %s %d" % (group, by_group[group]), flush=True)
    assert len(collection.objects) == len(records)
    bpy.ops.wm.save_as_mainfile(filepath=DST)
    print("SAVED_V149", flush=True)


if __name__ == "__main__":
    main()
