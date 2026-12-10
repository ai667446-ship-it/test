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
def punch(f0, f1, d, decay, drive=3.0, a=0.0015):
    """重い打撃の芯：f0 から f1 へ一気に落ちる正弦を歪ませて倍音を足す（スマホでも重さが聞こえる）"""
    n = int(SR * d)
    t = T(d)
    f = f1 + (f0 - f1) * np.exp(-t * 28)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    # 歪ませてから減衰をかける（先に減衰させると、歪みで尾が持ち上がって切れが悪くなる）
    e = env(n, a, decay)
    sat = np.tanh(x * drive * (0.4 + 0.6 * e)) / np.tanh(drive)
    return sat * e


def riser(d, f0=200, f1=3000):
    """逆回しのような吸い込み：だんだん大きく・高くなって、ぷつっと切れる"""
    w = swept_noise(d, lambda u: f0 * (f1 / f0) ** (u ** 1.5), q=1.0)
    return w * np.linspace(0, 1, len(w)) ** 2.5


def s_swing(size=1.0):
    d = 0.16 + 0.06 * size
    w = swept_noise(d, lambda u: 900 + 2600 * math.sin(math.pi * min(1, u * 1.2)) * size, q=1.3)
    w *= swell(len(w), 0.45, 1.6, 2.2)
    # 扇（布）のはためき：低めの帯域を 35Hz で揺らす
    fl = fft_filter(noise(len(w)), lo=250, hi=1600) * (0.6 + 0.4 * np.sin(2 * np.pi * 35 * T(d)[:len(w)]))
    fl *= swell(len(w), 0.35, 1.2, 2.5)
    return norm(w * 0.8 + norm(fl) * 0.35, 0.55)


def s_hit(size=1.0):
    """当たり：重い芯（160→45Hz を歪ませる）＋詰まった中低音の「ドスッ」＋破裂の立ち上がり"""
    d = 0.5
    n = int(SR * d)
    core = punch(170, 46, d, 0.13, drive=3.5)
    knock = fft_filter(noise(n), lo=120, hi=700) * env(n, 0.001, 0.06)      # 柔らかい体の詰まった音
    crack = fft_filter(noise(n), lo=2500, hi=12000) * env(n, 0.0004, 0.012)
    pop = crackle(0.3, 30, 0.08)
    x = core * 1.0 + norm(knock) * 0.6 + norm(crack) * 0.5
    x[:len(pop)] += pop * 0.35
    return norm(x, 1.0)


def s_big():
    """決めの当たり：いちばん重い。長い低音の芯＋地を割る中音＋炎の轟き"""
    d = 1.3
    n = int(SR * d)
    core = punch(150, 34, d, 0.38, drive=4.5)
    body = np.tanh(fft_filter(noise(n), lo=60, hi=500) * env(n, 0.001, 0.18) * 4) * 0.9
    crack = fft_filter(noise(n), lo=2000, hi=14000) * env(n, 0.0004, 0.02)
    roar = swept_noise(d, lambda u: 600 + 900 * (1 - u), q=0.8) * env(n, 0.04, 0.45) * 0.3
    x = core * 1.0 + norm(body) * 0.6 + norm(crack) * 0.55 + roar + crackle(d, 40, 0.35) * 0.4
    return norm(x, 1.0)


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
    """爆撃の一発：短く重い「ドン」。尾は短く切って、連続しても一発ずつ聞こえるように"""
    d = 0.45 + 0.25 * size
    n = int(SR * d)
    core = punch(130 / size ** 0.3, 40, d, 0.09 + 0.05 * size, drive=4.0)
    body = fft_filter(noise(n), lo=80, hi=900) * env(n, 0.001, 0.08 + 0.05 * size)
    crack = fft_filter(noise(n), lo=1800, hi=12000) * env(n, 0.0004, 0.015)
    x = core + norm(body) * 0.55 + norm(crack) * 0.4 + crackle(d, 25 * size, 0.15) * 0.3
    return norm(x, 1.0)


def s_final():
    """とどめの大爆発：芯を二段（ドッ・ゴォン）に重ね、長い地鳴りと炎の尾を引く"""
    d = 3.2
    n = int(SR * d)
    core = punch(140, 30, d, 0.75, drive=5.0)
    core2 = np.zeros(n)
    k = int(SR * 0.07)
    core2[k:] = punch(110, 38, d, 0.6, drive=4.0)[:n - k] * 0.8
    body = np.tanh(fft_filter(noise(n), lo=50, hi=700) * env(n, 0.001, 0.35) * 5)
    rumble = fft_filter(noise(n), lo=35, hi=140) * env(n, 0.1, 2.2)
    crack = fft_filter(noise(n), lo=1500, hi=14000) * env(n, 0.0004, 0.04)
    x = core + core2 + norm(body) * 0.7 + norm(rumble) * 0.55 + norm(crack) * 0.6 + crackle(d, 120, 1.2) * 0.6
    return norm(x, 1.0)


