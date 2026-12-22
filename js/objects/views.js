// What's outside the windows, painted: the street across from the noodle shop in the afternoon, the rooftops
// from home with the moon over them, and the town going by from the train in the morning.
import * as THREE from "three";
import { seeded } from "./textures.js";

const cache = {};
function canvas(w, h) { const c = document.createElement("canvas"); c.width = w; c.height = h; return [c, c.getContext("2d")]; }
function finish(c, blur) {
  let out = c;
  if (blur) { const [b, x] = canvas(c.width, c.height); x.filter = `blur(${blur}px)`; x.drawImage(c, 0, 0); out = b; }
  const t = new THREE.CanvasTexture(out); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return t;
}
const vGrad = (x, y0, y1, stops) => { const g = x.createLinearGradient(0, y0, 0, y1); stops.forEach(([k, c]) => g.addColorStop(k, c)); return g; };
function halo(x, px, py, r, col, a = 0.8) {
  const g = x.createRadialGradient(px, py, 0, px, py, r); g.addColorStop(0, col); g.addColorStop(1, "rgba(0,0,0,0)");
  x.save(); x.globalCompositeOperation = "lighter"; x.globalAlpha = a; x.fillStyle = g; x.fillRect(px - r, py - r, r * 2, r * 2); x.restore();
}
function cloud(x, rand, cx, cy, w, cols) {
  cols.forEach((col, k) => {
    x.fillStyle = col;
    for (let i = 0; i < 15; i++) { const u = rand() - 0.5; x.beginPath(); x.ellipse(cx + u * w, cy + k * 9 - Math.cos(u * 3) * 24 * rand(), w * (0.08 + rand() * 0.1), 8 + rand() * 18, 0, 0, 7); x.fill(); }
  });
}
function facade(x, rand, px, top, w, bottom, base, { on = 0.45, cell = 34 } = {}) {
  x.fillStyle = base; x.fillRect(px, top, w, bottom - top);
  x.fillStyle = "rgba(140,170,255,0.25)"; x.fillRect(px, top, w, 4);
  x.fillStyle = "rgba(8,8,40,0.28)"; x.fillRect(px + w * 0.82, top, w * 0.18, bottom - top);
  for (let wy = top + 18; wy < bottom - cell; wy += cell * 1.25) for (let wx = px + 12; wx < px + w - cell * 0.7; wx += cell) {
    const lit = rand() < on;
    x.fillStyle = lit ? ["#ffc66e", "#ffb054", "#ffe0a0", "#9ed8ff"][Math.floor(rand() * 3.4)] : "#131a44";
    x.fillRect(wx, wy, cell * 0.52, cell * 0.72);
    x.fillStyle = base; x.fillRect(wx + cell * 0.24, wy, 2, cell * 0.72); x.fillRect(wx, wy + cell * 0.32, cell * 0.52, 2);
    if (lit && rand() < 0.3) { x.fillStyle = "rgba(60,30,60,0.55)"; x.fillRect(wx, wy, cell * 0.52, cell * (0.15 + rand() * 0.3)); } // a blind half down
  }
}

