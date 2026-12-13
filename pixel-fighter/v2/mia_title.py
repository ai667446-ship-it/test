# -*- coding: utf-8 -*-
"""白夜ミア（氣・金）とベリアル（闇・紫）の技名。ThunderTitle を土台に色だけ差し替える（全部ドット絵）。"""
import numpy as np

import thunder_title as tt
import ui_kit

PALS = {
    "mia": (dict(SHADES=[(255, 255, 255), (255, 248, 214), (255, 228, 130), (246, 196, 64), (200, 140, 30)],
                 RIM=(80, 50, 10), BOLT=(255, 252, 230), GLOW=(255, 220, 90), GLOW2=(230, 160, 40), GOLD=(255, 240, 180),
                 PETAL=[(255, 240, 170), (240, 200, 90)]), (14, 12, 22), (240, 196, 60), (200, 140, 30), (60, 36, 4)),
    "belial": (dict(SHADES=[(250, 244, 255), (226, 206, 255), (184, 140, 250), (130, 80, 220), (84, 40, 160)],
                    RIM=(24, 8, 48), BOLT=(236, 220, 255), GLOW=(170, 100, 255), GLOW2=(110, 50, 200), GOLD=(255, 170, 80),
                    PETAL=[(200, 160, 255), (150, 100, 230)]), (14, 8, 24), (150, 90, 230), (90, 40, 160), (255, 255, 255)),
    "duo": (dict(SHADES=[(255, 255, 255), (255, 244, 214), (255, 214, 120), (200, 130, 230), (120, 60, 200)],
                 RIM=(40, 16, 60), BOLT=(255, 250, 230), GLOW=(255, 210, 90), GLOW2=(170, 100, 255), GOLD=(255, 230, 160),
                 PETAL=[(255, 230, 150), (190, 140, 255)]), (16, 10, 26), (240, 196, 60), (150, 90, 230), (60, 20, 80)),
}


class _Pal:
    def __init__(self, k):
        self.p = PALS[k][0]

    def __enter__(self):
        self.old = {k: getattr(tt, k) for k in self.p}
        for k, v in self.p.items():
            setattr(tt, k, v)

    def __exit__(self, *a):
        for k, v in self.old.items():
            setattr(tt, k, v)


class DuoTitle(tt.ThunderTitle):
    """kind：mia（金）／belial（紫）／duo（連携：金と紫）"""

    def __init__(self, name, attr, kind="mia", q=4, size=34, seed=31):
        self.kind = kind
        with _Pal(kind):
            super().__init__(name, attr, q, size, seed)
        _, _, lab, lab2, ink = PALS[kind]
        self.attr = ui_kit.dot_label(attr, int(30 * q / 4), (255, 255, 255) if kind != "mia" else (40, 26, 4), bg=lab)

    def render(self, i, hold):
        with _Pal(self.kind):
            cv = super().render(i, hold)
        if cv is None:
            return None
        _, band, lab, lab2, _ = PALS[self.kind]
        if self.IN <= i < self.PUNCH + hold:                     # 帯の地と下の線の色
            sel = (cv[..., 3] == 200)
            cv[sel, :3] = band
            sel = np.all(cv[..., :3] == (44, 84, 210), axis=-1)
            cv[sel, :3] = lab2
        return cv
