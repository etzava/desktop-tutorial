// Κοινά εργαλεία για τα εορταστικά βίντεο (canvas 1920x1080, ντετερμινιστικό draw(t))
const W = 1920, H = 1080;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const prog = (t, a, b) => clamp((t - a) / (b - a));
const lerp = (a, b, p) => a + (b - a) * p;
const ease = {
  out: x => 1 - Math.pow(1 - x, 3),
  in: x => x * x * x,
  inOut: x => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
  back: x => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },
};
function rng(seed) {
  return () => {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

async function loadFonts() {
  const faces = [];
  for (const w of [500, 700, 800]) {
    faces.push(new FontFace('Manrope', `url(assets/manrope-greek-${w}-normal.woff2)`, { weight: String(w), unicodeRange: 'U+0370-03FF, U+1F00-1FFF' }));
    faces.push(new FontFace('Manrope', `url(assets/manrope-latin-${w}-normal.woff2)`, { weight: String(w), unicodeRange: 'U+0000-00FF, U+2000-206F, U+20AC' }));
  }
  for (const f of faces) { document.fonts.add(f); await f.load(); }
}
function loadImage(src) {
  return new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = src; });
}

// Κείμενο με fade/rise in και fade out. win = [in, out]
function textAnim(ctx, str, x, y, t, win, o = {}) {
  const [tin, tout] = win;
  const pin = ease.out(prog(t, tin, tin + (o.inDur || 0.8)));
  const pout = tout == null ? 0 : ease.in(prog(t, tout, tout + (o.outDur || 0.5)));
  const a = pin * (1 - pout);
  if (a <= 0) return;
  let size = o.size || 60;
  ctx.font = `${o.weight || 700} ${size}px Manrope`;
  if (o.maxW) {
    const w = ctx.measureText(str).width;
    if (w > o.maxW) { size = Math.floor(size * o.maxW / w); ctx.font = `${o.weight || 700} ${size}px Manrope`; }
  }
  ctx.save();
  ctx.globalAlpha = a * (o.alpha == null ? 1 : o.alpha);
  ctx.fillStyle = o.color || '#fff';
  ctx.textAlign = o.align || 'left';
  ctx.textBaseline = 'alphabetic';
  if (o.shadow) { ctx.shadowColor = o.shadow; ctx.shadowBlur = 24; }
  ctx.fillText(str, x, y + (1 - pin) * 26 - pout * 14);
  ctx.restore();
}

function setup(drawFn, init) {
  const c = document.querySelector('canvas');
  c.width = W; c.height = H;
  const ctx = c.getContext('2d');
  window.ready = (async () => { await loadFonts(); if (init) await init(); })();
  window.draw = t => { ctx.save(); drawFn(ctx, t); ctx.restore(); };
  window.ready.then(() => {
    if (location.hash === '#play') {
      const t0 = performance.now();
      const loop = () => { window.draw(((performance.now() - t0) / 1000) % 30); requestAnimationFrame(loop); };
      loop();
    } else window.draw(0);
  });
}
