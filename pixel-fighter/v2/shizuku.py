# -*- coding: utf-8 -*-
"""鳴海 しずく（なるみ しずく）— 設定資料 ref/shizuku_design.png、立ち絵 ref/shizuku_art.png。
淡い水色で毛先がコーラルピンクの長い髪、頭上に金の星の輪、ターコイズの瞳、星のクロスのイヤリング。
白いフリルのミニドレス（胸に黒いリボン）、肩を出した白いキルトの大きな袖（黒いベルトと金の星）、
白いニーハイと金のガーター、白い厚底ブーツ。能力：音（振動）— 響刃・音壁・共鳴崩・無響。
"""
import rig7
from rig7 import THIGH, SHIN, W, H, OX, OY, STAND  # noqa: F401
from heads5 import variants

PAL = {
    "H": (186, 208, 240), "h": (130, 154, 204), "I": (240, 246, 255),     # 淡い水色の髪
    "C": (246, 150, 168), "c": (206, 102, 128),                            # コーラルピンクの毛先
    "S": (252, 234, 226), "s": (226, 192, 184),
    "a": (60, 214, 232), "A": (20, 134, 166), "N": (40, 44, 64),           # ターコイズの瞳
    "M": (220, 120, 130),
    "Y": (255, 210, 100), "y": (210, 150, 40),                             # 金の星の輪・飾り
    "D": (240, 242, 250), "d": (188, 196, 222),                            # 白いドレス
    "L": (255, 255, 255), "l": (206, 212, 232),                            # フリル・レース
    "G": (255, 206, 90), "g": (190, 140, 40),                              # 金の星
    "J": (236, 240, 250), "j": (176, 186, 214),                            # 白いキルトの袖
    "K": (244, 246, 252), "k": (196, 202, 224), "Q": (214, 220, 238),      # 白いニーハイ
    "E": (240, 240, 246), "e": (34, 34, 44),                               # 白い厚底ブーツ（黒い底）
    "O": (40, 40, 52), "o": (20, 20, 28), "T": (40, 40, 52),
    "V": (210, 214, 228), "v": (120, 124, 140), "B": (244, 246, 255),
}
TOP = [
    "Y.y.Y.y.Y.y..",
    ".HHHHHHHHHH..",
    "HHIHHHHHHHHH.",
    "HHHHHHIHHHHhh",
]
FACE = [
    "HHHHHHIHHHHhh",
    "HHHHHHHHIHHhh",
    "HHHHHHHHHHHhh",
    "HHSHHHHHHHHhh",
    "HSSSSSHHHHhhh",
    "NNSSNNHHHHhhh",
    "SaSSaAHHHhhhh",
    "SSSSSSSGHhhhh",
    "SSSSSSHHHhhCh",
    ".sSSSHHHhhCCc",
    "..ssSHHhhCCc.",
    "....HHhhCCc..",
]
HEADS = variants(TOP, FACE)
LOOK = dict(pal=PAL, heads=HEADS, head_anchor=(5, 15), outfit="dress", legs="thighhigh", shoes="boot",
            sleeve="wide", arm=("J", "j"), cuff="e", weapon=None, hair_len=-8, tips=True, tip_from=-2,
            hair_vol=8.5, wave=1.8)


def draw(pose=None):
    return rig7.draw(LOOK, pose)
