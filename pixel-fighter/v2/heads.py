# -*- coding: utf-8 -*-
"""頭部は手描き（顔は自動生成だと崩れるため）。
H/h 髪  S/s 肌  k まつげ・瞳  a 琥珀  R/r 緋  T 青緑
ANCHOR = 首の付け根に合わせる点（グリッド内座標）
"""

# 横（左向き・やや斜め）
SIDE = {
    "normal": """
...H......H....
..HRH....HRh...
..HRHh..HRRh...
.HHHHHHHHHHhh..
HHHHHHHRHHHHhh.
HHHHHHHHHHHHhhh
HSHHSHHSHHHHhhh
HSSSSSSSSHHHhhh
SkSSSkkSSHHHhhh
SaSSSkaRSHHhhhh
SSSSSSSrSHHhhhh
.SSSSSSSSHhhhh.
..sSSSSSHHhhh..
....sSSSHhhh...
""",
    "closed": """
...H......H....
..HRH....HRh...
..HRHh..HRRh...
.HHHHHHHHHHhh..
HHHHHHHRHHHHhh.
HHHHHHHHHHHHhhh
HSHHSHHSHHHHhhh
HSSSSSSSSHHHhhh
SSSSSSSSSHHHhhh
SkSSSkkRSHHhhhh
SSSSSSSrSHHhhhh
.SSSSSSSSHhhhh.
..sSSSSSHHhhh..
....sSSSHhhh...
""",
    "shout": """
...H......H....
..HRH....HRh...
..HRHh..HRRh...
.HHHHHHHHHHhh..
HHHHHHHRHHHHhh.
HHHHHHHHHHHHhhh
HSHHSHHSHHHHhhh
HSSSSSSSSHHHhhh
kSSSSkkSSHHHhhh
SaSSSaaRSHHhhhh
SSSSSSSrSHHhhhh
.SrrSSSSSHhhhh.
..sSSSSSHHhhh..
....sSSSHhhh...
""",
}
SIDE_ANCHOR = (6, 13)

FRONT = """
...H.........H...
..HRH.......HRH..
..HRHh.....hHRH..
.HHHHHHHHHHHHHHh.
HHHHHHHHRHHHHHHhh
HHHHHHHHHHHHHHHhh
HHSHHSHHSHHSHHHhh
HHSSSSSSSSSSSHHhh
HHSkkSSSSSkkSHHhh
HHSkaSSSSSakSHHhh
HHRSSSSSSSSSRHHhh
HhHSSSSSSSSSHHhhh
HhHHSSSSSSSHHHhhh
HhhH..SSS..HHhhh.
"""
FRONT_ANCHOR = (8, 13)

BACK = """
...H.........H...
..HRH.......HRH..
..hRHh.....hHRh..
.HHHHHHHHHHHHHHh.
HHHHHHHHHHHHHHHhh
HHHHHHHHHHHHHHHhh
HHHHHHHHHHHHHHHhh
HHHHHHHhHHHHHHHhh
HHHHHHHhHHHHHHhhh
HHHHHHhHhHHHHHhhh
HHHHHHhHhHHHHHhhh
HhHHHHhHhHHHHhhhh
HhHHHhHHHhHHHhhhh
HhhHHhHHHhHHhhhh.
"""
BACK_ANCHOR = (8, 13)
