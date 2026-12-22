// What's outside the windows, painted: the street across from the restaurant, the rooftops
// from home with the moon over them, and the town going by from the train.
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

// what's in a lit shop window, as shapes against the light
function shop(x, rand, kind, x0, w) {
  const dark = "rgba(92,34,52,0.72)", mid = "rgba(170,74,52,0.55)";
  const lamp = lx => { x.fillStyle = dark; x.fillRect(lx - 1, 812, 2, 34); x.beginPath(); x.moveTo(lx - 20, 862); x.lineTo(lx + 20, 862); x.lineTo(lx + 7, 844); x.lineTo(lx - 7, 844); x.fill(); x.fillStyle = "#fff6d8"; x.beginPath(); x.ellipse(lx, 864, 11, 5, 0, 0, 7); x.fill(); };
  const person = (cx, base, s, col) => { x.fillStyle = col; x.beginPath(); x.arc(cx, base - 74 * s, 15 * s, 0, 7); x.fill(); x.beginPath(); x.moveTo(cx - 30 * s, base); x.quadraticCurveTo(cx - 28 * s, base - 56 * s, cx, base - 58 * s); x.quadraticCurveTo(cx + 28 * s, base - 56 * s, cx + 30 * s, base); x.fill(); };
  if (kind === 0) { // a counter, two people sitting at it
    lamp(x0 + w * 0.22); lamp(x0 + w * 0.52); lamp(x0 + w * 0.82);
    person(x0 + w * 0.28, 1000, 1, mid); person(x0 + w * 0.74, 1000, 0.92, mid); x.fillStyle = dark; x.fillRect(x0, 984, w, 58);
  } else if (kind === 1) { // plants
    for (let k = 0; k < 6; k++) { const cx = x0 + w * (0.1 + k * 0.16), h = 50 + rand() * 70; x.fillStyle = dark; x.fillRect(cx - 13, 1010, 26, 32); x.fillStyle = "rgba(52,74,58,0.8)"; for (let l = 0; l < 9; l++) { const a = -Math.PI / 2 + (rand() - 0.5) * 2.2; x.beginPath(); x.ellipse(cx + Math.cos(a) * h * 0.4, 1008 + Math.sin(a) * h * 0.5, h * 0.42, 8, a, 0, 7); x.fill(); } }
  } else if (kind === 2) { // bottles and jars on two shelves
    [908, 984].forEach(y => { x.fillStyle = dark; x.fillRect(x0 + 10, y, w - 20, 6); for (let bx = x0 + 20; bx < x0 + w - 30; bx += 15 + rand() * 14) { const h = 16 + rand() * 24; x.fillStyle = rand() < 0.5 ? dark : mid; x.beginPath(); x.roundRect(bx, y - h, 11, h, 3); x.fill(); x.fillRect(bx + 3, y - h - 6, 5, 7); } });
    x.fillStyle = mid; x.fillRect(x0, 1016, w, 26);
  } else { lamp(x0 + w * 0.5); person(x0 + w * 0.36, 1042, 1.35, dark); x.fillStyle = mid; x.fillRect(x0 + w * 0.56, 960, w * 0.4, 82); }
}

