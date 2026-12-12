# -*- coding: utf-8 -*-
"""しずく手打ちドット 2：部品ごとの層に分けて、shade.py で光と影の面を入れる"""
import shizuku_hp as S
from shade import shade, antialias
from pix import render

PAL = dict(S.PAL)
PAL.update({
    "O": (58, 52, 112), "D": (104, 102, 184), "d": (134, 150, 222), "H": (172, 200, 244),
    "L": (212, 236, 255), "W": (246, 252, 255), "a": (96, 92, 168),
    "P": (138, 58, 104), "q": (204, 98, 140), "Q": (240, 146, 170), "R": (255, 196, 204),
    "o": (168, 96, 112), "s": (236, 170, 168), "S": (254, 226, 212), "T": (255, 242, 230),
    "c": (100, 98, 150), "x": (164, 164, 214), "X": (204, 210, 240), "C": (236, 242, 252), "V": (255, 255, 255),
    "e": (140, 136, 190),
})
MATS = {
    "hair": dict(chars="HLW", lines="dD", ramp="DdHL", out="O", lit_out="d", aa="a",
                 th=[-0.05, 0.28, 0.62], round=3.0, turn=0.45),
    "coral": dict(chars="QR", lines="q", ramp="qQR", out="P", lit_out="q", th=[0.1, 0.55]),
    "skin": dict(chars="ST", ramp="sST", out="o", lit_out="s", th=[-0.25, 0.62], round=2.0, turn=0.12, down=0.0),
    "cloth": dict(chars="CXV", lines="x", ramp="xXCV", out="c", lit_out="x", aa="e",
                  th=[0.0, 0.3, 0.66], round=3.0, turn=0.5),
}


def layers():
    out = []

    def L(fn):
        cv = S.canvas()
        fn(cv)
        out.append(cv)
    L(lambda cv: S.put(cv, 24, 20, S.BACK_HAIR, remap=(26, {"O": "P"})))
    L(lambda cv: S.put(cv, 6, 35, S.FAR_SLEEVE))
    L(lambda cv: (S.put(cv, 20, 55, S.LEG), S.put(cv, 19, 73, S.BOOT)))
    L(lambda cv: (S.put(cv, 13, 55, S.LEG), S.put(cv, 10, 73, S.BOOT)))
    L(lambda cv: S.put(cv, 9, 45, S.SKIRT))
    L(lambda cv: S.put(cv, 11, 32, S.TORSO))
    L(S.head)
    L(lambda cv: S.put(cv, 22, 36, S.NEAR_SLEEVE))
    L(S.halo)
    return out


def build():
    return antialias(shade(layers(), MATS, S.W_, S.H_), MATS)


if __name__ == "__main__":
    import sys
    render(build(), PAL, 8).save(sys.argv[1])
