# -*- coding: utf-8 -*-
"""効果音を一から合成して、anim.py のタイムラインに合わせて並べる（48kHz・ステレオ）。

anim.build_frames() が記録した出来事 (フレーム, 種類, 舞台の x, 大きさ) から音を置く。
x で左右に振る（画面の左で鳴った音は左から聞こえる）。外部の音源は使っていない。

  音の種類
  swing   扇の風切り（帯域を絞ったノイズが高く→低く掃く）＋布のはためき
  hit     当たり：柔らかい人形の詰まった低音＋布の擦れ＋破裂の立ち上がり＋小さな炎のはぜ
  big     決めの当たり：深い低音の衝撃＋長い炎の轟き
  dash    縮地：鋭い風＋床を擦る音
  step    足音・踏み切り・着地（大きさで重さが変わる）
  spin    空中回転の衣擦れ（短い風切り2つ）
  swirl   狐火の渦：揺らぐ高い倍音＋パチパチ
  kyubi   九尾焔の燃え上がり：低く唸って高まる炎の轟音
  launch  火球の発射（ボッ）＋落ちてくる口笛音
  boom    爆発：低音の衝撃＋重い残響＋はぜる音（大きさで長さと低さが変わる）
  final   とどめの大爆発：超低音・長い地鳴り
  snap    扇を閉じる「パチン」
  slam    人形が地面に叩きつけられる柔らかく重い音
  （全体にうっすら夜風）
"""
import math
import wave

import numpy as np

SR = 48000
rng = np.random.default_rng(21)


# ------------------------------------------------------------------ 部品
def T(d):
    return np.arange(int(SR * d)) / SR


def noise(n):
    return rng.standard_normal(n)


def fft_filter(x, lo=None, hi=None, slope=2.0):
    """周波数領域で帯域を絞る（なだらかな肩）"""
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = np.ones_like(f)
    if hi:
        g *= 1 / (1 + (f / hi) ** (2 * slope))
    if lo:
        g *= 1 / (1 + (lo / np.maximum(f, 1)) ** (2 * slope))
    return np.fft.irfft(X * g, n)


def swept_noise(d, fc, q=1.6, lo_floor=40):
    """中心周波数 fc(u)（u=0..1 の関数）で掃く帯域ノイズ。短い窓ごとに帯域を変えて重ね合わせる"""
    n = int(SR * d)
    N, hop = 1024, 256
    win = np.hanning(N)
    out = np.zeros(n + N)
    f = np.fft.rfftfreq(N, 1 / SR)
    for s in range(0, n, hop):
        u = s / max(1, n)
        c = max(lo_floor, fc(u))
        bw = c / q
        g = np.exp(-0.5 * ((f - c) / bw) ** 2)
        seg = np.fft.irfft(np.fft.rfft(rng.standard_normal(N)) * g, N) * win
        out[s:s + N] += seg
    out = out[:n]
    return out / (np.max(np.abs(out)) or 1)


def env(n, a=0.003, d=0.2, curve=3.0):
    """立ち上がり a 秒、そこから指数的に減衰（d 秒で約 1/e^curve）"""
    t = np.arange(n) / SR
    e = np.where(t < a, t / max(a, 1e-5), np.exp(-(t - a) / max(d, 1e-5) * curve / 3))
    return e


def swell(n, peak=0.5, a_pow=2.0, r_pow=1.5):
    u = np.arange(n) / max(1, n - 1)
    up = (u / peak) ** a_pow
    dn = ((1 - u) / (1 - peak)) ** r_pow
    return np.where(u < peak, up, dn)


def sine_sweep(d, f0, f1, curve=1.0):
    t = T(d)
    u = (t / d) ** curve
    f = f0 * (f1 / f0) ** u
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def crackle(d, rate=60, decay=0.25):
    """炎のパチパチ：ランダムな小さな破裂の粒"""
    n = int(SR * d)
    out = np.zeros(n)
    k = int(rate * d)
    for _ in range(k):
        p = int(rng.uniform(0, n - 600))
        L = int(rng.uniform(80, 500))
        g = rng.uniform(0.3, 1.0) * math.exp(-p / SR / max(decay, 1e-3))
        out[p:p + L] += noise(L) * np.exp(-np.arange(L) / (L / 4)) * g
    return fft_filter(out, lo=900, hi=9000)


