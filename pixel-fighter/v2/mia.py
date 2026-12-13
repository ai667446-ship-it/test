# -*- coding: utf-8 -*-
"""白夜ミア（しらや みあ）— 精霊召喚士。設定資料 ref/mia_design.png・技一覧 ref/mia_belial_skills.png（メモ ref/mia_belial.md）。
上級悪魔ベリアルを召喚して二人で戦う。属性なし・「氣」（金〜黄の光）を使う武闘派。素早い連打とコンビネーション。
銀髪ロング（毛先が黄）＋お団子と黄色いリボン、黄色い瞳、黒いスーツ・白いシャツ・黄色いネクタイ、黒い指ぬき手袋、黒いヒール。
"""
import rig7
from rig7 import THIGH, SHIN, W, H, OX, OY, STAND  # noqa: F401

PAL = {
    "H": (214, 216, 228), "h": (150, 152, 172), "I": (252, 252, 255),     # 銀髪
    "C": (255, 226, 110), "c": (232, 184, 50),                             # 毛先の黄
    "S": (250, 228, 214), "s": (216, 182, 170),
    "a": (255, 210, 50), "A": (255, 248, 196), "N": (60, 44, 20),          # 黄色い瞳
    "M": (210, 110, 110), "m": (120, 40, 50),
    "D": (24, 24, 32), "d": (10, 10, 16),                                  # 黒いスーツ
    "W": (244, 244, 250), "w": (200, 202, 214),                            # 白いシャツ
    "R": (255, 206, 40),                                                   # 黄色いネクタイ
    "G": (240, 196, 70), "g": (170, 126, 30),                              # 金のボタン・縁
    "Y": (255, 220, 60), "y": (210, 160, 30), "B": (255, 250, 220),        # リボン・耳飾り
    "L": (244, 244, 250), "l": (200, 202, 214),                            # シャツの袖口
    "K": (22, 22, 30), "k": (10, 10, 16), "Q": (50, 50, 64),               # 黒いパンツ
    "E": (20, 20, 28), "e": (8, 8, 12),                                    # ヒール・手袋
    "V": (240, 196, 70), "v": (170, 126, 30), "O": (40, 40, 52), "o": (20, 20, 28), "T": (240, 196, 70),
    "X": (24, 24, 32), "x": (10, 10, 16),
}
# 左向き 13×16：頭のてっぺんにお団子（黄色いリボン）、前髪、黄色い瞳、耳に金の飾り
TOP = [
    "....hHHh.....",
    "...YHHHHY....",
    "..hHHHHHHHh..",
    ".HHHHHHIHHHH.",
]
FACE = [
    "HHHIHHHHHHHhh",
    "HHHHHHHHIHHhh",
    "HSHHSHHHHHHhh",
    "SSSSSSSHHHHhh",
    "SSSSSSSHHHhhh",
    "aASaASSHHHhhh",
    "SSSSSSSSHhhhh",
    "SSSSSSSHYhhhh",
    "SMSSSSSHHhhhh",
    ".SSSSSSHHhhhh",
    "..SSSSHHhhhh.",
    "...sSHHhhhhh.",
]


def _face(eyes=None, mouth=None):
    f = list(FACE)
    if eyes is not None:
        f[5] = eyes + f[5][len(eyes):]
    if mouth is not None:
        f[8] = mouth + f[8][len(mouth):]
    return "\n" + "\n".join(TOP + f) + "\n"


HEADS = {
    "normal": _face(),
    "closed": _face(eyes="SNSSNS"),                              # 目を閉じる・被弾
    "shout": _face(eyes="aASaAS", mouth="mMSSS"),                # 掛け声
    "glow": _face(eyes="AASAAS"),                                # 氣を込める（瞳が光る）
    "smile": _face(eyes="NaSNaS", mouth="SMMSS"),                # 笑顔
}
HEADS["reso"] = HEADS["glow"]
LOOK = dict(pal=PAL, heads=HEADS, head_anchor=(5, 15), outfit="blazer", legs="pants", shoes="heel",
            sleeve="slim", arm=("D", "d"), cuff="W", glove=True, hair_len=-10, tips=True, tip_from=-6,
            hair_vol=9.0, wave=2.0)


def draw(pose=None):
    return rig7.draw(LOOK, pose)
