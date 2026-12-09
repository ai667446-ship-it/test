# -*- coding: utf-8 -*-
"""エフェクト単体の確認：透過 PNG の連番を、暗い舞台と実際の試合背景（キャラつき）に重ねて、
確認用 MP4（等速・1/4 速）とコマ送りシートを作る。

  python3 preview.py <連番フォルダ> <出力名> [--char shirahi|none] [--flip] [--x 0.5] [--y 0.5] [--scale 1.0]
"""
import argparse
import glob
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))


def game_bg(char):
    """試合背景＋白緋（一閃のポーズ・左向き）。戻り値：(背景, 白緋の肩の画面座標)"""
    import stage
    import rig
    bg = stage.background_ruins(0).resize((1920, 1080), Image.NEAREST)
    shoulder = (960, 540)
    if char == "shirahi":
        import anim
        import math
        import poses
        p = poses.resolve(anim.P("一閃"))
        im = rig.draw(p)
        S = 8
        big = im.resize((im.width * S, im.height * S), Image.NEAREST)
        ox = 1920 * 0.62 - rig.OX * S                      # 世界の原点（足もと）を画面の 62% に
        oy = 1080 * 0.82 - rig.OY * S + 16
        bg.alpha_composite(big, (int(ox), int(oy)))
        hx, hy = p["hip"]
        up = math.radians(-90 - p["lean"])
        sx, sy = hx + math.cos(up) * 11.5, hy + math.sin(up) * 11.5
        shoulder = (ox + (rig.OX + sx) * S, oy + (rig.OY + sy) * S)
    return bg, shoulder


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("seq")
    ap.add_argument("name")
    ap.add_argument("--char", default="none")
    ap.add_argument("--flip", action="store_true")
    ap.add_argument("--cx", type=float, default=420, help="エフェクト画像の中で、肩に合わせる点 x")
    ap.add_argument("--cy", type=float, default=380)
    ap.add_argument("--scale", type=float, default=1.0)
    a = ap.parse_args()
    fs = sorted(glob.glob(os.path.join(a.seq, "*.png")))
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    tmp = os.path.join(out, "_p")
    os.makedirs(tmp, exist_ok=True)
    dark = Image.new("RGBA", (1920, 1080), (13, 11, 28, 255))
    game, shoulder = game_bg(a.char)
    frames = []
    for i, f in enumerate(fs):
        fx = Image.open(f).convert("RGBA")
        if a.scale != 1:
            fx = fx.resize((int(fx.width * a.scale), int(fx.height * a.scale)), Image.BICUBIC)
        if a.flip:
            fx = fx.transpose(Image.FLIP_LEFT_RIGHT)
        cx = (Image.open(fs[0]).width - a.cx) * a.scale if a.flip else a.cx * a.scale
        pos = (int(shoulder[0] - cx), int(shoulder[1] - a.cy * a.scale))
        row = Image.new("RGBA", (1920, 1080))
        left = dark.copy()
        left.alpha_composite(fx, pos)
        right = game.copy()
        right.alpha_composite(fx, pos)
        # 左半分：暗い舞台／右半分：試合背景＋キャラ（同じフレームを半分ずつ縮めて並べる）
        row.paste(left.resize((960, 540)), (0, 270))
        row.paste(right.resize((960, 540)), (960, 270))
        d = ImageDraw.Draw(row)
        F = ImageFont.truetype("/usr/share/fonts/truetype/fonts-japanese-gothic.ttf", 30)
        d.text((20, 220), f"{a.name}  {i:02d}F  {i / 60:.3f}秒", font=F, fill=(230, 230, 240))
        row.convert("RGB").save(os.path.join(tmp, f"{i:04d}.png"))
        frames.append((left, right))
    for rate, suffix in ((60, ""), (15, "_slow")):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(rate), "-stream_loop", "2",
                        "-i", os.path.join(tmp, "%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                        "-r", "60", os.path.join(out, f"{a.name}{suffix}.mp4")], check=True)
    # コマ送り：全フレームを 9 列で（試合背景の上）
    cols, w, h = 9, 320, 180
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + 22)), (20, 18, 30))
    d = ImageDraw.Draw(sheet)
    F = ImageFont.truetype("/usr/share/fonts/truetype/fonts-japanese-gothic.ttf", 16)
    for i, (_, right) in enumerate(frames):
        X, Y = (i % cols) * w, (i // cols) * (h + 22)
        sheet.paste(right.convert("RGB").resize((w, h)), (X, Y + 22))
        d.text((X + 4, Y + 2), f"{i}F {i / 60:.2f}s", font=F, fill=(200, 200, 210))
    sheet.save(os.path.join(out, f"{a.name}_sheet.png"))
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    print("ok", len(frames))


if __name__ == "__main__":
    main()
