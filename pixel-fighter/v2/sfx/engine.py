# -*- coding: utf-8 -*-
"""効果音エンジン（書き出し用）：録音素材を重ねて、タイムラインの出来事に合わせて鳴らし、1 本のステレオ音声にミックスする。

この作品は動画（MP4）に音を焼き込むので、ブラウザの Web Audio API の代わりに、同じ役割をここで持つ：
  ・素材の事前読み込みとキャッシュ（Bank）          ・素材ごと／カテゴリー（バス）ごと／マスターの音量
  ・同時発音数の管理（バスごとの上限。超えたら古い音を短くフェードして止める）
  ・クリック音の防止（すべての音の頭と尻に短いフェード）  ・読み込み失敗時はその層だけ飛ばして続ける（警告を出す）
  ・同じ素材の連続を避ける（直前に使った素材は選ばない）＋音程・音量の小さなゆらぎ
  ・短い残響（センド）、打撃のたびのダッキング、低音の重なりすぎ防止、耳に刺さる高音の抑え、リミッター、ラウドネス合わせ

使い方：
  mix = Mixer()
  mix.play("r.laser.fire", t=4.40, x=0.3, s=1.0)        # 出来事の名前は profiles.py。x：-1（左）〜+1（右）、s：強さ
  mix.render("out.wav", duration)
"""
import json
import math
import os
import subprocess
import wave

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "lib")
SR = 48000

# バス（カテゴリー）：音量（dB）・同時発音数の上限・残響へ送る量
BUSES = {
    "move": dict(gain=-9.0, voices=6, send=0.10),       # 足音・衣擦れ・風切り
    "attack": dict(gain=-5.0, voices=8, send=0.15),     # 攻撃固有の音（発射・振り）
    "magic": dict(gain=-6.0, voices=10, send=0.28),     # 魔法陣・充填・持続音
    "impact": dict(gain=-2.0, voices=8, send=0.18),     # 命中・爆発・衝撃波
    "tail": dict(gain=-9.0, voices=10, send=0.35),      # 余韻・破片・消散
    "amb": dict(gain=-24.0, voices=2, send=0.0),        # 環境音
    "ui": dict(gain=-5.0, voices=8, send=0.15),         # 対戦表示の演出
    # 必殺専用：音量ではなく「低音・空間の広がり・持続・衝撃の重なり」で格を上げる。
    # 長い残響（ホール 2.6 秒・左右で別の響き）へ多めに送り、左右に広げ、低音の圧縮も通常より緩める
    "ult": dict(gain=-4.0, voices=14, send=0.20, hall=0.55, width=1.6, low_boost=5.0),
}
MASTER_DB = 0.0
TARGET_LUFS = -14.0          # TikTok 向けのラウドネス
CEILING = 0.84               # サンプルのピークの上限（約 -1.5 dBFS）


def db(x):
    return 10 ** (x / 20)


# ------------------------------------------------------------------ 素材
class Bank:
    """lib/ の WAV を読み込んでキャッシュする。名前（"punch"）→ その種類の全ファイル（punch_01.wav ...）"""

    def __init__(self, exclude=()):
        self.cache = {}
        self.last = {}
        self.missing = set()
        man = json.load(open(os.path.join(HERE, "manifest.json")))
        self.files = {k: [e["file"] for e in v if e["file"] not in exclude] for k, v in man.items()}

    def load(self, fn):
        if fn in self.cache:
            return self.cache[fn]
        path = os.path.join(LIB, fn)
        try:
            with wave.open(path) as w:
                x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).astype(np.float32) / 32768
            if x.shape[1] == 1:
                x = np.repeat(x, 2, 1)
            x = x - x.mean(0)                                   # 直流のずれを除く
            # 頭の無音を切る（出来事の瞬間に音の立ち上がりが来るように）
            env = np.abs(x).max(1)
            pk = env.max() or 1.0
            i0 = int(np.argmax(env > pk * 0.06))
            i0 = max(0, i0 - int(0.002 * SR))
            x = x[i0:] / pk
            # 尻の無音を切る
            env = np.abs(x).max(1)
            nz = np.nonzero(env > 0.003)[0]
            x = x[: (nz[-1] + 1) if len(nz) else len(x)]
        except Exception as e:
            print(f"[sfx] 素材を読めない：{fn}（{e}）")
            self.missing.add(fn)
            x = None
        self.cache[fn] = x
        return x

    def pick(self, name, rng, which=None):
        """種類から 1 本選ぶ。which で番号を固定できる。直前と同じ素材は避ける"""
        files = self.files.get(name, [])
        if which is not None:
            files = [f for f in files if any(f.endswith(f"_{w:02d}.wav") for w in np.atleast_1d(which))] or files
        if not files:
            if name not in self.missing:
                print(f"[sfx] 素材がない：{name}")
                self.missing.add(name)
            return None, None
        cand = [f for f in files if f != self.last.get(name)] or files
        fn = cand[int(rng.integers(len(cand)))]
        self.last[name] = fn
        return fn, self.load(fn)


