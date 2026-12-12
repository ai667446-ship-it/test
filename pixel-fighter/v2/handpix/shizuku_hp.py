# -*- coding: utf-8 -*-
"""鳴海 しずく：1 ドットずつ手で打った立ち絵（試作）。48×84、左向きの 3/4、約 3 頭身。
色は素材ごとに 4〜6 段（影は青寄り・光は白寄りに色相をずらす）、輪郭は素材ごとの濃い色。"""
from pix import render

PAL = {
    # 髪（淡い水色）と毛先（コーラル）
    "O": (64, 72, 130), "D": (110, 126, 192), "d": (146, 166, 222), "H": (186, 206, 244), "L": (218, 232, 255),
    "W": (250, 252, 255), "P": (160, 76, 110), "q": (214, 112, 146), "Q": (240, 150, 176), "R": (250, 190, 206),
    # 肌・目・口
    "o": (176, 108, 112), "s": (232, 178, 170), "S": (253, 230, 218), "T": (255, 244, 236), "b": (248, 184, 186),
    "m": (196, 92, 108), "E": (40, 36, 70), "i": (18, 92, 138), "I": (36, 170, 206), "J": (140, 236, 244),
    "w": (255, 255, 255),
    # 白い服（影は青紫寄り）・黒・金
    "c": (110, 116, 160), "x": (178, 186, 222), "X": (212, 218, 240), "C": (238, 241, 252), "V": (255, 255, 255),
    "K": (30, 28, 44), "k": (14, 12, 22), "y": (176, 116, 30), "Y": (232, 170, 52), "G": (255, 220, 110),
    "g": (255, 246, 200),
}
W_, H_ = 48, 84


def canvas():
    return [["."] * W_ for _ in range(H_)]


def put(cv, x0, y0, rows, remap=None):
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch == ".":
                continue
            if remap and j >= remap[0]:
                ch = remap[1].get(ch, ch)
            x, y = x0 + i, y0 + j
            if 0 <= x < W_ and 0 <= y < H_:
                cv[y][x] = ch


def segs(cv, y, *ss):
    for x, s in ss:
        put(cv, x, y, [s])