// ---- across the road from the noodle shop, mid afternoon. The sun is behind these buildings, so
// what faces us is in soft shade under a bright sky, roof edges lit, our own sunny side of the
// street showing in their windows. `STREET` is what the picture covers, in metres.
export const STREET = { w: 36, h: 12.5 };
// a parked car, side on: x is its back bumper, y the ground, m pixels to a metre
export function drawCar(x, px, y, m, col, { van = false, flip = false } = {}) {
  x.save(); x.translate(px + (flip ? 4.4 * m : 0), y); x.scale(flip ? -m : m, -m);
  const sh = x.createRadialGradient(2.2, 0, 0.2, 2.2, 0, 2.6); sh.addColorStop(0, "rgba(14,14,18,0.75)"); sh.addColorStop(1, "rgba(14,14,18,0)");
  x.save(); x.scale(1, 0.09); x.fillStyle = sh; x.fillRect(-1, -3, 7, 6); x.restore();
  const body = () => { x.beginPath(); x.moveTo(0.06, 0.34); x.quadraticCurveTo(0, 0.62, 0.05, 0.86);
    if (van) { x.lineTo(0.1, 1.7); x.quadraticCurveTo(0.16, 1.84, 0.4, 1.85); x.lineTo(2.9, 1.83); x.quadraticCurveTo(3.15, 1.8, 3.4, 1.4); x.lineTo(3.7, 1.04); }
    else { x.quadraticCurveTo(0.3, 0.98, 0.78, 0.98); x.quadraticCurveTo(1.15, 1.42, 1.5, 1.44); x.lineTo(2.35, 1.43); x.quadraticCurveTo(2.7, 1.4, 3.16, 0.98); }
    x.quadraticCurveTo(4.1, 0.92, 4.3, 0.74); x.quadraticCurveTo(4.42, 0.55, 4.36, 0.32); x.lineTo(3.98, 0.24); x.lineTo(0.4, 0.24); x.closePath(); };
  body(); x.fillStyle = col; x.fill(); x.save(); body(); x.clip();
  const g = x.createLinearGradient(0, 1.9, 0, 0.2); [[0, "rgba(255,250,238,0.75)"], [van ? 0.08 : 0.3, "rgba(255,250,238,0.35)"], [0.5, "rgba(255,255,255,0.1)"], [0.55, "rgba(8,10,18,0.25)"], [1, "rgba(8,10,18,0.8)"]].forEach(([k, c2]) => g.addColorStop(k, c2)); x.fillStyle = g; x.fillRect(0, 0, 5, 2);
  x.fillStyle = "rgba(255,248,232,0.5)"; x.fillRect(0, van ? 1.8 : 0.93, 4.4, 0.035); x.fillStyle = "rgba(0,0,0,0.3)"; x.fillRect(0.2, 0.5, 4, 0.02); [1.42, 2.35].forEach(d => x.fillRect(d, 0.32, 0.018, 0.62));
  x.restore();
  const glass = x.createLinearGradient(0, 1.8, 0, 0.95); glass.addColorStop(0, "#5d6a72"); glass.addColorStop(1, "#23282c"); x.fillStyle = glass; x.beginPath();
  if (van) { x.moveTo(0.42, 1.12); x.lineTo(0.42, 1.68); x.lineTo(2.84, 1.67); x.quadraticCurveTo(3.0, 1.62, 3.4, 1.12); } else { x.moveTo(1.0, 1.0); x.quadraticCurveTo(1.3, 1.34, 1.55, 1.36); x.lineTo(2.3, 1.35); x.quadraticCurveTo(2.55, 1.32, 2.92, 1.0); }
  x.closePath(); x.fill(); x.fillStyle = col; x.fillRect(1.86, 1.0, 0.07, van ? 0.72 : 0.42); if (van) x.fillRect(1.05, 1.1, 0.06, 0.62);
  [0.86, 3.44].forEach(w => { x.fillStyle = "#101113"; x.beginPath(); x.arc(w, 0.33, 0.37, 0, 7); x.fill(); x.fillStyle = "#1c1d1f"; x.beginPath(); x.arc(w, 0.31, 0.31, 0, 7); x.fill(); x.fillStyle = "#54575a"; x.beginPath(); x.arc(w, 0.31, 0.18, 0, 7); x.fill(); x.fillStyle = "#2b2d30"; for (let k = 0; k < 5; k++) { const a = k * 1.257; x.beginPath(); x.arc(w + Math.cos(a) * 0.11, 0.31 + Math.sin(a) * 0.11, 0.045, 0, 7); x.fill(); } });
  x.fillStyle = "#b8372a"; x.fillRect(0.03, 0.66, 0.1, 0.16); x.fillStyle = "#e9e4d4"; x.fillRect(4.14, 0.6, 0.18, 0.12);
  x.restore();
}
function street() {
  const m = 2048 / STREET.w, W = 2048, H = Math.round(STREET.h * m), [c, x] = canvas(W, H), rand = seeded(2203), Y = y => H - y * m;
  x.fillStyle = vGrad(x, 0, H, [[0, "#9fc3d8"], [0.35, "#cbdcdc"], [0.62, "#f6e8cd"], [1, "#fbe3ba"]]); x.fillRect(0, 0, W, H);
  x.filter = "blur(9px)"; for (let i = 0; i < 46; i++) { x.fillStyle = `rgba(255,250,240,${0.15 + rand() * 0.3})`; x.beginPath(); x.ellipse(rand() * W, 10 + rand() * H * 0.42, 60 + rand() * 170, 6 + rand() * 16, 0, 0, 7); x.fill(); } x.filter = "none";
  const leaves = (cx, cy, r, lit) => { for (let i = 0; i < 620; i++) { const a = rand() * 6.3, k = Math.sqrt(rand()) * r, u = Math.sin(a) * k, t = Math.pow(0.5 - u / r * 0.5, 1.3), v = 46 + t * 62 * lit + rand() * 26; x.fillStyle = `rgba(${v * 0.98},${v * 1.18},${v * 0.52},0.8)`; x.beginPath(); x.ellipse(cx + Math.cos(a) * k * 1.15, cy + u, 2 + rand() * 6, 1.6 + rand() * 4, a * 3, 0, 7); x.fill(); } };
  for (let i = 0; i < 12; i++) leaves(rand() * W, Y(6.4 + rand() * 1.6), (0.9 + rand() * 1.2) * m, 1.25); // trees behind the roofs
  const walls = ["#b98f6d", "#a9a28c", "#7f9a92", "#c0a47c", "#9b6a55", "#b7aa94", "#8d8f86"], cloths = ["#2f6a5c", "#a33c2c", "#c08a36", "#41617a", "#7a3b33"];
  for (let px = -60, i = 0; px < W; i++) {
    const w = (4.6 + rand() * 2.6) * m, h = 6.2 + rand() * 1.9, top = Y(h), wall = walls[i % 7];
    x.fillStyle = wall; x.fillRect(px, top, w, H - top);
    x.fillStyle = vGrad(x, top, H, [[0, "rgba(120,140,160,0.12)"], [0.5, "rgba(30,34,48,0.18)"], [1, "rgba(22,24,34,0.42)"]]); x.fillRect(px, top, w, H - top);
    for (let k = 0; k < 16; k++) { x.fillStyle = `rgba(40,34,30,${rand() * 0.1})`; x.fillRect(px + rand() * w, top + rand() * 60, 2 + rand() * 6, 40 + rand() * 160); } // rain-marked
    x.fillStyle = wall; x.fillRect(px - 3, top - 5, w + 6, 13); x.fillStyle = "rgba(255,240,208,0.95)"; x.fillRect(px - 3, top - 8, w + 6, 4); x.fillStyle = "rgba(20,20,30,0.3)"; x.fillRect(px, top + 8, w, 5);
    // flats upstairs: sash windows, some with a curtain, sky in the glass, an air conditioner or two
    const n = Math.floor(w / (1.5 * m)), gap = w / n;
    for (let k = 0; k < n; k++) {
      const wx = px + gap * (k + 0.5) - 0.42 * m, wy = Y(5.35), ww = 0.84 * m, wh = 1.45 * m;
      x.fillStyle = "rgba(240,232,214,0.75)"; x.fillRect(wx - 4, wy - 4, ww + 8, wh + 9); x.fillStyle = vGrad(x, wy, wy + wh, [[0, "#8ea0a6"], [0.5, "#56636a"], [1, "#343b40"]]); x.fillRect(wx, wy, ww, wh);
      if (rand() < 0.6) { x.fillStyle = ["rgba(236,226,204,0.8)", "rgba(196,150,110,0.7)", "rgba(170,186,180,0.75)"][Math.floor(rand() * 3)]; const cw = ww * (0.25 + rand() * 0.3); x.fillRect(wx, wy, cw, wh); x.fillRect(wx + ww - cw * 0.7, wy, cw * 0.7, wh); }
      x.fillStyle = "rgba(240,232,214,0.85)"; x.fillRect(wx, wy + wh * 0.48, ww, 3);
      if (rand() < 0.22) { x.fillStyle = "#c9c5b8"; x.fillRect(wx + 5, wy + wh - 20, ww - 10, 22); x.fillStyle = "rgba(40,40,44,0.5)"; for (let l = 0; l < 5; l++) x.fillRect(wx + 8, wy + wh - 16 + l * 4, ww - 16, 1.4); }
    }
    // the shop at street level
    const sy = Y(3.0), shut = i % 5 === 3;
    x.fillStyle = "rgba(34,34,38,0.85)"; x.fillRect(px + 10, sy, w - 20, H - sy);
    x.fillStyle = ["#d9cdb2", "#3d5a52", "#8f3a2c", "#d3c39c", "#38495a"][i % 5]; x.fillRect(px + 6, Y(3.5), w - 12, 0.5 * m); // a sign, too far off and out of focus to read
    x.fillStyle = i % 5 === 0 || i % 5 === 3 ? "rgba(120,40,30,0.7)" : "rgba(244,234,208,0.75)"; for (let q = px + w * 0.2; q < px + w * 0.78; q += 15) x.fillRect(q, Y(3.36), 9 + rand() * 3, 0.24 * m);
    if (shut) { x.fillStyle = "#83877f"; x.fillRect(px + 14, sy + 4, w - 28, H); x.fillStyle = "rgba(20,20,24,0.28)"; for (let y = sy + 8; y < H; y += 6) x.fillRect(px + 14, y, w - 28, 2); }
    else {
      const gx = px + 18, gw = w - 36, gy = Y(2.6); x.fillStyle = vGrad(x, gy, H, [[0, "#6f6a5c"], [0.35, "#8d7a5a"], [0.6, "#4e463c"], [1, "#26241f"]]); x.fillRect(gx, gy, gw, H);
      for (let k = 0; k < 24; k++) { x.fillStyle = `rgba(${["250,226,170", "190,90,60", "90,130,110", "40,36,34", "232,214,180"][Math.floor(rand() * 5)]},${0.2 + rand() * 0.4})`; const b = 5 + rand() * 24; x.fillRect(gx + rand() * (gw - b), Y(0.8 + rand() * 1.4), b, 6 + rand() * 26); }
      x.fillStyle = "rgba(255,238,200,0.2)"; x.beginPath(); x.moveTo(gx + gw * 0.2, gy); x.lineTo(gx + gw * 0.5, gy); x.lineTo(gx + gw * 0.3, H); x.lineTo(gx, H); x.fill();
      x.fillStyle = "#2c2d30"; [0, 0.36, 0.7, 1].forEach(k => x.fillRect(gx + gw * k - 3, gy, 6, H));
      const cy = Y(2.95); x.fillStyle = cloths[i % 5]; x.beginPath(); x.moveTo(px + 12, cy); x.lineTo(px + w - 12, cy); x.lineTo(px + w, Y(2.32)); x.lineTo(px, Y(2.32)); x.fill();
      x.fillStyle = "rgba(255,244,214,0.3)"; x.fillRect(px + 10, cy, w - 20, 6); x.fillStyle = "rgba(0,0,0,0.28)"; x.fillRect(px, Y(2.36), w, 0.16 * m);
    }
    x.fillStyle = "rgba(24,24,32,0.55)"; x.fillRect(px + w - 3, top, 5, H);
    px += w + 2;
  }
  // street trees and what's parked under them
  [330, 1010, 1660].forEach((tx, k) => { x.strokeStyle = "#4b4038"; x.lineWidth = 9; x.beginPath(); x.moveTo(tx, H); x.quadraticCurveTo(tx + 6, Y(1.8), tx - 4 + k * 5, Y(3.3)); x.stroke(); for (let q = 0; q < 6; q++) leaves(tx + (rand() - 0.5) * 2.2 * m, Y(3.7 + rand() * 1.8), (0.75 + rand() * 0.5) * m, 1.7); });
  x.fillStyle = "#6f685e"; x.fillRect(0, Y(0.16), W, 0.16 * m);
  [[60, "#8c2f26"], [470, "#c9c7bd", { van: true }], [800, "#36566b", { flip: true }], [1150, "#d8d2bf"], [1440, "#4c5a4a", { van: true, flip: true }], [1770, "#97423a", { flip: true }]].forEach(([p, col, o]) => drawCar(x, p, H - 2, m, col, o));
  x.fillStyle = "rgba(255,226,176,0.1)"; x.fillRect(0, 0, W, H); // afternoon haze
  return c;
}

