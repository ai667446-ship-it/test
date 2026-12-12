# -*- coding: utf-8 -*-
"""しずく手打ちドット 2：部品ごとの層に分けて、shade.py で光と影の面を入れる"""
import shizuku_hp as S
from shade import shade
from pix import render

PAL = dict(S.PAL)
MATS = {
    "hair": dict(chars="HLW", lines="dD", ramp="DdHL", out="O", lit_out="d",
                 th=[-0.05, 0.28, 0.62], round=3.0, turn=0.45),
    "coral": dict(chars="QR", lines="q", ramp="qQR", out="P", lit_out="q", th=[0.1, 0.55]),
    "skin": dict(chars="ST", ramp="sST", out="o", lit_out="s", th=[-0.25, 0.62], round=2.0, turn=0.12, down=0.0),
    "cloth": dict(chars="CXV", lines="x", ramp="xXCV", out="c", lit_out="x",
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
    return shade(layers(), MATS, S.W_, S.H_)


if __name__ == "__main__":
    import sys
    render(build(), PAL, 8).save(sys.argv[1])
