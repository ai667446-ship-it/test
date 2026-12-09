# -*- coding: utf-8 -*-
"""銀霆（ぎんてい）— 設定資料 ref/ginei_design.png。雷の魔術師（体術＋雷魔法）。
銀色の波打つ長い髪、光る水色の瞳、余裕の笑み（嘲笑）。紺のドレスに白いレース、黒タイツ、紺のヒール、光る耳飾り。
技：雷の奔流（雷の光線）／電磁展開（体のまわりに雷の輪）／雷霆の咆哮（必殺：巨大な雷の奔流）。
"""
import rig7
from rig7 import THIGH, SHIN, W, H, OX, OY, STAND  # noqa: F401

PAL = {
    "H": (214, 218, 240), "h": (150, 156, 198), "I": (250, 252, 255),     # 銀髪
    "S": (252, 230, 224), "s": (222, 184, 180),
    "a": (130, 236, 255), "A": (40, 150, 230), "N": (60, 64, 110),          # 光る瞳・まつげ
    "M": (190, 70, 96),                                                    # 笑う口
    "D": (44, 56, 104), "d": (26, 32, 66),                                 # 紺のドレス
    "L": (228, 238, 252), "l": (160, 178, 216),                            # 白いレース
    "K": (56, 60, 84), "k": (32, 34, 52), "Q": (100, 108, 146),            # タイツ
    "E": (64, 76, 120), "e": (36, 44, 74),                                 # ヒール
    "G": (150, 230, 255), "V": (200, 210, 236), "v": (130, 140, 170),
    "C": (150, 230, 255), "c": (90, 180, 240),
}
HEADS = {
    "normal": """
....HHHH.....
..HHHHHHHH...
.HHHHIHHHHH..
HHHHHHHIHHHh.
HHHHHHHHHHHhh
HSHHHSHHHHHhh
HSSSSSSHHHhhh
NNSSNNSHHHhhh
SaSSaASHHhhhh
SSSSSSSHHhhhh
SMMSSSHHHhhhh
.sSSSHHHhhhh.
..ssSHHhhhh..
""",
    "closed": """
....HHHH.....
..HHHHHHHH...
.HHHHIHHHHH..
HHHHHHHIHHHh.
HHHHHHHHHHHhh
HSHHHSHHHHHhh
HSSSSSSHHHhhh
SSSSSSSHHHhhh
NNSSNNSHHhhhh
SSSSSSSHHhhhh
SMSSSSHHHhhhh
.sSSSHHHhhhh.
..ssSHHhhhh..
""",
    "shout": """
....HHHH.....
..HHHHHHHH...
.HHHHIHHHHH..
HHHHHHHIHHHh.
HHHHHHHHHHHhh
HSHHHSHHHHHhh
HSSSSSSHHHhhh
NSSSNNSHHHhhh
SaSSaaSHHhhhh
SSSSSSSHHhhhh
MMMSSSHHHhhhh
.MSSSHHHhhhh.
..ssSHHhhhh..
""",
}
LOOK = dict(pal=PAL, heads=HEADS, head_anchor=(5, 13), outfit="dress", legs="tights", shoes="heel",
            sleeve="narrow", hair_len=-11, tips=False, hair_vol=10.5, wave=1.6)


def draw(pose=None):
    return rig7.draw(LOOK, pose)
