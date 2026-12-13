# -*- coding: utf-8 -*-
"""雑魚兵士（武装集団「黒蛇」の戦闘員）— ノアの任務動画の相手。
顔を覆うヘルメットに赤く光る横長のバイザー、口元は灰色の防護マスク。濃い灰の戦闘服に黒い防弾ベスト、肩に赤い隊章、
黒いブーツと手袋。武器は電撃警棒（先が赤く光る）か大型ナイフ。
"""
import rig7
from rig7 import THIGH, SHIN, W, H, OX, OY, STAND  # noqa: F401

PAL = {
    "H": (70, 74, 82), "h": (44, 46, 54), "I": (110, 114, 124),
    "S": (34, 34, 42), "s": (20, 20, 26),                                 # 手袋・首（黒い目出し帽）
    "X": (88, 94, 84), "x": (52, 56, 50), "U": (136, 142, 128),             # ヘルメット（つやは U）
    "a": (236, 52, 52), "A": (255, 170, 150), "N": (40, 10, 14),          # 赤いバイザー
    "Z": (124, 128, 136), "z": (80, 84, 92),                              # 防護マスク
    "M": (186, 86, 88),
    "D": (100, 106, 94), "d": (64, 68, 60),                                 # 戦闘服
    "O": (30, 32, 38), "o": (16, 16, 22),                                 # 防弾ベスト・ベルト
    "W": (200, 200, 206), "w": (150, 150, 160),
    "R": (210, 40, 40),                                                   # 赤い隊章
    "G": (170, 170, 176), "g": (110, 110, 118),
    "Y": (170, 170, 176), "y": (110, 110, 118), "B": (220, 224, 232),     # ナイフの刃
    "L": (100, 106, 94), "l": (64, 68, 60),
    "K": (84, 90, 80), "k": (54, 58, 52), "Q": (116, 122, 108),              # ズボン
    "E": (22, 22, 28), "e": (10, 10, 16),                                 # ブーツ・手袋・警棒
    "V": (150, 154, 164), "v": (100, 104, 112), "T": (150, 154, 164),
    "C": (70, 74, 82), "c": (44, 46, 54),
}
# 左向き 13×16：ヘルメットの丸い頭、目の高さに横長の赤いバイザー、口元はマスク
TOP = [
    ".....XXXX....",
    "...XUUXXXXx..",
    "..XUXXXXXXXx.",
    ".XXXXXXXXXXxx",
]
FACE = [
    "XXXXXXXXXXXxx",
    "xxxxxxxXXXXxx",
    "aAaaaaxXXXXxx",
    "aaaaaaxXXXXxx",
    "NNNNNNxXXXxxx",
    "ZZZZZzxXXXxxx",
    "ZzZzZzxXXXxx.",
    "ZZZZZzxXXxxx.",
    ".ZZZZzxXXxx..",
    "..zzzzxxxx...",
    "....zzzz.....",
    ".....ss......",
]


def _head(visor=None):
    f = list(FACE)
    if visor is not None:
        f[2], f[3] = visor
    return "\n" + "\n".join(TOP + f) + "\n"


HEADS = {
    "normal": _head(),
    "closed": _head(("NaNNaNxXXXXxx", "NNNNNNxXXXXxx")),        # 気絶：バイザーの光がほぼ消える
    "shout": _head(("AAAAAAxXXXXxx", "aAaaAaxXXXXxx")),        # 襲いかかる：強く光る
    "glow": _head(("AAAAAAxXXXXxx", "aAaaAaxXXXXxx")),
}
HEADS["reso"] = HEADS["glow"]
LOOK = dict(pal=PAL, heads=HEADS, head_anchor=(5, 15), outfit="tactical", legs="pants", shoes="boot",
            sleeve="slim", arm=("D", "d"), cuff="o", glove=True, weapon="baton", hair_len=None)


def draw(pose=None):
    return rig7.draw(LOOK, pose)


class _Variant:
    """武器違い（draw_char に渡すモジュールの代わり）"""

    def __init__(self, name, **kw):
        self.__name__ = name
        self.LOOK = dict(LOOK, **kw)

    def draw(self, pose=None):
        return rig7.draw(self.LOOK, pose)


BATON = _Variant("grunt_baton")
KNIFE = _Variant("grunt_knife", weapon="knife")