// across the road from the restaurant: small shops under flats, awnings, a lamp, the wet road
function street() {
  const W = 2048, H = 1366, [c, x] = canvas(W, H), rand = seeded(2203);
  x.fillStyle = vGrad(x, 0, H, [[0, "#141c52"], [0.45, "#3b2f74"], [0.7, "#7a4470"]]); x.fillRect(0, 0, W, H);
  cloud(x, rand, 500, 120, 900, ["#2f3a82", "#24306f"]); cloud(x, rand, 1550, 190, 800, ["#46407f", "#33357a"]);
  const cols = ["#2b3678", "#3a3476", "#263a72", "#443a74", "#2a2f6a"];
  let px = -20, i = 0;
  while (px < W) { const w = 210 + rand() * 170; facade(x, rand, px, 150 + rand() * 230, w, 760, cols[i++ % 5], { on: 0.5, cell: 44 }); px += w + 4; }
  // shopfronts
  px = -30; i = 0;
  const aw = [["#d8483c", "#f3d9b0"], ["#2f8f86", "#d9efe0"], ["#e0a040", "#fff0cf"], ["#7a4aa0", "#ecdcf6"], ["#c8574a", "#ffe2c0"]];
  while (px < W) {
    const w = 270 + rand() * 120, open = i !== 2;
    x.fillStyle = "#1b1f4c"; x.fillRect(px, 740, w, 330);
    if (open) {
      x.fillStyle = vGrad(x, 800, 1050, [[0, "#ffd48c"], [0.6, "#f5a45c"], [1, "#c9653e"]]); x.fillRect(px + 16, 812, w - 32, 230);
      shop(x, rand, i % 4, px + 16, w - 32);
      x.fillStyle = "#1b1f4c"; x.fillRect(px + w * 0.62, 812, 7, 230);
      halo(x, px + w / 2, 930, 260, "rgba(255,150,70,0.55)", 0.7);
    } else { x.fillStyle = "#39407c"; x.fillRect(px + 14, 800, w - 28, 250); x.fillStyle = "#2b316a"; for (let y = 806; y < 1050; y += 14) x.fillRect(px + 14, y, w - 28, 5); }
    const [a, b] = aw[i % 5], n = 9;
    for (let k = 0; k < n; k++) { x.fillStyle = k % 2 ? b : a; x.beginPath(); const s = w / n; x.moveTo(px + k * s, 742); x.lineTo(px + (k + 1) * s, 742); x.lineTo(px + (k + 1) * s + 4, 806); x.arc(px + (k + 0.5) * s + 2, 806, s / 2, 0, Math.PI); x.closePath(); x.fill(); }
    x.fillStyle = "rgba(20,16,70,0.28)"; x.fillRect(px, 742, w, 80);
    px += w + 8; i++;
  }
  // pavement and wet road, holding the lights upside down
  x.fillStyle = "#4a3f74"; x.fillRect(0, 1062, W, 44);
  x.save(); x.beginPath(); x.rect(0, 1106, W, H); x.clip(); x.translate(0, 2212); x.scale(1, -1); x.globalAlpha = 0.85; x.filter = "blur(5px)"; x.drawImage(c, 0, 0); x.restore();
  x.fillStyle = "rgba(20,22,80,0.42)"; x.fillRect(0, 1106, W, H);
  for (let k = 0; k < 90; k++) { x.fillStyle = `rgba(${rand() < 0.5 ? "20,24,84" : "255,200,150"},${0.1 + rand() * 0.18})`; x.fillRect(rand() * W, 1112 + rand() * 250, 60 + rand() * 260, 2 + rand() * 5); }
  // two street lamps
  [[620, 470], [1500, 450]].forEach(([lx, ly]) => { x.fillStyle = "#121744"; x.fillRect(lx, ly, 12, 1075 - ly); x.fillRect(lx - 70, ly, 80, 9); x.fillStyle = "#fff4d2"; x.beginPath(); x.ellipse(lx - 60, ly + 16, 26, 13, 0, 0, 7); x.fill(); halo(x, lx - 60, ly + 20, 230, "rgba(255,214,140,0.8)", 0.8); });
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

// from the train: the town at a distance, low blocks and trees, wrapped by mirroring
function passing() {
  const W = 2048, H = 512, [c, x] = canvas(W, H), rand = seeded(2417);
  x.fillStyle = vGrad(x, 0, H, [[0, "#141f5c"], [0.45, "#3a3f8c"], [0.72, "#a05c86"], [0.86, "#5a3a70"]]); x.fillRect(0, 0, W, H);
  cloud(x, rand, 500, 90, 800, ["#4c57a4", "#333f8c"]); cloud(x, rand, 1500, 140, 900, ["#6a5ca0", "#454a96"]);
  x.fillStyle = "#383f86"; x.beginPath(); x.moveTo(0, H); for (let i = 0; i <= W; i += 12) x.lineTo(i, 270 - Math.sin(i * 0.006) * 40 - Math.sin(i * 0.017 + 2) * 16); x.lineTo(W, H); x.fill();
  for (let i = 0; i < 160; i++) { x.fillStyle = "#ffcf8c"; x.globalAlpha = 0.4 + rand() * 0.6; x.fillRect(rand() * W, 280 + rand() * 90, 4, 4); } x.globalAlpha = 1;
  for (let i = 0, px = -20; px < W; i++) { const w = 80 + rand() * 130; facade(x, rand, px, 270 + rand() * 130, w, H, ["#232d70", "#2c2f74", "#1c2560"][i % 3], { on: 0.42, cell: 24 }); px += w + rand() * 30; }
  for (let i = 0; i < 9; i++) halo(x, rand() * W, 400 + rand() * 60, 90, ["rgba(255,180,90,0.9)", "rgba(255,110,80,0.8)", "rgba(110,220,220,0.7)"][i % 3], 0.7);
  return c;
}

const PAINT = { street, rooftops, passing };
export function nightView(kind, { blur = 0 } = {}) {
  const key = `${kind}:${blur}`;
  return (cache[key] ||= finish(PAINT[kind](), blur));
}
