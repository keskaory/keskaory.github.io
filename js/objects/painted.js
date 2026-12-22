// What's outside at dusk: the view from the window, the neighbours' windows and the sky. The
// pictures are drawn once to a canvas.
import * as THREE from "three";
import { seeded } from "./textures.js";

function canvas(w, h) { const c = document.createElement("canvas"); c.width = w; c.height = h; return [c, c.getContext("2d", { willReadFrequently: false })]; }
function texture(c) { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }

// soft noise: a tiny random picture stretched over the canvas. nx, ny set how large its patches are.
function wash(ctx, rand, nx, ny, alpha, mode = "soft-light") {
  const [c, x] = canvas(nx, ny), im = x.createImageData(nx, ny);
  for (let i = 0; i < nx * ny; i++) { const v = rand() * 255; im.data.set([v, v, v, 255], i * 4); }
  x.putImageData(im, 0, 0);
  ctx.save(); ctx.globalCompositeOperation = mode; ctx.globalAlpha = alpha; ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";
  // the outermost pixels have no neighbour to blend with, so they're kept off the edge
  ctx.drawImage(c, 0.5, 0.5, Math.max(1, nx - 1), Math.max(1, ny - 1), 0, 0, ctx.canvas.width, ctx.canvas.height);
  ctx.restore();
}

// ---- outside the room at dusk: the sun just down behind the houses, cloud lit from under,
// roofs, a pole with its wires. Slightly out of focus, as it is through a window.
export function duskView() {
  const W = 1024, H = 740, HZ = 0.72, rand = seeded(2503);
  const [c, ctx] = canvas(W, H), [n, nx] = canvas(W, H);
  nx.fillStyle = "#808080"; nx.fillRect(0, 0, W, H);
  [[3, 5, 1], [6, 11, 0.42], [13, 24, 0.24], [30, 50, 0.13], [70, 110, 0.07]].forEach(([a, b, k]) => wash(nx, rand, a, b, k, "source-over"));
  const N = nx.getImageData(0, 0, W, H).data, im = ctx.createImageData(W, H);
  const stops = [[0, [96, 138, 164]], [0.35, [142, 178, 190]], [0.62, [226, 208, 186]], [0.74, [246, 190, 146]], [1, [232, 160, 128]]];
  const sky = v => { let i = 0; while (i < stops.length - 2 && v > stops[i + 1][0]) i++; const [a, p] = stops[i], [b, q] = stops[i + 1], k = Math.min(1, (v - a) / (b - a)); return p.map((x, j) => x + (q[j] - x) * k); };
  const step = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  for (let y = 0; y < H; y++) {
    const v = y / H, s = sky(v / HZ * 0.76);
    for (let x = 0; x < W; x++) {
      const i = (y * W + x) * 4, d = N[i] / 255, under = N[Math.min(H - 1, y + 14) * W * 4 + x * 4] / 255;
      const a = step(0.52, 0.66, d + (0.5 - Math.abs(v - 0.3)) * 0.07) * 0.88, lit = step(-0.05, 0.07, d - under); // lit where the cloud thins below
      for (let j = 0; j < 3; j++) { const body = [118, 142, 160][j], edge = [255, 216, 184][j]; im.data[i + j] = s[j] + (body + (edge - body) * lit * (0.35 + v * 0.8) - s[j]) * a; }
      im.data[i + 3] = 255;
    }
  }
  ctx.putImageData(im, 0, 0);
  const hz = H * HZ;
  // far hills and town, pale with distance
  ctx.fillStyle = "#8b98a4"; ctx.beginPath(); ctx.moveTo(0, H); for (let x = 0; x <= W; x += 8) ctx.lineTo(x, hz - 26 - Math.sin(x * 0.006 + 1) * 20 - Math.sin(x * 0.02) * 5); ctx.lineTo(W, H); ctx.fill();
  for (let x = -20; x < W;) { const w = 24 + rand() * 50, h = 14 + rand() * 46; ctx.fillStyle = `hsl(${205 + rand() * 14},${10 + rand() * 6}%,${45 + rand() * 8}%)`; ctx.fillRect(x, hz - h, w, H); ctx.fillStyle = "rgba(255,206,160,0.35)"; ctx.fillRect(x, hz - h, w, 2); x += w * 0.9; }
  // trees between the houses, in clumps
  const tree = (cx, cy, r, l) => { for (let i = 0; i < 150; i++) { const a = rand() * 6.3, k = Math.sqrt(rand()) * r, up = -Math.sin(a) * k; ctx.fillStyle = `hsla(${165 + rand() * 25},${14 + rand() * 10}%,${l + (up / -r) * 5 + rand() * 6}%,0.8)`; ctx.beginPath(); ctx.ellipse(cx + Math.cos(a) * k, cy + up * -0.7, r * 0.12, r * 0.08, a, 0, 7); ctx.fill(); } };
  for (let i = 0; i < 9; i++) tree(rand() * W, hz + 22 + rand() * 16, 34 + rand() * 26, 26);
  // houses: tiled roofs catching the last light, walls in shade, some windows on
  const house = (x, y, w, h, l) => {
    ctx.fillStyle = `hsl(204,12%,${l + 12}%)`; ctx.fillRect(x, y, w, H - y);
    const g = ctx.createLinearGradient(0, y - h, 0, y); g.addColorStop(0, `hsl(208,14%,${l + 14}%)`); g.addColorStop(1, `hsl(208,18%,${l}%)`);
    const roof = new Path2D(); roof.moveTo(x - 14, y + 5); roof.lineTo(x + w * 0.18, y - h); roof.lineTo(x + w * 0.82, y - h); roof.lineTo(x + w + 14, y + 5); roof.closePath();
    ctx.fillStyle = g; ctx.fill(roof); ctx.save(); ctx.clip(roof); ctx.strokeStyle = "rgba(18,28,38,0.3)"; ctx.lineWidth = 1.4; for (let k = 0; k < h + 6; k += 6) { ctx.beginPath(); ctx.moveTo(x - 20, y - k); ctx.lineTo(x + w + 20, y - k); ctx.stroke(); } ctx.restore();
    ctx.fillStyle = "rgba(255,212,170,0.75)"; ctx.fillRect(x + w * 0.18, y - h - 1.5, w * 0.64, 2.5);
    for (let k = 0; k < w / 62; k++) { const on = rand() < 0.4, wx = x + 16 + k * 58, wy = y + 22; ctx.fillStyle = on ? "#ffd596" : "#54697a"; ctx.fillRect(wx, wy, 30, 30); ctx.fillStyle = `hsl(204,12%,${l}%)`; ctx.fillRect(wx + 14, wy, 2, 30); }
  };
  house(-40, hz + 58, 210, 48, 30); house(560, hz + 50, 190, 44, 32); house(800, hz + 66, 260, 54, 28); house(230, hz + 84, 280, 58, 25);
  tree(196, hz + 118, 54, 17); tree(772, hz + 118, 60, 17); tree(535, hz + 150, 58, 15);
  // the pole and its wires
  ctx.fillStyle = "#38464f"; ctx.fillRect(676, 120, 13, H); ctx.fillRect(626, 164, 112, 7); ctx.fillRect(638, 206, 88, 6);
  ctx.beginPath(); ctx.roundRect(694, 232, 34, 58, 6); ctx.fill();
  ctx.strokeStyle = "rgba(48,62,72,0.9)"; ctx.lineWidth = 2;
  [[630, 160, 60], [654, 160, 74], [712, 160, 66], [734, 160, 82], [644, 203, 130], [720, 203, 150]].forEach(([x, y, d]) => { ctx.beginPath(); ctx.moveTo(-10, y + d * 0.2); ctx.quadraticCurveTo(x * 0.5, y + d, x, y); ctx.quadraticCurveTo((x + W) / 2 + 40, y + d * 0.7, W + 10, y - 10); ctx.stroke(); });
  const [b, bx] = canvas(W, H); bx.filter = "blur(3.2px)"; bx.drawImage(c, 0, 0);
  return texture(b);
}

