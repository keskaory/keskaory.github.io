// Paper on a wall: sheets that curl a little away from it, the tape that holds them, the shadow they
// throw, and the Polaroid card itself (glossy film window, matte card).
import * as THREE from "three";
import { seeded } from "./textures.js";

function canvas(w, h, draw) { const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d"), c); return c; }
function texture(c, srgb = true) { const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }

// `lift`: how far the free bottom edge stands off the wall; `bow`: how far the sides come forward;
// `corner`: an extra curl at one bottom corner. All in metres.
export function curledSheet(w, h, { lift = 0.004, bow = 0.002, corner = 0, side = 1, ripple = 0, seed = 1 } = {}) {
  const g = new THREE.PlaneGeometry(w, h, 12, 14), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const u = p.getX(i) / w * 2, down = 0.5 - p.getY(i) / h;
    const c = Math.max(0, u * side * 0.5 + down - 0.85) / 0.65;
    p.setZ(i, 0.0012 + lift * down * down + bow * u * u * (0.35 + 0.65 * down) + corner * c * c
      + ripple * Math.sin(u * 2.3 + seed) * Math.sin(down * 5 + seed * 2));
  }
  g.computeVertexNormals();
  return g;
}

// masking tape, torn off by hand: ragged ends, crepe ridges, more see-through where it's thin
const tapes = [];
function tapeMaterial(k) {
  if (tapes[k]) return tapes[k];
  const W = 256, H = 96, rand = seeded(700 + k * 31);
  const c = canvas(W, H, ctx => {
    ctx.beginPath();
    ctx.moveTo(10, 4);
    ctx.lineTo(W - 12, 4);
    for (let y = 4; y < H - 4; y += 5) ctx.lineTo(W - 6 - rand() * 12, y);
    ctx.lineTo(W - 12, H - 4); ctx.lineTo(10, H - 4);
    for (let y = H - 4; y > 4; y -= 5) ctx.lineTo(4 + rand() * 12, y);
    ctx.closePath(); ctx.clip();
    ctx.fillStyle = "rgba(226,212,172,0.8)"; ctx.fillRect(0, 0, W, H);
    for (let x = 0; x < W; x += 2 + rand() * 4) { // crepe
      const dark = rand() < 0.5;
      ctx.strokeStyle = dark ? `rgba(120,98,58,${0.05 + rand() * 0.13})` : `rgba(255,250,228,${0.05 + rand() * 0.2})`;
      ctx.lineWidth = 0.8 + rand() * 1.4;
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.quadraticCurveTo(x + rand() * 5 - 2.5, H / 2, x + rand() * 4 - 2, H); ctx.stroke();
    }
    ctx.fillStyle = "rgba(255,252,236,0.16)"; ctx.fillRect(0, H * 0.52, W, H * 0.12); // pressed over the paper's edge
    ctx.fillStyle = "rgba(90,72,40,0.12)"; ctx.fillRect(0, H * 0.47, W, 4);
  });
  return (tapes[k] = new THREE.MeshStandardMaterial({ map: texture(c), transparent: true, roughness: 0.75, depthWrite: false }));
}
export function tapeStrip(k, w = 0.045, h = 0.017) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), tapeMaterial(k % 4));
  m.renderOrder = 3;
  return m;
}

// the shadow a taped sheet throws: tight where it's held, wide and soft where it stands away.
// (canvas shadowBlur, because Safari has no canvas filters)
let cast;
export function sheetShadow(w, h, { dx = 0.004, dy = 0.002, opacity = 0.7 } = {}) {
  cast ||= new THREE.CanvasTexture(canvas(256, 256, ctx => {
    const soft = (x, y, sw, sh, blur, a) => { ctx.shadowColor = `rgba(0,0,0,${a})`; ctx.shadowBlur = blur; ctx.shadowOffsetX = 1000; ctx.fillStyle = "#000"; ctx.fillRect(x - 1000, y, sw, sh); };
    soft(40, 40, 176, 176, 8, 0.75);
    soft(44, 90, 172, 130, 26, 0.55);
    soft(48, 150, 166, 72, 40, 0.5);
  }));
  const s = 256 / 176;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w * s, h * s), new THREE.MeshBasicMaterial({ map: cast, color: "#05080c", transparent: true, opacity, depthWrite: false }));
  m.position.set(dx, dy, 0.0004);
  m.renderOrder = 1;
  return m;
}

const W = 640, H = 768, P = 560, X = 40, Y = 42;
let gloss;
// The photo is already developed as instant film (dev/polaroids.py); this is the card around it.
export function polaroidMaterial(src, seed) {
  const rand = seeded(seed);
  const c = canvas(W, H, ctx => {
    const card = ctx.createLinearGradient(0, 0, W * (rand() - 0.3), H);
    card.addColorStop(0, "#f1ede3"); card.addColorStop(1, ["#e9e2d1", "#ece7da", "#e5dcc6"][seed % 3]); // whites that have aged differently
    ctx.fillStyle = card; ctx.fillRect(0, 0, W, H);
    for (let i = 0; i < 900; i++) { ctx.fillStyle = `rgba(${rand() < 0.5 ? "110,92,62" : "255,255,255"},${rand() * 0.06})`; ctx.fillRect(rand() * W, rand() * H, 1 + rand() * 5, 1 + rand() * 2); } // card stock
    for (let i = 0; i < 3; i++) { // a thumb, now and then
      const x = rand() * W, y = 640 + rand() * 130, r = 40 + rand() * 40, g = ctx.createRadialGradient(x, y, 0, x, y, r);
      g.addColorStop(0, "rgba(120,98,66,0.07)"); g.addColorStop(1, "rgba(120,98,66,0)"); ctx.fillStyle = g; ctx.fillRect(x - r, y - r, r * 2, r * 2);
    }
    ctx.strokeStyle = "rgba(112,96,70,0.4)"; ctx.lineWidth = 3; ctx.strokeRect(0, 0, W, H); // the card's own thickness
    ctx.fillStyle = "#2b2830"; ctx.fillRect(X, Y, P, P); // undeveloped until the photo loads
  });
  const map = texture(c);
  const img = new Image();
  img.onload = () => {
    const ctx = c.getContext("2d");
    ctx.save();
    ctx.beginPath(); ctx.roundRect ? ctx.roundRect(X, Y, P, P, 5) : ctx.rect(X, Y, P, P); ctx.clip();
    ctx.drawImage(img, X, Y, P, P);
    ctx.fillStyle = "rgba(20,16,12,0.35)"; ctx.fillRect(X, Y, P, 2); ctx.fillRect(X, Y, 2, P); // the window is cut into the card
    ctx.restore();
    map.needsUpdate = true;
  };
  img.src = src;
  gloss ||= texture(canvas(160, 192, ctx => {
    ctx.fillStyle = "rgb(0,205,0)"; ctx.fillRect(0, 0, 160, 192);
    ctx.fillStyle = "rgb(0,62,0)"; ctx.fillRect(10, 10.5, 140, 140); // film: shiny
  }), false);
  return new THREE.MeshStandardMaterial({ map, emissiveMap: map, emissive: "#3b3733", roughness: 1, roughnessMap: gloss, envMapIntensity: 1.6 });
}
