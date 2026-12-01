# -*- coding: utf-8 -*-
"""白緋の技アニメ（約5.5秒・30fps）を組み立てて書き出す。

  python3 anim.py            → out/ に GIF（確認用）・MP4（横 1920×1080）・コマ一覧を書き出す

・キーポーズは poses.py。中割りはキー同士を補間して作る（脚は足首の位置を補間してから IK で膝を解くので、
  足が地面を滑ったり膝が逆に曲がったりしない）。全コマに関節の可動域チェックをかける。
・ドット絵らしく、1枚の絵を 2〜4 フレーム表示する（=約 8〜15 コマ/秒）。
・速い動きのコマには残像（直前の絵の緋色のシルエット）を付ける。
・当たった瞬間は白い発光1フレーム、決めはヒットストップ（4フレーム停止＋画面の揺れ）。
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import poses
import rig
import rig_fb
import rig_q
from poses import K, STAND, STAND_END, END_X, resolve, check, norm

HERE = os.path.dirname(os.path.abspath(__file__))
import stage
FPS = 30
GROUND = stage.GROUND  # 横長の舞台（320×180 ドット → 6倍で 1920×1080）
ORIGIN_X = 214         # 構えの立ち位置（足元中央）の x。相手は左側に立つ

ANGLES = ("f_up", "f_low", "b_up", "b_low", "f_thigh", "f_shin", "b_thigh", "b_shin", "fan_ang")
LINEAR = ("lean", "tail", "hair", "fan_spread", "head_dy")


# ------------------------------------------------------------------ 補間
def P(name):
    return K[name][1]


def lerp(a, b, t):
    """2つの横向きポーズの中割り。両方が地上なら足首と腰を補間して IK、どちらかが空中なら角度を補間。"""
    ground = "f_foot" in a and "f_foot" in b and not a.get("air") and not b.get("air")
    if not ground:
        a, b = resolve(a), resolve(b)
    out = dict(b if t >= 0.5 else a)
    for k in ("fan", "face"):
        out[k] = (b if t >= 0.5 else a).get(k, out.get(k))
    out["hip"] = tuple(x + (y - x) * t for x, y in zip(a["hip"], b["hip"]))
    if ground:
        for k in ("f_foot", "b_foot"):
            out[k] = tuple(x + (y - x) * t for x, y in zip(a[k], b[k]))
        for k in ("f_thigh", "f_shin", "b_thigh", "b_shin"):
            out.pop(k, None)
    else:
        out.pop("f_foot", None)
        out.pop("b_foot", None)
        out["air"] = True
    # 親の骨（上腕・太もも）は角度を補間し、子の骨（前腕・すね・扇）は「関節の曲げ角」を補間する。
    # こうすると中割りでも肘・膝が逆に曲がらない（実際の関節の回り方と同じ）
    for side in "fb":
        up_a, up_b = a[side + "_up"], b[side + "_up"]
        up = up_a + norm(up_b - up_a) * t
        el_a, el_b = norm(a[side + "_low"] - up_a), norm(b[side + "_low"] - up_b)
        out[side + "_up"], out[side + "_low"] = up, up + el_a + (el_b - el_a) * t
        if not ground:
            th_a, th_b = a[side + "_thigh"], b[side + "_thigh"]
            th = th_a + norm(th_b - th_a) * t
            kn_a, kn_b = norm(th_a - a[side + "_shin"]), norm(th_b - b[side + "_shin"])
            out[side + "_thigh"], out[side + "_shin"] = th, th - (kn_a + (kn_b - kn_a) * t)
    wr_a = norm(a.get("fan_ang", 90) - a["f_low"])
    wr_b = norm(b.get("fan_ang", 90) - b["f_low"])
    out["fan_ang"] = out["f_low"] + wr_a + (wr_b - wr_a) * t
    for k in LINEAR:
        va, vb = a.get(k, rig.STAND.get(k, 130 if k == "fan_spread" else 0)), b.get(k, rig.STAND.get(k, 130 if k == "fan_spread" else 0))
        out[k] = va + (vb - va) * t
    return out


# ------------------------------------------------------------------ 1枚の絵
class Cel:
    """アニメの1枚（1つの絵）。view: s / s_flip / q / front / back"""

    def __init__(self, label, view, pose=None, hold=2, lift=0, dx=0, flash=False, shake=False, ghost=0):
        self.label, self.view, self.pose = label, view, pose or {}
        self.hold, self.lift, self.dx = hold, lift, dx
        self.flash, self.shake, self.ghost = flash, shake, ghost

    def image(self):
        """(RGBA 画像, 画像内での世界原点の位置)"""
        v = self.view
        if v in ("s", "s_flip"):
            p = resolve(self.pose)
            bad = check(p)
            if bad:
                raise ValueError(f"{self.label}: 関節の可動域外 {bad}")
            im = rig.draw(p)
            if v == "s_flip":
                # 腰の位置を軸に左右反転（回転の途中で背中を相手に向けたコマ）
                hx = p["hip"][0]
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
                return im, (rig.W - 1 - rig.OX - 2 * hx, rig.OY)
            return im, (rig.OX, rig.OY)
        if v == "q":
            return rig_q.draw(self.pose), (rig.OX, rig.OY)
        if v == "front":
            return rig_fb.front(), (rig.OX, rig.OY)
        if v == "back":
            return rig_fb.back(), (rig.OX, rig.OY)
        raise ValueError(v)


def timeline():
    L = lerp
    s = lambda n: P(n)
    cels = []

    def add(*a, **k):
        cels.append(Cel(*a, **k))

    # 1 構え（0.0〜0.7秒）呼吸：上半身が1ドット上下、尻尾と髪が遅れて揺れる
    add("構え", "q", dict(fan="closed"), hold=6)
    add("構え b", "q", dict(fan="closed", tail=1, hair=0.5), hold=5)
    add("構え c", "q", dict(fan="closed", bob=1, tail=2, hair=1), hold=5)
    add("構え d", "q", dict(fan="closed", bob=1, tail=1, hair=1), hold=5)
    # 2 踏み込み（0.7〜0.9秒）横を向きながら沈み、扇を担ぐ。ここで一瞬止める
    add("踏み込み・中", "s", L(STAND, s("踏み込み"), 0.5), hold=2)
    add("踏み込み", "s", s("踏み込み"), hold=4)
    # 3 一閃（0.9〜1.3秒）
    add("一閃・中", "s", L(s("踏み込み"), s("一閃"), 0.45), hold=2, ghost=1)
    add("一閃", "s", s("一閃"), hold=1, flash=True, ghost=2)
    add("一閃", "s", s("一閃"), hold=3, ghost=2)
    add("一閃・抜け", "s", s("一閃・抜け"), hold=6)
    # 4 二閃（1.3〜1.7秒）
    add("二閃・振り上げ", "s", s("二閃・振り上げ"), hold=3, ghost=1)
    add("二閃・中", "s", L(s("二閃・振り上げ"), s("二閃"), 0.5), hold=2, ghost=1)
    add("二閃", "s", s("二閃"), hold=1, flash=True, ghost=2)
    add("二閃", "s", s("二閃"), hold=6, ghost=2)
    # 5 三閃（1.7〜2.1秒）
    add("三閃・中", "s", L(s("二閃"), s("三閃"), 0.5), hold=2, ghost=1)
    add("三閃", "s", s("三閃"), hold=1, flash=True, ghost=2)
    add("三閃", "s", s("三閃"), hold=3, ghost=2)
    add("三閃・余韻", "s", L(s("三閃"), s("舞・溜め"), 0.15), hold=6)
    # 6 舞（2.1〜3.0秒）沈んで跳び、空中で1回転（左向き→背中→右向き→正面→左向き）
    add("舞・溜め", "s", s("舞・溜め"), hold=4)
    add("舞・離陸", "s", L(s("舞・溜め"), s("舞・回転"), 0.5), hold=3, lift=5, ghost=1)
    add("舞・回転 背", "back", hold=4, lift=13, dx=-9, ghost=2)
    add("舞・回転 右", "s_flip", s("舞・回転"), hold=4, lift=19, ghost=2)
    add("舞・回転 正面", "front", hold=4, lift=22, dx=-9, ghost=2)
    add("舞", "s", s("舞"), hold=8, lift=24, ghost=1)
    # 7 決め（3.0〜3.6秒）空中から振り下ろす。当たった瞬間に発光＋ヒットストップ
    add("決め・中", "s", L(s("舞"), s("決め"), 0.5), hold=2, lift=22, ghost=1)
    add("決め", "s", s("決め"), hold=1, lift=18, flash=True, ghost=2)
    add("決め・停止", "s", s("決め"), hold=4, lift=18, shake=True)
    add("決め", "s", s("決め"), hold=7, lift=18)
    add("落下 1", "s", L(s("決め"), s("着地"), 0.35), hold=2, lift=11, ghost=1)
    add("落下 2", "s", L(s("決め"), s("着地"), 0.7), hold=2, lift=4, ghost=2)
    # 8 着地（3.6〜4.0秒）膝と股関節で衝撃を吸収
    add("着地", "s", s("着地"), hold=4, shake=True)
    add("着地・戻り 1", "s", L(s("着地"), STAND_END, 0.12), hold=4)
    add("着地・戻り 2", "s", L(s("着地"), STAND_END, 0.25), hold=4)
    # 9 残心（4.0〜5.5秒）立ち上がって斜め前に戻り、扇をパチンと閉じて静止
    add("残心・中", "s", L(s("着地"), STAND_END, 0.6), hold=4)
    add("残心", "q", dict(fan="closed", face="closed"), hold=20, dx=END_X)
    add("残心 b", "q", dict(fan="closed", face="closed", tail=1, hair=0.5), hold=21, dx=END_X)
    return cels


# ------------------------------------------------------------------ 書き出し
GHOST = [(255, 128, 112, 190), (240, 64, 84, 110)]     # 新しい残像 → 古い残像（明るい緋 → 濃い緋）
SHAKE = [(2, -1), (-2, 1), (1, 1), (-1, 0)]


def silhouette(im, rgba):
    a = np.array(im)
    m = a[..., 3] > 0
    out = np.zeros_like(a)
    out[m] = rgba
    return Image.fromarray(out, "RGBA")


def place(stage, cel_img, origin, cel, color=None):
    im, (ox, oy) = cel_img
    if color is not None:
        im = silhouette(im, color)
    x = ORIGIN_X + cel.dx - ox
    y = GROUND - cel.lift - oy
    stage.alpha_composite(im, (int(round(x)), int(round(y))))


def render_frames(cels):
    bg = stage.background()
    imgs = [c.image() for c in cels]
    frames = []
    shake_i = 0
    for i, c in enumerate(cels):
        for f in range(c.hold):
            st = bg.copy()
            # 残像：直前の絵を古い順に重ねる。出た直後の2フレームだけ濃く、その後は1段薄くする
            if c.ghost:
                fade = 0 if f < 2 else 1
                for g in range(c.ghost, 0, -1):
                    j = i - g
                    if j < 0 or g + fade > len(GHOST):
                        continue
                    if cels[j].label.split(" ")[0] == c.label.split(" ")[0] and cels[j].view == c.view and cels[j].pose == c.pose:
                        continue
                    place(st, imgs[j], None, cels[j], GHOST[g - 1 + fade])
            place(st, imgs[i], None, c, (255, 252, 244, 255) if c.flash else None)
            if c.shake:
                dx, dy = SHAKE[shake_i % len(SHAKE)]
                shake_i += 1
                st = Image.fromarray(np.roll(np.roll(np.array(st), dy, 0), dx, 1), "RGBA")
            frames.append(st.convert("RGB"))
    return frames


def contact_sheet(cels, path):
    """コマ一覧：使っている絵を順に並べ、表示フレーム数を添える（Aseprite で描き直すときの下絵用）"""
    F = "/usr/share/fonts/opentype/unifont/unifont_jp.otf"
    S, cw, chh, cols = 4, 64, 84, 8
    rows = math.ceil(len(cels) / cols)
    out = Image.new("RGB", (cols * cw * S, rows * (chh * S + 56) + 20), (40, 38, 48))
    d = ImageDraw.Draw(out)
    t = 0
    for i, c in enumerate(cels):
        im, (ox, oy) = c.image()
        cell = Image.new("RGBA", (cw, chh), (124, 120, 134, 255))
        ImageDraw.Draw(cell).rectangle([0, chh - 6, cw, chh], fill=(160, 156, 168, 255))
        im = silhouette(im, (255, 252, 244, 255)) if c.flash else im
        im = im.crop(im.getbbox())
        # 地面からの高さは半分に縮めて表示（枠に収めるため）
        bottom = chh - 6 - int(min(c.lift, 24) * 0.5) if c.lift else chh - 6 + (0 if c.view != "s" else 0)
        cell.alpha_composite(im, ((cw - im.width) // 2, max(0, bottom - im.height)))
        X, Y = (i % cols) * cw * S, (i // cols) * (chh * S + 56) + 10
        out.paste(cell.resize((cw * S, chh * S), Image.NEAREST), (X, Y + 50))
        d.text((X + 8, Y + 2), f"{i + 1}. {c.label}", font=ImageFont.truetype(F, 20), fill=(240, 236, 244))
        tag = f"{t / FPS:.2f}秒〜 {c.hold}F" + ("  発光" if c.flash else "") + ("  揺れ" if c.shake else "") + (f"  残像{c.ghost}" if c.ghost else "")
        d.text((X + 8, Y + 26), tag, font=ImageFont.truetype(F, 16), fill=(180, 174, 196))
        t += c.hold
    out.save(path)


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    cels = timeline()
    frames = render_frames(cels)
    print(f"{len(cels)}枚 / {len(frames)}フレーム = {len(frames) / FPS:.2f}秒")

    # 確認用 GIF：キャラの周りを切り出して4倍
    box = (130, 48, 250, 156)
    g = [f.crop(box).resize(((box[2] - box[0]) * 4, (box[3] - box[1]) * 4), Image.NEAREST) for f in frames]
    g[0].save(os.path.join(out, "shirahi_move_v1.gif"), save_all=True, append_images=g[1:],
              duration=[33 if i % 3 else 34 for i in range(len(g))], loop=0, disposal=1)
    # スロー（1/3速）
    g[0].save(os.path.join(out, "shirahi_move_v1_slow.gif"), save_all=True, append_images=g[1:],
              duration=100, loop=0, disposal=1)

    # MP4（横 1920×1080、6倍ニアレスト）
    tmp = os.path.join(out, "_frames")
    os.makedirs(tmp, exist_ok=True)
    for i, f in enumerate(frames):
        f.resize((1920, 1080), Image.NEAREST).save(os.path.join(tmp, f"{i:04d}.png"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", os.path.join(out, "shirahi_move_v1.mp4")],
                   check=True)
    for fn in os.listdir(tmp):
        os.remove(os.path.join(tmp, fn))
    os.rmdir(tmp)
    contact_sheet(cels, os.path.join(out, "shirahi_cels_v1.png"))


if __name__ == "__main__":
    main()
