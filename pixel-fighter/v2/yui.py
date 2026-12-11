# -*- coding: utf-8 -*-
"""墨崎 結（すみさき ゆい）— 設定資料 ref/yui_design.png・ref/yui_pixel.png。
黒いくせのある短い髪（内側と毛先が水色）、水色の髪紐の房、水色の瞳に赤い目尻。
黒い着物（白い半襟・墨のにじみの長い袖）、帯と水色の帯締め、墨の筆跡の入った黒い袴、黒いヒールのブーツ。
武器：刀（黒い鞘・金の金具）。能力：墨の操作（墨の斬撃・墨の展開・墨化しての高速移動）。
"""
import rig7
from rig7 import THIGH, SHIN, W, H, OX, OY, STAND  # noqa: F401
from heads5 import variants

PAL = {
    "H": (30, 32, 40), "h": (12, 12, 18), "I": (48, 104, 108),             # 黒髪（青緑のつや）
    "C": (56, 176, 156), "c": (26, 108, 102),                              # 水色の内側・毛先
    "S": (248, 226, 220), "s": (220, 184, 178),
    "a": (72, 206, 184), "A": (22, 112, 104), "N": (20, 16, 22), "r": (206, 70, 80),   # 水色の瞳・赤い目尻
    "M": (204, 82, 92),
    "D": (32, 32, 38), "d": (14, 14, 18),                                  # 黒い着物
    "W": (232, 232, 238),                                                  # 白い半襟
    "G": (128, 128, 138), "g": (82, 82, 92),                               # 墨のにじみ（灰）
    "O": (52, 52, 60), "o": (26, 26, 32),                                  # 帯
    "L": (64, 196, 172), "l": (30, 120, 112),                              # 水色の帯締め・髪紐
    "K": (28, 28, 34), "k": (12, 12, 16), "Q": (56, 56, 66),               # 黒い袴（ひだ）
    "E": (30, 28, 32), "e": (10, 10, 12),                                  # ブーツ・鞘
    "G2": (0, 0, 0),
    "V": (206, 210, 222), "v": (110, 112, 126), "B": (244, 246, 255), "Y": (196, 156, 76), "T": (64, 196, 172),
}
PAL.pop("G2")
TOP = [
    "...H...HH....",
    "..HHHHHHHHH..",
    ".HHHHHHHHHHh.",
    "HHHHHHHIHHHhh",
]
FACE = [
    "HHHHHHIHHHHh.",
    "HHHHHHHHIHHhh",
    "HHHHHHHHHHHhh",
    "HHHSHHHHHHHhh",
    "HSSSSSHHHHhhh",
    "NNSSNrHHHHhhh",
    "SaSSaAHHHhhhh",
    "SSSSSSSHHhhCh",
    "SSSSSSHHHhCCc",
    ".sSSSLHHhCCc.",
    "..ssSLHhCCc..",
    ".....L..Cc...",
    ".....L.......",
    ".....T.......",
]
HEADS = variants(TOP, FACE)
LOOK = dict(pal=PAL, heads=HEADS, head_anchor=(5, 15), outfit="kimono", legs="hakama", shoes="boot",
            sleeve="kimono", weapon="katana", saya=True, hair_len=12, tips=True, tip_from=15, hair_vol=6.5, wave=1.8)


def draw(pose=None):
    return rig7.draw(LOOK, pose)
