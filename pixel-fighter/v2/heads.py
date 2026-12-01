# -*- coding: utf-8 -*-
"""頭部は手描き（顔は自動生成だと崩れるため）。
H/h 髪  S/s 肌  k まつげ・瞳  a 琥珀  R/r 緋  T 青緑
ANCHOR = 首の付け根に合わせる点（グリッド内座標）
"""

# 横（左向き・やや斜め）
SIDE = {
    "normal": """
...H......H..
..HRH....HR..
..HRHh..HRR..
.HHHHHHHHHH..
HHHHHHHRHHHh.
HHHHHHHHHHHhh
HSHHSHHHHHHhh
HSSSSSSSHHHhh
SkSSSkkSHHHhh
SaSSSkaRHHHhh
SSSSSSSrHHHhh
.SSSSSSSHHhh.
..sSSSSHHHh..
....sSSHHhh..
""",
    "closed": """
...H......H..
..HRH....HR..
..HRHh..HRR..
.HHHHHHHHHH..
HHHHHHHRHHHh.
HHHHHHHHHHHhh
HSHHSHHHHHHhh
HSSSSSSSHHHhh
SSSSSSSSHHHhh
SkSSSkkRHHHhh
SSSSSSSrHHHhh
.SSSSSSSHHhh.
..sSSSSHHHh..
....sSSHHhh..
""",
    "shout": """
...H......H..
..HRH....HR..
..HRHh..HRR..
.HHHHHHHHHH..
HHHHHHHRHHHh.
HHHHHHHHHHHhh
HSHHSHHHHHHhh
HSSSSSSSHHHhh
kSSSSkkSHHHhh
SaSSSaaRHHHhh
SSSSSSSrHHHhh
.SrrSSSSHHhh.
..sSSSSHHHh..
....sSSHHhh..
""",
}
SIDE_ANCHOR = (6, 13)

FRONT = """
..H.......H..
.HRH.....HRH.
.HRHh...hHRh.
HHHHHHHHHHHHh
HHHHHHRHHHHHh
HHHHHHHHHHHHh
HHHSHHSHHSHHh
HHHSSSSSSSHHh
HHHkSSSSSkHHh
HHRaSSSSSaRHh
HHHSSSSSSSHHh
HhHHSSSSSHHhh
HhHHHSSSHHHhh
.hH...S...Hh.
"""
FRONT_ANCHOR = (6, 13)

BACK = """
..H.......H..
.HRH.....HRH.
.hRHh...hHRh.
HHHHHHHHHHHHh
HHHHHHHHHHHHh
HHHHHHHHHHHHh
HHHHHHhHHHHHh
HHHHHHhHHHHhh
HHHHHhHhHHHhh
HHHHHhHhHHHhh
HhHHHhHhHHHhh
HhHHhHHHhHhhh
HhHHhHHHhHhhh
.hHHhHHHhHhh.
"""
BACK_ANCHOR = (6, 13)


# 斜め前（3/4・左向き）— 開幕の立ち姿用。顔の肌は6ドット幅
QUARTER = {
    "normal": """
...H......H..
..HRH....HR..
..HRHh..HRR..
.HHHHHHHHHH..
HHHHHRHHHHHh.
HHHHHHHHHHHhh
HSHHSHHHHHHhh
HSSSSSHHHHHhh
HkSSkkSHHHHhh
HSSSkaRHHHHhh
HSSSSSrHHHhh.
.SSSSSSHHhh..
..sSSSHHhhh..
...sSSHhhh...
""",
    "closed": """
...H......H..
..HRH....HR..
..HRHh..HRR..
.HHHHHHHHHH..
HHHHHRHHHHHh.
HHHHHHHHHHHhh
HSHHSHHHHHHhh
HSSSSSHHHHHhh
HSSSSSSHHHHhh
HkSSkkRHHHHhh
HSSSSSrHHHhh.
.SSSSSSHHhh..
..sSSSHHhhh..
...sSSHhhh...
""",
}
QUARTER_ANCHOR = (4, 13)
