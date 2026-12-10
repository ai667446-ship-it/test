// 自作の再利用エフェクト（Battle VFX Pack の原本とは別。battlefx.js の BFX.register で同じ層として使える）。
// 共通の品質基準：どれも 3 層で組む
//   コア＝高輝度の中心光／メイン＝属性のエネルギー／外周＝粒子・火花・破片・衝撃波
// 動かすのは transform と opacity が中心（形の属性を毎フレーム書き換えるのは、流れの dash とノイズの強さだけ）。
// フィルターは 1 部品につき 1〜2 個まで（ぼかしに頼らず、形・速さ・向き・透明度・出る時刻の差で見せる）。
// 座標：部品の中心＝(0,0)、+x＝攻撃の向き。大きさは「カメラ等倍の画面 px」。
(() => {
  const NS = "http://www.w3.org/2000/svg";
  const el = (tag, a, p) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; };
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const seg = (u, a, b) => clamp((u - a) / (b - a));
  const out3 = u => 1 - Math.pow(1 - clamp(u), 3);
  const in2 = u => clamp(u) ** 2;
  const rng = s => () => ((s = (s * 16807) % 2147483647) / 2147483647);
  let uid = 0;
  const tf = (e, x, y, r = 0, sx = 1, sy = sx) => e.setAttribute("transform", `translate(${x.toFixed(2)} ${y.toFixed(2)}) rotate(${r.toFixed(2)}) scale(${sx.toFixed(3)} ${sy.toFixed(3)})`);
  const op = (e, o) => e.setAttribute("opacity", clamp(o).toFixed(3));

  // ---------------------------------------------------------------- 予備動作の光（攻撃の直前、力が一点に集まる）
  // コア：白い点が膨らんでから一瞬で締まる／メイン：属性色の 4 方向の光芒が回りながら細くなる／外周：輪が外から内へ縮む＋粒が吸い込まれる
  function glint(svg, pal, seed) {
    const r = rng(seed * 7 + 3), g = el("g", {}, svg);
    const ring = el("circle", { r: 60, fill: "none", stroke: pal[2], "stroke-width": 3 }, g);
    const dots = Array.from({ length: 10 }, () => {
      const a = r() * Math.PI * 2, d = 50 + r() * 40;
      return { e: el("rect", { x: -2.5, y: -2.5, width: 5, height: 5, fill: pal[3] }, g), a, d, k: 0.5 + r() * 0.5 };
    });
    const star = el("path", { d: "M-46 0L-5 -4 0 -46 5 -4 46 0 5 4 0 46 -5 4Z", fill: pal[2] }, g);
    const core = el("circle", { r: 9, fill: pal[4] }, g);
    return u => {
      const gather = seg(u, 0, 0.7), snap = seg(u, 0.7, 1);
      tf(ring, 0, 0, 0, 1.2 - out3(gather)); op(ring, 0.9 * gather * (1 - snap));
      for (const p of dots) { const k = 1 - out3(seg(u, 0, 0.75) * p.k + (1 - p.k) * seg(u, 0, 0.75)); tf(p.e, Math.cos(p.a) * p.d * k, Math.sin(p.a) * p.d * k, 45); op(p.e, (1 - k) * (1 - snap) + 0.2); }
      tf(star, 0, 0, u * 90, 0.3 + 0.9 * out3(gather) - 0.9 * snap, 0.3 + 0.9 * out3(gather) - 0.9 * snap); op(star, 1 - snap);
      tf(core, 0, 0, 0, 0.4 + 1.2 * gather - 1.3 * in2(snap)); op(core, 1 - in2(snap));
    };
  }

  // ---------------------------------------------------------------- 打撃の軌跡（突き・掌打：腕の向きへ一直線）
  // コア：白い細い線が先端から伸びる／メイン：属性色の先細りのくさび（根もとほど透明＝マスク）／外周：速度線が後ろへ流れる
  function thrust(svg, pal, seed) {
    const id = "th" + (++uid), r = rng(seed * 13 + 1);
    const d = el("defs", {}, svg);
    const lg = el("linearGradient", { id: id + "g", x1: 0, x2: 1 }, d);
    el("stop", { offset: 0, "stop-color": pal[1], "stop-opacity": 0 }, lg);
    el("stop", { offset: 0.6, "stop-color": pal[2], "stop-opacity": 0.85 }, lg);
    el("stop", { offset: 1, "stop-color": pal[3] }, lg);
    const mk = el("mask", { id: id + "m", maskUnits: "userSpaceOnUse", x: -400, y: -100, width: 600, height: 200 }, d);
    const mg = el("linearGradient", { id: id + "mg", x1: 0, x2: 1 }, d);
    el("stop", { offset: 0, "stop-color": "#000" }, mg); el("stop", { offset: 0.35, "stop-color": "#fff" }, mg);
    el("rect", { x: -320, y: -100, width: 380, height: 200, fill: `url(#${id}mg)` }, mk);
    const g = el("g", { mask: `url(#${id}m)` }, svg);
    const lines = Array.from({ length: 7 }, (_, i) => ({ e: el("rect", { x: -60, y: -1, width: 60 + r() * 80, height: i % 3 ? 1.5 : 2.5, fill: pal[i % 2 ? 3 : 2] }, g), y: (r() - 0.5) * 70, sp: 0.7 + r() * 0.6 }));
    const wedge = el("path", { d: "M-300 0 L0 -16 L22 0 L0 16 Z", fill: `url(#${id}g)` }, g);
    const core = el("path", { d: "M-280 0 L0 -3 L26 0 L0 3 Z", fill: pal[4] }, g);
    return u => {
      const shoot = out3(seg(u, 0, 0.35)), fade = seg(u, 0.35, 1);
      tf(wedge, 0, 0, 0, Math.max(0.01, shoot), 1 - 0.7 * fade); op(wedge, 1 - fade);
      tf(core, 0, 0, 0, Math.max(0.01, shoot), 1 - fade); op(core, 1 - in2(fade));
      for (const l of lines) { tf(l.e, -260 * out3(seg(u, 0.1, 1)) * l.sp, l.y * (0.6 + 0.4 * shoot)); op(l.e, seg(u, 0.05, 0.2) * (1 - fade)); }
    };
  }

  // ---------------------------------------------------------------- 毒霧（毒：侵食する霧・紫と緑のエネルギー）
  // コア：ライムの閃光が一瞬で縮む／メイン：ノイズで縁が蝕まれた霧（feTurbulence＋feDisplacementMap）が膨らんで薄れる。緑と紫の 2 層が逆に回る
  // 外周：侵食の粒（四角い欠片）が上へ漂いながら小さくなる＋地を這う輪
  function toxic_mist(svg, pal, seed) {
    const id = "tm" + (++uid), r = rng(seed * 31 + 7), PUR = ["#2a0b3d", "#6d1fa8", "#a65cf0"];
    const d = el("defs", {}, svg);
    const f = el("filter", { id: id + "f", x: "-60%", y: "-60%", width: "220%", height: "220%" }, d);
    const turb = el("feTurbulence", { type: "fractalNoise", baseFrequency: 0.022, numOctaves: 2, seed: seed % 97, result: "n" }, f);
    const disp = el("feDisplacementMap", { in: "SourceGraphic", in2: "n", scale: 40, xChannelSelector: "R", yChannelSelector: "G" }, f);
    const rg = (k, c0, c1) => { const g = el("radialGradient", { id: id + k }, d); el("stop", { offset: 0, "stop-color": c0, "stop-opacity": 0.9 }, g); el("stop", { offset: 0.55, "stop-color": c1, "stop-opacity": 0.55 }, g); el("stop", { offset: 1, "stop-color": c1, "stop-opacity": 0 }, g); return `url(#${id + k})`; };
    const fogG = rg("a", pal[2], pal[1]), fogP = rg("b", PUR[2], PUR[1]);
    const ringE = el("ellipse", { rx: 120, ry: 26, fill: "none", stroke: pal[1], "stroke-width": 5, "stroke-dasharray": "18 10" }, svg);
    const fog = el("g", { filter: `url(#${id}f)` }, svg);
    const blobs = [];
    for (let i = 0; i < 7; i++) {
      const purple = i % 3 === 2;
      blobs.push({ e: el("circle", { r: 40 + r() * 30, fill: purple ? fogP : fogG }, fog), x: (r() - 0.5) * 90, y: (r() - 0.5) * 60, vx: (r() - 0.5) * 120, vy: -20 - r() * 60, rot: (purple ? -1 : 1) });
    }
    const bits = Array.from({ length: 16 }, (_, i) => ({ e: el("rect", { x: -3, y: -3, width: 6, height: 6, fill: i % 4 === 0 ? PUR[2] : pal[3] }, svg), a: r() * Math.PI * 2, v: 60 + r() * 120, up: 40 + r() * 80, s: 0.6 + r() * 0.8, d0: r() * 0.25 }));
    const core = el("circle", { r: 34, fill: pal[4] }, svg);
    const coreG = el("circle", { r: 60, fill: fogG }, svg);
    return u => {
      const grow = out3(seg(u, 0, 0.6)), fade = seg(u, 0.35, 1);
      disp.setAttribute("scale", (30 + 50 * u).toFixed(1));                     // 進むほど縁が蝕まれる
      turb.setAttribute("baseFrequency", (0.026 - 0.01 * u).toFixed(4));
      blobs.forEach((b, i) => { tf(b.e, b.x + b.vx * grow, b.y + b.vy * grow, b.rot * 40 * u, 0.5 + 1.1 * grow); op(b.e, (0.85 - 0.1 * (i % 3)) * (1 - in2(fade))); });
      for (const p of bits) { const v = out3(seg(u, p.d0, 1)); tf(p.e, Math.cos(p.a) * p.v * v, Math.sin(p.a) * p.v * 0.5 * v - p.up * v, 45 + 200 * v * p.s, p.s * (1 - 0.8 * v)); op(p.e, seg(u, p.d0, p.d0 + 0.05) * (1 - seg(u, 0.5, 1))); }
      tf(ringE, 0, 30, 0, 0.3 + 0.9 * out3(seg(u, 0, 0.5)), 0.3 + 0.9 * out3(seg(u, 0, 0.5))); op(ringE, 0.8 * (1 - seg(u, 0.15, 0.6)));
      tf(core, 0, 0, 0, 1.2 - 1.1 * out3(seg(u, 0, 0.18))); op(core, 1 - seg(u, 0.05, 0.2));
      tf(coreG, 0, 0, 0, 0.6 + 0.6 * out3(seg(u, 0, 0.25))); op(coreG, 1 - seg(u, 0.1, 0.45));
    };
  }

  // ---------------------------------------------------------------- 氷と水圧の炸裂（氷・水・結晶：流動する軌跡・水圧・氷片）
  // コア：白い閃光と十字の光芒／メイン：水圧の三日月（stroke-dashoffset で流れる、わずかにノイズで揺らす）が攻撃方向へ開く
  // 外周：氷片（光の面と影の面を持つ三角）が回転しながら飛ぶ＋薄い衝撃の輪
  function ice_burst(svg, pal, seed) {
    const id = "ib" + (++uid), r = rng(seed * 17 + 5);
    const d = el("defs", {}, svg);
    const f = el("filter", { id: id + "f", x: "-30%", y: "-30%", width: "160%", height: "160%" }, d);
    el("feTurbulence", { type: "turbulence", baseFrequency: 0.05, numOctaves: 1, seed: seed % 89, result: "n" }, f);
    el("feDisplacementMap", { in: "SourceGraphic", in2: "n", scale: 3.5, xChannelSelector: "R", yChannelSelector: "G" }, f);
    const lg = el("linearGradient", { id: id + "s", x1: 0, y1: 0, x2: 1, y2: 1 }, d);
    el("stop", { offset: 0, "stop-color": pal[4] }, lg); el("stop", { offset: 0.5, "stop-color": pal[3] }, lg); el("stop", { offset: 1, "stop-color": pal[1] }, lg);
    const wave = el("ellipse", { rx: 70, ry: 70, fill: "none", stroke: pal[3], "stroke-width": 4 }, svg);
    const flow = el("g", { filter: `url(#${id}f)` }, svg);
    const arcs = [0, 1, 2, 3].map(i => {
      const R = 46 + i * 22, a0 = -70 + i * 8, a1 = 70 - i * 8, rad = Math.PI / 180;
      const p = el("path", { d: `M${(Math.cos(a0 * rad) * R).toFixed(1)} ${(Math.sin(a0 * rad) * R).toFixed(1)} A${R} ${R} 0 0 1 ${(Math.cos(a1 * rad) * R).toFixed(1)} ${(Math.sin(a1 * rad) * R).toFixed(1)}`,
        fill: "none", stroke: i % 2 ? pal[2] : pal[3], "stroke-width": 9 - i * 1.6, "stroke-linecap": "round", pathLength: 1, "stroke-dasharray": "0.7 1" }, flow);
      return { p, i };
    });
    const shards = Array.from({ length: 12 }, () => {
      const g = el("g", {}, svg), s = 0.6 + r() * 0.9;
      el("path", { d: "M0 -14 L7 10 L-6 8 Z", fill: `url(#${id}s)` }, g);
      el("path", { d: "M0 -14 L7 10 L1 4 Z", fill: pal[1], opacity: 0.7 }, g);     // 影の面
      const a = (r() - 0.5) * 2.2;                                                  // 攻撃の向き（+x）へ扇状に
      return { g, a, v: 120 + r() * 160, s, spin: (r() - 0.5) * 720, d0: r() * 0.12 };
    });
    const cross = el("path", { d: "M-70 0L-4 -3 0 -70 4 -3 70 0 4 3 0 70 -4 3Z", fill: pal[3] }, svg);
    const core = el("circle", { r: 22, fill: pal[4] }, svg);
    return u => {
      const open = out3(seg(u, 0, 0.45)), fade = seg(u, 0.3, 1);
      arcs.forEach(({ p, i }) => { p.setAttribute("stroke-dashoffset", (-0.9 * out3(seg(u, 0.02 * i, 0.7))).toFixed(3)); tf(p, 6 + 26 * open, 0, 0, 0.6 + 0.6 * open); op(p, 1 - in2(fade)); });
      for (const s of shards) { const v = out3(seg(u, s.d0, 1)); tf(s.g, Math.cos(s.a) * s.v * v, Math.sin(s.a) * s.v * v + 60 * in2(seg(u, 0.3, 1)), s.spin * v, s.s * (1 - 0.5 * v)); op(s.g, seg(u, s.d0, s.d0 + 0.04) * (1 - seg(u, 0.55, 1))); }
      tf(wave, 0, 0, 0, 0.2 + 1.6 * out3(seg(u, 0, 0.5)), 0.2 + 1.6 * out3(seg(u, 0, 0.5)) * 0.8); op(wave, 0.8 * (1 - seg(u, 0.1, 0.55)));
      tf(cross, 0, 0, 15, 1.3 - 1.2 * out3(seg(u, 0, 0.3)), 1.3 - 1.2 * out3(seg(u, 0, 0.3))); op(cross, 1 - seg(u, 0.1, 0.3));
      tf(core, 0, 0, 0, 1.5 - 1.4 * out3(seg(u, 0, 0.22))); op(core, 1 - seg(u, 0.08, 0.25));
    };
  }

  BFX.register("glint", { life: 0.18, size: 260, build: glint });
  BFX.register("thrust", { life: 0.22, size: 700, build: thrust });
  BFX.register("toxic_mist", { life: 1.0, size: 600, build: toxic_mist });
  BFX.register("ice_burst", { life: 0.6, size: 700, build: ice_burst });
})();
