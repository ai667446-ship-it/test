# -*- coding: utf-8 -*-
"""効果音とBGMをチップチューン風に合成する（著作権フリー・自作）。"""
import math
import os
import wave

import numpy as np

SR = 44100
OUT = os.path.join(os.path.dirname(__file__), "..", "video", "public", "sfx")
rng = np.random.default_rng(7)


def t_(d):
    return np.arange(int(SR * d)) / SR


def env(n, a=0.005, r=0.2, shape=2.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4))
    rel = np.clip((t[-1] - t) / max(r, 1e-4), 0, 1) ** shape if r > 0 else 1
    return e * rel


def square(f, t, duty=0.5):
    ph = np.cumsum(np.broadcast_to(f, t.shape) / SR)
    return np.where((ph % 1) < duty, 1.0, -1.0)


def tri(f, t):
    ph = np.cumsum(np.broadcast_to(f, t.shape) / SR) % 1
    return 4 * np.abs(ph - 0.5) - 1


def noise(n):
    return rng.uniform(-1, 1, n)


def lowpass(x, k):
    """簡易ローパス（移動平均を k 回）"""
    for _ in range(2):
        x = np.convolve(x, np.ones(k) / k, mode="same")
    return x


def crush(x, steps=16):
    return np.round(x * steps) / steps