# ------------------------------------------------------------------ 加工
def resample(x, ratio):
    """音程を変える（ratio>1 で高く・短く）"""
    if abs(ratio - 1) < 1e-3:
        return x
    n = int(len(x) / ratio)
    if n < 8:
        return x
    src = np.arange(n) * ratio
    return np.stack([np.interp(src, np.arange(len(x)), x[:, c]) for c in range(2)], 1).astype(np.float32)


def filt(x, hp=None, lp=None):
    if hp:
        x = signal.sosfilt(signal.butter(2, hp, "hp", fs=SR, output="sos"), x, axis=0)
    if lp:
        x = signal.sosfilt(signal.butter(2, lp, "lp", fs=SR, output="sos"), x, axis=0)
    return x.astype(np.float32)


def fades(x, a=0.003, r=0.012):
    n = len(x)
    na, nr = min(n // 2, int(a * SR)), min(n // 2, int(r * SR))
    if na:
        x[:na] *= np.linspace(0, 1, na)[:, None] ** 2
    if nr:
        x[-nr:] *= np.linspace(1, 0, nr)[:, None] ** 2
    return x


def synth_sub(d=0.5, f0=95, f1=38, decay=0.25):
    """補助の合成：打撃の芯を支える重低音（素材の低音が足りないときだけ薄く足す）"""
    t = np.arange(int(d * SR)) / SR
    f = f1 + (f0 - f1) * np.exp(-t * 22)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / decay)
    y = np.tanh(y * 1.8) / np.tanh(1.8)
    return np.repeat(y[:, None], 2, 1).astype(np.float32)


# ------------------------------------------------------------------ 音・振動の合成（鳴海しずく：低・中・高の 3 帯域）
def _st(y):
    return np.repeat(y[:, None], 2, 1).astype(np.float32) if y.ndim == 1 else y.astype(np.float32)


def synth_thump(d=0.45, f0=130, f1=42, decay=0.16, click=0.35, seed=1):
    """低音の衝撃：沈む正弦波の芯＋頭の短い空気の破裂"""
    y = synth_sub(d, f0, f1, decay)[:, 0]
    n = int(0.012 * SR)
    nz = np.random.default_rng(seed).standard_normal(n) * np.linspace(1, 0, n) ** 2
    nz = filt(_st(nz), lp=1800)[:, 0]
    y[:n] += nz * click
    return _st(y / max(1e-6, np.abs(y).max()))


def synth_reso(d=1.0, f=520, beat=3.5, decay=0.45, ratios=(1.0, 2.32, 4.25), amps=(1.0, 0.45, 0.2), attack=0.004):
    """中音域の共鳴：鉢のような非整数倍音。左右でわずかにずらし、うなり（beat）で空気がふるえる"""
    t = np.arange(int(d * SR)) / SR
    out = []
    for c, sgn in ((0, 1), (1, -1)):
        y = np.zeros_like(t)
        for r, a in zip(ratios, amps):
            fr_ = f * r
            y += a * (np.sin(2 * np.pi * fr_ * t) + np.sin(2 * np.pi * (fr_ + sgn * beat * r) * t + c)) * np.exp(-t / (decay / r ** 0.5))
        out.append(y)
    y = np.stack(out, 1)
    na = max(1, int(attack * SR))
    y[:na] *= np.linspace(0, 1, na)[:, None]
    return (y / max(1e-6, np.abs(y).max())).astype(np.float32)


def synth_sonic(d=0.22, f0=5200, f1=1300, decay=0.07, trem=70.0, noise=0.35, seed=2):
    """高音域の鋭い音波：急に下がる正弦の掃引＋細かい振動（トレモロ）＋高い空気のこすれ"""
    t = np.arange(int(d * SR)) / SR
    f = f1 + (f0 - f1) * np.exp(-t / (d * 0.35))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.65 + 0.35 * np.sin(2 * np.pi * trem * t))
    nz = filt(_st(np.random.default_rng(seed).standard_normal(len(t))), hp=3500)[:, 0]
    y = (y + nz * noise) * np.exp(-t / decay)
    return _st(y / max(1e-6, np.abs(y).max()))


