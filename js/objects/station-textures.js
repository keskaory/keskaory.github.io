// Textures for the station, drawn on canvases: the dot-matrix board, the paper ticket, the line
// map and the name signs.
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

// A 5x7 dot-matrix alphabet for the departure board: capitals, digits, a little punctuation.
const LED = {
  A: ["01110","10001","10001","11111","10001","10001","10001"], B: ["11110","10001","10001","11110","10001","10001","11110"],
  C: ["01110","10001","10000","10000","10000","10001","01110"], D: ["11110","10001","10001","10001","10001","10001","11110"],
  E: ["11111","10000","10000","11110","10000","10000","11111"], F: ["11111","10000","10000","11110","10000","10000","10000"],
  G: ["01110","10001","10000","10111","10001","10001","01111"], H: ["10001","10001","10001","11111","10001","10001","10001"],
  I: ["01110","00100","00100","00100","00100","00100","01110"], J: ["00111","00010","00010","00010","00010","10010","01100"],
  K: ["10001","10010","10100","11000","10100","10010","10001"], L: ["10000","10000","10000","10000","10000","10000","11111"],
  M: ["10001","11011","10101","10101","10001","10001","10001"], N: ["10001","10001","11001","10101","10011","10001","10001"],
  O: ["01110","10001","10001","10001","10001","10001","01110"], P: ["11110","10001","10001","11110","10000","10000","10000"],
  Q: ["01110","10001","10001","10001","10101","10010","01101"], R: ["11110","10001","10001","11110","10100","10010","10001"],
  S: ["01111","10000","10000","01110","00001","00001","11110"], T: ["11111","00100","00100","00100","00100","00100","00100"],
  U: ["10001","10001","10001","10001","10001","10001","01110"], V: ["10001","10001","10001","10001","10001","01010","00100"],
  W: ["10001","10001","10001","10101","10101","10101","01010"], X: ["10001","10001","01010","00100","01010","10001","10001"],
  Y: ["10001","10001","01010","00100","00100","00100","00100"], Z: ["11111","00001","00010","00100","01000","10000","11111"],
  "0": ["01110","10001","10011","10101","11001","10001","01110"], "1": ["00100","01100","00100","00100","00100","00100","01110"],
  "2": ["01110","10001","00001","00010","00100","01000","11111"], "3": ["11110","00001","00001","01110","00001","00001","11110"],
  "4": ["00010","00110","01010","10010","11111","00010","00010"], "5": ["11111","10000","11110","00001","00001","10001","01110"],
  "6": ["00110","01000","10000","11110","10001","10001","01110"], "7": ["11111","00001","00010","00100","01000","01000","01000"],
  "8": ["01110","10001","10001","01110","10001","10001","01110"], "9": ["01110","10001","10001","01111","00001","00010","01100"],
  ":": ["00000","00100","00100","00000","00100","00100","00000"], "-": ["00000","00000","00000","11111","00000","00000","00000"],
  ".": ["00000","00000","00000","00000","00000","01100","01100"], " ": ["00000","00000","00000","00000","00000","00000","00000"],
};
// Two rows: the line's badge and destination on top, a status line below.
export function ledBoard({ line = "K", colour = "#c8261f", destination = "", status = "" }) {
  const W = 804, H = 168, gap = 8, dot = 6.2; // sixteen characters: enough for NEXT SAN LEANDRO
  const [c, ctx] = cv(W, H);
  ctx.fillStyle = "#0a0b0a";
  ctx.fillRect(0, 0, W, H);
  for (let x = 12; x < W - 6; x += gap) for (let y = 12; y < H - 6; y += gap) {
    ctx.fillStyle = "#181a17"; ctx.beginPath(); ctx.arc(x, y, dot / 2, 0, Math.PI * 2); ctx.fill();
  }
  const row = (text, x0, y0, colourOn) => {
    let cx = x0;
    for (const ch of text.toUpperCase()) {
      const g = LED[ch] || LED[" "];
      g.forEach((r, ry) => [...r].forEach((on, k) => {
        if (on === "1") { ctx.fillStyle = colourOn; ctx.beginPath(); ctx.arc(cx + k * gap, y0 + ry * gap, dot / 2, 0, Math.PI * 2); ctx.fill(); }
      }));
      cx += 6 * gap;
    }
  };
  // the line bullet: a lit disc in the line's colour, the letter knocked out, as on the map
  ctx.fillStyle = colour;
  ctx.beginPath(); ctx.arc(47, 47, 34, 0, Math.PI * 2); ctx.fill();
  const g = LED[line.toUpperCase()] || LED[" "];
  g.forEach((r, ry) => [...r].forEach((on, k) => {
    if (on === "1") { ctx.fillStyle = "#fff3e6"; ctx.beginPath(); ctx.arc(31 + k * 8, 23 + ry * 8, dot / 2, 0, Math.PI * 2); ctx.fill(); }
  }));
  row(destination, 100, 20, "#ffb347");
  row(status, 20, 100, "#ffb347");
  return tex(c);
}

