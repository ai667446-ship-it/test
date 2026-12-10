# -*- coding: utf-8 -*-
"""攻撃モーションの上乗せ（全キャラ共通）：キーで決めたポーズに、予備動作・フォロースルー・のけぞりを足す。

キー（どこで何をするか）はそのまま。攻撃の時刻と種類だけを Strike で渡すと、その前後に
  予備動作   腰を落とし（hip の y）、重心を後ろへ（hip の x）、上体を引き（lean）、打つ腕を引く・逆の腕を前へ
  打ち出し   キーの ease="in" の加速のまま当てる（ここでは触らない）
  フォロー   重心を攻撃の向きへ乗せ（hip の x）、上体をかぶせ（lean）、打った腕を伸ばし切り、逆の腕を後ろへ振る。
             2〜3 フレーム伸び切ったまま止めてから、少し戻り過ぎて落ち着く（減衰する揺り戻し）
  のけぞり   受けた側：上体が打たれた向きへ流れ、腕が遅れて跳ね、腰が沈む
を足す。腰・肩・腕・脚は同じ曲線で動くので連動する（脚は足首が床に付いたまま IK で曲がる）。
関節の可動域（poses.check）を外れるときは、足す量を半分 → 0 にして必ず可動域の中に収める。

座標：キャラの向きによらず「-x が前」（ポーズの座標）。lean は + が前へ倒れる。hip の y は + が下。
"""
import math

from poses import resolve, check

# 種類ごとの足し方（1 = strength 1 のとき）。腕：f_up/f_low（前の腕）・b_up/b_low（後ろの腕）
KINDS = {
    #          予備動作                                  フォロー
    "punch": dict(a=dict(lean=-8, hx=2.5, hy=1.8, f=-30, b=18), f=dict(lean=7, hx=-3.0, hy=0.6, f=10, b=-22)),
    "palm2": dict(a=dict(lean=-8, hx=2.5, hy=1.8, f=18, b=-30), f=dict(lean=7, hx=-3.0, hy=0.6, f=-22, b=10)),
    "kick":  dict(a=dict(lean=-6, hx=2.0, hy=-0.6, f=0, b=14, th=-18), f=dict(lean=-5, hx=-1.5, hy=0.0, f=0, b=-14, th=10)),
    "cast":  dict(a=dict(lean=-7, hx=2.0, hy=1.4, f=-26, b=12), f=dict(lean=5, hx=-2.0, hy=0.4, f=6, b=-10)),
    "cast2": dict(a=dict(lean=-9, hx=2.5, hy=2.0, f=-24, b=-24), f=dict(lean=6, hx=-2.5, hy=0.8, f=6, b=6)),
    "throw": dict(a=dict(lean=-9, hx=1.5, hy=0.0, f=-34, b=14), f=dict(lean=8, hx=-1.0, hy=0.0, f=12, b=-16)),
    "upslash": dict(a=dict(lean=6, hx=1.5, hy=2.5, f=-20, b=10), f=dict(lean=-6, hx=-1.0, hy=-1.2, f=10, b=-6)),
    "dash":  dict(a=dict(lean=-6, hx=2.0, hy=2.4, f=-10, b=10), f=dict(lean=4, hx=-2.0, hy=0.0, f=0, b=0)),
}
REACT = dict(lean=-15, hx=4.0, hy=1.6, f=22, b=30)       # のけぞり（strength 1）
RECOIL = dict(lean=-5, hx=1.6, hy=0.6, f=-10, b=6)        # 撃った側の反動（遠距離の当たり）
GAIN = 1.3                                                # 全体の量


class Strike:
    """t：当たる（腕が伸び切る）時刻。kind：KINDS の名前。s：強さ。wind：予備動作の長さ（秒）"""

    def __init__(self, t, kind, s=1.0, wind=0.12):
        self.t, self.kind, self.s, self.wind = t, kind, s, wind


def _bump_anticip(t, st):
    """予備動作の曲線：ゆっくり溜めて（ease out）、当たる 0.035 秒前から一気に解く"""
    t0 = st.t - st.wind - 0.035
    tp = st.t - 0.035
    if t < t0 or t >= st.t:
        return 0.0
    if t < tp:
        u = (t - t0) / (tp - t0)
        return 1 - (1 - u) ** 2.2
    u = (t - tp) / 0.035
    return (1 - u) ** 2


def _follow(t, st):
    """フォロー：当たった直後に伸び切り（2〜3 フレーム保つ）、減衰しながら少し戻り過ぎて落ち着く"""
    d = t - st.t
    if d < 0 or d > 0.42:
        return 0.0
    rise = min(1.0, d / 0.025)
    if d < 0.06:
        return rise
    e = d - 0.06
    return math.exp(-e / 0.10) * math.cos(e * 2 * math.pi / 0.36)


def _react(t, t_hit):
    d = t - t_hit
    if d < 0 or d > 0.6:
        return 0.0
    return min(1.0, d / 0.02) * math.exp(-d / 0.18) * (1 + 0.25 * math.sin(d * 40) * math.exp(-d / 0.05))


def offsets(t, strikes, hits=(), opts=None, recoils=()):
    """時刻 t に足す量 {lean, hx, hy, f, b, th}"""
    opts = opts or {}
    o = dict(lean=0.0, hx=0.0, hy=0.0, f=0.0, b=0.0, th=0.0)
    for st in strikes:
        K = KINDS[st.kind]
        if opts.get("anticipation", True):
            w = _bump_anticip(t, st) * st.s * GAIN
            if w:
                for k, v in K["a"].items():
                    o[k] += v * w
        if opts.get("followthrough", True):
            w = _follow(t, st) * st.s * GAIN
            if w:
                for k, v in K["f"].items():
                    o[k] += v * w
    if opts.get("hit_react", True):
        for th_, amp in hits:
            w = _react(t, th_) * amp * GAIN
            if w:
                for k, v in REACT.items():
                    o[k] += v * w
        for th_, amp in recoils:
            w = _react(t, th_) * amp * GAIN * 0.8
            if w:
                for k, v in RECOIL.items():
                    o[k] += v * w
    return o


def apply(pose, o, legs, lean_max=40, lean_min=-35):
    """ポーズに足す。可動域を外れたら量を減らす"""
    if not any(abs(v) > 1e-3 for v in o.values()):
        return pose
    for k in (1.0, 0.6, 0.3, 0.0):
        p = dict(pose)
        p["lean"] = p.get("lean", 0) + o["lean"] * k
        hx, hy = p["hip"]
        p["hip"] = (hx + o["hx"] * k, hy + o["hy"] * k)
        p["f_up"] += o["f"] * k
        p["f_low"] += o["f"] * k * 1.15
        p["b_up"] += o["b"] * k
        p["b_low"] += o["b"] * k * 1.15
        if o["th"] and "f_thigh" in p and "f_foot" not in p:
            p["f_thigh"] += o["th"] * k
            p["f_shin"] += o["th"] * k
        if k == 0.0 or not check(resolve(p, *legs), lean_max=lean_max, lean_min=lean_min):
            return p
    return pose