def s_suck():
    """とどめの直前の吸い込み（このあと一瞬の無音）"""
    return norm(riser(0.42, 250, 4500), 0.5)


def s_snap():
    d = 0.18
    n = int(SR * d)
    t = T(d)
    click = fft_filter(noise(n), lo=3000, hi=14000) * env(n, 0.0002, 0.006)
    wood = (np.sin(2 * np.pi * 1850 * t) + 0.6 * np.sin(2 * np.pi * 3100 * t)) * env(n, 0.0005, 0.035)
    slap = fft_filter(noise(n), lo=400, hi=2500) * env(n, 0.001, 0.02)
    return norm(norm(click) * 0.8 + wood * 0.7 + norm(slap) * 0.5, 0.75)


def s_slam(size=1.0):
    """人形が地面に叩きつけられる：重く鈍い「ドサッ」"""
    d = 0.6
    n = int(SR * d)
    core = punch(120, 40, d, 0.12, drive=3.0)
    flop = fft_filter(noise(n), lo=100, hi=800) * env(n, 0.002, 0.1)
    dust = fft_filter(noise(n), lo=900, hi=5000) * env(n, 0.01, 0.22) * 0.25
    return norm(core + norm(flop) * 0.6 + norm(dust), 0.6 + 0.4 * min(size, 1.0))


def s_guard(size=1.0):
    """ガード：扇で受け止める硬い「ガッ」。芯は軽め、擦れと硬い打音を強く"""
    d = 0.35
    n = int(SR * d)
    t = T(d)
    core = punch(220, 90, d, 0.06, drive=3.0)
    knock = (np.sin(2 * np.pi * 1450 * t) + 0.5 * np.sin(2 * np.pi * 2380 * t)) * env(n, 0.0004, 0.03)
    scrape = fft_filter(noise(n), lo=1500, hi=9000) * env(n, 0.001, 0.08)
    return norm(core * 0.8 + knock * 0.6 + norm(scrape) * 0.5, 0.9)


def s_petal(size=1.0):
    """花弁の衝撃：ふわっと吸ってから「ボフッ」と花びらの風が噴き出す＋きらめき"""
    d = 0.9
    n = int(SR * d)
    t = T(d)
    gust = swept_noise(d, lambda u: 2200 * (1 - u) + 500, q=0.9) * env(n, 0.006, 0.35)
    core = punch(140, 50, d, 0.12, drive=3.0)
    shimmer = np.zeros(n)
    for f in (1567, 2093, 2637, 3136):
        shimmer += np.sin(2 * np.pi * f * t) * env(n, 0.002, 0.35 + rng.uniform(0, 0.2))
    return norm(norm(gust) * 0.7 + core * 0.8 + norm(shimmer) * 0.25, 0.9)


def s_ring(d=0.9):
    """花環の展開：鈴のような和音がふくらむ"""
    n = int(SR * d)
    t = T(d)
    x = np.zeros(n)
    for k, f in enumerate((523, 659, 784, 1047, 1319)):
        x += np.sin(2 * np.pi * f * t + k) * (0.6 + 0.4 * np.sin(2 * np.pi * (4 + k) * t))
    return norm(x * swell(n, 0.4, 1.4, 1.4), 0.4)


def s_bloom(d=1.0):
    """天華の開花の溜め：低い唸りと高い和音が重なって高まっていく（途中で斬られる）"""
    n = int(SR * d)
    t = T(d)
    x = np.zeros(n)
    for f in (130.8, 196, 261.6, 392, 523, 784):
        x += np.sin(2 * np.pi * f * t * (1 + 0.15 * (t / d) ** 2)) / (1 + f / 400)
    air = swept_noise(d, lambda u: 400 + 3000 * u ** 2, q=1.2) * 0.3
    return norm((x + air) * np.linspace(0.05, 1, n) ** 1.5, 0.6)


