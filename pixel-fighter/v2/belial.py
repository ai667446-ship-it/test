# -*- coding: utf-8 -*-
"""ベリアル — ミアが召喚する上級悪魔。闇属性（紫）を載せた打撃。メモ ref/mia_belial.md。
骸骨の仮面に白い角、橙に光る目、黒い筋骨隆々の体、肩から紫のぼろ布のマント。ミアより大きく描く（SCALE 倍）。
"""
import rig7
from rig7 import THIGH, SHIN, W, H, OX, OY, STAND  # noqa: F401

SCALE = 1.3
PAL = {
    "Z": (232, 228, 220), "z": (160, 154, 150),                            # 骸骨の仮面
    "W": (246, 244, 240), "w": (180, 176, 172),                            # 白い角
    "a": (255, 150, 40), "A": (255, 226, 150), "N": (30, 10, 20),          # 橙に光る目
    "X": (30, 24, 40), "x": (14, 10, 20),                                  # フードの闇
    "H": (40, 30, 56), "h": (20, 14, 30), "I": (60, 46, 80),
    "S": (36, 32, 46), "s": (20, 18, 28),                                  # 黒い肌
    "D": (36, 32, 46), "d": (20, 18, 28),
    "K": (36, 32, 46), "k": (20, 18, 28), "Q": (88, 78, 108),              # 筋肉の線（灰紫）
    "V": (96, 56, 140), "v": (52, 28, 82),                                 # 紫のマント
    "L": (36, 32, 46), "l": (20, 18, 28),
    "E": (24, 20, 30), "e": (10, 8, 14), "G": (200, 150, 255), "g": (120, 80, 180),
    "O": (40, 34, 52), "o": (20, 18, 28), "T": (96, 56, 140), "R": (96, 56, 140),
    "Y": (200, 150, 255), "y": (120, 80, 180), "B": (230, 210, 255), "C": (96, 56, 140), "c": (52, 28, 82),
    "M": (30, 10, 20), "m": (30, 10, 20),
}
# 左向き 13×16：白い 2 本の角、骸骨の仮面（目が橙に光る・歯）、後ろはフードの闇
TOP = [
    ".W.......W...",
    ".WW.....WW...",
    "..WWXXXWW....",
    "..XXXXXXXXx..",
]
FACE = [
    "ZZZZZZZXXXxx.",
    "ZZZZZZZZXXxx.",
    "zaAZzaAZXXxx.",
    "ZNNZZNNZXXxx.",
    "ZZZzZZZXXXxx.",
    "ZZzzZZZXXXxx.",
    "zZzZzZXXXXxx.",
    "ZzZzZZXXXxx..",
    ".zZZZXXXXxx..",
    "..XXXXXXXxx..",
    "...XXXXXxx...",
    "....XXXx.....",
]


def _face(eyes=None, teeth=None):
    f = list(FACE)
    if eyes is not None:
        f[2] = eyes + f[2][len(eyes):]
    if teeth is not None:
        f[6] = teeth + f[6][len(teeth):]
    return "\n" + "\n".join(TOP + f) + "\n"


HEADS = {
    "normal": _face(),
    "closed": _face(eyes="zNNZzNN"),
    "shout": _face(eyes="zAAZzAA", teeth="ZXZXZ"),               # 咆哮（歯をむく）
    "glow": _face(eyes="zAAZzAA"),
}
HEADS["reso"] = HEADS["glow"]
HEADS["smile"] = HEADS["normal"]
LOOK = dict(pal=PAL, heads=HEADS, head_anchor=(5, 15), outfit="demon", legs="pants", shoes="boot",
            sleeve="slim", arm=("K", "k"), cuff="K", glove=True, hair_len=None)


def draw(pose=None):
    return rig7.draw(LOOK, pose)
