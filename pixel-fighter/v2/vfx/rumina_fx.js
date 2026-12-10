// 影環ルミナのエフェクト（幻・風／ライム）。SVG の層を作り、onFrame(t) で 1 フレームずつ形を更新する
// （render.js が各フレームで呼ぶ。ブラウザで開いたときは requestAnimationFrame でループ再生）。
// 形の約束（雷・結晶・炎と変える）：
//   ・魔法陣：少し斜めから見た楕円。外輪・目盛りの輪・紋様の輪・六芒星・中心の菱形。輪ごとに逆向きに回る。Stroke Dash で描かれていく
//   ・レーザー：針のように細くまっすぐ。芯（白）→ 本体（ライム）→ 光（にじみ 2 段）。先端はとがる。まわりに風の螺旋が 2 本巻きつく
//   ・風：細い三日月の筋・渦。粒は小さな菱形（光の欠片）で、風に流されて漂う
//   ・色：芯 #ffffff / 明るい #f2ffb8 / 本体 #c4f43c / 光 #7fd21a / 深い #2f5a08
const RU = (() => {
  const { rng, el } = VFX;
  const C = { core: "#ffffff", pale: "#f2ffb8", main: "#c4f43c", glow: "#7fd21a", deep: "#2f5a08" };
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const ease = { out: u => 1 - Math.pow(1 - clamp(u), 3), in: u => Math.pow(clamp(u), 3), io: u => { u = clamp(u); return u * u * (3 - 2 * u); } };
  const seg = (t, a, b) => clamp((t - a) / (b - a));
  const fmt = pts => "M" + pts.map(p => p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" L");

  function defs(svg) {
    const d = el("defs", {}, svg);
    for (const [id, s] of [["bXL", 26], ["bL", 12], ["bM", 5], ["bS", 1.6]]) {
      const f = el("filter", { id, filterUnits: "userSpaceOnUse", x: -400, y: -400, width: 3000, height: 2000 }, d);
      el("feGaussianBlur", { stdDeviation: s }, f);
    }
    const rg = el("radialGradient", { id: "ruCore" }, d);
    el("stop", { offset: 0, "stop-color": "#fff" }, rg);
    el("stop", { offset: .35, "stop-color": C.pale }, rg);
    el("stop", { offset: .7, "stop-color": C.glow, "stop-opacity": .6 }, rg);
    el("stop", { offset: 1, "stop-color": C.deep, "stop-opacity": 0 }, rg);
    return d;
  }

  // ---- 魔法陣：cx,cy 中心、ry 縦の半径、k 横のつぶれ（1 で正円）。毎フレーム draw(t 相対, 明るさ, 描かれ具合, 回転)
  function Circle(parent, cx, cy, ry, k, seed) {
    const r = rng(seed);
    const g = el("g", {}, parent);
    const glow = el("g", { filter: "url(#bL)" }, g);
    const sharp = el("g", {}, g);
    const P = (a, R) => [cx + Math.cos(a) * R * k, cy + Math.sin(a) * R];
    const ring = (R, n = 72, a0 = 0, span = Math.PI * 2) => fmt(Array.from({ length: n + 1 }, (_, i) => P(a0 + span * i / n, R)));
    const mk = (tag, a, p) => el(tag, a, p);
    const gOuter = mk("path", { fill: "none", stroke: C.glow, "stroke-width": 10, opacity: .8 }, glow);
    const outer = mk("path", { fill: "none", stroke: C.main, "stroke-width": 3.2, pathLength: 1 }, sharp);
    const outer2 = mk("path", { fill: "none", stroke: C.pale, "stroke-width": 1.4, pathLength: 1 }, sharp);
    const ticks = mk("path", { fill: "none", stroke: C.main, "stroke-width": 2.2 }, sharp);
    const runes = mk("path", { fill: "none", stroke: C.pale, "stroke-width": 1.8 }, sharp);
    const inner = mk("path", { fill: "none", stroke: C.main, "stroke-width": 2, pathLength: 1 }, sharp);
    const star = mk("path", { fill: "none", stroke: C.main, "stroke-width": 2.4, pathLength: 1, "stroke-linejoin": "miter" }, sharp);
    const gStar = mk("path", { fill: "none", stroke: C.glow, "stroke-width": 8, opacity: .7 }, glow);
    const core = mk("path", { fill: C.pale, stroke: C.core, "stroke-width": 1.2 }, sharp);
    const runeAng = Array.from({ length: 14 }, () => r() * 0.25);
    return {
      g,
      draw(t, bright, drawn, rot) {
        g.setAttribute("opacity", clamp(bright, 0, 1.4).toFixed(3));
        const R1 = ry, R2 = ry * 0.86, R3 = ry * 0.66, R4 = ry * 0.6;
        outer.setAttribute("d", ring(R1)); gOuter.setAttribute("d", ring(R1));
        outer2.setAttribute("d", ring(R2));
        inner.setAttribute("d", ring(R4, 48));
        for (const [e, del] of [[outer, 0], [outer2, .12], [inner, .25], [star, .4]]) {
          const u = ease.out(seg(drawn, del, del + .55));
          e.setAttribute("stroke-dasharray", `${u.toFixed(3)} 1`);
        }
        // 目盛りの輪（外輪と第 2 輪の間）：回る
        let s = "";
        for (let i = 0; i < 36; i++) {
          const a = rot + i * Math.PI * 2 / 36;
          const L = i % 3 === 0 ? 0.12 : 0.06;
          const p1 = P(a, R1 * 0.97), p2 = P(a, R1 * (0.97 - L));
          s += `M${p1[0].toFixed(1)} ${p1[1].toFixed(1)} L${p2[0].toFixed(1)} ${p2[1].toFixed(1)} `;
        }
        ticks.setAttribute("d", drawn > .3 ? s : "");
        // 紋様の輪（第 2 輪の内側）：短い弧と点が逆に回る
        s = "";
        for (let i = 0; i < 14; i++) {
          const a = -rot * 1.5 + i * Math.PI * 2 / 14 + runeAng[i];
          s += ring(R3 + ry * 0.07, 4, a, 0.22) + " ";
          const q = P(a + 0.3, R3 + ry * 0.07);
          s += `M${(q[0] - 1.5).toFixed(1)} ${q[1].toFixed(1)} L${(q[0] + 1.5).toFixed(1)} ${q[1].toFixed(1)} `;
        }
        runes.setAttribute("d", drawn > .45 ? s : "");
        // 六芒星（外輪に内接）：ゆっくり回る
        const tri = o => { const p = [0, 1, 2, 0].map(i => P(rot * 0.5 + o + i * Math.PI * 2 / 3, R4)); return fmt(p) + "Z"; };
        const st = tri(-Math.PI / 2) + " " + tri(Math.PI / 2);
        star.setAttribute("d", st); gStar.setAttribute("d", drawn > .6 ? st : "");
        const c = [P(-Math.PI / 2, ry * .16), P(0, ry * .1), P(Math.PI / 2, ry * .16), P(Math.PI, ry * .1)];
        core.setAttribute("d", fmt(c) + "Z");
      },
    };
  }

  // ---- レーザー：x0→x1（y）。th 太さ、len 0..1 伸び具合、tail 0..1 後ろから消える具合
  function Laser(parent, y, th) {
    const g = el("g", {}, parent);
    const glow2 = el("path", { fill: C.glow, opacity: .55, filter: "url(#bXL)" }, g);
    const glow1 = el("path", { fill: C.main, opacity: .8, filter: "url(#bM)" }, g);
    const body = el("path", { fill: C.main }, g);
    const core = el("path", { fill: C.core }, g);
    const helix = [0, 1].map(() => el("path", { fill: "none", stroke: C.pale, "stroke-width": 1.6, opacity: .9 }, g));
    const shape = (x0, x1, h) => {
      const tipL = Math.min(60, (x1 - x0) * 0.3);
      return `M${x0} ${y - h * .6} L${x0 + 18} ${y - h} L${x1 - tipL} ${y - h} L${x1} ${y} L${x1 - tipL} ${y + h} L${x0 + 18} ${y + h} L${x0} ${y + h * .6}Z`;
    };
    return {
      g,
      draw(x0, x1, w, phase, helixAmp) {
        if (x1 - x0 < 2 || w <= 0.01) { g.setAttribute("opacity", 0); return; }
        g.setAttribute("opacity", 1);
        glow2.setAttribute("d", shape(x0, x1, th * 3.2 * w));
        glow1.setAttribute("d", shape(x0, x1, th * 1.6 * w));
        body.setAttribute("d", shape(x0, x1, th * w));
        core.setAttribute("d", shape(x0 + 6, x1 - 4, th * 0.38 * w));
        helix.forEach((h, k) => {
          const pts = [];
          for (let x = x0 + 10; x <= x1 - 20; x += Math.max(6, th / 2)) {
            const u = (x - x0) / Math.max(1, x1 - x0);
            const a = helixAmp * th * 1.9 * w * Math.min(1, u * 5);
            pts.push([x, y + Math.sin((x - x0) / (46 * Math.max(1, th / 7)) * Math.PI * 2 - phase + k * Math.PI) * a]);
          }
          h.setAttribute("d", pts.length > 1 ? fmt(pts) : "");
          h.setAttribute("opacity", (0.85 * w).toFixed(2));
        });
      },
    };
  }

  // ---- 粒：小さな菱形が風に流される。spawn(t) で生まれ、fn で位置を計算
  function Motes(parent, n, seed, fn) {
    const r = rng(seed);
    const items = Array.from({ length: n }, (_, i) => ({
      e: el("path", { fill: r() < .4 ? C.pale : C.main, d: "M0 -3 L1.6 0 L0 3 L-1.6 0Z" }, parent),
      p: { i, a: r(), b: r(), c: r(), d: r() },
    }));
    return {
      draw(t) {
        for (const it of items) {
          const s = fn(t, it.p);
          if (!s || s.o <= 0) { it.e.setAttribute("opacity", 0); continue; }
          it.e.setAttribute("opacity", clamp(s.o).toFixed(2));
          it.e.setAttribute("transform", `translate(${s.x.toFixed(1)} ${s.y.toFixed(1)}) rotate(${(s.r || 0).toFixed(1)}) scale(${(s.s || 1).toFixed(2)})`);
        }
      },
    };
  }

  // ---- 衝撃：とがった閃光＋途切れた輪（攻撃の向きへつぶす）
  function Burst(parent, cx, cy, seed) {
    const r = rng(seed);
    const g = el("g", {}, parent);
    const flash = el("path", { fill: C.pale, filter: "url(#bS)" }, g);
    const glow = el("circle", { cx, cy, r: 10, fill: "url(#ruCore)" }, g);
    const rings = [0, 1, 2].map(i => el("path", { fill: "none", stroke: i ? C.main : C.pale, "stroke-width": 3 - i }, g));
    const spk = VFX.spikes(0, 0, 9, 1, .18, r);
    return {
      draw(u, size, squash = 0.55) {        // u：0..1 の経過
        if (!(u > 0 && u < 1)) { g.setAttribute("opacity", 0); return; }
        g.setAttribute("opacity", 1);
        const a = 1 - ease.in(u);
        const s1 = size * (0.6 + 0.6 * ease.out(u * 2));
        flash.setAttribute("d", spk);
        flash.setAttribute("transform", `translate(${cx} ${cy}) scale(${(s1 * squash).toFixed(1)} ${s1.toFixed(1)})`);
        flash.setAttribute("opacity", (a * (u < .4 ? 1 : .3)).toFixed(2));
        glow.setAttribute("r", (size * 0.9 * (1 + u)).toFixed(1));
        glow.setAttribute("opacity", a.toFixed(2));
        rings.forEach((e, i) => {
          const R = size * (0.5 + (1.4 + i * 0.35) * ease.out(seg(u, i * .08, .9)));
          e.setAttribute("d", VFX.arcs(cx, cy, R * squash, R, 5, .35, rng(seed + i)));
          e.setAttribute("opacity", (a * .9).toFixed(2));
        });
      },
    };
  }

  // ---- 風の筋：細い三日月（Stroke Dash で走って消える）
  function Gusts(parent, n, seed, box) {
    const r = rng(seed);
    const items = Array.from({ length: n }, () => {
      const y = box.y0 + r() * (box.y1 - box.y0), x = box.x0 + r() * (box.x1 - box.x0) * 0.4;
      const L = 120 + r() * 220, bend = (r() - .5) * 60;
      const e = el("path", { fill: "none", stroke: r() < .5 ? C.pale : C.main, "stroke-width": 1 + r() * 2, "stroke-linecap": "round",
        pathLength: 1, d: `M${x} ${y} Q${x + L / 2} ${y + bend} ${x + L} ${y + bend * .3}` }, parent);
      return { e, t0: r() * .5, dur: .18 + r() * .2, dx: 80 + r() * 160 };
    });
    return {
      draw(t, base = 0) {
        for (const it of items) {
          const u = seg(t - base, it.t0, it.t0 + it.dur);
          if (u <= 0 || u >= 1) { it.e.setAttribute("opacity", 0); continue; }
          const head = ease.out(u), tail = ease.in(u);
          it.e.setAttribute("opacity", ".85");
          it.e.setAttribute("stroke-dasharray", `${(head - tail).toFixed(3)} 2`);
          it.e.setAttribute("stroke-dashoffset", (-tail).toFixed(3));
          it.e.setAttribute("transform", `translate(${(it.dx * u).toFixed(1)} 0)`);
        }
      },
    };
  }

  // ---- 再生：render.js は onFrame(t) を呼ぶ。ブラウザで直接開いたらループ
  function run(T, onFrame) {
    window.onFrame = onFrame;
    onFrame(0);
    window.VFX_READY = true;
    if (location.hash === "#loop" || document.body.classList.contains("preview")) {
      const t0 = performance.now();
      const tick = () => { onFrame(((performance.now() - t0) / 1000) % T); requestAnimationFrame(tick); };
      requestAnimationFrame(tick);
    }
  }
  return { C, clamp, ease, seg, fmt, defs, Circle, Laser, Motes, Burst, Gusts, run };
})();
