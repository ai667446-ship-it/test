# -*- coding: utf-8 -*-
"""技の流れのキーポーズと、関節の可動域チェック。

座標は「世界座標」：原点 = 構えたときの両足の中央（地面）。y は上がマイナス。
キャラは左向き（前 = -x）。角度は度で 0=右(後ろ), 90=下, 180=左(前), 270(-90)=上。

■ 脚：地面に着いている脚は「足首の位置」で指定し、膝は IK（2関節の逆運動学）で求める。
  膝は必ず前（-x 側）に出る解を選ぶので、膝が逆に曲がることはない。
  空中の脚は角度で指定する（太もも th / すね sh）。
■ 関節の可動域（人間の目安。体の傾き lean を差し引いた「胴体に対する角度」で判定）
  - 膝   ：曲げ 0〜150°（すねは太ももより後ろにしか回らない）
  - 股関節：前へ 125°（腿上げ）〜 後ろへ 35°（踏み込みの後ろ脚）
  - 肘   ：曲げ -5〜150°（前腕は「手のひら側」にしか曲がらない）
  - 肩   ：前へ 180°（真上）〜 後ろへ 60°。真上を越えて後ろへ回すのは不可
  - 体の傾き lean：-20°（反る）〜 35°（前に倒す）
"""
import math

THIGH = SHIN = 11.0
ANKLE_Y = -2.0          # 地面に立つときの足首の高さ（草履の底が y=0）
HIP_F = (-0.8, 0.5)     # 腰の点から見た前脚・後脚の付け根（rig.py と同じ）
HIP_B = (1.2, 0.5)


def norm(a):
    """-180〜180 に"""
    return (a + 180.0) % 360.0 - 180.0


def ik_leg(hip, ankle, thigh=THIGH, shin=SHIN):
    """付け根 hip → 足首 ankle を結ぶ脚の (太もも角, すね角)。膝は前（-x）に出す。
    thigh, shin：脚の長さ（キャラごとに違う。白緋は 11・11）"""
    dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
    d = min(math.hypot(dx, dy), thigh + shin - 0.01)
    base = math.degrees(math.atan2(dy, dx))
    # 余弦定理：太もも側の角
    a = math.degrees(math.acos(max(-1, min(1, (thigh * thigh + d * d - shin * shin) / (2 * thigh * d)))))
    best = None
    for s in (1, -1):
        th = base + s * a
        kx = hip[0] + math.cos(math.radians(th)) * thigh
        ky = hip[1] + math.sin(math.radians(th)) * thigh
        if best is None or kx < best[0]:
            sh = math.degrees(math.atan2(ankle[1] - ky, ankle[0] - kx))
            best = (kx, th, sh)
    return best[1] % 360, best[2] % 360


def resolve(p, thigh=THIGH, shin=SHIN):
    """足首指定の脚を角度に直した完全なポーズを返す。"""
    p = dict(p)
    hx, hy = p["hip"]
    for k, off in (("f", HIP_F), ("b", HIP_B)):
        if k + "_foot" in p:
            fx, fy = p[k + "_foot"]
            th, sh = ik_leg((hx + off[0], hy + off[1]), (fx, fy), thigh, shin)
            p[k + "_thigh"], p[k + "_shin"] = th, sh
    return p


def check(p, lean_max=35, lean_min=-20):
    """可動域の外れを文字列のリストで返す（空なら OK）。p は resolve 済み。
    lean_max：体を前に倒せる角度（人形は腰から大きく折れるので 85 まで許す）"""
    bad = []
    lean = p.get("lean", 0)
    down = 90 - lean          # 胴体にとっての「真下」の向き
    if not lean_min <= lean <= lean_max:
        bad.append(f"体の傾き {lean:.0f}°")
    for k in "fb":
        th, sh = p[k + "_thigh"], p[k + "_shin"]
        knee = norm(th - sh)
        if not -3 <= knee <= 150:
            bad.append(f"{k}膝 {knee:.0f}°")
        hipr = norm(th - down)
        if not -35 <= hipr <= 125:
            bad.append(f"{k}股関節 {hipr:.0f}°")
        up, low = p[k + "_up"], p[k + "_low"]
        el = norm(low - up)
        if not -5 <= el <= 150:
            bad.append(f"{k}肘 {el:.0f}°")
        sh_r = (up - down) % 360          # 0=下ろす, 90=前, 180=真上, 300=後ろ60°
        if not (sh_r <= 180 or sh_r >= 300):
            bad.append(f"{k}肩 {sh_r:.0f}°")
    return bad


