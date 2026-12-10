# -*- coding: utf-8 -*-
"""演出の ON/OFF（全キャラ共通）。どの演出も 1 つずつ切れる。

  python3 fight4.py --off afterimage,shake        → その演出だけ切って書き出す
  python3 fight4.py --only-new-off                 → この表の演出をすべて切る（素の動き。--on で 1 つずつ戻して確かめる）
  python3 fight4.py --range 6.4 7.2 --preview out.mp4   → 動きの時計 6.4〜7.2 秒だけを書き出す（比較用）

FX[名前] が False の演出は、その処理を通らない（ゲームの進行・当たり・HP の処理は変わらない）。
"""
import sys

# 名前: (段階, 説明)
SPEC = {
    # 1. 高速残像
    "afterimage":    (1, "多重残像（速さで数・長さ・間隔が変わる。古いほど小さく暗く、色は新しい→古いで変わる）"),
    "ghost_break":   (1, "残像の形の崩れ（帯ごとのずれ・欠け）"),
    "limb_trail":    (1, "腕・脚・髪・衣装の先の軌跡"),
    "speed_lines":   (1, "輪郭から伸びる速度線（体から離れて後ろへ流れる）"),
    "smear":         (1, "スメア（多重の手足・流線・輪郭の引き伸ばし）"),
    "blur":          (1, "動きの向きのブラー"),
    # 2. 攻撃モーション
    "anticipation":  (2, "予備動作（腰を落として重心を後ろへ・腕を引く）"),
    "followthrough": (2, "フォロースルー（重心を前へ・振り抜いて戻る）"),
    "secondary":     (2, "髪・衣装の遅延運動（体の傾きの速さにも反応して揺り戻す）"),
    "hit_react":     (2, "受けた側ののけぞり（打たれた向きへ上体が流れる）"),
    # 3. ヒット
    "hitstop":       (3, "ヒットストップ（2〜4 フレーム）"),
    "hit_flash":     (3, "瞬間的な白いフラッシュ（受けた側と画面）"),
    "shockwave":     (3, "当たりの衝撃波"),
    "knockback":     (3, "攻撃の向きへのノックバック"),
    "sparks":        (3, "火花・粒子（大きさと速さにばらつき）"),
    "shake":         (3, "カメラの揺れ（打たれた向きに振れて減衰）"),
    # 4. エフェクトの質感
    "magic_fx":      (4, "ルミナの魔法（時間差で開く魔法陣・収束・発射直後の中心光・光線の周りの不規則なエネルギー・命中の大爆発）"),
    "k_slashes":     (4, "紺星の青い斬撃の軌跡（接近斬り・連続斬り・斬り上げ・反撃・魔力の斬撃と飛ぶ斬撃）"),
    "fx_layers":     (4, "当たりの多層エフェクト（中心光・本体・外周光、揺らぎ）"),
    # 5. カメラ
    "cam_follow":    (5, "高速移動の向きへの先読み追従"),
    "cam_zoom":      (5, "必殺の一瞬のズーム・強い当たりの寄り"),
    "cam_impact":    (5, "大きな着弾で画面全体に伝わる衝撃"),
    "ult_pull":      (5, "必殺の発動中にいったん引いて全体を見せる"),
    # 6. 必殺
    "ult_stages":    (6, "必殺の段階ごとの別エフェクト（収束・発動・爆発・余韻）"),
}

FX = {k: True for k in SPEC}


def parse(argv=None):
    argv = sys.argv if argv is None else argv
    if "--only-new-off" in argv:
        for k in FX:
            FX[k] = False
    if "--off" in argv:
        for k in argv[argv.index("--off") + 1].split(","):
            if k not in FX:
                raise SystemExit(f"不明な演出 {k}。使えるもの：{', '.join(FX)}")
            FX[k] = False
    if "--on" in argv:
        for k in argv[argv.index("--on") + 1].split(","):
            FX[k] = True
    rng = None
    if "--range" in argv:
        i = argv.index("--range")
        rng = (float(argv[i + 1]), float(argv[i + 2]))
    prev = argv[argv.index("--preview") + 1] if "--preview" in argv else None
    return rng, prev


def on(name):
    return FX[name]
