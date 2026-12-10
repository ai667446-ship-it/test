# -*- coding: utf-8 -*-
"""凪・紫苑の顔のドット（左向き 13×16）。目の行だけ差し替えて normal / closed / shout を作る"""


def variants(top, face_rows, hair_char="H"):
    """top：頭の上（耳・お団子）4 行。face_rows：元の 12 行（目は 6・7 行目）"""
    n = top + face_rows
    closed = list(n)
    closed[10] = "SSSSSS" + n[10][6:]
    closed[11] = "NNSSNN" + n[11][6:]
    shout = list(n)
    shout[10] = "NSSSNN" + n[10][6:]
    shout[11] = "SaSSaa" + n[11][6:]
    shout[13] = "MMSSSS" + n[13][6:]
    j = lambda rows: "\n" + "\n".join(rows) + "\n"
    return {"normal": j(n), "closed": j(closed), "shout": j(shout)}


FACE = [
    ".HHHHHIHHHH..",
    "HHHHHHHHIHHh.",
    "HHHHHHHHHHHhh",
    "HHHSHHHHHHHhh",
    "HSSSSSHHHHhhh",
    "NNSSNNHHHHhhh",
    "SaSSaAHHHhhhh",
    "SSSSSSSHHhhhh",
    "SSSSSSHHHhhhh",
    ".sSSSHHHhhhh.",
    "..ssSHHhhhh..",
]