// from home: rooftops stepping down to the water, tanks and wires, the moon behind cloud
function rooftops() {
  const W = 1536, H = 1110, [c, x] = canvas(W, H), rand = seeded(2311);
  x.fillStyle = vGrad(x, 0, H, [[0, "#10205e"], [0.4, "#2c3c8e"], [0.66, "#8a5590"], [0.76, "#d9826e"]]); x.fillRect(0, 0, W, H);
  for (let i = 0; i < 90; i++) { x.fillStyle = `rgba(230,240,255,${0.3 + rand() * 0.6})`; x.beginPath(); x.arc(rand() * W, rand() * 430, 1 + rand() * 2, 0, 7); x.fill(); }
  halo(x, 1010, 300, 470, "rgba(150,190,255,0.6)", 0.8);
  x.fillStyle = "#fff3cf"; x.beginPath(); x.arc(1010, 300, 98, 0, 7); x.fill();
  x.fillStyle = "rgba(226,196,150,0.55)"; [[980, 270, 26], [1040, 320, 34], [1000, 350, 16]].forEach(([a, b, r]) => { x.beginPath(); x.ellipse(a, b, r, r * 0.7, 0.4, 0, 7); x.fill(); });
  cloud(x, rand, 1130, 400, 760, ["#8f86c4", "#5a5fae", "#414b98"]); cloud(x, rand, 330, 250, 620, ["#5a66b4", "#3b4a98"]); cloud(x, rand, 520, 560, 900, ["#c98aa0", "#8d6ba2"]);
  // the bay, a strip of light on it, and the hills over the far side
  x.fillStyle = "#54508e"; x.beginPath(); x.moveTo(0, 740); for (let i = 0; i <= W; i += 16) x.lineTo(i, 712 - Math.sin(i * 0.004 + 1) * 34 - Math.sin(i * 0.013) * 9); x.lineTo(W, 760); x.fill();
  x.fillStyle = "#6a5c9a"; x.fillRect(0, 740, W, 60); for (let i = 0; i < 60; i++) { x.fillStyle = "rgba(255,226,190,0.5)"; x.fillRect(860 + rand() * 300, 745 + rand() * 50, 20 + rand() * 60, 2.5); }
  for (let i = 0; i < 90; i++) { x.fillStyle = rand() < 0.7 ? "#ffd08a" : "#cfe4ff"; x.fillRect(rand() * W, 722 + rand() * 18, 4, 4); }
  const cols = ["#2a3478", "#312f70", "#232e6a", "#3a3678"];
  for (let i = 0, px = -30; px < W; i++) { const w = 130 + rand() * 130; facade(x, rand, px, 770 + rand() * 90, w, H, cols[i % 4], { on: 0.42, cell: 32 }); px += w - 6; }
  [[250, 800], [1180, 790]].forEach(([a, b]) => { x.fillStyle = "#151c50"; [0, 44, 66].forEach(d => x.fillRect(a + d - 4, b - 6, 6, 60)); x.fillRect(a - 12, b - 84, 88, 80); x.beginPath(); x.moveTo(a - 18, b - 84); x.lineTo(a + 32, b - 122); x.lineTo(a + 82, b - 84); x.fill(); });
  for (let i = 0, px = -60; px < W; i++) { const w = 240 + rand() * 170; facade(x, rand, px, 930 + rand() * 70, w, H, ["#182058", "#1d2160", "#141b4e"][i % 3], { on: 0.35, cell: 46 }); px += w; }
  x.strokeStyle = "#10164a"; x.lineWidth = 4; [[690, 742], [730, 760]].forEach(([a, b]) => { x.beginPath(); x.moveTo(-10, a); x.quadraticCurveTo(620, a + 130, 1190, b - 40); x.quadraticCurveTo(1400, b + 20, W + 10, a - 20); x.stroke(); });
  return c;
}

