# -*- coding: utf-8 -*-
"""レヴァナ（Revana）— 敵組織「アビスコード」幹部・『焔蝶の魔女』。設定資料 ref/revana_design.png。
年齢不詳（20 代後半の姿）・168cm。属性：炎・蝕（侵蝕）。妖艶・冷徹・享楽的。
黒いフードを深くかぶり、灰がかった茶色の長い髪がフードからこぼれる。赤い瞳、赤い唇、くわえ煙草。
黒く長いローブ（裾と袖の内側が赤）、胸に赤い十字の首飾り。
魔法：焔蝶乱舞・蝕の花園・幻夢ノ檻・終焔の蝶。
"""
import rig7
from rig7 import THIGH, SHIN, W, H, OX, OY, STAND  # noqa: F401

PAL = {
    "H": (156, 126, 102), "h": (104, 82, 68), "I": (204, 178, 150),        # 灰茶の髪
    "S": (242, 218, 208), "s": (204, 170, 164),
    "X": (26, 20, 30), "x": (10, 8, 14),                                   # フード
    "a": (226, 34, 48), "A": (255, 156, 150), "N": (60, 10, 20),           # 赤い瞳
    "M": (196, 34, 58),                                                    # 赤い唇
    "W": (240, 236, 228), "R": (255, 120, 50),                             # 煙草（白・火）
    "D": (28, 22, 32), "d": (12, 10, 16),                                  # 黒いローブ
    "V": (196, 30, 44), "v": (120, 14, 26),                                # 赤い縁・裏地
    "G": (230, 44, 56), "g": (140, 20, 30),                                # 赤い十字
    "L": (28, 22, 32), "l": (12, 10, 16),
    "K": (20, 16, 24), "k": (8, 6, 12), "Q": (44, 36, 50),                 # ローブの下の黒
    "E": (16, 12, 18), "e": (6, 4, 8),                                     # ヒール
    "O": (40, 32, 44), "o": (20, 16, 24), "T": (196, 30, 44), "Y": (230, 44, 56), "y": (140, 20, 30),
    "B": (255, 200, 210), "C": (156, 126, 102), "c": (104, 82, 68), "J": (28, 22, 32), "j": (12, 10, 16),
}
# 左向き 13×16：深くかぶったフード（縁が赤）、前髪が目にかかる、くわえ煙草
TOP = [
    "....xXXXx....",
    "..xXXXXXXXx..",
    ".xXXXXXXXXXx.",
    "xXXXHHHHHXXXx",
]
FACE = [
    "VHHHHHHIHHXXx",
    "HHHHHHHHHHXXx",
    "HHSSSSHHHHXXx",
    "HSSSSSSHHHXXx",
    "SaASaASHHHXXx",
    "SSSSSSSHHHXXx",
    "SSSSSSHHHHVXx",
    "RWMSSSHHHHVXx",
    ".SSSSHHHHHVXx",
    ".SSSsHHHHHVx.",
    "..SsHHHHHHVx.",
    "...sHHHHHVx..",
]


def _face(eyes=None, mouth=None):
    f = list(FACE)
    if eyes is not None:
        f[4] = eyes + f[4][len(eyes):]
    if mouth is not None:
        f[7] = mouth + f[7][len(mouth):]
    return "\n" + "\n".join(TOP + f) + "\n"


HEADS = {
    "normal": _face(),
    "smile": _face(eyes="SNaSNa"),                              # 細めた目（嘲り）
    "laugh": _face(eyes="SNaSNa", mouth="..MMS"),               # 高笑い（煙草を外して）
    "shout": _face(eyes="SAASAA", mouth="..MMS"),
    "glow": _face(eyes="SAASAA"),                               # 魔力解放（瞳が強く光る）
    "closed": _face(eyes="SSSSSS", mouth="..MSS"),              # 被弾
    "nocig": _face(mouth="..MSS"),
}
HEADS["reso"] = HEADS["glow"]
LOOK = dict(pal=PAL, heads=HEADS, head_anchor=(5, 15), outfit="coat", legs="pants", shoes="heel",
            sleeve="wide", arm=("D", "d"), cuff="V", hair_len=-14, hair_vol=8.0, wave=1.6)


def draw(pose=None):
    return rig7.draw(LOOK, pose)
