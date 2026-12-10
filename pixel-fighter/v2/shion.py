# -*- coding: utf-8 -*-
"""紫苑（しおん）— 黒髪のお団子ふたつと長い髪、赤い瞳。水色の縁取りの黒いチャイナドレス、広い黒の袖、
黒い長靴下。紫の房のついた刀。黒い霊の玉を連れている。
刀＋体術＋毒術：連続斬り／毒霧散布／毒蝕の印（床の陣 → 毒の棘）／必殺 百花毒ノ舞（連続斬り → 毒の蓮が咲いて爆ぜる）。
"""
import rig7
from rig7 import THIGH, SHIN, W, H, OX, OY, STAND  # noqa: F401
from heads5 import variants, FACE

PAL = {
    "H": (34, 30, 46), "h": (14, 12, 22), "I": (92, 76, 130),              # 黒髪（紫のつや）
    "S": (250, 228, 220), "s": (220, 180, 174),
    "a": (226, 46, 60), "A": (136, 18, 34), "N": (20, 16, 26),             # 赤い瞳
    "M": (176, 64, 80),
    "D": (32, 28, 44), "d": (14, 12, 22),                                  # 黒いチャイナドレス
    "L": (52, 200, 208), "l": (24, 118, 136),                              # 水色の縁取り
    "K": (30, 26, 40), "k": (12, 10, 18), "Q": (76, 64, 108),              # 黒い長靴下
    "E": (26, 22, 32), "e": (10, 8, 14),
    "G": (200, 120, 255), "V": (196, 200, 222), "v": (110, 112, 136),
    "B": (244, 246, 255), "Y": (204, 172, 84), "T": (150, 76, 232),        # 刃・鍔・紫の房
}
TOP = [
    "..HHH...HHH..",
    ".HHIHH.HHHHH.",
    ".HHHHHHHHHLH.",
    "..HHHHHHHHH..",
]
HEADS = variants(TOP, FACE)
LOOK = dict(pal=PAL, heads=HEADS, head_anchor=(5, 15), outfit="qipao", legs="thighhigh", shoes="heel",
            sleeve="wide", cuff="L", weapon="katana", hair_len=-3, tips=False, hair_vol=7.5, wave=0.8)


def draw(pose=None):
    return rig7.draw(LOOK, pose)