// from the train in the morning: hills in haze, roofs, trees and blocks, the light coming from
// behind them. Mirrored end to end.
function passing() {
  const W = 2048, H = 512, [c, x] = canvas(W, H), rand = seeded(2417);
  x.fillStyle = vGrad(x, 0, H, [[0, "#7f9db4"], [0.3, "#b4c0c2"], [0.55, "#ecd2b0"], [0.7, "#f2c79a"]]); x.fillRect(0, 0, W, H);
  // cloud: soft streaks, warm underneath
  x.filter = "blur(7px)";
  for (let i = 0; i < 90; i++) { const y = 20 + rand() * 210; x.fillStyle = rand() < 0.5 ? `rgba(255,232,206,${0.12 + rand() * 0.2})` : `rgba(120,140,158,${0.08 + rand() * 0.14})`; x.beginPath(); x.ellipse(rand() * W, y, 60 + rand() * 170, 4 + rand() * 11, 0, 0, 7); x.fill(); }
  x.filter = "none";
  [["#aeb0b2", 262, 34, 0.005], ["#929ca0", 292, 26, 0.009]].forEach(([col, y, a, f], k) => { x.fillStyle = col; x.beginPath(); x.moveTo(0, H); for (let i = 0; i <= W; i += 8) x.lineTo(i, y - Math.sin(i * f + k * 2) * a - Math.sin(i * f * 3.1 + 1) * a * 0.3 - rand() * 2); x.lineTo(W, H); x.fill(); });
  const foliage = (cx, cy, r, dark) => { for (let i = 0; i < 190; i++) { const a = rand() * 6.3, k = Math.sqrt(rand()) * r, up = Math.sin(a) * k, t = 0.5 - up / r * 0.5; x.fillStyle = `rgba(${dark + t * 46 + rand() * 14},${dark + 10 + t * 42 + rand() * 14},${dark + 4 + t * 18},0.75)`; x.beginPath(); x.ellipse(cx + Math.cos(a) * k * 1.2, cy + up, 2 + rand() * 6, 2 + rand() * 4, a, 0, 7); x.fill(); } };
  for (let row = 0; row < 3; row++) {
    const near = row / 2, y0 = 330 + row * 46;
    for (let px = -40; px < W;) {
      const w = 70 + rand() * 110 + row * 30, h = 26 + rand() * 40 + (rand() < 0.22 ? 60 : 0), top = y0 - h, v = 150 - near * 52 + rand() * 16, warm = rand() * 16;
      if (rand() < 0.2) { foliage(px + w / 2, y0 - 14, 40 + row * 10, 78 - row * 18); px += w * 0.8; continue; }
      x.fillStyle = `rgb(${v + warm},${v},${v - warm * 0.6})`; x.fillRect(px, top, w, H - top);
      if (h < 62) { x.fillStyle = `rgb(${v - 34},${v - 38},${v - 38})`; x.beginPath(); x.moveTo(px - 6, top + 3); x.lineTo(px + w * 0.18, top - 20); x.lineTo(px + w * 0.82, top - 20); x.lineTo(px + w + 6, top + 3); x.fill(); x.fillStyle = "rgba(255,226,186,0.85)"; x.fillRect(px + w * 0.18, top - 21.5, w * 0.64, 2.2); }
      else { x.fillStyle = "rgba(255,226,186,0.85)"; x.fillRect(px, top - 1, w, 2.2); }
      for (let wy = top + 12; wy < H; wy += 24) for (let wx = px + 10; wx < px + w - 14; wx += 22) { x.fillStyle = rand() < 0.07 ? "#f6cf92" : `rgba(${v - 62},${v - 52},${v - 38},0.8)`; x.fillRect(wx, wy, 10, 13); }
      px += w + rand() * 16;
      if (rand() < 0.45) foliage(px, y0 + 4, 22 + rand() * 20 + row * 8, 74 - row * 18);
    }
    x.fillStyle = `rgba(236,206,174,${0.26 - row * 0.09})`; x.fillRect(0, 220, W, H); // haze between the rows
  }
  // lineside poles and their wires
  x.strokeStyle = "rgba(60,62,66,0.75)"; x.lineWidth = 1.6;
  for (let px = 120; px < W; px += 512) { x.fillStyle = "#4c4d50"; x.fillRect(px, 130, 7, H); x.fillRect(px - 32, 150, 71, 4); x.fillRect(px - 24, 172, 55, 3); [152, 173].forEach((y, k) => [-26, 30].forEach(o => { x.beginPath(); x.moveTo(px + o, y); x.quadraticCurveTo(px + o + 256, y + 26 + k * 6, px + o + 512, y); x.stroke(); })); }
  return c;
}

const PAINT = { street, rooftops, passing };
export function nightView(kind, { blur = 0 } = {}) {
  const key = `${kind}:${blur}`;
  return (cache[key] ||= finish(PAINT[kind](), blur));
}