# ------------------------------------------------------------------ ポーズ
# s = 横向き（rig.py）, q = 斜め前（rig_q.py）, back/front = 背面・正面（rig_fb.py）

# 自然立ち（横向き）：構えから横向きに切り替わる最初の1枚の基準
STAND = dict(
    lean=0, hip=(0, -24.5), f_foot=(-3, ANKLE_Y), b_foot=(3, ANKLE_Y),
    f_up=100, f_low=130, b_up=88, b_low=110,
    fan="closed", fan_ang=110, tail=0, hair=0, face="normal")

K = {}
K["構え"] = ("q", dict(fan="closed"))

# 腰を落として重心を後ろへ。扇を頭の後ろへ担ぐ（投げる前の腕と同じ：肩を上げ、肘を深く曲げる）
K["踏み込み"] = ("s", dict(
    lean=-6, hip=(2.5, -21.5), f_foot=(-6, ANKLE_Y), b_foot=(7, ANKLE_Y),
    f_up=245, f_low=355, b_up=150, b_low=200,
    fan="closed", fan_ang=10, tail=-3, hair=-1, face="normal"))

# 前足を大きく踏み出し、体重を前へ。腕は前に伸ばし切り、後ろの腕は釣り合いで後ろへ
K["一閃"] = ("s", dict(
    lean=12, hip=(-5, -20.5), f_foot=(-15, ANKLE_Y), b_foot=(7, ANKLE_Y),
    f_up=182, f_low=184, b_up=40, b_low=60,
    fan="open", fan_ang=186, tail=4, hair=4, face="shout"))

# 振り抜いた後：腕がさらに先へ流れ、上体が少し入る（フォロースルー）
K["一閃・抜け"] = ("s", dict(
    lean=16, hip=(-6, -20), f_foot=(-15, ANKLE_Y), b_foot=(7, ANKLE_Y),
    f_up=160, f_low=175, b_up=35, b_low=55,
    fan="open", fan_ang=170, tail=6, hair=6, face="shout"))

# 返しの前：肘から扇を振り上げる
K["二閃・振り上げ"] = ("s", dict(
    lean=6, hip=(-5, -21.5), f_foot=(-15, ANKLE_Y), b_foot=(7, ANKLE_Y),
    f_up=250, f_low=300, b_up=70, b_low=100,
    fan="open", fan_ang=300, tail=3, hair=2, face="normal"))

# 斬り下ろし：腰を沈め、腕は斜め下へ振り切る
K["二閃"] = ("s", dict(
    lean=20, hip=(-6, -19), f_foot=(-15, ANKLE_Y), b_foot=(7, ANKLE_Y),
    f_up=128, f_low=145, b_up=55, b_low=85,
    fan="open", fan_ang=120, tail=5, hair=5, face="shout"))

# 斬り上げ：前脚で地面を押して伸び上がり、後ろ足を引き寄せる。腕は前上方へ
K["三閃"] = ("s", dict(
    lean=-8, hip=(-8, -24), f_foot=(-14, ANKLE_Y), b_foot=(1, ANKLE_Y),
    f_up=222, f_low=236, b_up=100, b_low=150,
    fan="open", fan_ang=238, tail=-2, hair=-3, face="shout"))

# 跳ぶ前の沈み込み：両足をそろえ、膝と股関節を深く曲げる。腕は胸に引き寄せる（回転を速める）
K["舞・溜め"] = ("s", dict(
    lean=22, hip=(-8, -16.5), f_foot=(-12, ANKLE_Y), b_foot=(-4, ANKLE_Y),
    f_up=120, f_low=230, b_up=80, b_low=150,
    fan="open", fan_ang=220, fan_spread=100, tail=2, hair=3, face="closed"))

