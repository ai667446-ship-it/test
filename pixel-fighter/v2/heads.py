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
HSHHSHHHHHHHhhh
HSSSSSSSHHHHhhh
SkSSSkkSHHHHhhh
SaSSSkaRHHHhhhh
SSSSSSSrHHHhhhh
.SSSSSSSHHhhhh.
..sSSSSHHHhhh..
....sSSHHhhh...
""",
    "closed": """
...H......H....
..HRH....HRh...
..HRHh..HRRh...
.HHHHHHHHHHhh..
HHHHHHHRHHHHhh.
HHHHHHHHHHHHhhh
HSHHSHHHHHHHhhh
HSSSSSSSHHHHhhh
SSSSSSSSHHHHhhh
SkSSSkkRHHHhhhh
SSSSSSSrHHHhhhh
.SSSSSSSHHhhhh.
..sSSSSHHHhhh..
....sSSHHhhh...
""",
    "shout": """
...H......H....
..HRH....HRh...
..HRHh..HRRh...
.HHHHHHHHHHhh..
HHHHHHHRHHHHhh.
HHHHHHHHHHHHhhh
HSHHSHHHHHHHhhh
HSSSSSSSHHHHhhh
kSSSSkkSHHHHhhh
SaSSSaaRHHHhhhh
SSSSSSSrHHHhhhh
.SrrSSSSHHhhhh.
..sSSSSHHHhhh..
....sSSHHhhh...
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
HHHSHHSHHSHHSHHhh
HHHHSSSSSSSSHHHhh
HHHkkSSSSSkkHHHhh
HHHkaSSSSSakHHHhh
HHHRSSSSSSSRHHhhh
HhHHSSSSSSSHHHhhh
HhHHHSSSSSHHHhhh.
HhhH..SSS..Hhhh..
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


# 斜め前（3/4・左向き）— 開幕の立ち姿用。顔の肌は6ドット幅
QUARTER = {
    "normal": """
...H......H....
..HRH....HRh...
..HRHh..HRRh...
.HHHHHHHHHHhh..
HHHHHRHHHHHHhh.
HHHHHHHHHHHHhhh
HSHHSHHHHHHHhhh
HSSSSSHHHHHHhhh
HkSSkkSHHHHhhhh
HSSSkaRHHHHhhhh
HSSSSSrHHHhhhh.
.SSSSSSHHhhhh..
..sSSSHHhhhh...
...sSSHhhh.....
""",
    "closed": """
...H......H....
..HRH....HRh...
..HRHh..HRRh...
.HHHHHHHHHHhh..
HHHHHRHHHHHHhh.
HHHHHHHHHHHHhhh
HSHHSHHHHHHHhhh
HSSSSSHHHHHHhhh
HSSSSSSHHHHhhhh
HkSSkkRHHHHhhhh
HSSSSSrHHHhhhh.
.SSSSSSHHhhhh..
..sSSSHHhhhh...
...sSSHhhh.....
""",
}
QUARTER_ANCHOR = (4, 13)