// a neighbour's window from outside: the sky in the glass, curtains behind it, a light on or not
export function paneTexture(seed, lit) {
  const W = 256, H = 184, [c, ctx] = canvas(W, H), rand = seeded(seed);
  const g = ctx.createLinearGradient(0, 0, W * 0.3, H);
  (lit ? ["#8a7a68", "#c79a68", "#e0b27a"] : ["#7f9aa8", "#4c6472", "#2c3d48"]).forEach((k, i) => g.addColorStop(i / 2, k));
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  const cw = W * (0.12 + rand() * 0.22); // a curtain drawn part way from each side
  [[0, cw], [W - cw * 0.8, cw * 0.8]].forEach(([x0, w]) => { for (let x = 0; x < w; x += 7) { ctx.fillStyle = `rgba(${lit ? "240,206,160" : "150,164,168"},${0.28 + rand() * 0.22})`; ctx.fillRect(x0 + x, 0, 5 + rand() * 3, H); } });
  wash(ctx, rand, 6, 4, 0.5);
  ctx.fillStyle = "rgba(226,236,236,0.16)"; ctx.beginPath(); ctx.moveTo(W * 0.52, 0); ctx.lineTo(W * 0.74, 0); ctx.lineTo(W * 0.44, H); ctx.lineTo(W * 0.22, H); ctx.fill(); // the sky's slant across the glass
  const s = ctx.createLinearGradient(0, 0, 0, 30); s.addColorStop(0, "rgba(14,22,28,0.6)"); s.addColorStop(1, "rgba(14,22,28,0)"); ctx.fillStyle = s; ctx.fillRect(0, 0, W, 30);
  ctx.fillStyle = "#87908f"; ctx.fillRect(W / 2 - 3, 0, 6, H); ctx.fillStyle = "rgba(20,28,32,0.5)"; ctx.fillRect(W / 2 + 3, 0, 3, H);
  return texture(c);
}

// the same dusk over the whole sky, for the shot from outside: cloud lit from under, moving slowly
export function duskSky() {
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { time: { value: 0 } },
    vertexShader: "varying vec3 vDir; void main() { vDir = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = p.xyww; }",
    fragmentShader: /* glsl */ `
      uniform float time; varying vec3 vDir;
      float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
        return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
      float fbm(vec2 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { s += a * noise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p + 3.1; a *= 0.5; } return s; }
      void main() {
        vec3 d = normalize(vDir); float h = max(d.y, 0.0);
        vec3 c = mix(vec3(0.86, 0.52, 0.34), vec3(0.62, 0.66, 0.66), smoothstep(0.0, 0.22, h));
        c = mix(c, vec3(0.17, 0.32, 0.45), smoothstep(0.15, 0.8, h));
        vec2 q = d.xz / (h + 0.25) * 1.3 + time * 0.004;
        float f = fbm(q), under = fbm(q + vec2(0.0, 0.09));
        vec3 body = mix(vec3(0.36, 0.42, 0.5), vec3(0.95, 0.68, 0.5), smoothstep(-0.03, 0.06, f - under));
        gl_FragColor = vec4(mix(c, body, smoothstep(0.48, 0.66, f) * 0.85), 1.0);
      }`,
  });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), mat);
  dome.frustumCulled = false; dome.renderOrder = 60;
  dome.userData.tick = t => { mat.uniforms.time.value = t; };
  return dome;
}