// The K line map: one straight line in the line's colour, stations evenly
// spaced, a tick for each stop and a ring for each end, names set level above
// the line, the current stop (where I live now) filled and marked. It's a
// personal line, so the header says so. Stops and order come from site.json.
const SANS = '"Helvetica Neue", Helvetica, Arial, sans-serif';
export function routeMap(route) {
  const W = 1600, H = 640;
  const [c, ctx] = cv(W, H);
  const col = route.colour || "#c8261f";
  const ink = "#1c201f", soft = "#6c706c";
  ctx.fillStyle = "#f3f1ea";
  ctx.fillRect(0, 0, W, H);
  // header band: the bullet, the line's name, both ends
  ctx.fillStyle = ink;
  ctx.fillRect(0, 0, W, 132);
  ctx.fillStyle = col;
  ctx.beginPath(); ctx.arc(92, 66, 42, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#fff";
  ctx.textAlign = "center";
  ctx.font = `700 50px ${SANS}`;
  ctx.fillText(route.line, 92, 84);
  ctx.textAlign = "left";
  ctx.font = `600 46px ${SANS}`;
  ctx.fillText(route.name || `${route.line} Line`, 160, 82);
  const stops = route.stops;
  ctx.font = `400 30px ${SANS}`;
  ctx.fillStyle = "#b9bdb8";
  const ends = `${stops[0].name}  –  ${stops[stops.length - 1].name}`;
  ctx.fillText(ends, W - 64 - ctx.measureText(ends).width, 80);
  // the line itself, with rounded ends past the termini
  const y = 380, x0 = 190, x1 = W - 190;
  ctx.strokeStyle = col;
  ctx.lineWidth = 26;
  ctx.lineCap = "round";
  ctx.beginPath(); ctx.moveTo(x0 - 30, y); ctx.lineTo(x1 + 30, y); ctx.stroke();
  stops.forEach((s, i) => {
    const x = x0 + (x1 - x0) * (i / (stops.length - 1));
    const end = i === 0 || i === stops.length - 1;
    if (s.here) {
      // the current stop: a heavy ring filled with the line's colour, a dark flag above
      ctx.fillStyle = "#fff"; ctx.strokeStyle = ink; ctx.lineWidth = 9;
      ctx.beginPath(); ctx.arc(x, y, 31, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x, y, 15, 0, Math.PI * 2); ctx.fill();
    } else if (end) {
      ctx.fillStyle = "#fff"; ctx.strokeStyle = ink; ctx.lineWidth = 8;
      ctx.beginPath(); ctx.arc(x, y, 24, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    } else {
      // an intermediate stop: a white tick across the line
      ctx.fillStyle = "#fff";
      ctx.fillRect(x - 5, y - 13, 10, 26);
    }
    ctx.textAlign = "center";
    ctx.fillStyle = ink;
    ctx.font = `${s.here ? 700 : end ? 600 : 500} ${s.here ? 46 : 40}px ${SANS}`;
    ctx.fillText(s.name, x, y - 70);
    if (s.here) {
      ctx.font = `700 22px ${SANS}`;
      const t = "YOU ARE HERE";
      const tw = ctx.measureText(t).width;
      ctx.fillStyle = ink;
      ctx.beginPath(); ctx.roundRect(x - tw / 2 - 16, y + 54, tw + 32, 40, 4); ctx.fill();
      ctx.fillStyle = "#fff";
      ctx.fillText(t, x, y + 82);
    }
    ctx.textAlign = "left";
  });
  // the small print, the way real maps carry it
  ctx.fillStyle = soft;
  ctx.font = `400 24px ${SANS}`;
  ctx.fillText(route.note || "", 64, H - 46);
  ctx.strokeStyle = "rgba(0,0,0,0.12)"; ctx.lineWidth = 10; ctx.strokeRect(5, 5, W - 10, H - 10);
  return tex(c);
}

// A station-name sign for the wall: the dark band, the line's bullet, the name in white.
export function stationSign(route, name) {
  const W = 1024, H = 160;
  const [c, ctx] = cv(W, H);
  const col = route.colour || "#c8261f";
  ctx.fillStyle = "#1c201f";
  ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = col;
  ctx.beginPath(); ctx.arc(84, 80, 46, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#fff";
  ctx.textAlign = "center";
  ctx.font = `700 56px ${SANS}`;
  ctx.fillText(route.line, 84, 100);
  ctx.textAlign = "left";
  ctx.font = `600 78px ${SANS}`;
  ctx.fillText(name, 164, 108);
  ctx.fillStyle = col;
  ctx.fillRect(0, H - 10, W, 10);
  return tex(c);
}