BACK_HAIR = [
    "...OOOO.............",
    "..OHHHHOO...........",
    ".OHHHHHHdO..........",
    ".OHHHHHHHdO.........",
    "OHHHHHHHHdDO........",
    "OHHHHHHHHHdDO.......",
    "OHHHLHHHHHdDO.......",
    "OHHHLHHHHHHdDO......",
    "OHHHLHHHHHHdDO......",
    "OHHHHLHHHHHdDDO.....",
    "OHHHHLHHHHHHdDO.....",
    ".OHHHLHHHHHHdDDO....",
    ".OHHHHLHHHHHHdDO....",
    ".OHHHHLHHHHHHdDDO...",
    ".OHHHHHLHHHHHHdDO...",
    "..OHHHHLHHHHHHdDDO..",
    "..OHHHHLHHHHHHHdDO..",
    "..OHHHHHLHHHHHHdDDO.",
    "..OHHHHHLHHHHHHHdDO.",
    "...OHHHHLHHHHHHHdDO.",
    "...OHHHHHLHHHHHHdDDO",
    "...OHHHHHLHHHHHHHdDO",
    "...OHHHHHHLHHHHHHdDO",
    "....OHHHHHLHHHHHHdDO",
    "....OHHHHHRHHHHHHdDO",
    "....OHHHRHRHHHRHHdDO",
    "....ORHRHRRRHRHRRqDO",
    "....ORRRRRRRRRRRRqqO",
    "....ORRRRQRRRRRRQqqO",
    "....OQRRRQRRRRRQQqO.",
    "....OQQRRQQRRRQQQqO.",
    ".....OQQRQQQRQQQqqO.",
    ".....OQQQQQQQQQQqO..",
    ".....OQQQqQQQqQQqO..",
    "......OQqOQQqOQqO...",
    "......OqO.OqO.OqO...",
    ".......O...O...O....",
]
FAR_SLEEVE = [
    "..cccc....",
    ".cXCCCc...",
    "cXCCCCCc..",
    "cXCxCCCCc.",
    "cXCCxCCCc.",
    "cXCCCxCCc.",
    "cKKKKKKKc.",
    "cXCCxCCCc.",
    "cXCxCCxCc.",
    "cXCCCxCCc.",
    "cXCCxCCxc.",
    ".cXCCCCc..",
    ".cXXXXXc..",
    ".ccXXXcc..",
    "..csSSc...",
    "...ooo....",
]
LEG = [                       # 太もも（素肌）→ レースの縁 → 白いニーハイ
    "oSSSSo.",
    "oSSSSso",
    "oSTSSso",
    "oSSSsso",
    "cVVVVVc",
    "cXCXCXc",
    "cCCCCxc",
    "cCCCCxc",
    "cCVCCxc",
    "cCVCCxc",
    "cCCCCxc",
    "cCCCxxc",
    ".cCCCxc",
    ".cCCCxc",
    ".cCVCxc",
    ".cCCCxc",
    ".cCCxxc",
    ".cCCCxc",
]
BOOT = [                      # 白い厚底ブーツ（金の靴ひも・金の縁・黒い底）
    "...cCCCCxc.",
    "...cGCCCxc.",
    "...cCGCCxc.",
    "..ccGCCCxc.",
    ".cCCCCCCxc.",
    "cCVCCCCCCxc",
    "cCCCCCCCxxc",
    "cYYYYYYYYYc",
    "kKKKKKKKKKk",
    "kKKKKKKKKKk",
    ".kkkkkkkkk.",
]
SKIRT = [
    ".....cccccccccccccc......",
    "....cCCCCCCCCCCCCCCc.....",
    "...cCCVCCCCCCCCCCCxCc....",
    "...cCVCCCxCCCCxCCCxxc....",
    "..cCCVCCCxCCCCxCCCCxxc...",
    "..cCVCCCCxCCCCCxCCCCxc...",
    ".cCCVCCCCxCCCCCxCCCCxxc..",
    ".cCVCCCCCxCCCCCCxCCCCxc..",
    "cCCVCCCCxCCCCCCCxCCCCxxc.",
    "cXVVXVVXVVXVVXVVXVVXVVXc.",
    "cVVcVVcVVcVVcVVcVVcVVcVc.",
    ".c..c..c..c..c..c..c..c..",
]
TORSO = [
    ".....oSSo.........",
    "....cCKKCc........",
    "....cKGKKc........",
    "..ooSSSSSSoo......",
    ".oSSSSSSSSSSso....",
    "oSSTSSSSSSSSSso...",
    "cVVVVVVVVVVVVVc...",
    "cXVXVXVXVXVXVXc...",
    "cCCCKKCKKCCCCxc...",
    "cCCCCKKKCCCCCxc...",
    "cCCCKCCCKCCCCxc...",
    "cCxCKCCCKCxCCxc...",
    ".cCxCCCCCCxCCxc...",
    ".cCxCCCCCCxCxxc...",
]
NEAR_SLEEVE = [
    "....cccccc......",
    "..ccVVVVVVcc....",
    ".cVVgVVgVVVVc...",
    ".cCCCCCCCCCxXc..",
    "cCCxCCCCxCCCxXc.",
    "cCxCCyCxCCCCCxXc",
    "cCCCyGyCCCxCCCxc",
    "cCCCCyCCCxCCCCxc",
    "cKKKKKKKKKKKKKKc",
    "cKKKKYGYKKKKKKKc",
    "cCCxCCCCxCCCCxXc",
    "cCxCCCCxCCCCxCXc",
    "cCCCCCxCCCCxCCxc",
    "cCCCCxCCCCxCCCxc",
    ".cCCxCCCCxCCCxc.",
    ".cCCCCCCxCCCCxc.",
    "..cXXXXXXXXXXc..",
    "..cXVVVVVVVVXc..",
    "..cXXXXXXXXXXc..",
    "....osSSSo......",
    ".....oooo.......",
]


