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


# ---------------------------------------------------------------- HD（1 ドットを 2×2 に細かく描く版）
# 顔は 1/2 ドット単位の手描き（26×36、左向きの 3/4）。頭上に傾いた金の星の輪、アホ毛、ふわっとした淡い水色の髪
# （毛束の影 6・白いつや I）、後ろ髪の毛先はコーラルピンク。大きなターコイズの瞳（上 4・中 a・下 5・光 3）、
# 目の下にほんのり赤み（2）、小さな口、耳に金の星のクロスのイヤリング（Y）。
PAL_HD = dict(PAL)
PAL_HD.update({
    "6": (150, 174, 222), "2": (246, 206, 204), "4": (18, 118, 150), "5": (170, 244, 252), "3": (255, 255, 255),
    "N": (58, 62, 96), "M": (214, 112, 124), "y": (214, 150, 40), "Y": (255, 214, 96),
    "E": (246, 246, 252),
    "C": (248, 178, 196), "c": (236, 136, 162),            # 毛先のコーラル（明るめ・2 段のグラデーション）
})
HEAD_HD = [
    ".......Y...........Y......",
    "....yyYYYyyyyyyyyyYYYy....",
    "..yy...Y...........Y..yy..",
    ".y......................y.",
    "..yy.....Y............yy..",
    "....yyyyYYYyyyyyyyyyy.....",
    ".........Y................",
    "..........................",
    "..........H...............",
    ".........H..HH............",
    "......HHHHHHHHHHH.........",
    "....HHHHIIIHHHHHHHH.......",
    "...HHHIIHHHHHHHHHHHHh.....",
    "..HHHIHHHHHHHHHHHHHHhh....",
    ".HHHHHHHHHHH6HHHHHHHhhh...",
    ".HHHHHHHH6HHHHHHHHHhhhhh..",
    "HHHH6HHHHHH6HHHHHHHhhhhh..",
    "HHH6HHHH6HHHHHHHHHhhhhhh..",
    "HH6HHHH6HHHH6HHHHHhhhhhhh.",
    "HH6SHH6SSHHH6HHHHhhhhhhhh.",
    "H6SSH6SSSSHHH6HHHhhhhhhhh.",
    "6SSSS6SSSSSHHH6HHhhhhhhhhh",
    "SSSSSSSSSSSSHHHHhhhhhhhhhh",
    "NNSSSNNNNNNSSHHHhhhhhhhhhh",
    "4NSSN34444NSSHHHhhhhhhhhhh",
    "aaSSS3aa3aNSSsHHhhhhhhhhhh",
    "55SSSN5a55NSSsHhhhhhhhhhhh",
    "SSSSSSNNNNSSSSYHhhhhhhhhhh",
    "S2SSSSSSS2SSSYYYhhhhhhhhhh",
    "SSSSSSSSSSSSSSYHhhhhhhhhhh",
    ".SSSSSSSSSSSsHHHhhhhhhhhhh",
    ".SSSSMMSSSSssHHHhhhhhhhhhh",
    "..SSSSSSSSssHHHhhhhhhhhhhh",
    "...sSSSSSsshHHhhhhhhhhhhh.",
    ".....ssss.HHHhhhhhhhhhhh..",
    "..........HHhhhhhhhhhhh...",
    "..........Hhhhhhhhhhh.....",
    "...........hhhhhhhh.......",
    "............hhhh..........",
]


def _var(base, rows):
    out = list(base)
    for j, pre in rows.items():
        out[j] = pre + base[j][len(pre):]
    return out


HEADS_HD = {
    "normal": HEAD_HD,
    "closed": _var(HEAD_HD, {23: "SSSSSSSSSSS", 24: "SSSSSSSSSSS", 25: "NNSSSNNNNNN", 26: "SSSSSSSSSSS", 27: "SSSSSSSSSSSS"}),
    "shout": _var(HEAD_HD, {31: ".SSSSNNSSSS", 32: "..SSSMMSSss"}),
    "reso": _var(HEAD_HD, {24: "3NSSN33333N", 25: "33SSS33333N", 26: "55SSSN5555N"}),
}
LOOK_HD = dict(LOOK, hd=2, pal=PAL_HD, heads_hd=HEADS_HD, head_anchor_hd=(10, 35), dress_hd=True,
               hair_len=-15, hair_vol=10.0, wave=2.6, tip_from=-1)


def draw_hd(pose=None):
    return rig7.draw(LOOK_HD, pose)