def synth_rumble(d=1.0, f=42, trem=11.0, seed=3, rise=0.6):
    """地鳴り（共鳴崩）：低い正弦＋こもった雑音を小刻みに揺らす。だんだん強くなる"""
    t = np.arange(int(d * SR)) / SR
    nz = filt(_st(np.random.default_rng(seed).standard_normal(len(t))), lp=140)[:, 0]
    nz /= max(1e-6, np.abs(nz).max())
    y = (np.sin(2 * np.pi * f * t) * 0.7 + nz * 0.6) * (0.6 + 0.4 * np.sin(2 * np.pi * trem * t))
    y *= np.minimum(1.0, t / max(1e-3, d * rise)) ** 1.5
    return _st(y / max(1e-6, np.abs(y).max()))


SYNTHS = dict(thump=synth_thump, reso=synth_reso, sonic=synth_sonic, rumble=synth_rumble)


def reverb_ir(rt=0.9, pre=0.012, seed=3):
    """短い残響（ステレオで左右をずらしたノイズの減衰。高音ほど早く消える）"""
    rng = np.random.default_rng(seed)
    n = int(rt * SR)
    t = np.arange(n) / SR
    out = []
    for c in range(2):
        nz = rng.standard_normal(n)
        lo = filt(np.repeat(nz[:, None], 2, 1), lp=2500)[:, 0] * np.exp(-t * 6.9 / rt)
        hi = filt(np.repeat(nz[:, None], 2, 1), hp=2500)[:, 0] * np.exp(-t * 6.9 / (rt * 0.45))
        y = lo + hi * 0.5
        y = np.concatenate([np.zeros(int(pre * SR)), y])
        out.append(y)
    ir = np.stack(out, 1)
    return (ir / np.sqrt((ir ** 2).sum() / 2)).astype(np.float32)


# ------------------------------------------------------------------ ラウドネス（ITU-R BS.1770 の K 特性）
def lufs(x):
    sos = np.vstack([
        signal.tf2sos([1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]),
        signal.tf2sos([1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621])])
    y = signal.sosfilt(sos, x, axis=0)
    blk, hop = int(0.4 * SR), int(0.1 * SR)
    ms = np.array([(y[i:i + blk] ** 2).mean(0).sum() for i in range(0, max(1, len(y) - blk), hop)])
    ms = ms[ms > 0]
    if not len(ms):
        return -70.0
    l = -0.691 + 10 * np.log10(ms)
    ms = ms[l > -70]
    rel = -0.691 + 10 * np.log10(ms.mean()) - 10
    ms = ms[-0.691 + 10 * np.log10(ms) > rel]
    return -0.691 + 10 * np.log10(ms.mean())