def save(name, x, vol=0.8):
    os.makedirs(OUT, exist_ok=True)
    x = np.asarray(x, dtype=float)
    m = np.max(np.abs(x)) or 1
    x = x / m * vol
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def mix(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros(n)
    for p in parts:
        out[: len(p)] += p
    return out


# ---------------------------------------------------------------- 各効果音
def vs_slam():
    t = t_(0.7)
    boom = np.sin(2 * math.pi * (90 * np.exp(-t * 6) + 40) * t) * np.exp(-t * 5)
    hit = lowpass(noise(len(t)), 6) * np.exp(-t * 18)
    return mix(boom * 1.0, hit * 0.7)


def fight():
    t = t_(0.45)
    f = 300 + 900 * (t / t[-1])
    return crush(square(f, t, 0.25) * env(len(t), 0.005, 0.25), 8)


def shot_blue():
    t = t_(0.5)
    f = 900 * np.exp(-t * 4) + 120
    return mix(square(f, t, 0.125) * np.exp(-t * 5) * 0.5, lowpass(noise(len(t)), 4) * np.exp(-t * 6) * 0.5)


def barrier():
    t = t_(0.6)
    crackle = lowpass(noise(len(t)), 2) * (rng.uniform(0, 1, len(t)) > 0.7) * np.exp(-t * 4)
    hum = tri(220 + 30 * np.sin(t * 40), t) * np.exp(-t * 3) * 0.4
    return mix(crackle, hum)


def charge():
    t = t_(3.0)
    f = 80 + 500 * (t / t[-1]) ** 2
    vib = 1 + 0.03 * np.sin(2 * math.pi * 12 * t)
    tone = square(f * vib, t, 0.5) * 0.25 + tri(f * 2 * vib, t) * 0.25
    roar = lowpass(noise(len(t)), 10) * (t / t[-1]) * 0.6
    return (tone + roar) * env(len(t), 0.3, 0.1)


def bell():
    out = np.zeros(int(SR * 0.9))
    for k, d in enumerate((0.0, 0.09, 0.18)):
        t = t_(0.6)
        s = sum(np.sin(2 * math.pi * f * t) * a for f, a in ((2093, 1), (3136, 0.5), (4186, 0.3)))
        s *= np.exp(-t * 7)
        i = int(d * SR)
        out[i:i + len(s)] += s[: len(out) - i] * (0.9 - k * 0.2)
    return out


def special():
    t = t_(1.6)
    roar = lowpass(noise(len(t)), 5) * env(len(t), 0.05, 0.6)
    sweep = square(200 + 300 * np.sin(t * 9) ** 2, t, 0.3) * 0.3 * env(len(t), 0.01, 0.8)
    return mix(roar, sweep)


def impact():
    t = t_(1.2)
    boom = np.sin(2 * math.pi * (70 * np.exp(-t * 4) + 30) * t) * np.exp(-t * 3)
    crack = noise(len(t)) * np.exp(-t * 25)
    rumble = lowpass(noise(len(t)), 30) * np.exp(-t * 2.5) * 2.5
    return mix(boom * 1.2, crack * 0.8, rumble)


def crumble():
    out = np.zeros(int(SR * 1.0))
    for k in range(9):
        i = int(rng.uniform(0, 0.75) * SR)
        t = t_(0.08)
        c = lowpass(noise(len(t)), 3) * np.exp(-t * 60) * rng.uniform(0.4, 1)
        out[i:i + len(c)] += c
    t = t_(1.0)
    out += np.sin(2 * math.pi * 55 * t) * np.exp(-t * 4) * 0.5
    return out


def ko():
    t = t_(0.8)
    f = 600 * np.exp(-t * 3)
    return crush(square(f, t, 0.5) * env(len(t), 0.005, 0.5), 6)


def win():
    notes = [523, 659, 784, 1047, 784, 1047]
    dur = [0.1, 0.1, 0.1, 0.25, 0.1, 0.45]
    out = []
    for f, d in zip(notes, dur):
        t = t_(d)
        out.append(square(f, t, 0.25) * env(len(t), 0.005, d * 0.8) * 0.6 + tri(f / 2, t) * env(len(t), 0.005, d) * 0.4)
    return np.concatenate(out)


def whoosh():
    t = t_(0.35)
    n = noise(len(t))
    k = (4 + 20 * (1 - np.abs(t / t[-1] - 0.5) * 2)).astype(int)
    out = lowpass(n, 5) * np.sin(math.pi * t / t[-1]) ** 2
    return out


# ---------------------------------------------------------------- BGM（和風チップチューン 16秒）
def bgm(seconds=16.0, bpm=150):
    beat = 60 / bpm
    total = int(SR * seconds)
    out = np.zeros(total)
    # 陰音階（都節）: D Eb G A Bb
    scale = [293.66, 311.13, 392.0, 440.0, 466.16, 587.33, 622.25, 783.99]
    melody = [5, 4, 3, 2, 3, 4, 2, 1, 0, 1, 2, 3, 4, 3, 2, -1,
              5, 6, 7, 6, 5, 4, 3, 4, 2, 3, 4, 5, 4, 3, 2, -1]
    bass = [146.83, 146.83, 116.54, 130.81]
    step = beat / 2
    n_steps = int(seconds / step)
    for i in range(n_steps):
        s = int(i * step * SR)
        m = melody[i % len(melody)]
        if m >= 0 and i * step > 2.0:  # 頭2秒は太鼓だけ
            t = t_(step * 0.9)
            v = square(scale[m], t, 0.25) * env(len(t), 0.005, step * 0.6) * 0.22
            out[s:s + len(v)] += v[: total - s]
        if i % 2 == 0:
            b = bass[(i // 8) % len(bass)]
            t = t_(beat * 0.95)
            v = tri(b, t) * env(len(t), 0.005, beat * 0.5) * 0.35
            out[s:s + len(v)] += v[: total - s]
        # 太鼓（ドン）と締太鼓（カッ）
        if i % 4 == 0:
            t = t_(0.3)
            v = np.sin(2 * math.pi * (110 * np.exp(-t * 20) + 50) * t) * np.exp(-t * 10) * 0.7
            out[s:s + len(v)] += v[: total - s]
        if i % 4 == 2 or (i % 8 == 7):
            t = t_(0.06)
            v = lowpass(noise(len(t)), 2) * np.exp(-t * 80) * 0.35
            out[s:s + len(v)] += v[: total - s]
    # 終わりをフェード
    fade = int(SR * 1.0)
    out[-fade:] *= np.linspace(1, 0, fade)
    return out


if __name__ == "__main__":
    for fn in (vs_slam, fight, shot_blue, barrier, charge, bell, special, impact, crumble, ko, win, whoosh):
        save(fn.__name__, fn())
    save("bgm", bgm(), vol=0.5)
    print(sorted(os.listdir(OUT)))