def s_shatter(size=1.0):
    """蓮が斬り散らされる：ガラスのような高いきらめきが散る"""
    d = 1.0
    n = int(SR * d)
    out = np.zeros(n)
    for _ in range(26):
        p = int(rng.uniform(0, n * 0.5))
        f = rng.uniform(2500, 7000)
        L = int(SR * rng.uniform(0.05, 0.25))
        L = min(L, n - p)
        tt = np.arange(L) / SR
        out[p:p + L] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * rng.uniform(10, 30)) * rng.uniform(0.3, 1)
    burst = fft_filter(noise(n), lo=3000, hi=14000) * env(n, 0.001, 0.12)
    return norm(out + norm(burst) * 0.6, 0.7)


def s_intro(size=1.0):
    """対戦表示：重い「ドン」と金属的な残響"""
    d = 1.6
    n = int(SR * d)
    t = T(d)
    core = punch(120, 38, d, 0.3, drive=4.0)
    ring = (np.sin(2 * np.pi * 220 * t) + 0.5 * np.sin(2 * np.pi * 330 * t) + 0.3 * np.sin(2 * np.pi * 523 * t)) * env(n, 0.002, 0.9)
    return norm(core + ring * 0.35, 0.95)


def s_ko(size=1.0):
    """決着：残響の長い低い一撃と高い鈴"""
    d = 2.4
    n = int(SR * d)
    t = T(d)
    core = punch(100, 34, d, 0.5, drive=4.0)
    bell = (np.sin(2 * np.pi * 784 * t) + 0.6 * np.sin(2 * np.pi * 1175 * t) + 0.3 * np.sin(2 * np.pi * 1568 * t)) * env(n, 0.002, 1.6)
    return norm(core + bell * 0.3, 0.95)


def s_cast(size=1.0):
    """魔法を放つ：きらめく和音＋「シュッ」と飛び出す風"""
    d = 0.45
    n = int(SR * d)
    t = T(d)
    x = np.zeros(n)
    for f in (1047, 1319, 1568, 2093):
        x += np.sin(2 * np.pi * f * t * (1 + 0.02 * t)) * env(n, 0.003, 0.18)
    whoosh = swept_noise(d, lambda u: 1200 + 3500 * u, q=1.1) * env(n, 0.01, 0.12)
    return norm(norm(x) * 0.5 + whoosh * 0.6, 0.6)


def s_thunder(size=1.0):
    """落雷・雷の一撃：鋭い「バリッ」＋重い低音＋遠ざかる鳴り"""
    d = 0.9 + 0.5 * size
    n = int(SR * d)
    crack = fft_filter(noise(n), lo=1200, hi=14000) * env(n, 0.0003, 0.05)
    sizzle = fft_filter(noise(n), lo=3000, hi=12000) * env(n, 0.002, 0.18) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 70 * T(d)[:n])))
    core = punch(150, 40, d, 0.14 + 0.06 * size, drive=4.5)
    rumble = fft_filter(noise(n), lo=35, hi=180) * env(n, 0.03, 0.5 * size)
    return norm(norm(crack) * 0.8 + norm(sizzle) * 0.4 + core * 0.9 + norm(rumble) * 0.5, 0.95)


def s_zap(size=1.0):
    """電気のはぜる音：短いブザー＋パチパチ"""
    d = 0.3
    n = int(SR * d)
    t = T(d)
    buzz = np.sign(np.sin(2 * np.pi * 120 * t)) * fft_filter(noise(n), lo=800, hi=7000) * env(n, 0.002, 0.12)
    return norm(norm(buzz) + crackle(d, 80, 0.15), 0.6)


def s_beam(d=0.6):
    """光線を撃ち続ける：うなる低音＋ジリジリした高音"""
    n = int(SR * d)
    t = T(d)
    hum = np.tanh(np.sin(2 * np.pi * 55 * t) * 3) * 0.6 + np.sin(2 * np.pi * 110 * t) * 0.3
    fizz = fft_filter(noise(n), lo=2000, hi=9000) * (0.6 + 0.4 * np.sin(2 * np.pi * 31 * t))
    e = np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.12)
    return norm((hum + norm(fizz) * 0.5) * e, 0.8)


def s_crystal(size=1.0):
    """結晶：硬く澄んだ「キィン」と割れる音"""
    d = 0.7
    n = int(SR * d)
    t = T(d)
    ring = sum(np.sin(2 * np.pi * f * t) * env(n, 0.001, 0.2 + k * 0.08) for k, f in enumerate((2093, 2794, 3520, 4186)))
    crack = fft_filter(noise(n), lo=2500, hi=12000) * env(n, 0.0005, 0.03)
    return norm(norm(ring) * 0.6 + norm(crack) * 0.7 + punch(200, 80, d, 0.05, 2.0) * 0.4, 0.75)