def norm(x, peak=1.0):
    return x / (np.max(np.abs(x)) or 1) * peak


# ------------------------------------------------------------------ 音
def s_swing(size=1.0):
    d = 0.16 + 0.06 * size
    w = swept_noise(d, lambda u: 900 + 2600 * math.sin(math.pi * min(1, u * 1.2)) * size, q=1.3)
    w *= swell(len(w), 0.45, 1.6, 2.2)
    # 扇（布）のはためき：低めの帯域を 35Hz で揺らす
    fl = fft_filter(noise(len(w)), lo=250, hi=1600) * (0.6 + 0.4 * np.sin(2 * np.pi * 35 * T(d)[:len(w)]))
    fl *= swell(len(w), 0.35, 1.2, 2.5)
    return norm(w * 0.8 + norm(fl) * 0.35, 0.55)


def s_hit(size=1.0):
    d = 0.45
    n = int(SR * d)
    t = T(d)
    thump = np.sin(2 * np.pi * np.cumsum(110 * np.exp(-t * 18) + 48) / SR) * env(n, 0.002, 0.16)   # 詰まった低音
    cloth = fft_filter(noise(n), lo=180, hi=1500) * env(n, 0.001, 0.07)                       # 布の擦れ（柔らかい体）
    crack = fft_filter(noise(n), lo=2500, hi=12000) * env(n, 0.0005, 0.018)                   # 破裂の立ち上がり
    pop = crackle(d, 40, 0.12) * 0.5                                                          # 小さな炎のはぜ
    x = thump * 1.0 + norm(cloth) * 0.55 + norm(crack) * 0.45 + pop
    return norm(x, 0.85 * min(1.0, 0.7 + 0.3 * size))


def s_big():
    d = 1.2
    n = int(SR * d)
    t = T(d)
    sub = np.sin(2 * np.pi * np.cumsum(90 * np.exp(-t * 6) + 32) / SR) * env(n, 0.003, 0.6)
    body = fft_filter(noise(n), hi=700) * env(n, 0.002, 0.35)
    crack = fft_filter(noise(n), lo=2000, hi=14000) * env(n, 0.0005, 0.03)
    roar = swept_noise(d, lambda u: 500 + 900 * (1 - u), q=0.8) * env(n, 0.03, 0.6) * 0.4
    x = sub * 1.0 + norm(body) * 0.7 + norm(crack) * 0.5 + roar + crackle(d, 60, 0.5) * 0.5
    return norm(x, 0.95)


def s_dash():
    d = 0.32
    w = swept_noise(d, lambda u: 1400 + 4200 * u ** 0.6, q=1.0) * swell(int(SR * d), 0.6, 2.4, 1.2)
    skid = fft_filter(noise(len(w)), lo=1500, hi=6000) * env(len(w), 0.02, 0.18) * 0.35
    return norm(w + skid, 0.6)


def s_step(size=1.0):
    d = 0.25 + 0.2 * size
    n = int(SR * d)
    t = T(d)
    thud = np.sin(2 * np.pi * np.cumsum(80 * np.exp(-t * 25) + 55) / SR) * env(n, 0.002, 0.08 + 0.06 * size)
    grit = fft_filter(noise(n), lo=600, hi=5000) * env(n, 0.003, 0.05 + 0.08 * size)
    return norm(thud + norm(grit) * 0.4, 0.35 + 0.25 * min(size, 1.5))


def s_spin():
    a = s_swing(0.6)
    gap = np.zeros(int(SR * 0.09))
    return norm(np.concatenate([a * 0.8, gap, a]), 0.45)


