# -*- coding: utf-8 -*-
"""影環ルミナ（えいかん るみな）— 設定資料 ref/rumina_design.png。幻・風の中距離魔道士。冷静・合理的・自由。
あごまでの黒髪（下半分がライムのグラデーション・アホ毛）、光る黄色の瞳。光沢の黒いボディスーツ（ライムの縁の光・
胸元の銀の輪・肩は出す）、ライムのリストバンド、黒いヒール。
技：魔法陣射撃（陣からレーザー）／連環陣（陣を連ねて撃ち抜く）／環状展開（体のまわりに陣を並べて一斉射撃）／
万環レーザー（必殺：巨大な陣と環から降り注ぐレーザー）。幻：攻撃を受けた姿が幻で、風になって散る。
"""
import rig7
from rig7 import THIGH, SHIN, W, H, OX, OY, STAND  # noqa: F401

PAL = {
    "H": (34, 34, 42), "h": (16, 16, 22), "I": (78, 82, 96),               # 黒髪・つや
    "C": (196, 244, 60), "c": (120, 176, 34),                              # ライムのグラデーション
    "S": (250, 228, 216), "s": (220, 182, 172),
    "a": (255, 240, 80), "A": (196, 168, 20), "N": (18, 18, 24),            # 光る黄色の瞳・まつげ
    "M": (170, 70, 80),
    "D": (36, 36, 44), "d": (16, 16, 22),                                  # 黒いボディスーツ
    "L": (196, 244, 60), "l": (120, 176, 34),                              # ライムのリストバンド
    "K": (34, 34, 42), "k": (16, 16, 22), "Q": (176, 228, 54),             # 脚（縁の光はライム）
    "E": (28, 28, 34), "e": (12, 12, 16),                                  # ヒール
    "G": (214, 255, 100), "V": (206, 210, 220), "v": (130, 134, 150),      # 光・銀
}
HEADS = {
    "normal": """
...C.HHH.....
..HHHHHHHH...
.HHHHHIHHHH..
HHHHHHHHIHHh.
HHHHHHHHHHHhh
HHHSHHHHHHHhh
HSSSSSHHHHhhh
NNSSNNHHHHhhh
SaSSaAHHHhhhh
SSSSSSHCChhhh
SSSSSSCCCchhh
.sSSSCCCcccc.
..ssCCccc....
""",
    "closed": """
...C.HHH.....
..HHHHHHHH...
.HHHHHIHHHH..
HHHHHHHHIHHh.
HHHHHHHHHHHhh
HHHSHHHHHHHhh
HSSSSSHHHHhhh
SSSSSSHHHHhhh
NNSSNNHHHhhhh
SSSSSSHCChhhh
SSSSSSCCCchhh
.sSSSCCCcccc.
..ssCCccc....
""",
    "shout": """
...C.HHH.....
..HHHHHHHH...
.HHHHHIHHHH..
HHHHHHHHIHHh.
HHHHHHHHHHHhh
HHHSHHHHHHHhh
HSSSSSHHHHhhh
NSSSNNHHHHhhh
SaSSaaHHHhhhh
SSSSSSHCChhhh
MMSSSSCCCchhh
.sSSSCCCcccc.
..ssCCccc....
""",
}
LOOK = dict(pal=PAL, heads=HEADS, head_anchor=(5, 13), outfit="suit", legs="tights", shoes="heel",
            sleeve="narrow", hair_len=12, tips=True, tip_from=15, hair_vol=5.5, wave=0.8)


def draw(pose=None):
    return rig7.draw(LOOK, pose)