def s_circle(d=0.9):
    """魔法陣：上がっていく澄んだ和音"""
    n = int(SR * d)
    t = T(d)
    x = sum(np.sin(2 * np.pi * f * t * (1 + 0.25 * t / d)) for f in (392, 587, 784, 1175))
    return norm(x * swell(n, 0.6, 1.4, 1.0), 0.4)


def s_clash(d=2.4):
    """必殺技のぶつかり合い：途切れない轟音にバチバチが混ざり、だんだん高まる"""
    n = int(SR * d)
    t = T(d)
    roar = fft_filter(noise(n), lo=40, hi=900) * (0.6 + 0.4 * t / d)
    hum = np.tanh(np.sin(2 * np.pi * 48 * t) * 4) * 0.5
    fizz = fft_filter(noise(n), lo=2500, hi=11000) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 7 * t)))
    e = np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.05)
    return norm((norm(roar) + hum + norm(fizz) * 0.5 + crackle(d, 200, 10.0) * 0.8) * e, 0.9)


def s_barrier(size=1.0):
    """障壁で受ける：ガラスのような「カキン」"""
    d = 0.35
    n = int(SR * d)
    t = T(d)
    ring = (np.sin(2 * np.pi * 1760 * t) + 0.6 * np.sin(2 * np.pi * 2637 * t)) * env(n, 0.0005, 0.12)
    return norm(ring * 0.7 + punch(180, 70, d, 0.05, 2.5) * 0.6, 0.8)


def s_laser(size=1.0):
    """細い光線：鋭い「ピシュン」。高い音から一気に下がる掃引＋薄いきらめき＋小さな芯"""
    d = 0.32 + 0.1 * size
    n = int(SR * d)
    t = T(d)
    f = 900 + 3600 * np.exp(-t * 22)
    zip_ = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.09 + 0.04 * size)
    shine = fft_filter(noise(n), lo=4000, hi=12000) * env(n, 0.001, 0.05)
    return norm(zip_ * 0.7 + norm(shine) * 0.35 + punch(260, 90, d, 0.04, 2.0) * 0.45 * size, 0.7)


def s_wind(size=1.0):
    """風の踏み込み：短く吹き抜ける「ヒュッ」"""
    d = 0.28 + 0.12 * size
    w = swept_noise(d, lambda u: 500 + 2600 * math.sin(math.pi * u) ** 2, q=1.4)
    return norm(w * swell(len(w), 0.35, 1.6, 1.4), 0.6)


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
    "slam": lambda s: s_slam(s), "suck": lambda s: s_suck(),
    "guard": lambda s: s_guard(s), "petal": lambda s: s_petal(s), "ring": lambda s: s_ring(),
    "bloom": lambda s: s_bloom(s), "shatter": lambda s: s_shatter(s), "intro": lambda s: s_intro(s),
    "ko": lambda s: s_ko(s), "punch": lambda s: s_swing(0.7), "cast": lambda s: s_cast(s),
    "thunder": lambda s: s_thunder(s), "zap": lambda s: s_zap(s), "beam": lambda s: s_beam(s),
    "crystal": lambda s: s_crystal(s), "circle": lambda s: s_circle(), "clash": lambda s: s_clash(s),
    "barrier": lambda s: s_barrier(s), "laser": lambda s: s_laser(s), "wind": lambda s: s_wind(s),
}
# 音量：打撃（当たり・爆発・叩きつけ）は大きく、それ以外は控えめにして差をつける
GAIN = {"swing": 0.45, "hit": 1.0, "big": 1.0, "dash": 0.5, "step": 0.35, "spin": 0.35, "swirl": 0.3,
        "kyubi": 0.35, "launch": 0.28, "boom": 0.75, "final": 1.0, "snap": 0.9, "slam": 0.7, "suck": 0.8,
        "guard": 0.85, "petal": 0.85, "ring": 0.45, "bloom": 0.55, "shatter": 0.7, "intro": 0.9, "ko": 0.85,
        "punch": 0.45, "cast": 0.55, "thunder": 0.85, "zap": 0.5, "beam": 0.6, "crystal": 0.7, "circle": 0.45,
        "clash": 0.75, "barrier": 0.8, "laser": 0.6, "wind": 0.4}
IMPACT = {"hit": 0.06, "big": 0.09, "slam": 0.04, "boom": 0.0, "guard": 0.03, "petal": 0.05, "thunder": 0.03}   # 打撃の直前にほかの音を引っ込める長さ（秒）


