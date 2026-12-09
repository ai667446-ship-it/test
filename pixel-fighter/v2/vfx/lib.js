// エフェクト用の共通部品（SVG の Path を作る）。乱数は種つきで、何度描いても同じ形になる。
const VFX = (() => {
  function rng(seed) {
    let s = seed >>> 0;
    return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  }
  const NS = "http://www.w3.org/2000/svg";
  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  // a → b をぎざぎざに結ぶ稲妻。amp は振れ幅、n は折れの数。端ほど振れが小さい
  function jag(r, ax, ay, bx, by, n, amp) {
    const dx = bx - ax, dy = by - ay, L = Math.hypot(dx, dy) || 1, nx = -dy / L, ny = dx / L;
    const pts = [[ax, ay]];
    for (let i = 1; i < n; i++) {
      const u = i / n, o = (r() * 2 - 1) * amp * Math.sqrt(Math.sin(Math.PI * u));
      pts.push([ax + dx * u + nx * o, ay + dy * u + ny * o]);
    }
    pts.push([bx, by]);
    return pts;
  }
  const d = pts => "M" + pts.map(p => p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" L");
  // 枝分かれつきの稲妻：本線と、本線から生える枝（さらに小枝）の Path 文字列の配列
  function bolt(r, ax, ay, bx, by, n, amp, branches, blen) {
    const main = jag(r, ax, ay, bx, by, n, amp);
    const out = [{ d: d(main), w: 1 }];
    for (let k = 0; k < branches; k++) {
      const i = 1 + Math.floor(r() * (main.length - 2));
      const [x, y] = main[i];
      const base = Math.atan2(by - ay, bx - ax) + (r() < 0.5 ? -1 : 1) * (0.4 + r() * 0.9);
      const L = blen * (0.4 + r() * 0.8);
      const br = jag(r, x, y, x + Math.cos(base) * L, y + Math.sin(base) * L, 5, L * 0.18);
      out.push({ d: d(br), w: 0.55 });
      if (r() < 0.5) {
        const j = 1 + Math.floor(r() * (br.length - 2));
        const a2 = base + (r() - 0.5) * 1.6, L2 = L * 0.45;
        out.push({ d: d(jag(r, br[j][0], br[j][1], br[j][0] + Math.cos(a2) * L2, br[j][1] + Math.sin(a2) * L2, 3, L2 * 0.2)), w: 0.35 });
      }
    }
    return out;
  }
  // 光線に巻きつく螺旋（正弦波）。phase をずらすと2本目
  function helix(x0, x1, y, amp, wave, phase, step = 4) {
    const pts = [];
    for (let x = x0; x <= x1; x += step) {
      const u = (x - x0) / (x1 - x0);
      const a = amp * Math.min(1, u * 6) * (1 - 0.3 * u);
      pts.push([x, y + Math.sin((x - x0) / wave * Math.PI * 2 + phase) * a]);
    }
    return d(pts);
  }
  // 先のとがった星形（衝撃の閃光）：長短の棘が交互
  function spikes(cx, cy, n, r1, r2, r, rot = 0) {
    const pts = [];
    for (let i = 0; i < n * 2; i++) {
      const a = rot + i * Math.PI / n;
      const R = i % 2 === 0 ? r1 * (0.6 + r() * 0.6) : r2;
      pts.push([cx + Math.cos(a) * R, cy + Math.sin(a) * R]);
    }
    return d(pts) + "Z";
  }
  // 途切れた円弧（衝撃波のリング）
  function arcs(cx, cy, rx, ry, segs, gap, r) {
    let s = "";
    let a = r() * Math.PI * 2;
    for (let i = 0; i < segs; i++) {
      const len = (Math.PI * 2 / segs) * (1 - gap * (0.5 + r()));
      const a2 = a + len;
      const p1 = [cx + Math.cos(a) * rx, cy + Math.sin(a) * ry], p2 = [cx + Math.cos(a2) * rx, cy + Math.sin(a2) * ry];
      s += `M${p1[0].toFixed(1)} ${p1[1].toFixed(1)} A${rx} ${ry} 0 0 1 ${p2[0].toFixed(1)} ${p2[1].toFixed(1)} `;
      a += Math.PI * 2 / segs;
    }
    return s;
  }
  return { rng, el, jag, d, bolt, helix, spikes, arcs, NS };
})();