def s_swirl(d=1.1):
    n = int(SR * d)
    t = T(d)
    x = np.zeros(n)
    for f, ph in ((880, 0), (1320, 1.3), (1760, 2.1), (2640, 0.7)):
        x += np.sin(2 * np.pi * f * t * (1 + 0.004 * np.sin(2 * np.pi * 5.5 * t + ph))) / (f / 880)
    trem = 0.6 + 0.4 * np.sin(2 * np.pi * 9 * t)
    x = x * trem * swell(n, 0.25, 1.5, 1.3)
    fire = fft_filter(noise(n), lo=200, hi=1200) * swell(n, 0.3, 1.2, 1.2) * 0.5
    return norm(x * 0.35 + norm(fire) * 0.4 + crackle(d, 50, 2.0) * 0.6, 0.45)


def s_kyubi(d=1.6):
    n = int(SR * d)
    roar = swept_noise(d, lambda u: 220 + 1300 * u ** 0.7, q=0.7) * swell(n, 0.35, 1.4, 1.1)
    low = fft_filter(noise(n), hi=260) * swell(n, 0.3, 1.2, 1.0)
    return norm(roar + norm(low) * 0.6 + crackle(d, 140, 3.0) * 0.9, 0.75)


def s_launch(flight=0.18):
    d = 0.18
    n = int(SR * d)
    fwoosh = fft_filter(noise(n), lo=150, hi=1400) * env(n, 0.004, 0.09)
    whistle = sine_sweep(flight, 2200, 900, 1.3) * swell(int(SR * flight), 0.2, 1.2, 0.6) * 0.18
    out = np.zeros(max(n, len(whistle)))
    out[:n] += norm(fwoosh) * 0.5
    out[:len(whistle)] += whistle
    return out


def s_boom(size=1.0):
    d = 0.5 + 0.45 * size
    n = int(SR * d)
    t = T(d)
    f0 = 75 / (0.7 + 0.3 * size)
    sub = np.sin(2 * np.pi * np.cumsum(f0 * 1.8 * np.exp(-t * 9) + f0 * 0.5) / SR) * env(n, 0.002, 0.25 + 0.2 * size)
    body = fft_filter(noise(n), hi=500 + 300 / size) * env(n, 0.002, 0.16 + 0.12 * size)
    crack = fft_filter(noise(n), lo=1800, hi=12000) * env(n, 0.0005, 0.025)
    tail = fft_filter(noise(n), hi=220) * env(n, 0.04, 0.25 * size) * 0.5
    x = sub + norm(body) * 0.8 + norm(crack) * 0.4 + norm(tail) * 0.4 + crackle(d, 35 * size, 0.3 * size) * 0.4
    return norm(x, min(0.95, 0.55 + 0.2 * size))


def s_final():
    d = 3.2
    n = int(SR * d)
    t = T(d)
    sub = np.sin(2 * np.pi * np.cumsum(70 * np.exp(-t * 4) + 26) / SR) * env(n, 0.003, 1.2)
    body = fft_filter(noise(n), hi=600) * env(n, 0.002, 0.6)
    rumble = fft_filter(noise(n), hi=120) * env(n, 0.08, 2.2)
    crack = fft_filter(noise(n), lo=1500, hi=14000) * env(n, 0.0005, 0.05)
    x = sub * 1.1 + norm(body) * 0.8 + norm(rumble) * 0.8 + norm(crack) * 0.5 + crackle(d, 160, 1.4)
    return norm(x, 1.0)


def s_snap():
    d = 0.18
    n = int(SR * d)
    t = T(d)
    click = fft_filter(noise(n), lo=3000, hi=14000) * env(n, 0.0002, 0.006)
    wood = (np.sin(2 * np.pi * 1850 * t) + 0.6 * np.sin(2 * np.pi * 3100 * t)) * env(n, 0.0005, 0.035)
    slap = fft_filter(noise(n), lo=400, hi=2500) * env(n, 0.001, 0.02)
    return norm(norm(click) * 0.8 + wood * 0.7 + norm(slap) * 0.5, 0.75)


