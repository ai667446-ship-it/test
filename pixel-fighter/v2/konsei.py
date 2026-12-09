# -*- coding: utf-8 -*-
"""紺星（こんせい）— 設定資料 ref/konsei_design.png。蒼い魔力の魔術師（体術＋魔法）。
紺から水色へ変わる長い髪、赤い瞳。フードつきの長い紺のコート（銀の縁取り・胸に星のブローチ）、短いスカート、
長いソックス、ブーツ。技：魔力掌打（蒼い光弾）／魔法陣展開（足もとの陣から結晶の棘）／蒼耀の奔流（必殺：蒼い結晶の奔流）。
"""
import rig7
from rig7 import THIGH, SHIN, W, H, OX, OY, STAND  # noqa: F401

PAL = {
    "H": (40, 46, 104), "h": (22, 24, 60), "I": (78, 92, 170),             # 紺の髪
    "C": (90, 210, 245), "c": (46, 140, 210),                              # 水色の毛先
    "S": (250, 228, 222), "s": (220, 182, 178),
    "a": (214, 56, 78), "A": (130, 22, 44), "N": (24, 22, 46),             # 赤い瞳・まつげ
    "M": (170, 60, 80),
    "D": (34, 36, 70), "d": (18, 18, 40),                                  # 紺のコート
    "L": (200, 206, 226), "l": (130, 136, 162),
    "K": (44, 40, 60), "k": (26, 22, 38), "Q": (84, 80, 110),              # 長いソックス
    "E": (36, 32, 52), "e": (20, 18, 30),                                  # ブーツ
    "G": (130, 225, 255), "V": (204, 210, 228), "v": (130, 136, 162),      # 星の光・銀
}
HEADS = {
    "normal": """
....HHHH.....
..HHHHHHHH...
.HHHHHIHHHH..
HHHHHHHHIHHh.
HHHHHHHHHHHhh
HHHSHHHHHHHhh
HSSSSSHHHHhhh
NNSSNNHHHHhhh
SaSSaAHHHhhhh
SSSSSSSHHhhhh
SSSSSSHHHhhhh
.sSSSHHHhhhh.
..ssSHHhhhh..
""",
    "closed": """
....HHHH.....
..HHHHHHHH...
.HHHHHIHHHH..
HHHHHHHHIHHh.
HHHHHHHHHHHhh
HHHSHHHHHHHhh
HSSSSSHHHHhhh
SSSSSSHHHHhhh
NNSSNNHHHhhhh
SSSSSSSHHhhhh
SSSSSSHHHhhhh
.sSSSHHHhhhh.
..ssSHHhhhh..
""",
    "shout": """
....HHHH.....
..HHHHHHHH...
.HHHHHIHHHH..
HHHHHHHHIHHh.
HHHHHHHHHHHhh
HHHSHHHHHHHhh
HSSSSSHHHHhhh
NSSSNNHHHHhhh
SaSSaaHHHhhhh
SSSSSSSHHhhhh
MMSSSSHHHhhhh
.sSSSHHHhhhh.
..ssSHHhhhh..
""",
}
LOOK = dict(pal=PAL, heads=HEADS, head_anchor=(5, 13), outfit="coat", legs="thighhigh", shoes="boot",
            sleeve="wide", hair_len=-3, tips=True, hair_vol=8.0, wave=0.6)


def draw(pose=None):
    return rig7.draw(LOOK, pose)