# 踏み切り①：後ろ脚はまだ地面を押している（ほぼ伸び切る）。前の膝が先に上へ振り上がり、腕も振り上げる
K["離陸1"] = ("s", dict(
    lean=10, hip=(-12.6, -23), b_foot=(-4, ANKLE_Y),
    f_thigh=168, f_shin=112,
    f_up=200, f_low=228, b_up=60, b_low=90,
    fan="open", fan_ang=225, fan_spread=110, tail=1, hair=2, face="shout"))

# 踏み切り②：体が浮く。前の膝は高く、後ろ脚は伸びたまま遅れてついてくる（両足が同時には上がらない）
K["離陸2"] = ("s", dict(
    lean=6, hip=(-13, -32), air=True,
    f_thigh=188, f_shin=112, b_thigh=82, b_shin=74,
    f_up=228, f_low=250, b_up=75, b_low=110,
    fan="open", fan_ang=245, fan_spread=120, tail=1, hair=2, face="closed"))

# 空中：膝を抱え込み、扇を頭上に掲げて全開（ここから回転を止めて振り下ろしへ）
K["舞"] = ("s", dict(
    lean=4, hip=(-14, -50), air=True,
    f_thigh=175, f_shin=100, b_thigh=125, b_shin=75,
    f_up=262, f_low=275, b_up=120, b_low=170,
    fan="open", fan_ang=270, fan_spread=160, tail=5, hair=5, face="closed"))

# 決め：空中から体ごと振り下ろす。前脚は着地に向けて伸ばし、後ろ脚は畳んだまま
K["決め"] = ("s", dict(
    lean=24, hip=(-16, -42), air=True,
    f_thigh=135, f_shin=105, b_thigh=70, b_shin=20,
    f_up=125, f_low=140, b_up=40, b_low=70,
    fan="open", fan_ang=115, tail=6, hair=6, face="shout"))

# 接地：前足が先に地面に着く。後ろ脚はまだ空中で畳んだまま
K["接地"] = ("s", dict(
    lean=20, hip=(-18, -21), f_foot=(-24, ANKLE_Y),
    b_thigh=105, b_shin=35,
    f_up=130, f_low=146, b_up=50, b_low=80,
    fan="open", fan_ang=122, tail=6, hair=6, face="shout"))

# 着地：衝撃を膝と股関節で吸収して低い姿勢。後ろ脚は膝を深く曲げて踏ん張る
K["着地"] = ("s", dict(
    lean=18, hip=(-16, -15.5), f_foot=(-24, ANKLE_Y), b_foot=(-6, ANKLE_Y),
    f_up=135, f_low=150, b_up=60, b_low=95,
    fan="open", fan_ang=130, tail=3, hair=4, face="normal"))

# 空中で回る途中（横向きの1枚。左右反転して「背中を相手に向けた」コマに使う）
K["舞・回転"] = ("s", dict(
    lean=0, hip=(-13.5, -44), air=True,
    f_thigh=120, f_shin=95, b_thigh=95, b_shin=80,
    f_up=110, f_low=225, b_up=95, b_low=200,
    fan="open", fan_ang=230, fan_spread=90, tail=4, hair=4, face="closed"))

# 残心の直前に通る横向きの立ち姿（着地した位置）
STAND_END = dict(STAND, hip=(-15, -24.5), f_foot=(-18, ANKLE_Y), b_foot=(-12, ANKLE_Y),
                 fan="open", fan_ang=120, face="closed")

K["残心"] = ("q", dict(fan="closed", face="closed"))

# 動きの設定シートに載せる順番
ORDER = ["構え", "踏み込み", "一閃", "二閃", "三閃", "舞", "決め", "着地", "残心"]

# 残心での立ち位置（q は自分の足の位置が固定なので、x だけずらして置く）
END_X = -15


if __name__ == "__main__":
    for name, (v, p) in K.items():
        if v != "s":
            continue
        r = resolve(p)
        b = check(r)
        print(f"{name:10s}", "OK" if not b else "NG " + ", ".join(b),
              " 前脚 %.0f/%.0f 後脚 %.0f/%.0f" % (r["f_thigh"], r["f_shin"], r["b_thigh"], r["b_shin"]))
