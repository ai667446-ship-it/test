# -*- coding: utf-8 -*-
"""雷神 ノア（雷属性・金）の技名。夕斗の ThunderTitle（青い雷）を土台に、色を金と白に変え、
入りは「雷槍が横から文字を貫いて突き立つ」演出に差し替える（全部ドット絵）。

  0–3    画面の外から金の雷槍が水平に飛び込み、文字の帯を貫く（白い軌跡）
  3–6    貫かれた所から文字が横に裂けた帯 → カチッと揃う
  6–12   一瞬大きく → 定位置（槍は帯の右端に刺さったまま震え、6 フレームで光の粒に散る）
  12〜   金の電撃が輪郭を這い、文字の間を弧が跳ぶ（ThunderTitle と同じ）
  最後   横一線の光になって駆け抜ける
"""
import numpy as np

import thunder_title as tt
import ui_kit

GOLDS = dict(
    SHADES=[(255, 255, 255), (255, 246, 206), (255, 226, 120), (246, 190, 60), (206, 140, 30)],
    RIM=(90, 54, 10), BOLT=(255, 255, 255), GLOW=(255, 210, 80), GLOW2=(220, 150, 30), GOLD=(255, 240, 180),
    PETAL=[(255, 236, 150), (240, 200, 90)],
)
BAND = (14, 12, 26)
SPEAR = [(255, 250, 220), (255, 214, 80), (200, 140, 30), (40, 36, 50)]


class _Gold:
    """thunder_title の色（モジュールの定数）を一時的に金へ差し替える"""

    def __enter__(self):
        self.old = {k: getattr(tt, k) for k in GOLDS}
        for k, v in GOLDS.items():
            setattr(tt, k, v)

    def __exit__(self, *a):
        for k, v in self.old.items():
            setattr(tt, k, v)


class RaijinTitle(tt.ThunderTitle):
    def __init__(self, name, attr="雷術", q=4, size=34, seed=11):
        with _Gold():
            super().__init__(name, attr, q, size, seed)
        self.attr = ui_kit.dot_label(attr, int(30 * q / 4), (20, 16, 30), bg=(240, 190, 60))
        self.petals = []

    def _spear(self, cv, x_tip, y, al=255, behind=False):
        """左向きの雷槍（穂先が x_tip）：白い芯の金の穂・黒い柄に金の筋。behind＝文字の上には描かない"""
        W = self.W
        if behind:
            px0 = self._px
            block = self.mask | self.edge

            def _px(cv_, x, y_, col, a_=255):
                xi, yi = int(round(x)), int(round(y_))
                if 0 <= xi < W and 0 <= yi < self.H and block[yi, xi]:
                    return
                px0(cv_, x, y_, col, a_)
            self._px = _px
        head = [(0, 0), (1, -1), (1, 1), (2, -2), (2, 2), (3, -1), (3, 1), (4, -2), (4, 2), (5, -1), (5, 1), (6, 0)]
        for dx, dy in head:
            self._px(cv, x_tip + dx, y + dy, SPEAR[1] if abs(dy) < 2 else SPEAR[2], al)
        for dx in range(0, 7):
            self._px(cv, x_tip + dx, y, SPEAR[0], al)
        for dx in range(7, W):
            self._px(cv, x_tip + dx, y, SPEAR[3] if dx % 3 else SPEAR[1], al)
            self._px(cv, x_tip + dx, y - 1, SPEAR[2], int(al * 0.5))
        if behind:
            del self._px

    def render(self, i, hold):
        with _Gold():
            cv = super().render(i, hold)
        if cv is None:
            return None
        end = self.PUNCH + hold
        y = self.pad_top + self.th // 2
        if i < end and i >= self.IN:                       # 帯の地を深い紺から黒紫へ、下の線は濃い金
            sel = (cv[..., 3] == 200)
            cv[sel, :3] = BAND
            sel = np.all(cv[..., :3] == (44, 84, 210), axis=-1)
            cv[sel, :3] = (200, 140, 30)
        if i < 2:                                          # 入りの閃光は白金に
            sel = (cv[..., 3] == 170) | (cv[..., 3] == 90)
            cv[sel, :3] = (255, 236, 170)
        if i < self.SNAP:                                  # 雷槍が右から飛び込み、帯を貫く
            u = min(1.0, (i + 1) / self.SNAP)
            x_tip = int(self.W - (self.W - 4) * (1 - (1 - u) ** 2))
            for dx in range(x_tip + 7, self.W):            # 軌跡は白く
                self._px(cv, dx, y - 1, (255, 255, 255), 200)
                self._px(cv, dx, y + 1, (255, 226, 120), 160)
            self._spear(cv, x_tip, y)
        elif i < self.PUNCH + 6:                           # 刺さったまま震えて、光の粒に散る
            k = i - self.SNAP
            al = int(255 * max(0.0, 1 - k / (self.PUNCH + 6 - self.SNAP)))
            rng = np.random.default_rng(self.seed * 31 + k)
            jit = (1 if k % 2 else -1) if k < 4 else 0
            if k < 6:
                self._spear(cv, 4 + jit, y, al, behind=True)
            else:
                for _ in range(10):
                    self._px(cv, rng.integers(4, self.W), y + rng.integers(-2, 3), SPEAR[int(rng.integers(0, 2))], al)
        return cv
