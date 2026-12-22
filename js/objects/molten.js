// The Molten V5M5000, from photos of the real one. Six sides of three panels: a white S sweeping
// between a red and a green one, all in raised honeycomb. Every side has the same cut (drawn once,
// in a square) turned and coloured to meet its neighbours the way they do on the ball.
import * as THREE from "three";

const RED = "#b3203a", GREEN = "#008069", WHITE = "#ebe9e2";
// the seam above the white panel, corner to corner; the one below is the same turned half way round
const SEAM = [[-1, -1], [-0.93, -0.78], [-0.84, -0.45], [-0.76, -0.1], [-0.6, 0.2], [-0.33, 0.39], [0, 0.45], [0.28, 0.475], [0.58, 0.57], [0.83, 0.76], [1, 1]];
const curve = new THREE.CatmullRomCurve3(SEAM.map(([x, y]) => new THREE.Vector3(x, y, 0))).getPoints(80);

// each side: which way it faces, its right and up, whether its pattern is turned a quarter, and
// its colours: [over the S, the S, under it]
const SIDES = [
  { n: [0, 0, 1], r: [1, 0, 0], u: [0, 1, 0], turn: false, paint: [RED, WHITE, GREEN], marks: "front" },
  { n: [0, 1, 0], r: [1, 0, 0], u: [0, 0, -1], turn: true, paint: [RED, WHITE, GREEN] },
  { n: [0, -1, 0], r: [1, 0, 0], u: [0, 0, 1], turn: true, paint: [RED, WHITE, GREEN], marks: "under" },
  { n: [-1, 0, 0], r: [0, 0, 1], u: [0, 1, 0], turn: true, paint: [WHITE, GREEN, RED] },
  { n: [1, 0, 0], r: [0, 0, -1], u: [0, 1, 0], turn: true, paint: [GREEN, RED, WHITE] },
  { n: [0, 0, -1], r: [-1, 0, 0], u: [0, 1, 0], turn: true, paint: [GREEN, WHITE, RED] },
];

