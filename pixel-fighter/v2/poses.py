# -*- coding: utf-8 -*-
"""技の流れのキーポーズ（角度は度。0=右, 90=下, 180=左(前), -90=上）。
キャラは左向き：前 = 180°方向。
"""

KEY = [
    ("構え", "q", dict(fan="closed")),
    ("踏み込み（予備動作）", "s", dict(
        lean=-2, hip=(2, -22.5), f_thigh=150, f_shin=96, b_thigh=58, b_shin=108,
        f_up=-40, f_low=-80, b_up=110, b_low=150, fan="closed", fan_ang=-70,
        tail=-3, hair=1, face="normal")),
    ("一閃（横薙ぎ）", "s", dict(
        lean=9, hip=(-3, -22.5), f_thigh=142, f_shin=96, b_thigh=40, b_shin=52,
        f_up=186, f_low=182, b_up=60, b_low=20, fan="open", fan_ang=205,
        tail=4, hair=4, face="shout")),
    ("二閃（返し）", "s", dict(
        lean=5, hip=(-2, -23), f_thigh=130, f_shin=94, b_thigh=55, b_shin=75,
        f_up=140, f_low=110, b_up=70, b_low=40, fan="open", fan_ang=110,
        tail=3, hair=3, face="normal")),
    ("三閃（打ち上げ）", "s", dict(
        lean=-5, hip=(0, -26), f_thigh=112, f_shin=95, b_thigh=70, b_shin=95,
        f_up=-140, f_low=-128, b_up=100, b_low=140, fan="open", fan_ang=-130,
        tail=-2, hair=-2, face="shout")),
    ("舞（空中で回る）", "s", dict(
        lean=14, hip=(0, -40), f_thigh=165, f_shin=80, b_thigh=125, b_shin=60,
        f_up=-150, f_low=-160, b_up=60, b_low=30, fan="open", fan_ang=-160, fan_spread=160,
        tail=5, hair=5, face="closed")),
    ("決め：緋扇・九尾焔", "s", dict(
        lean=16, hip=(-1, -38), f_thigh=118, f_shin=110, b_thigh=50, b_shin=35,
        f_up=128, f_low=118, b_up=40, b_low=10, fan="open", fan_ang=125,
        tail=6, hair=6, face="shout")),
    ("着地", "s", dict(
        lean=8, hip=(0, -17.5), f_thigh=165, f_shin=78, b_thigh=40, b_shin=105,
        f_up=165, f_low=140, b_up=70, b_low=40, fan="open", fan_ang=95,
        tail=2, hair=3, face="normal")),
    ("残心（扇を閉じる）", "q", dict(fan="closed", face="closed")),
]