def s_slam(size=1.0):
    d = 0.6
    n = int(SR * d)
    t = T(d)
    thud = np.sin(2 * np.pi * np.cumsum(95 * np.exp(-t * 20) + 42) / SR) * env(n, 0.002, 0.2)
    flop = fft_filter(noise(n), lo=120, hi=900) * env(n, 0.002, 0.12)
    dust = fft_filter(noise(n), lo=800, hi=5000) * env(n, 0.01, 0.25) * 0.3
    return norm(thud + norm(flop) * 0.5 + norm(dust), 0.5 + 0.3 * min(size, 1.5))


def ambience(d):
    n = int(SR * d)
    wind = swept_noise(d, lambda u: 300 + 120 * math.sin(u * 7.0), q=0.6)
    hum = fft_filter(noise(n), hi=90)
    return norm(wind, 1) * 0.035 + norm(hum, 1) * 0.03


SOUNDS = {
    "swing": lambda s: s_swing(s), "hit": lambda s: s_hit(s), "big": lambda s: s_big(),
    "dash": lambda s: s_dash(), "step": lambda s: s_step(s), "spin": lambda s: s_spin(),
    "swirl": lambda s: s_swirl(), "kyubi": lambda s: s_kyubi(), "launch": lambda s: s_launch(s),
    "boom": lambda s: s_boom(s), "final": lambda s: s_final(), "snap": lambda s: s_snap(),
    "slam": lambda s: s_slam(s),
}
GAIN = {"swing": 0.7, "hit": 0.8, "big": 0.85, "dash": 0.7, "step": 0.7, "spin": 0.6, "swirl": 0.55,
        "kyubi": 0.42, "launch": 0.45, "boom": 0.42, "final": 1.0, "snap": 0.85, "slam": 0.65}


# ------------------------------------------------------------------ 並べる
def render(log, nframes, fps, path, stage_w=320, tail=1.2):
    """log: [(フレーム, 種類, 舞台の x, 大きさ)] → path に WAV を書き、(L, R) を返す"""
    d = nframes / fps + tail
    n = int(SR * d)
    L, R = np.zeros(n), np.zeros(n)          # ふつうの音
    FL, FR = np.zeros(n), np.zeros(n)        # とどめの大爆発（ほかの音を引っ込めて際立たせる）
    amb = ambience(d)
    L += amb
    R += amb
    for f, kind, x, size in log:
        snd = SOUNDS[kind](size) * GAIN[kind]
        p = int(f / fps * SR)
        if p >= n:
            continue
        snd = snd[:n - p]
        pan = max(-1.0, min(1.0, (x - stage_w / 2) / (stage_w / 2))) * 0.6
        gl, gr = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
        bl, br = (FL, FR) if kind in ("final", "snap") else (L, R)
        bl[p:p + len(snd)] += snd * gl * 1.41
        br[p:p + len(snd)] += snd * gr * 1.41
    # とどめの直前 0.12 秒でほかの音をすっと引っ込め（溜め）、爆発のあと 1.2 秒かけて戻す
    finals = [int(f / fps * SR) for f, k, _, _ in log if k == "final"]
    duck = np.ones(n)
    for p in finals:
        a = max(0, p - int(SR * 0.12))
        duck[a:p] = np.minimum(duck[a:p], np.linspace(1, 0.08, p - a))
        r = min(n, p + int(SR * 1.2))
        duck[p:r] = np.minimum(duck[p:r], np.linspace(0.08, 1, r - p) ** 2)
    L = L * duck + FL
    R = R * duck + FR
    # スマホで鳴らない 30Hz 未満と直流のずれを切る（音量の余裕を食うだけなので）
    L, R = fft_filter(L, lo=30, slope=3), fft_filter(R, lo=30, slope=3)
    # 重なりで割れないよう、なだらかに頭を抑える（ソフトリミッタ）
    st = np.stack([L, R], 1)
    st = st * 0.55
    st = np.tanh(st * 1.2) / np.tanh(1.2)
    st = st / max(1.0, np.max(np.abs(st)) / 0.97)
    # 動画の長さに合わせて切り、最後の 0.3 秒はフェードアウト
    st = st[:int(SR * nframes / fps)]
    fo = int(SR * 0.3)
    st[-fo:] *= np.linspace(1, 0, fo)[:, None]
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())
    return st
