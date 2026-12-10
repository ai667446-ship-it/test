// 攻撃ごとの素材の組み合わせ（battlefx.js の Stage.preset で使う）。Python（vfx_layer.py）も読むので、中身は厳密な JSON で書く。
// 座標は「画面 px（カメラ等倍・舞台 1 ドット＝6px）」で、中心（打点・足もと・手）からの相対。+x＝攻撃の向き（左向きは flip）。
// w,h,c：連番に書き出すときの画像の大きさと中心。secs：長さ。layers：BFX.Stage.spawn の spec（start は秒）。
// pal を書いた層はその色に固定。書いていない層は呼ぶ側のパレット（キャラの色）になる。
const BFX_PRESETS = {
 "hit_small": {"desc": "小さな当たり：爆ぜ＋向きのある輪＋粒", "w": 600, "h": 500, "c": [300, 250], "secs": 0.6,
  "layers": [
   {"m": "explosion", "s": 0.12, "life": 0.42, "glow": 4},
   {"m": "shockwave", "s": 0.13, "r": 90, "x": 8, "life": 0.36},
   {"m": "particles", "s": 0.55, "x": 30, "start": 0.02, "life": 0.5},
   {"m": "particles", "s": 0.47, "x": 30, "start": 0.04, "life": 0.5, "r": 27}]},
 "hit_heavy": {"desc": "重い当たり：大きな爆ぜ＋輪 2 重＋粒 2 群", "w": 900, "h": 700, "c": [450, 350], "secs": 0.8,
  "layers": [
   {"m": "explosion", "s": 0.2, "life": 0.55, "glow": 6},
   {"m": "shockwave", "s": 0.2, "r": 90, "x": 10, "life": 0.42},
   {"m": "shockwave", "s": 0.3, "r": 90, "x": 30, "start": 0.06, "life": 0.5, "o": 0.7},
   {"m": "particles", "s": 0.67, "x": 50, "start": 0.02, "life": 0.6},
   {"m": "particles", "s": 0.55, "x": -10, "r": 140, "start": 0.05, "life": 0.55, "pal": "white", "o": 0.8}]},
 "kick": {"desc": "蹴り：振りの斬撃（0.08 秒前から）→ 重い当たり", "w": 1000, "h": 800, "c": [520, 400], "secs": 0.9,
  "layers": [
   {"m": "slash", "s": 0.2, "x": -70, "y": 10, "r": -12, "life": 0.22},
   {"m": "explosion", "s": 0.2, "start": 0.08, "life": 0.55, "glow": 6},
   {"m": "shockwave", "s": 0.22, "r": 90, "x": 12, "start": 0.08, "life": 0.42},
   {"m": "particles", "s": 0.7, "x": 50, "start": 0.09, "life": 0.6},
   {"m": "particles", "s": 0.59, "x": 50, "start": 0.11, "life": 0.6, "r": 27}]},
 "trail": {"desc": "踏み込みの残像（後ろに流れる）", "w": 700, "h": 360, "c": [380, 180], "secs": 0.45,
  "layers": [
   {"m": "afterimage", "s": 0.15, "x": -50, "sy": 0.9, "life": 0.36, "o": 0.85}]},
 "ground": {"desc": "地面から噴き上がる（棘・着弾）：噴出＋地面の輪＋粒", "w": 600, "h": 600, "c": [300, 460], "secs": 0.85,
  "layers": [
   {"m": "ground-burst", "s": 0.15, "life": 0.6, "glow": 4},
   {"m": "shockwave", "s": 0.14, "sy": 0.32, "y": -2, "life": 0.45},
   {"m": "particles", "s": 0.55, "y": -60, "start": 0.05, "life": 0.6},
   {"m": "particles", "s": 0.47, "y": -60, "start": 0.07, "life": 0.6, "r": 27}]},
 "ground_small": {"desc": "小さな着弾（矢・雨）", "w": 400, "h": 400, "c": [200, 300], "secs": 0.6,
  "layers": [
   {"m": "ground-burst", "s": 0.08, "life": 0.45},
   {"m": "shockwave", "s": 0.08, "sy": 0.32, "life": 0.35}]},
 "land": {"desc": "重い着地・叩きつけ（無属性）：地面の輪＋舞う粒", "w": 600, "h": 300, "c": [300, 200], "secs": 0.6,
  "layers": [
   {"m": "shockwave", "s": 0.13, "sy": 0.28, "life": 0.45, "pal": "white", "o": 0.8},
   {"m": "particles", "s": 0.55, "sy": 0.5, "y": -14, "life": 0.5, "pal": "white", "o": 0.7},
   {"m": "particles", "s": 0.47, "sy": 0.5, "y": -14, "life": 0.5, "pal": "white", "o": 0.7, "r": 27, "start": 0.02}]},
 "barrier_break": {"desc": "障壁が割れる：紺星の輪と粒＋ルミナの爆ぜ", "w": 800, "h": 700, "c": [400, 350], "secs": 0.8,
  "layers": [
   {"m": "explosion", "s": 0.15, "life": 0.5, "pal": "lime", "glow": 6},
   {"m": "shockwave", "s": 0.24, "r": 90, "life": 0.45, "pal": "konsei"},
   {"m": "particles", "s": 0.72, "x": 40, "start": 0.03, "life": 0.65, "pal": "konsei"},
   {"m": "particles", "s": 0.61, "x": 40, "start": 0.05, "life": 0.65, "pal": "konsei", "r": 27}]},
 "ring_hit": {"desc": "全方位からの収束が当たる：爆ぜ＋丸い輪＋粒", "w": 900, "h": 800, "c": [450, 400], "secs": 0.85,
  "layers": [
   {"m": "explosion", "s": 0.24, "life": 0.6, "glow": 8},
   {"m": "shockwave", "s": 0.22, "sx": 0.75, "sy": 1.3, "life": 0.5},
   {"m": "particles", "s": 0.8, "start": 0.03, "life": 0.65},
   {"m": "particles", "s": 0.56, "r": 180, "start": 0.06, "life": 0.6, "pal": "toxic"}]},
 "clash": {"desc": "必殺の押し合いの拍：縦の輪＋粒（無属性＋両者の色）", "w": 700, "h": 600, "c": [350, 300], "secs": 0.6,
  "layers": [
   {"m": "shockwave", "s": 0.2, "r": 90, "life": 0.38, "pal": "white"},
   {"m": "particles", "s": 0.55, "life": 0.5, "pal": "lime"},
   {"m": "particles", "s": 0.55, "r": 180, "life": 0.5, "pal": "konsei"}]},
 "final": {"desc": "決着：大爆発＋2 重の輪＋地面の噴出＋毒の粒", "w": 1300, "h": 1000, "c": [650, 560], "secs": 1.2,
  "layers": [
   {"m": "explosion", "s": 0.42, "life": 0.95},
   {"m": "shockwave", "s": 0.34, "life": 0.6},
   {"m": "shockwave", "s": 0.5, "sy": 0.4, "y": 60, "start": 0.08, "life": 0.7, "o": 0.8},
   {"m": "ground-burst", "s": 0.24, "y": 70, "start": 0.05, "life": 0.75, "pal": "toxic"},
   {"m": "particles", "s": 1.0, "start": 0.04, "life": 0.9},
   {"m": "particles", "s": 0.88, "r": 120, "start": 0.15, "life": 0.85, "pal": "toxic"}]},
 "circle_charge": {"desc": "手もとの魔法陣（横から見た縦長の陣）：溜めのあいだ回り続ける", "w": 360, "h": 360, "c": [180, 180], "secs": 1.0,
  "layers": [
   {"m": "magic-circle", "s": 0.24, "sx": 0.34, "life": 1.0, "fadein": 0.15, "fade": 0.2, "spin": 3, "glow": 4}]},
 "circle_floor": {"desc": "足もとの魔法陣（寝かせた陣）", "w": 600, "h": 300, "c": [300, 150], "secs": 1.0,
  "layers": [
   {"m": "magic-circle", "s": 0.32, "sy": 0.26, "life": 1.0, "fadein": 0.15, "fade": 0.25, "spin": 2, "glow": 4}]},
 "ru_circles": {"desc": "ルミナの射撃：魔法陣 3 枚が時間差で開き、それぞれ違う速さで回る（中は逆回り）", "w": 520, "h": 520, "c": [200, 260], "secs": 0.62,
  "layers": [
   {"m": "magic-circle", "s": 0.2, "sx": 0.34, "life": 0.6, "fadein": 0.06, "fade": 0.15, "spin": 2.5, "glow": 3},
   {"m": "magic-circle", "s": 0.15, "sx": 0.34, "x": 30, "start": 0.07, "life": 0.53, "fadein": 0.06, "fade": 0.15, "spin": 5, "flip": true},
   {"m": "magic-circle", "s": 0.1, "sx": 0.34, "x": 56, "start": 0.14, "life": 0.46, "fadein": 0.06, "fade": 0.15, "spin": 9}]},
 "muzzle": {"desc": "発射直後の強い中心光（光線の根もと）", "w": 520, "h": 460, "c": [240, 230], "secs": 0.3,
  "layers": [
   {"m": "impact", "s": 0.5, "life": 0.28}]},
 "arc_laser": {"desc": "光線の周りの不規則なエネルギー（+x へ 680px）", "w": 760, "h": 260, "c": [60, 130], "secs": 0.46,
  "layers": [
   {"m": "arc_energy", "s": 1.0, "life": 0.45}]},
 "k_slash": {"desc": "紺星の斬撃：青い弧 2 枚（奥と手前）＋粒", "w": 760, "h": 560, "c": [380, 280], "secs": 0.45,
  "layers": [
   {"m": "slash", "s": 0.36, "r": -8, "life": 0.28, "glow": 5},
   {"m": "slash", "s": 0.27, "r": -20, "x": 10, "start": 0.02, "life": 0.26, "o": 0.75, "pal": "white"},
   {"m": "particles", "s": 0.42, "x": 40, "start": 0.04, "life": 0.4}]},
 "k_slash2": {"desc": "紺星の返しの斬撃（逆向きの弧）", "w": 760, "h": 560, "c": [380, 280], "secs": 0.45,
  "layers": [
   {"m": "slash", "s": 0.36, "sy": -1, "r": 10, "life": 0.28, "glow": 5},
   {"m": "slash", "s": 0.27, "sy": -1, "r": 22, "x": 10, "start": 0.02, "life": 0.26, "o": 0.75, "pal": "white"},
   {"m": "particles", "s": 0.42, "x": 40, "start": 0.04, "life": 0.4}]},
 "k_upslash": {"desc": "紺星の斬り上げ：下から上への青い弧＋上へ散る粒", "w": 640, "h": 760, "c": [300, 420], "secs": 0.5,
  "layers": [
   {"m": "slash", "s": 0.4, "r": -72, "life": 0.3, "glow": 5},
   {"m": "slash", "s": 0.3, "r": -84, "y": -10, "start": 0.02, "life": 0.28, "o": 0.75, "pal": "white"},
   {"m": "particles", "s": 0.48, "y": -70, "start": 0.04, "life": 0.45}]},
 "k_mslash": {"desc": "紺星の魔力の大斬撃：大きな弧 2 枚＋衝撃の輪＋氷の炸裂＋粒", "w": 1200, "h": 860, "c": [600, 430], "secs": 0.6,
  "layers": [
   {"m": "slash", "s": 0.62, "r": -10, "life": 0.36, "glow": 8},
   {"m": "slash", "s": 0.48, "r": -24, "x": 16, "start": 0.03, "life": 0.32, "o": 0.8, "pal": "white"},
   {"m": "shockwave", "s": 0.3, "r": 90, "x": 60, "start": 0.04, "life": 0.45},
   {"m": "ice_burst", "s": 0.6, "x": 30, "start": 0.03, "life": 0.5},
   {"m": "particles", "s": 0.7, "x": 80, "start": 0.05, "life": 0.55}]},
 "k_wave": {"desc": "紺星の飛ぶ斬撃（縦の三日月の刃）", "w": 560, "h": 860, "c": [280, 430], "secs": 0.5,
  "layers": [
   {"m": "slash", "s": 0.44, "r": -74, "life": 0.5, "glow": 6},
   {"m": "slash", "s": 0.34, "r": -80, "x": 14, "life": 0.5, "o": 0.7, "pal": "white"}]},
 "impact_light": {"desc": "当たりの閃光（軽）：白い芯＋割れ形 3 枚＋暈＋ばらつく火花", "w": 520, "h": 460, "c": [240, 230], "secs": 0.36,
  "layers": [
   {"m": "impact", "s": 0.42, "life": 0.34}]},
 "impact_heavy": {"desc": "当たりの閃光（重）", "w": 760, "h": 640, "c": [340, 320], "secs": 0.46,
  "layers": [
   {"m": "impact", "s": 0.68, "life": 0.44}]},
 "ult_converge": {"desc": "必殺：エネルギー収束（らせんで吸い込む粒＋縮む輪＋脈打つ球）", "w": 640, "h": 600, "c": [320, 300], "secs": 0.9,
  "layers": [
   {"m": "converge", "s": 0.95, "life": 0.9}]},
 "ult_ignite": {"desc": "必殺：発動（白い閃光＋光柱＋六角の輪＋揺らぐ光芒）", "w": 1000, "h": 1000, "c": [500, 500], "secs": 0.7,
  "layers": [
   {"m": "ignite", "s": 1.0, "life": 0.7}]},
 "ult_afterglow": {"desc": "必殺：余韻（地面の光の溜まり＋崩れながら昇る煙＋冷える残り火）", "w": 900, "h": 900, "c": [450, 700], "secs": 1.8,
  "layers": [
   {"m": "afterglow", "s": 1.0, "life": 1.8}]},
 "anticip": {"desc": "予備動作：攻撃の直前に力が手もとへ集まる", "w": 300, "h": 300, "c": [150, 150], "secs": 0.2,
  "layers": [
   {"m": "glint", "s": 0.6, "life": 0.18}]},
 "strike": {"desc": "打撃の軌跡：突き・掌打の向きへ一直線（+x）", "w": 460, "h": 200, "c": [400, 100], "secs": 0.25,
  "layers": [
   {"m": "thrust", "s": 0.9, "life": 0.22}]},
 "ice_small": {"desc": "氷・結晶の属性（小）：水圧の三日月＋氷片", "w": 500, "h": 400, "c": [170, 200], "secs": 0.45,
  "layers": [
   {"m": "ice_burst", "s": 0.45, "life": 0.42}]},
 "ice_heavy": {"desc": "氷・結晶の属性（大）", "w": 800, "h": 640, "c": [280, 320], "secs": 0.62,
  "layers": [
   {"m": "ice_burst", "s": 0.75, "life": 0.6}]},
 "toxic_small": {"desc": "毒の属性（小）：侵食する霧＋紫と緑＋欠片", "w": 520, "h": 520, "c": [260, 290], "secs": 0.8,
  "layers": [
   {"m": "toxic_mist", "s": 0.5, "life": 0.78}]},
 "toxic_heavy": {"desc": "毒の属性（大）：必殺・決着の毒霧", "w": 860, "h": 860, "c": [430, 480], "secs": 1.15,
  "layers": [
   {"m": "toxic_mist", "s": 0.95, "life": 1.1}]},
 "slash": {"desc": "斬撃（見本）", "w": 600, "h": 400, "c": [300, 200], "secs": 0.4,
  "layers": [
   {"m": "slash", "s": 0.3, "life": 0.34}]},
 "laser_shot": {"desc": "光線の発射→当たり（見本）：レーザー＋先端の爆ぜ＋粒", "w": 1000, "h": 400, "c": [80, 200], "secs": 0.8,
  "layers": [
   {"m": "laser", "s": 0.5, "life": 0.5, "glow": 4},
   {"m": "explosion", "s": 0.12, "x": 840, "start": 0.08, "life": 0.45},
   {"m": "particles", "s": 0.55, "x": 840, "start": 0.1, "life": 0.5},
   {"m": "particles", "s": 0.47, "x": 840, "start": 0.12, "life": 0.5, "r": 27}]}
};
