# -*- coding: utf-8 -*-
"""雷神 ノア（らいじん のあ）— 設定資料 ref/noa_design.png・ref/noa_moves.png。
政府直属 特務戦闘部隊「雷鳴」の隊長格（エース・“切り札”）。26 歳・172cm・冷静で合理的、任務最優先。
腰より長い金髪（雷を帯びて逆立つ）、角のある黒い鬼の仮面（白い歯・金に光る目）、金の瞳、耳に金のピアス。
黒いスーツの上着（燕尾のように後ろが長い・金の縁）、白いシャツに黒いネクタイ、黒いパンツ、黒いヒール、黒い手袋。
武器：雷槍（らいそう）。能力：雷（高火力・高機動・雷化）。
技：雷迅突・雷槍連撃・迅雷斬・雷閃跳・雷幕・雷鎖・雷化・瞬雷・雷鳴波・天雷召・必殺 雷神ノ裁。
"""
import rig7
from rig7 import THIGH, SHIN, W, H, OX, OY, STAND  # noqa: F401

PAL = {
    "H": (246, 204, 84), "h": (196, 140, 36), "I": (255, 242, 176),        # 金髪（濃い金の影・白金のつや）
    "S": (246, 222, 206), "s": (214, 178, 164),
    "X": (30, 28, 42), "x": (14, 12, 22),                                  # 黒い鬼の仮面
    "Z": (240, 236, 224), "z": (170, 164, 156),                            # 仮面の白い歯
    "a": (255, 226, 96), "A": (255, 252, 214), "N": (20, 18, 30),          # 金に光る目
    "M": (186, 86, 88),
    "D": (30, 30, 44), "d": (16, 16, 26),                                  # 黒いスーツ
    "W": (240, 240, 246), "w": (196, 198, 212),                            # 白いシャツ
    "R": (12, 12, 18),                                                     # 黒いネクタイ
    "G": (232, 190, 80), "g": (160, 120, 40),                              # 金の縁・ボタン
    "Y": (255, 214, 80), "y": (200, 140, 30), "B": (255, 250, 220),        # 雷槍（金・濃い金・白く光る芯）
    "L": (240, 240, 246), "l": (196, 198, 212),                            # シャツの袖口
    "K": (28, 28, 42), "k": (14, 14, 24), "Q": (56, 56, 80),               # 黒いパンツ（折り目）
    "E": (24, 24, 32), "e": (10, 10, 16),                                  # ヒール・手袋・柄
    "V": (232, 190, 80), "v": (160, 120, 40), "O": (40, 40, 52), "o": (20, 20, 28), "T": (232, 190, 80),
    "C": (255, 236, 150), "c": (255, 220, 110),
}
# 左向き 13×16。上 4 行：仮面の 2 本の角と金髪。顔：額から顎まで仮面（右の後ろ側は金髪と耳・金のピアス）
TOP = [
    "...X....X....",
    "...XX...XX...",
    "..HXXHHHXXH..",
    ".HHHHHHHIHHH.",
]
FACE = [
    "HHHHHHIHHHHhh",
    "XXXHHHHHIHHhh",
    "XXXXXHHHHHHhh",
    "XXXXXXHHHHHhh",
    "XXXXXXHHHHhhh",
    "aAXXaAXHHHhhh",
    "XXXXXXXHHhhhh",
    "XXXXXXSSHhhhh",
    "ZZZZZXSYHhhhh",
    "zZzZzXSYHhhhh",
    ".XXXXSHHhhhh.",
    "..xxSHHhhhhh.",
]


def _rows(rows):
    return "\n" + "\n".join(rows) + "\n"


def _face(eyes=None, teeth=None):
    f = list(FACE)
    if eyes is not None:
        f[5] = eyes + f[5][len(eyes):]
    if teeth is not None:
        f[8], f[9] = teeth[0] + f[8][5:], teeth[1] + f[9][5:]
    return _rows(TOP + f)


HEADS = {
    "normal": _face(),
    "closed": _face(eyes="XXXXXX"),                              # 目の光を消す（静かに構える）
    "shout": _face(eyes="AAXXAA", teeth=("ZZZZZ", "ZzZzZ")),     # 目が強く光る
    "glow": _face(eyes="AAXAAA"),                                # 雷化（発光）
}
HEADS["reso"] = HEADS["glow"]
LOOK = dict(pal=PAL, heads=HEADS, head_anchor=(5, 15), outfit="tailcoat", legs="pants", shoes="heel",
            sleeve="slim", arm=("D", "d"), cuff="G", weapon="spear", hair_len=-12, tips=True, tip_from=4,
            hair_vol=10.0, wave=2.4)


def draw(pose=None):
    return rig7.draw(LOOK, pose)