def head(cv):
    S = segs
    S(cv, 3, (24, "O"))
    S(cv, 4, (22, "OOHO"))
    S(cv, 5, (21, "OHHO"))
    S(cv, 6, (13, "OOOOOOOOOOOOOOOO"))
    S(cv, 7, (10, "OOOHHHHHLLLLLHHHHHOOO"))
    S(cv, 8, (8, "OOHHHHHLLLWWWLLHHHHHHHdOO"))
    S(cv, 9, (7, "OHHHHHHLLWWWWLLHHHHHHHHHddO"))
    S(cv, 10, (6, "OHHHHHHHLLLLLLLHHHHHHHHHHHddO"))
    S(cv, 11, (6, "OHHHdHHHHHHHHHHHdHHHHHHHHHdDDO"))
    S(cv, 12, (5, "OHHHdHHHHHHHHHHdHHHHdHHHHHHdDDO"))
    S(cv, 13, (5, "OHHdHHHHHHHHHHdHHHHHdHHHHHHHdDDO"))
    S(cv, 14, (5, "OHdHHHHHHHHHHdHHHHdHHHHHHHHHHdDO"))
    S(cv, 15, (5, "OdHHHdHHHHHdSdHHHdHHHHHHHHHHHdDO"))
    S(cv, 16, (5, "OdHHdSdHHHdSSSdHdSdHHHHHHHHHHdDO"))
    S(cv, 17, (5, "OdHdSSSdHdSSSSSdSSSdHHHHHHHHHdDO"))
    S(cv, 18, (5, "OdHdSSSSdSSSSSSSSSSSdHHHHHHHHdDO"))
    S(cv, 19, (5, "OdHsSSSSSSSSSSSSSSSSSdHHHHHHHdDO"))
    S(cv, 20, (5, "OdHs" + "EEEE" + "SSS" + "EEEEEE" + "SSsdHHHHHHHHdDO"))
    S(cv, 21, (5, "OdHS" + "iwiE" + "SSS" + "EwwiiE" + "SSsdHHHHHHHHdDO"))
    S(cv, 22, (5, "OdHS" + "IIIE" + "SSS" + "EwIIiE" + "SSsdHHHHHHHHdDO"))
    S(cv, 23, (5, "OdHS" + "JJIs" + "SSS" + "sIJJIs" + "SSsdHHHHHHHHdDO"))
    S(cv, 24, (5, "OdHS" + "SEES" + "SSS" + "SsEEsS" + "SSsSdHHHHHHHdDO"))
    S(cv, 25, (5, "OdHS" + "bbSS" + "SSS" + "SSbbbS" + "SSsSSdHHHHHHdDO"))
    S(cv, 26, (5, "OdHS" + "SSSS" + "SSS" + "SSSSSS" + "SsoSSdHHHHHHdDO"))
    S(cv, 27, (5, "OdHo" + "SSSS" + "mmS" + "SSSSSS" + "soOsdHHHHHHHdDO"))
    S(cv, 28, (5, "OdH"), (9, "oSSSSSSSSSSSso"), (23, "OdHHHHHHHHdDO"))
    S(cv, 29, (5, "OdH"), (10, "oSSSSSSSSSso"), (23, "OdHHHHHHHdDO"))
    S(cv, 30, (6, "OH"), (12, "ooSSSSSoo"), (23, "OdHHHHHHdO"))
    S(cv, 31, (6, "O"), (14, "ooooo"), (24, "OdHHHHdO"))
    S(cv, 32, (6, "OHO"))
    S(cv, 33, (6, "OdO"))
    S(cv, 34, (7, "O"))
    # 星のクロスのイヤリング
    S(cv, 27, (25, "G"))
    S(cv, 28, (24, "YGY"))
    S(cv, 29, (23, "GGgGG"))
    S(cv, 30, (24, "YGY"))
    S(cv, 31, (25, "y"))


def halo(cv):
    S = segs
    S(cv, 0, (14, "g"), (27, "g"))
    S(cv, 1, (11, "yyYGYyyyyyyyyyYGYyy"))
    S(cv, 2, (8, "yyy"), (14, "g"), (27, "g"), (30, "yyy"))
    S(cv, 3, (6, "yy"), (34, "yy"))
    S(cv, 4, (7, "YY"), (34, "YY"))
    S(cv, 5, (9, "YYYYYYGYYYYYYYYYYYYYYYYY"))
    S(cv, 6, (15, "g"))


def build():
    cv = canvas()
    put(cv, 24, 20, BACK_HAIR, remap=(26, {"O": "P"}))
    put(cv, 6, 35, FAR_SLEEVE)
    put(cv, 20, 55, LEG)                       # 奥の脚
    put(cv, 19, 73, BOOT)
    put(cv, 13, 55, LEG)                       # 手前の脚
    put(cv, 10, 73, BOOT)
    put(cv, 9, 45, SKIRT)
    put(cv, 11, 32, TORSO)
    head(cv)
    put(cv, 22, 36, NEAR_SLEEVE)
    halo(cv)
    return ["".join(r) for r in cv]


if __name__ == "__main__":
    import sys
    rows = build()
    render(rows, PAL, 8).save(sys.argv[1] if len(sys.argv) > 1 else "shizuku_hp.png")
