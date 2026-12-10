# -*- coding: utf-8 -*-
"""映像と音の同期の確認：当たりの表（HITS）・光線の発射の各時刻について、
「映像で当たる（ヒットストップが始まる）出力フレーム」と「音の立ち上がり（打撃のピーク）」の差を測る。
    python3 av_sync.py [out/fight4_sfx.wav]
音の立ち上がり＝150Hz 以上の包絡（1ms 刻み）の、映像の時刻 -40〜+80ms の中でいちばん急に上がった所。"""
import pickle
import sys
import wave

import numpy as np
from scipy import signal

import fight4 as F


def onset_table(x, sr, times):
    """times の各時刻の前後で、いちばん急に立ち上がった所との差（ms）"""
    x = signal.sosfilt(signal.butter(2, 150, "hp", fs=sr, output="sos"), x)
    hop = sr // 1000
    env = np.sqrt(np.convolve(x ** 2, np.ones(hop * 3) / (hop * 3), "same"))[::hop]
    envdb = 20 * np.log10(env + 1e-6)
    out = []
    for T in times:
        a, b = int(T * 1000) - 40, int(T * 1000) + 80
        seg = envdb[a:b]
        rise = seg[8:] - seg[:-8]
        k = int(np.argmax(rise)) + 8
        out.append((a + k - T * 1000, float(rise.max())))
    return out


def stem(first):
    """当たりの音だけを鳴らした音（ほかの音に埋もれずに、素材の立ち上がりそのものを測る）"""
    import importlib.util, os, tempfile
    sys.path.insert(0, os.path.join(F.HERE, "sfx"))
    spec = importlib.util.spec_from_file_location("sfx_engine", os.path.join(F.HERE, "sfx", "engine.py"))
    E = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(E)
    mix = E.Mixer()
    times = []
    for t, who, kind, fl, stop, amp in F.HITS:
        T = first[F.fr(t)] / F.FPS
        times.append(T)
        for name, s in F.HIT_SOUNDS.get(kind, []):
            mix.play(name, T, 0.0, s)
    p = os.path.join(tempfile.gettempdir(), "_hits_stem.wav")
    mix.render(p, 31.0, ambience=False)
    w = wave.open(p)
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float32).mean(1) / 32768
    return onset_table(x, w.getframerate(), times)


def main():
    wav = sys.argv[1] if len(sys.argv) > 1 else "out/fight4_sfx.wav"
    n, track, t_ko = pickle.load(open("out/_fight4_track.pkl", "rb"))
    first = {}
    for i, rec in enumerate(track):
        first.setdefault(rec[0], i)
    w = wave.open(wav)
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float32).mean(1) / 32768
    x = signal.sosfilt(signal.butter(2, 150, "hp", fs=sr, output="sos"), x)
    hop = sr // 1000
    env = np.sqrt(np.convolve(x ** 2, np.ones(hop * 3) / (hop * 3), "same"))[::hop]       # 1ms ごと
    envdb = 20 * np.log10(env + 1e-6)
    rows = []
    for t, who, kind, fl, stop, amp in F.HITS:
        T = first[F.fr(t)] / F.FPS
        a, b = int(T * 1000) - 40, int(T * 1000) + 80
        seg = envdb[a:b]
        rise = seg[8:] - seg[:-8]                       # 8ms での上がり方
        k = int(np.argmax(rise)) + 8
        pk = a + k
        rows.append((t, kind, T, (pk - T * 1000), float(rise.max()), stop))
    print("当たり   種類        映像(出力秒)  音の立ち上がりとの差(ms)  上がり(dB)  ヒットストップ(F)")
    for t, kind, T, d, r, stop in rows:
        flag = "" if abs(d) <= 17 else "  ← 1 フレームより大きい"
        print(f"{t:6.2f}  {kind:10s}  {T:8.3f}      {d:+6.0f}                  {r:5.1f}       {stop}{flag}")
    st = stem(first)
    print("\n当たりの音だけ（ステム）で測った立ち上がりの差(ms)：")
    print("  " + "  ".join(f"{t:.2f}:{d:+.0f}" for (t, *_), (d, _) in zip(rows, st)))
    sd = np.array([d for d, _ in st])
    print(f"  ステム：平均 {sd.mean():+.1f}ms / 最大のずれ {np.abs(sd).max():.0f}ms / 1 フレーム以内 {int((np.abs(sd) <= 17).sum())}/{len(sd)}")
    ds = np.array([r[3] for r in rows])
    print(f"平均 {ds.mean():+.1f}ms / 最大のずれ {np.abs(ds).max():.0f}ms / 1 フレーム(16.7ms)以内 {int((np.abs(ds) <= 17).sum())}/{len(ds)}")


if __name__ == "__main__":
    main()
