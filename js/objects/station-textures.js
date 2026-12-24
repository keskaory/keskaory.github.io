// Textures for the station, drawn on canvases: the lit letters on the train board, and the
// paper ticket. (The line map is printed by dev/station/linemap.py and is part of the pictures.)
import * as THREE from "three";
import { seeded } from "./textures.js";

function cv(w, h) {
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  return [c, c.getContext("2d")];
}
function tex(c, { repeat = null, srgb = true } = {}) {
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...repeat); }
  t.anisotropy = 16; // three.js clamps this to what the GPU supports; it keeps fine floor patterns from shimmering at a low angle
  return t;
}
function speckle(ctx, w, h, rand, n, a) {
  for (let i = 0; i < n; i++) {
    ctx.fillStyle = `rgba(${rand() < 0.5 ? "0,0,0" : "255,255,255"},${rand() * a})`;
    ctx.fillRect(rand() * w, rand() * h, 1 + rand() * 2, 1 + rand() * 2);
  }
}

// a paper ticket: printed with the facts, a magnetic stripe on the back
export function ticketTexture(person, sample) {
  const W = 512, H = 256;
  const [c, ctx] = cv(W, H);
  const rand = seeded(311);
  ctx.fillStyle = "#e9e1cf";
  ctx.fillRect(0, 0, W, H);
  speckle(ctx, W, H, rand, 3000, 0.05);
  ctx.fillStyle = "#8a6a3a";
  ctx.fillRect(0, 0, W, 34);
  ctx.fillStyle = "#211c16";
  ctx.font = '30px "Courier Prime", "Courier New", monospace';
  ctx.fillText(person.name.toUpperCase(), 26, 92);
  ctx.font = '22px "Courier Prime", "Courier New", monospace';
  ctx.fillText(person.school, 26, 132);
  ctx.fillText(person.graduation, 26, 164);
  ctx.fillText("RESUME", 26, 214);
  ctx.strokeStyle = "rgba(33,28,22,0.6)";
  ctx.setLineDash([4, 4]);
  ctx.beginPath(); ctx.moveTo(400, 34); ctx.lineTo(400, H); ctx.stroke();
  ctx.setLineDash([]);
  if (sample) {
    ctx.save();
    ctx.translate(410, 150);
    ctx.rotate(-0.18);
    ctx.strokeStyle = "rgba(142,43,35,0.7)";
    ctx.fillStyle = "rgba(142,43,35,0.7)";
    ctx.lineWidth = 3;
    ctx.font = '700 24px "Helvetica Neue", Arial, sans-serif';
    ctx.strokeRect(-6, -26, 96, 34);
    ctx.fillText("SAMPLE", 0, 0);
    ctx.restore();
  }
  return tex(c);
}

// What the board over the platform says, in fine rows of small lamps: the line's badge and the
// train on top, what it's doing below. Only the light is drawn, on black, to be added over the dark glass in the picture.
export function ledBoard({ line = "K", colour = "#4d86ff", top = "", status = "" }) {
  const COLS = 190, ROWS = 40, P = 8, AMBER = "#ffb23e";
  const [small, g] = cv(COLS, ROWS); // one pixel a lamp
  const write = (text, x, y, size, c, align = "left") => { g.font = `700 ${size}px "Helvetica Neue", Helvetica, Arial, sans-serif`; g.textAlign = align; g.textBaseline = "alphabetic"; g.fillStyle = c; g.fillText(text, x, y); };
  g.fillStyle = colour; g.beginPath(); g.arc(14, 11, 8.5, 0, Math.PI * 2); g.fill();
  write(line, 14, 15.5, 12.5, "#fff", "center"); write(top, 28, 17, 17, AMBER); write(status, 5, 36, 17, AMBER);
  const px = g.getImageData(0, 0, COLS, ROWS).data, rand = seeded(7);
  const [c, ctx] = cv(COLS * P, ROWS * P), [lit, l] = cv(COLS * P, ROWS * P);
  ctx.fillStyle = "#000"; ctx.fillRect(0, 0, c.width, c.height);
  for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++) {
    const i = (y * COLS + x) * 4, a = px[i + 3] / 255, on = a > 0.5, to = on ? l : ctx;
    to.fillStyle = on ? `rgb(${px[i]},${px[i + 1]},${px[i + 2]})` : "#0c0a07"; to.globalAlpha = on ? (0.86 + rand() * 0.14) * Math.min(1, 0.55 + a * 0.5) : 1; // no two lamps quite alike
    to.beginPath(); to.arc((x + 0.5) * P, (y + 0.5) * P, on ? 3.5 : 2.2, 0, Math.PI * 2); to.fill();
  }
  // each letter's own glow on the glass: the lamps shrunk and drawn back large
  ctx.globalCompositeOperation = "lighter"; ctx.imageSmoothingEnabled = true;
  for (const [k, a] of [[10, 0.42], [34, 0.3]]) { const [s, t] = cv(Math.ceil(c.width / k), Math.ceil(c.height / k)); t.imageSmoothingQuality = "high"; t.drawImage(lit, 0, 0, s.width, s.height); ctx.globalAlpha = a; ctx.drawImage(s, 0, 0, c.width, c.height); }
  ctx.globalAlpha = 1; ctx.drawImage(lit, 0, 0);
  return tex(c);
}