def render(log, nframes, fps, path, stage_w=320, tail=1.2):
    """log: [(フレーム, 種類, 舞台の x, 大きさ)] → path に WAV を書き、(L, R) を返す"""
    d = nframes / fps + tail
    n = int(SR * d)
    # 攻撃の直前でない風切り・小さな足音は鳴らさない（音を絞ってメリハリを出す）
    hits = [f for f, k, _, _ in log if k in ("hit", "big", "guard", "petal")]
    log = [e for e in log if not (e[1] == "swing" and not any(0 <= h - e[0] <= 10 for h in hits))
           and not (e[1] == "step" and e[3] < 0.95)]
    # とどめの 0.42 秒前から吸い込み
    log = log + [(f - 0.47 * fps, "suck", x, 1.0) for f, k, x, _ in log if k == "final"]
    B = {k: (np.zeros(n), np.zeros(n)) for k in ("other", "impact", "final")}
    amb = ambience(d) * 0.6
    B["other"][0][:] += amb
    B["other"][1][:] += amb
    for f, kind, x, size in log:
        snd = SOUNDS[kind](size) * GAIN[kind]
        p = int(f / fps * SR)
        if p >= n or p < 0:
            continue
        snd = snd[:n - p]
        pan = max(-1.0, min(1.0, (x - stage_w / 2) / (stage_w / 2))) * 0.6
        gl, gr = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
        bus = "final" if kind in ("final", "snap", "suck") else ("impact" if kind in IMPACT else "other")
        B[bus][0][p:p + len(snd)] += snd * gl * 1.41
        B[bus][1][p:p + len(snd)] += snd * gr * 1.41
    # 打撃のたびに、直前でほかの音を引っ込め（一瞬の間）、当たってから 0.25 秒かけて戻す
    duck = np.ones(n)
    for f, kind, _, _ in log:
        if kind not in IMPACT:
            continue
        p = int(f / fps * SR)
        pre = int(SR * IMPACT[kind])
        depth = 0.25 if kind != "boom" else 0.6
        if pre:
            a = max(0, p - pre)
            duck[a:p] = np.minimum(duck[a:p], np.linspace(1, depth, p - a))
        r = min(n, p + int(SR * 0.25))
        duck[p:r] = np.minimum(duck[p:r], depth + (1 - depth) * np.linspace(0, 1, r - p) ** 2)
    # とどめ：吸い込みのあと 0.05 秒の完全な無音を作り、爆発のあと 1.2 秒かけて戻す
    duck_all = np.ones(n)
    for f, kind, _, _ in log:
        if kind != "final":
            continue
        p = int(f / fps * SR)
        a = max(0, p - int(SR * 0.05))
        duck[max(0, p - int(SR * 0.5)):p] = np.minimum(duck[max(0, p - int(SR * 0.5)):p], 0.15)
        duck_all[a:p] = 0.0
        r = min(n, p + int(SR * 1.2))
        duck[p:r] = np.minimum(duck[p:r], np.linspace(0.1, 1, r - p) ** 2)
    L = (B["other"][0] * duck + B["impact"][0] * np.maximum(duck, 0.6)) * duck_all + B["final"][0]
    R = (B["other"][1] * duck + B["impact"][1] * np.maximum(duck, 0.6)) * duck_all + B["final"][1]
    # 吸い込みは無音の手前で切る（final バスの中の suck にも無音をかける）
    for f, kind, _, _ in log:
        if kind == "final":
            p = int(f / fps * SR)
            a = max(0, p - int(SR * 0.05))
            L[a:p] = 0
            R[a:p] = 0
    # スマホで鳴らない 30Hz 未満と直流のずれを切る
    L, R = fft_filter(L, lo=30, slope=3), fft_filter(R, lo=30, slope=3)
    # 仕上げ：全体は潰さず、0.8 を超えた頭だけなだらかに抑える（大小の差＝メリハリを残す）
    st = np.stack([L, R], 1) * MASTER
    a_ = np.abs(st)
    st = np.where(a_ < 0.75, st, np.sign(st) * (0.75 + 0.07 * np.tanh((a_ - 0.75) / 0.07)))   # 上限 0.82（約 -1.7dBFS。AAC 変換で少し上がる分の余裕）
    # 15kHz より上を落として、歪みの鋭い角を丸める（AAC に変換したときにピークが跳ね上がるのを防ぐ）
    st = np.stack([fft_filter(st[:, 0], hi=15000, slope=4), fft_filter(st[:, 1], hi=15000, slope=4)], 1)
    st = st / max(1.0, np.max(np.abs(st)) / 0.76)
    st = st[:int(SR * nframes / fps)]
    fo = int(SR * 0.3)
    st[-fo:] *= np.linspace(1, 0, fo)[:, None]
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())
    return st


MASTER = 1.2