// 3 x 2 tiles, one per side
export function moltenGeometry(radius, seg = 20) {
  const pos = [], uv = [], idx = [], V3 = a => new THREE.Vector3(...a);
  SIDES.forEach((s, k) => {
    const n = V3(s.n), r = V3(s.r), u = V3(s.u), o = pos.length / 3;
    for (let j = 0; j <= seg; j++) for (let i = 0; i <= seg; i++) {
      const x = i / seg * 2 - 1, y = j / seg * 2 - 1;
      const d = n.clone().addScaledVector(r, Math.tan(x * Math.PI / 4)).addScaledVector(u, Math.tan(y * Math.PI / 4)).normalize();
      // the front and back are cut wide: their side seams bow out, and the sides give way
      const lat = Math.asin(d.y), lon = Math.atan2(d.x, d.z), w = Math.max(0, 1 - (lat / 0.66) ** 2);
      const L = lon + 0.2 * Math.sin(2 * lon) * w, c = Math.cos(lat);
      pos.push(Math.sin(L) * c * radius, d.y * radius, Math.cos(L) * c * radius);
      const [px, py] = s.turn ? [-y, x] : [x, y];
      uv.push((k % 3 + (px + 1) / 2) / 3, (Math.floor(k / 3) + (py + 1) / 2) / 2);
    }
    for (let j = 0; j < seg; j++) for (let i = 0; i < seg; i++) { const a = o + j * (seg + 1) + i, b = a + seg + 1; idx.push(a, a + 1, b, a + 1, b + 1, b); }
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("normal", new THREE.Float32BufferAttribute(pos.map(v => v / radius), 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  return g;
}

function seamPath(ctx, flip) { curve.forEach((p, i) => ctx[i ? "lineTo" : "moveTo"](flip ? -p.x : p.x, flip ? -p.y : p.y)); }
function hexes(ctx, r) {
  ctx.beginPath();
  for (let row = -1; row * r * 1.5 < 2.2; row++) for (let x = -1.1 + (row & 1) * r * 0.866; x < 1.2; x += r * 1.732) {
    const y = -1 + row * r * 1.5;
    for (let k = 0; k < 4; k++) { const a = Math.PI / 6 + k * Math.PI / 3; ctx[k ? "lineTo" : "moveTo"](x + Math.cos(a) * r, y + Math.sin(a) * r); }
  }
  ctx.stroke();
}
// the wordmark, in strokes. Drawn with y down; `x` and `y` are its left end and baseline
function wordmark(ctx, x, y, s) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, -s);
  ctx.strokeStyle = ctx.fillStyle = "#121214"; ctx.lineWidth = 0.27; ctx.lineCap = "butt"; ctx.lineJoin = "round";
  const stroke = f => { ctx.beginPath(); f(); ctx.stroke(); };
  const arch = (a, w) => stroke(() => { ctx.moveTo(a, 0); ctx.lineTo(a, -0.55); ctx.arc(a + w / 2, -0.62, w / 2, Math.PI, 0); ctx.lineTo(a + w, 0); });
  arch(0.14, 0.52); arch(0.66, 0.52); // m
  ctx.beginPath(); ctx.ellipse(1.93, -0.5, 0.5, 0.52, 0, 0, 7); ctx.fill(); // o, with the flame cut out of it
  ctx.fillStyle = WHITE;
  ctx.beginPath(); ctx.moveTo(1.98, -0.98); ctx.bezierCurveTo(2.0, -0.7, 1.5, -0.7, 1.62, -0.24); ctx.lineTo(1.84, -0.24); ctx.bezierCurveTo(1.72, -0.48, 2.12, -0.55, 1.98, -0.98); ctx.fill();
  ctx.beginPath(); ctx.moveTo(2.12, -0.74); ctx.bezierCurveTo(2.16, -0.5, 1.9, -0.44, 1.93, -0.24); ctx.lineTo(2.1, -0.24); ctx.bezierCurveTo(2.3, -0.38, 2.24, -0.62, 2.12, -0.74); ctx.fill();
  ctx.fillRect(1.4, -0.2, 1.06, 0.05);
  stroke(() => { ctx.moveTo(2.72, 0); ctx.lineTo(2.72, -1.36); }); // l
  stroke(() => { ctx.moveTo(3.16, -1.36); ctx.lineTo(3.16, -0.36); ctx.quadraticCurveTo(3.16, -0.13, 3.4, -0.13); ctx.lineTo(3.6, -0.13); }); // t
  stroke(() => { ctx.moveTo(3.16, -0.88); ctx.lineTo(3.58, -0.88); });
  stroke(() => { ctx.moveTo(3.9, -0.5); ctx.lineTo(4.56, -0.5); ctx.arc(4.21, -0.5, 0.36, 0, 0.9, true); }); // e
  arch(5.0, 0.56); // n
  ctx.restore();
}
function text(ctx, str, x, y, size, colour, { wide = 1, outline = false, italic = false } = {}) {
  ctx.save(); ctx.translate(x, y); ctx.scale(size * wide / 40, -size / 40);
  ctx.font = `${italic ? "italic " : ""}600 40px "Barlow Condensed", sans-serif`; ctx.textAlign = "center";
  if (outline) { ctx.strokeStyle = colour; ctx.lineWidth = 1.6; ctx.strokeText(str, 0, 0); } else { ctx.fillStyle = colour; ctx.fillText(str, 0, 0); }
  ctx.restore();
}

export function moltenMaterial(small) {
  const T = small ? 384 : 768, R = 0.088;
  // draw in a side's own square: x and y from -1 to 1, y up
  const tile = (ctx, col, row, f) => { ctx.save(); ctx.beginPath(); ctx.rect(col * T, row * T, T, T); ctx.clip(); ctx.translate((col + 0.5) * T, (row + 0.5) * T); ctx.scale(T / 2, -T / 2); f(ctx); ctx.restore(); };
  const make = (w, h, srgb) => { const c = document.createElement("canvas"); c.width = w; c.height = h; const t = new THREE.CanvasTexture(c); t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return [c.getContext("2d"), t]; };

  const [ctx, map] = make(T * 3, T * 2, true);
  SIDES.forEach((s, k) => tile(ctx, k % 3, 1 - Math.floor(k / 3), c => {
    c.fillStyle = s.paint[1]; c.fillRect(-1, -1, 2, 2);
    c.fillStyle = s.paint[0]; c.beginPath(); seamPath(c, false); c.lineTo(-1, 1); c.closePath(); c.fill();
    c.fillStyle = s.paint[2]; c.beginPath(); seamPath(c, true); c.lineTo(1, -1); c.closePath(); c.fill();
    c.lineWidth = 0.011; c.strokeStyle = "rgba(255,255,255,0.16)"; hexes(c, R); // the ridges catch the light and rub paler
    if (s.marks === "front") {
      wordmark(c, -0.56, -0.13, 0.205);
      text(c, "FIVB", 0.12, -0.72, 0.24, "#121214", { wide: 1.5 });
      c.fillStyle = "#121214"; c.beginPath(); c.moveTo(-0.22, -0.82); c.quadraticCurveTo(0.12, -0.755, 0.5, -0.8); c.quadraticCurveTo(0.12, -0.775, -0.22, -0.82); c.fill();
      text(c, "5000", 0.02, 0.78, 0.15, "#c9c3c4", { wide: 2.6, outline: true });
      c.fillStyle = "#c9c3c4"; c.beginPath(); c.arc(0.02, 0.65, 0.05, 0, 7); c.fill(); text(c, "5", 0.02, 0.622, 0.08, RED, { wide: 1.3 });
    }
    if (s.marks === "under") { c.save(); c.rotate(Math.PI / 2); text(c, "FLISTATEC", 0.2, 0.74, 0.14, "#cfc9c6", { wide: 1.5, italic: true }); c.restore(); }
    c.lineWidth = 0.013; c.strokeStyle = "rgba(24,20,22,0.5)"; // seams
    [false, true].forEach(f => { c.beginPath(); seamPath(c, f); c.stroke(); });
    c.strokeRect(-1, -1, 2, 2);
  }));

  // relief: raised honeycomb, panels rolled down into the seams. One side's worth, used for all six
  const [b, bump] = make(T, T, false);
  tile(b, 0, 0, c => {
    c.fillStyle = "#a0a0a0"; c.fillRect(-1, -1, 2, 2);
    c.strokeStyle = "rgba(255,255,255,0.5)"; c.lineWidth = 0.03; hexes(c, R);
    c.strokeStyle = "#e8e8e8"; c.lineWidth = 0.014; hexes(c, R);
    [[0.1, 0.12], [0.07, 0.2], [0.045, 0.35], [0.022, 0.8]].forEach(([w, a]) => {
      c.strokeStyle = `rgba(0,0,0,${a})`; c.lineWidth = w;
      [false, true].forEach(f => { c.beginPath(); seamPath(c, f); c.stroke(); });
      c.strokeRect(-1, -1, 2, 2);
    });
  });
  bump.wrapS = bump.wrapT = THREE.RepeatWrapping; bump.repeat.set(3, 2);
  return new THREE.MeshStandardMaterial({ map, bumpMap: bump, bumpScale: 1.4, roughness: 0.52 });
}
