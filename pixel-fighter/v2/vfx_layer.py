# -*- coding: utf-8 -*-
"""SVG＋CSS で作ったエフェクト（vfx/）を、試合の動画に重ねる層。

エフェクトは vfx/render.js で透過 PNG の連番にしておき（無ければここで書き出す）、
出力解像度（1920×1080）のフレームに、カメラの変換をかけた位置・大きさ・向きで重ねる。

斬撃（vfx/slash.html）の基準の形：画像 1000×760、振りの中心 C=(420,380)、半径 300px、
攻撃は +x 向き、振りは -150° → +35°（時計回り）、打点（衝撃波）は振りの 78% の所・7.8 フレーム目。
"""
import math
import os
import subprocess

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
VFX = os.path.join(HERE, "vfx")

SLASH = dict(html="slash.html", secs=0.9, w=1000, h=760, c=(420, 380), radius=300.0,
             hit_frame=8, hit_angle=-150 + 185 * 0.78)


def load_seq(spec):
    seq = os.path.join(VFX, "out", spec["html"].replace(".html", "_seq"))
    n = round(spec["secs"] * 60)
    if not os.path.isdir(seq) or len(os.listdir(seq)) < n:
        subprocess.run(["node", "render.js", spec["html"], seq, str(spec["secs"]), "60", str(spec["w"]), str(spec["h"])],
                       cwd=VFX, check=True)
    return [Image.open(os.path.join(seq, f"{i:04d}.png")).convert("RGBA") for i in range(n)]


class Slashes:
    """斬撃をいくつも管理する。add() で 1 回分を登録し、draw() で毎フレーム重ねる。

    face：-1＝左向きのキャラ（白緋）／+1＝右向き。vflip：下から上への斬り上げ。
    hit_src：打点の「動きの時計」のフレーム。anchor_fn(f_src) → 肩の舞台座標、tip：打点での扇の先の舞台座標"""

    def __init__(self, spec=SLASH):
        self.spec = spec
        self.frames = load_seq(spec)
        self.items = []
        self._cache = {}

    def add(self, hit_src, face, vflip, shoulder, tip, scale=1.0):
        dx, dy = tip[0] - shoulder[0], tip[1] - shoulder[1]
        length = math.hypot(dx, dy)
        actual = math.degrees(math.atan2(dy, dx))
        base = self.spec["hit_angle"]
        if face < 0:
            base = 180 - base
        if vflip:
            base = -base
        rot = actual - base
        self.items.append(dict(start=hit_src - self.spec["hit_frame"], face=face, vflip=vflip, rot=rot,
                               length=length * scale, anchor=shoulder))

    def _oriented(self, i, face, vflip, rot):
        """i 枚目を反転・回転した画像と、その中の振りの中心"""
        key = (i, face, vflip, round(rot, 1))
        if key in self._cache:
            return self._cache[key]
        im = self.frames[i]
        cx, cy = self.spec["c"]
        if face < 0:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
            cx = im.width - cx
        if vflip:
            im = im.transpose(Image.FLIP_TOP_BOTTOM)
            cy = im.height - cy
        # 中心を真ん中に置いた大きな画像にしてから回す（はみ出さないように）
        P = 1700
        pad = Image.new("RGBA", (P, P))
        pad.alpha_composite(im, (int(P / 2 - cx), int(P / 2 - cy)))
        pad = pad.rotate(-rot, resample=Image.BICUBIC, center=(P / 2, P / 2))
        bb = pad.getbbox()
        if not bb:
            res = (None, None)
        else:
            res = (pad.crop(bb), (P / 2 - bb[0], P / 2 - bb[1]))
        if len(self._cache) > 400:
            self._cache.clear()
        self._cache[key] = res
        return res

    def draw(self, frame, f_src, to_screen, px_per_stage, shoulder_now=None):
        """frame：出力フレーム（RGBA）。to_screen：舞台座標 → 画面座標。px_per_stage：舞台 1 ドットの画面での大きさ"""
        n = len(self.frames)
        for it in self.items:
            i = f_src - it["start"]
            if not 0 <= i < n:
                continue
            im, c = self._oriented(i, it["face"], it["vflip"], it["rot"])
            if im is None:
                continue
            k = it["length"] * px_per_stage / self.spec["radius"]
            im2 = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.BICUBIC)
            # 打点までは今の肩に付いていき、打点からはその場に残る
            anchor = shoulder_now if (shoulder_now is not None and i < self.spec["hit_frame"]) else it["anchor"]
            sx, sy = to_screen(anchor)
            frame.alpha_composite(im2, (int(round(sx - c[0] * k)), int(round(sy - c[1] * k))))
        self.items = [it for it in self.items if f_src - it["start"] < n]


IMPACT = dict(html="impact.html", secs=0.4, w=600, h=600, c=(300, 300))


class Bursts:
    """全キャラ共通のインパクト（vfx/impact.html）：放射状のエネルギー線・小さな衝撃波・中心の閃光。
    add(打点の動きの時計のフレーム, 打点の舞台座標, 打った向き（ラジアン）, 大きさ)"""

    def __init__(self, spec=IMPACT):
        self.spec = spec
        self.frames = load_seq(spec)
        self.items = []

    def add(self, f_src, at, direction, scale=1.0):
        self.items.append(dict(start=f_src, at=at, rot=math.degrees(direction), scale=scale))

    def draw(self, frame, f_src, to_screen, px_per_stage):
        n = len(self.frames)
        for it in self.items:
            i = f_src - it["start"]
            if not 0 <= i < n:
                continue
            im = self.frames[i].rotate(-it["rot"], resample=Image.BICUBIC, center=self.spec["c"])
            k = px_per_stage * 0.22 * it["scale"]          # 舞台 1 ドット = 0.22 × 600/… の大きさ
            im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.BICUBIC)
            sx, sy = to_screen(it["at"])
            frame.alpha_composite(im, (int(round(sx - self.spec["c"][0] * k)), int(round(sy - self.spec["c"][1] * k))))
        self.items = [it for it in self.items if f_src - it["start"] < n]
