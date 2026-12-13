# -*- coding: utf-8 -*-
"""レヴァナ（炎・蝕）の技名。ThunderTitle を土台に色を紅と紫へ変え、入りは「炎の蝶の群れが帯を横切り、
通った跡から文字が燃え出る」演出に差し替える（全部ドット絵）。輪郭を這う電撃は紅い炎の筋に見える色にする。"""
import numpy as np

import thunder_title as tt
import ui_kit

CRIMSON = dict(
    SHADES=[(255, 240, 236), (255, 190, 180), (240, 96, 100), (200, 40, 60), (130, 16, 40)],
    RIM=(40, 4, 16), BOLT=(255, 200, 150), GLOW=(240, 60, 70), GLOW2=(170, 60, 230), GOLD=(255, 200, 200),
    PETAL=[(230, 60, 70), (190, 100, 250)],
)
BAND = (20, 6, 18)
WING = [(255, 220, 200), (255, 130, 80), (230, 46, 60), (120, 14, 40), (190, 100, 250)]
_B = ["##.....##", "###...###", "####b####", ".###b###.", "..##b##..", ".##.b.##.", ".#.....#."]
_B2 = ["..#...#..", ".##...##.", ".###b###.", "..##b##..", "...#b#...", "..##b##..", "........."]


class _Crimson:
    def __enter__(self):
        self.old = {k: getattr(tt, k) for k in CRIMSON}
        for k, v in CRIMSON.items():
            setattr(tt, k, v)

    def __exit__(self, *a):
        for k, v in self.old.items():
            setattr(tt, k, v)


class RevanaTitle(tt.ThunderTitle):
    def __init__(self, name, attr="焔蝶術", q=4, size=34, seed=21):
        with _Crimson():
            super().__init__(name, attr, q, size, seed)
        self.attr = ui_kit.dot_label(attr, int(30 * q / 4), (255, 236, 236), bg=(170, 26, 50))
        self.petals = []

    def _fly(self, cv, x, y, k, al=255, purple=False):
        g = _B if (k // 3) % 2 == 0 else _B2
        for j, row in enumerate(g):
            for i, ch in enumerate(row):
                if ch == ".":
                    continue
                col = WING[0] if ch == "b" else (WING[4] if purple else WING[2])
                if ch == "#" and (j == 0 or i in (0, 8)):
                    col = WING[3]
                for a_ in range(2):                          # 2 倍の大きさで描く
                    for b_ in range(2):
                        self._px(cv, x + (i - 4) * 2 + a_, y + (j - 3) * 2 + b_, col, al)

    def render(self, i, hold):
        with _Crimson():
            cv = super().render(i, hold)
        if cv is None:
            return None
        end = self.PUNCH + hold
        y = self.pad_top + self.th // 2
        if self.IN <= i < end:                              # 帯の地を黒紅に、下の線を紅に
            sel = (cv[..., 3] == 200)
            cv[sel, :3] = BAND
            sel = np.all(cv[..., :3] == (44, 84, 210), axis=-1)
            cv[sel, :3] = (200, 40, 60)
        if i < 2:
            sel = (cv[..., 3] == 170) | (cv[..., 3] == 90)
            cv[sel, :3] = (255, 160, 150)
        if i < self.PUNCH + 8:                              # 炎の蝶の群れが右から左へ横切り、散っていく
            rng = np.random.default_rng(self.seed)
            for n in range(6):
                sp = rng.uniform(0.8, 1.3)
                x = self.W + 6 - (i + 2) * self.W / (self.PUNCH + 2) * sp + rng.uniform(-6, 6)
                yy = y + rng.integers(-self.th // 2, self.th // 2 + 1) + int(2 * np.sin(i * 0.8 + n))
                al = int(255 * max(0.0, min(1.0, (self.PUNCH + 8 - i) / 6)))
                if -4 < x < self.W + 4:
                    self._fly(cv, int(x), int(yy), i + n, al, purple=n % 3 == 0)
                    for t_ in range(1, 4):                  # 通った跡の火の粉
                        self._px(cv, int(x) + 3 + t_ * 2, int(yy) + rng.integers(-1, 2), WING[1], al // (t_ + 1))
        return cv