# ------------------------------------------------------------------ ミキサー
class Mixer:
    def __init__(self, profiles=None, seed=7, exclude=()):
        import profiles as P                                  # 同じフォルダ
        self.P = profiles or P.EVENTS
        self.exclude_default = getattr(P, "EXCLUDE", ())
        self.bank = Bank(exclude=tuple(exclude) + tuple(self.exclude_default))
        self.rng = np.random.default_rng(seed)
        self.voices = []           # dict(bus, start(サンプル), data(ステレオ), send)
        self.ducks = []            # (時刻, 深さ, 戻る長さ)
        self.log = []              # 鳴らした出来事（確認用）
        self.unknown = set()

    def play(self, name, t, x=0.0, s=1.0, dur=None):
        """出来事を 1 つ鳴らす。dur：持続音の長さ（秒）"""
        ev = self.P.get(name)
        if ev is None:
            if name not in self.unknown:
                print(f"[sfx] 出来事の定義がない：{name}")
                self.unknown.add(name)
            return
        self.log.append((round(t, 3), name, round(x, 2), round(s, 2)))
        for L in ev["layers"]:
            if s < L.get("min_s", 0):
                continue
            self._layer(L, t, x, s, dur)
        if ev.get("duck"):
            self.ducks.append((t, ev["duck"] * min(1.3, s), ev.get("duck_len", 0.25)))

    def _layer(self, L, t, x, s, dur):
        if L.get("synth") == "sub":
            data = synth_sub(L.get("len", 0.5), *L.get("sub", (95, 38)), L.get("decay", 0.25))
        elif L.get("synth") in SYNTHS:
            kw = dict(L.get("args", {}))
            if L.get("sustain") and dur:
                kw["d"] = dur + L.get("release", 0.25)
            data = SYNTHS[L["synth"]](**kw)
        else:
            fn, data = self.bank.pick(L["src"], self.rng, L.get("which"))
            if data is None:
                return
        p = L.get("pitch", 0.0) + self.rng.uniform(-1, 1) * L.get("pitch_var", 0.6)      # 半音
        data = resample(data, 2 ** (p / 12))
        if L.get("reverse"):
            data = data[::-1].copy()
        off = L.get("offset", 0.0)                       # 素材の途中から使う（秒）
        if off:
            data = data[int(off * SR):]
        length = L.get("len")
        if L.get("sustain") and dur:                     # 持続音：出来事の長さに合わせる（足りなければつなぐ）
            length = dur + L.get("release", 0.25)
            need = int(length * SR)
            if len(data) < need:
                rep = int(math.ceil(need / max(1, len(data) - int(0.1 * SR))))
                xf = int(0.1 * SR)
                out = data.copy()
                for _ in range(rep):
                    a = out[-xf:] * np.linspace(1, 0, xf)[:, None] + data[:xf] * np.linspace(0, 1, xf)[:, None]
                    out = np.concatenate([out[:-xf], a, data[xf:]])
                data = out
        if length:
            data = data[: int(length * SR)]
        data = filt(data.copy(), L.get("hp"), L.get("lp"))
        data = fades(data, L.get("fade_in", 0.003), L.get("fade_out", 0.03 if not L.get("sustain") else L.get("release", 0.25)))
        g = L.get("gain", 0.0) + self.rng.uniform(-1, 1) * 1.0 + L.get("s_db", 6.0) * (s - 1)
        pan = max(-1, min(1, x * L.get("pan", 0.7)))
        gl, gr = math.cos((pan + 1) * math.pi / 4) * 1.41, math.sin((pan + 1) * math.pi / 4) * 1.41
        data = data * db(g) * np.array([gl, gr], np.float32)
        start = int((t + L.get("at", 0.0)) * SR)
        # 打撃（impact・ult バス）は「音の頭」ではなく「ピークの立ち上がり」を命中の瞬間に合わせる：
        # 最初の 150ms で最大値の半分を超える所まで、鳴らし始めを前へずらす（ゆっくり膨らむ爆発音でも遅れない）
        if L.get("align", L.get("bus") in ("impact", "ult") and not L.get("sustain") and L.get("synth") != "sub"):
            head = np.abs(data[: int(0.15 * SR)]).max(1)
            if len(head) and head.max() > 0:
                start -= int(np.argmax(head > 0.5 * head.max()))
        if start < 0:
            data, start = data[-start:], 0
        self.voices.append(dict(bus=L.get("bus", "attack"), start=start, data=data,
                                send=L.get("send", BUSES[L.get("bus", "attack")]["send"]), order=len(self.voices)))

    def _limit_voices(self):
        """バスごとの同時発音数：上限を超えた瞬間に、いちばん古い音を 30ms で消す"""
        for bus, cfg in BUSES.items():
            vs = sorted([v for v in self.voices if v["bus"] == bus], key=lambda v: v["start"])
            active = []
            for v in vs:
                active = [a for a in active if a["start"] + len(a["data"]) > v["start"]]
                if len(active) >= cfg["voices"]:
                    old = active.pop(0)
                    cut = v["start"] - old["start"]
                    nf = int(0.03 * SR)
                    old["data"] = old["data"][: cut + nf].copy()
                    if len(old["data"]) > nf:
                        old["data"][-nf:] *= np.linspace(1, 0, nf)[:, None]
                active.append(v)

    def render(self, path, duration, ambience=True):
        n = int(duration * SR) + int(1.5 * SR)
        self._limit_voices()
        buses = {b: np.zeros((n, 2), np.float32) for b in BUSES}
        send = np.zeros((n, 2), np.float32)
        hall_send = np.zeros((n, 2), np.float32)
        for v in self.voices:
            d = v["data"][: max(0, n - v["start"])]
            buses[v["bus"]][v["start"]:v["start"] + len(d)] += d
            if v["send"]:
                send[v["start"]:v["start"] + len(d)] += d * v["send"]
            hs = BUSES[v["bus"]].get("hall", 0.0)
            if hs:
                hall_send[v["start"]:v["start"] + len(d)] += d * hs
        if ambience:
            fn, a = self.bank.pick("night_wind", self.rng)
            if a is not None:
                a = filt(a.copy(), hp=120, lp=3000)
                reps = int(math.ceil(n / len(a)))
                a = np.tile(a, (reps, 1))[:n]
                buses["amb"] += fades(a, 0.5, 0.5)
        # 打撃のたびに、ほかの音を一瞬引っ込める（打撃そのものと必殺の音は引っ込めない）
        duck = np.ones(n, np.float32)
        for t, depth, rl in self.ducks:
            p = int(t * SR)
            pre = int(0.035 * SR)
            a = max(0, p - pre)
            lvl = 1 - min(0.75, depth)
            duck[a:p] = np.minimum(duck[a:p], np.linspace(1, lvl, p - a))
            r = min(n, p + int(rl * SR))
            if r > p:
                duck[p:r] = np.minimum(duck[p:r], lvl + (1 - lvl) * np.linspace(0, 1, r - p) ** 2)
        mix = np.zeros((n, 2), np.float32)
        mix_ult = np.zeros((n, 2), np.float32)            # 必殺は低音の圧縮を別に（緩く）かける
        for b, cfg in BUSES.items():
            y = buses[b] * db(cfg["gain"])
            if cfg.get("low_boost"):                      # 低音を持ち上げる（120Hz 未満）
                y = y + filt(y, lp=120) * (db(cfg["low_boost"]) - 1)
            if cfg.get("width"):                          # 左右の広がり（中央はそのまま、左右の差を強める）
                mid, side = (y[:, 0] + y[:, 1]) / 2, (y[:, 0] - y[:, 1]) / 2 * cfg["width"]
                y = np.stack([mid + side, mid - side], 1)
            if b in ("move", "tail", "amb", "magic"):
                y = y * duck[:, None]
            if b == "ult":
                mix_ult += y
            else:
                mix += y
        rev = signal.fftconvolve(filt(send, hp=200, lp=7000), reverb_ir(), axes=0)[:n].astype(np.float32)
        mix += rev * db(-12)
        if np.abs(hall_send).max() > 0:                    # 必殺の広い残響（左右を入れ替えて広げる）
            hall = signal.fftconvolve(filt(hall_send, hp=120, lp=6000), reverb_ir(rt=2.6, pre=0.03, seed=11), axes=0)[:n]
            mix += hall[:, ::-1].astype(np.float32) * db(-10)
        # 低音の重なりすぎを抑える（80Hz 未満だけをゆるく圧縮）／耳に刺さる高音を抑える
        def low_comp(m, thr, ratio_pow):
            low = filt(m, lp=90)
            high = m - low
            env = signal.sosfilt(signal.butter(1, 8, fs=SR, output="sos"), np.abs(low).max(1))
            g = np.where(env > thr, (thr / np.maximum(env, 1e-6)) ** ratio_pow, 1.0).astype(np.float32)
            return low * g[:, None] + high
        # 通常：80Hz 未満を 0.25 からゆるく圧縮（重なりすぎを防ぐ）。必殺：0.6 から、さらに緩く（重低音を残す）
        mix = low_comp(mix, 0.25, 0.5) + low_comp(mix_ult, 0.6, 0.35)
        mix = filt(mix, hp=30)
        shelf = filt(mix, hp=7500)
        mix = mix - shelf * (1 - db(-3))                  # 7.5kHz より上を約 3dB 下げる
        mix *= db(MASTER_DB)
        # ラウドネスを合わせてから、ピークをなだらかに抑える
        L = lufs(mix[: int(duration * SR)])
        mix *= db(TARGET_LUFS - L)
        mix = limiter(mix, CEILING)
        mix = mix[: int(duration * SR)]
        fo = int(0.3 * SR)
        mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
        with wave.open(path, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
        return dict(lufs_before=L, peak=float(np.abs(mix).max()), voices=len(self.voices),
                    missing=sorted(self.bank.missing), unknown=sorted(self.unknown))


def limiter(x, ceil, look=0.004, rel=0.08):
    """先読みつきのリミッター：ピークの少し前から下げ始め、ゆっくり戻す（歪ませずに頭だけ抑える）"""
    pk = np.abs(x).max(1)
    need = np.minimum(1.0, ceil / np.maximum(pk, 1e-9))
    la = int(look * SR)
    # 先読み：前後 la サンプルの最小値
    from scipy.ndimage import minimum_filter1d
    g = minimum_filter1d(need, size=2 * la + 1)
    # 戻り：1 次の追従（下がるのは即、戻るのはゆっくり）
    a = math.exp(-1 / (rel * SR))
    out = np.empty_like(g)
    cur = 1.0
    for i in range(0, len(g), 64):                       # 64 サンプルごとに計算して速くする
        blk = g[i:i + 64].min()
        cur = blk if blk < cur else cur * a ** 64 + blk * (1 - a ** 64)
        out[i:i + 64] = cur
    out = signal.sosfiltfilt(signal.butter(1, 200, fs=SR, output="sos"), out)
    out = np.minimum(out, g)
    return x * out[:, None]
