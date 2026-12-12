# -*- coding: utf-8 -*-
"""天ヶ瀬 夕斗（あまがせ ゆうと）— 設定資料 ref/yuto_design.png・yuto_design2.png、立ち絵 ref/yuto_art.png。
紺色で毛先が白銀のぼさっとした髪（後ろ髪は首まで）、金色の瞳、右耳に細長い青い水晶のピアス。
黒い立ち襟の着物と黒い袴、白地に紺の桜と雷雲柄の羽織（広い袖）、金の飾り鎖と青い組紐、黒いブーツ。
武器：刀（雷刃・紺の柄・青い房）。能力：雷（雷閃・瞬雷・雷連斬・雷鳴の陣・必殺 天雷一閃）。
"""
import rig7
from rig7 import THIGH, SHIN, W, H, OX, OY, STAND  # noqa: F401
from heads5 import variants

PAL = {
    "H": (50, 56, 118), "h": (26, 28, 70), "I": (176, 186, 230),           # 紺の髪（白銀のつや）
    "C": (214, 222, 244), "c": (150, 160, 200),                            # 白銀の毛先
    "S": (246, 222, 206), "s": (214, 178, 164),
    "a": (246, 200, 70), "A": (176, 120, 24), "N": (22, 20, 36),            # 金色の瞳
    "M": (186, 86, 88), "m": (60, 40, 50),                                 # 口・泣きぼくろ
    "R": (80, 150, 255),                                                   # 青い水晶のピアス
    "D": (30, 30, 40), "d": (14, 14, 22),                                  # 黒い着物
    "W": (226, 230, 240),                                                  # 立ち襟の縁
    "J": (238, 240, 248), "j": (176, 182, 206), "n": (58, 72, 150),        # 白い羽織と紺の柄
    "G": (222, 182, 84), "g": (150, 120, 50),                              # 帯の金の線
    "O": (36, 36, 50), "o": (18, 18, 28),
    "L": (64, 110, 240), "l": (34, 60, 160),                               # 青い組紐
    "K": (26, 28, 42), "k": (12, 12, 22), "Q": (54, 62, 112),              # 黒い袴（紺のひだ）
    "E": (30, 30, 40), "e": (12, 12, 18),                                  # ブーツ・柄・鞘
    "V": (200, 214, 240), "v": (100, 116, 160), "B": (240, 248, 255), "Y": (222, 182, 84), "T": (64, 110, 240),
}
TOP = [
    "..H...H.H....",
    ".HHH.HHHHH.H.",
    "HHIHHHHHHHHH.",
    "HHHHHHIHHHHhh",
]
FACE = [
    "HHHHHHIHHHHhh",
    "HHHHHHHHIHHhh",
    "HHHHHHHHHHHhh",
    "HHSHHHHHHHHhh",
    "HSSSSHHHHHhhh",
    "NNSSNNHHHHhhh",
    "SaSSaASHHhhhh",
    "SSSSSmSSHhhCh",
    "SSSSSSSHRhCCc",
    ".sSSSSHHRhCc.",
    "..ssSSHhRCc..",
    ".......C.c...",
]
HEADS = variants(TOP, FACE)
LOOK = dict(pal=PAL, heads=HEADS, head_anchor=(5, 15), outfit="kimono", haori=True, legs="hakama", shoes="boot",
            sleeve="wide", arm=("J", "j"), cuff="n", weapon="katana", saya=True, hair_len=13, tips=True,
            tip_from=16, hair_vol=6.0, wave=2.2)


def draw(pose=None):
    return rig7.draw(LOOK, pose)


# ---------------------------------------------------------------- HD（1 ドットを 2×2 に細かく描く版）
# 顔は 1/2 ドット単位の手描き（26×32、左向きの 3/4）。紺の髪は毛束ごとに影（6）とつや（I）、後ろ髪の毛先が白銀。
# 金の瞳は上が濃く（4）下が明るい（5）、白いハイライト（3）。右目の下に泣きぼくろ（m）、右耳に細長い青い水晶。
PAL_HD = dict(PAL)
PAL_HD.update({
    "6": (34, 36, 88), "2": (222, 178, 168), "4": (168, 104, 22), "5": (255, 228, 130), "3": (255, 252, 246),
    "r": (40, 90, 200), "N": (30, 22, 40), "M": (176, 84, 86), "m": (110, 60, 64),
})
HEAD_HD = [
    ".......H.....H............",
    "......HH....HH....H.......",
    "..H..HHH...HHH...HH.......",
    "..HH.HHHH.HHHHH.HHH..H....",
    "...HHHHHHHHHHHHHHHHHHH....",
    "..HHHHHIIIHHHHHHHHHHHHH...",
    ".HHHIIHHHHIIHHHHHHHHHHHh..",
    ".HHIHHHHHHHHIIHHHHHHHHHhh.",
    "HHHHHHHHHHHHHHHHHHHHHHhhh.",
    "HHHHHHHHHHHHHHHHHHHHHhhhh.",
    "HHH6HHHH6HHHHH6HHHHHHhhhhh",
    "HHH6HHHH6HHHHH6HHHHHhhhhhh",
    "HH6HHHHH6HHHH6HHHHHHhhhhhh",
    "HH6HHHH6HHHHH6HHHHHhhhhhhh",
    "H6HH2HH6HH2HH6HHHHHhhhhhhh",
    "H6H22H6HH22HH6HHHHhhhhhhh.",
    "6HS22H6HS2S2HHHHHHhhhhhhh.",
    "HSSSS6HSSSS6HHHHHhhhhhhhh.",
    "S6SSSS6666SHSHHHHhhhhhhhh.",
    "NNSSSNNNNNNHSHHHhhhhhhhCh.",
    "4aSSN3444aNSSSHHhhhhhhCCh.",
    "a5SSS3a3a5aSSsSHhhhhhCCc..",
    "SSSSSS3555NSSsSHhhhhCCcc..",
    "SSSSSSSSSSSmSsSRHhhhCCc...",
    "sSSSSSSSSSSSSsSRhhhCCcc...",
    "S2SSSSSSSSSSssRR3hCcc.....",
    ".SSSSSSSSSSSsHhRhCc.......",
    ".SSSMMSSSSSSsHHrhC........",
    "..SSSSSSSSSssHHr..........",
    "...sSSSSSSsshH............",
    ".....sssss..hH............",
]


def _var(base, rows):
    out = list(base)
    for j, pre in rows.items():
        out[j] = pre + base[j][len(pre):]
    return out


HEADS_HD = {
    "normal": HEAD_HD,
    "closed": _var(HEAD_HD, {19: "SSSSSSSSSSH", 20: "SSSSSSSSSSS", 21: "NNSSSNNNNNN", 22: "SSSSSSNNNSS"}),
    "shout": _var(HEAD_HD, {18: "SS6SSSSS666", 19: "NNSS6NNNNNNH", 26: ".SSSNNSSSSSS", 27: ".SSSMMSSSSSS"}),
}
LOOK_HD = dict(LOOK, hd=2, pal=PAL_HD, heads_hd=HEADS_HD, head_anchor_hd=(10, 31))


def draw_hd(pose=None):
    return rig7.draw(LOOK_HD, pose)
