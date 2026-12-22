// Early morning, seen from the platform: the sun a hand's width over the Berkeley hills, thin
// cloud lit from its side, the town and the Campanile standing in the haze. The horizon is
// painted once to a canvas; the sky, the cloud and the haze are worked out per pixel.
import * as THREE from "three";
import { seeded } from "./textures.js";

const AZ0 = -25, AZ1 = 95, EL0 = -5, EL1 = 25; // what the painted horizon covers, in degrees
export const SUN = { az: 10.5, el: 13 };       // along the line, a little to the track side
export function bearing(az, el) { const a = THREE.MathUtils.degToRad(az), e = THREE.MathUtils.degToRad(el); return new THREE.Vector3(Math.cos(e) * Math.cos(a), Math.sin(e), Math.cos(e) * Math.sin(a)); }

const mix3 = (a, b, k) => a.map((v, i) => Math.round(v + (b[i] - v) * k));
const rgb = (c, a = 1) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
const HAZE = [206, 190, 176];

function horizon() {
  const W = 4096, H = 1024;
  const c = document.createElement("canvas"); c.width = W; c.height = H;
  const x = c.getContext("2d");
  const rand = seeded(1207);
  const X = az => ((az - AZ0) / (AZ1 - AZ0)) * W, Y = el => H - ((el - EL0) / (EL1 - EL0)) * H;
  const D = W / (AZ1 - AZ0); // pixels to a degree
  const ridge = (base, amps, seed) => {
    const r = seeded(seed), ph = amps.map(() => r() * 9);
    return az => base + amps.reduce((s, [a, f], i) => s + Math.sin(az * f + ph[i]) * a, 0);
  };
  // each ridge a step nearer: darker, and with more of its trees showing along the top
  const hill = (f, col, foot, tree) => {
    const g = x.createLinearGradient(0, Y(7), 0, Y(0)); g.addColorStop(0, rgb(col)); g.addColorStop(1, rgb(mix3(col, HAZE, foot)));
    x.fillStyle = g; x.beginPath(); x.moveTo(0, H);
    for (let px = 0; px <= W; px += 3) x.lineTo(px, Y(f(AZ0 + px / D)) - (tree ? Math.pow(rand(), 2) * tree : 0));
    x.lineTo(W, H); x.fill();
    if (!tree) return;
    for (let i = 0; i < 5200; i++) { // woods and open slopes
      const az = AZ0 + rand() * 120, top = f(az), el = top * (0.25 + rand() * 0.75) - 0.06, wood = Math.sin(az * 0.9 + el * 1.3) + Math.sin(az * 0.37 - el * 2.1);
      if (wood < -0.1) continue;
      x.fillStyle = rgb(mix3(mix3(col, [40, 52, 50], 0.3 + rand() * 0.25), HAZE, foot * (1 - el / top)), 0.32);
      x.beginPath(); x.ellipse(X(az), Y(el), tree * (0.4 + rand() * 0.7), tree * (0.25 + rand() * 0.4), 0, 0, 7); x.fill();
    }
  };
  hill(ridge(7.0, [[1.3, 0.11], [0.5, 0.37], [0.12, 1.3]], 3), [150, 152, 160], 0.75, 0);
  hill(ridge(5.4, [[1.3, 0.15], [0.45, 0.47], [0.14, 1.7]], 5), [122, 130, 138], 0.7, 3);
  const mid = ridge(3.5, [[0.9, 0.19], [0.35, 0.63], [0.12, 2.1]], 8);
  hill(mid, [92, 103, 108], 0.6, 6);
  // houses climbing the slope between the trees, their roofs catching light from the sun's side
  for (let i = 0; i < 620; i++) {
    const az = AZ0 + rand() * 120, el = 0.4 + Math.pow(rand(), 1.4) * (mid(az) - 0.9); if (el < 0.3) continue;
    const w = 6 + rand() * 9, h = 4 + rand() * 5, px = X(az), py = Y(el), far = 0.35 + 0.3 * rand();
    x.fillStyle = rgb(mix3([128, 122, 116], HAZE, far)); x.fillRect(px, py - h, w, h);
    x.fillStyle = rgb(mix3([92, 88, 90], HAZE, far)); x.beginPath(); x.moveTo(px - 1, py - h); x.lineTo(px + w * 0.3, py - h - 3.5); x.lineTo(px + w * 0.7, py - h - 3.5); x.lineTo(px + w + 1, py - h); x.fill();
    if (rand() < 0.3) { x.fillStyle = "rgba(255,232,200,0.75)"; x.fillRect(px + w * 0.3, py - h - 4, w * 0.42, 1); }
  }
  // the bridge, a long way off over the water
  {
    const y0 = Y(1.7), a0 = 46, a1 = 92;
    x.strokeStyle = "rgba(128,134,142,0.8)"; x.lineWidth = 2.4; x.beginPath(); x.moveTo(X(a0), y0); x.lineTo(X(a1), y0); x.stroke();
    x.lineWidth = 1.2;
    for (let k = 0; k < 4; k++) {
      const a = a0 + 6 + k * 11, top = Y(5.2);
      x.fillStyle = "rgba(128,134,142,0.85)"; x.fillRect(X(a) - 2.5, top, 5, y0 - top + 20);
      x.beginPath(); for (let i = 0; i <= 44; i++) { const u = i / 44, sag = 4 * u * (1 - u); x.lineTo(X(a + u * 11), top + (y0 - top) * 0.92 * sag); } x.stroke();
    }
  }
  // town: we see the sides turned from the sun, so they're flat and dim, with bright top edges
  const block = (az, w, el, near) => {
    const px = X(az), top = Y(el), bw = w * D, warm = rand();
    const wall = mix3(mix3([104, 104, 108], [132, 116, 102], warm), HAZE, 0.52 - near * 0.4);
    const g = x.createLinearGradient(0, top, 0, Y(-0.6)); g.addColorStop(0, rgb(wall)); g.addColorStop(1, rgb(mix3(wall, HAZE, 0.35)));
    x.fillStyle = g; x.fillRect(px, top, bw, H - top);
    x.fillStyle = rgb(mix3(wall, [40, 44, 52], 0.22)); x.fillRect(px, top, bw * 0.16, H - top); // the corner furthest from the sun
    x.fillStyle = "rgba(255,226,190,0.85)"; x.fillRect(px, top - 1, bw, 1.6);
    x.fillStyle = rgb(wall); x.fillRect(px + bw * 0.3, top - 7, bw * 0.2, 7); x.fillStyle = "rgba(255,226,190,0.7)"; x.fillRect(px + bw * 0.3, top - 8, bw * 0.2, 1.4);
    const pane = mix3(wall, [62, 72, 86], 0.5), step = 9 + near * 4, style = rand();
    for (let wy = top + 8; wy < Y(-1); wy += step * 1.15) {
      if (style < 0.35) { x.fillStyle = rgb(pane, 0.75); x.fillRect(px + 4, wy, bw - 8, step * 0.42); continue; } // ribbon windows
      for (let wx = px + 5; wx < px + bw - 6; wx += step) { x.fillStyle = rand() < 0.05 ? "rgba(255,214,150,0.9)" : rgb(pane, 0.55 + rand() * 0.35); x.fillRect(wx, wy, step * 0.45, step * 0.6); }
    }
  };
  for (let az = AZ0; az < AZ1;) { const w = 0.9 + rand() * 1.9; if (Math.abs(az + 1.9) > 1.9) block(az, w, 0.9 + rand() * 1.4, 0.2 + rand() * 0.3); az += w + rand() * 0.35; }
  [[24, 2.2, 4.4], [27.4, 1.6, 5.4], [33, 2.4, 3.9], [38, 1.8, 5.9], [41, 2.6, 4.6], [14, 2, 3.4]].forEach(([a, w, e]) => block(a, w, e, 0.45));
  // the Campanile: pale granite, lit down its sun side, hazier toward the foot
  {
    const cx = X(-1.9), w = 1.15 * D, y0 = Y(0.2), yT = Y(10.2);
    const g = x.createLinearGradient(0, yT, 0, y0); g.addColorStop(0, "#a5a09c"); g.addColorStop(0.55, "#b1a9a2"); g.addColorStop(1, rgb(HAZE));
    x.fillStyle = g; x.fillRect(cx - w / 2, yT, w, y0 - yT);
    x.fillStyle = "rgba(96,100,112,0.28)"; x.fillRect(cx - w / 2, yT, w * 0.5, (y0 - yT) * 0.8);
    const s = x.createLinearGradient(0, yT, 0, y0); s.addColorStop(0, "rgba(255,232,200,0.95)"); s.addColorStop(1, "rgba(255,226,196,0.1)");
    x.fillStyle = s; x.fillRect(cx + w * 0.38, yT, w * 0.12, y0 - yT);
    x.fillStyle = "rgba(84,88,100,0.4)"; [-0.24, -0.02, 0.2].forEach(k => x.fillRect(cx + k * w, yT + 58, 1.8, (y0 - yT) * 0.7)); // slit windows
    x.fillStyle = "#c3bab0"; x.fillRect(cx - w * 0.58, yT + 30, w * 1.16, 3); x.fillRect(cx - w * 0.58, yT - 3, w * 1.16, 4); // cornices
    x.fillStyle = "#66687a"; [-0.28, 0, 0.28].forEach(k => { x.beginPath(); x.arc(cx + k * w, yT + 12, w * 0.09, Math.PI, 0); x.rect(cx + k * w - w * 0.09, yT + 12, w * 0.18, 15); x.fill(); });
    x.fillStyle = "#d6cdc0"; x.beginPath(); x.arc(cx, yT + 46, 5.5, 0, 7); x.fill();
    x.strokeStyle = "#5c5c68"; x.lineWidth = 1.2; x.beginPath(); x.moveTo(cx, yT + 42); x.lineTo(cx, yT + 46); x.lineTo(cx + 3, yT + 47.5); x.stroke();
    x.fillStyle = "#908c8e"; x.beginPath(); x.moveTo(cx - w * 0.5, yT - 3); x.lineTo(cx, yT - 46); x.lineTo(cx + w * 0.5, yT - 3); x.fill();
    x.fillStyle = "rgba(255,230,200,0.7)"; x.beginPath(); x.moveTo(cx + w * 0.3, yT - 3); x.lineTo(cx, yT - 46); x.lineTo(cx + w * 0.5, yT - 3); x.fill();
    x.fillStyle = "#908c8e"; x.fillRect(cx - 1, yT - 56, 2, 12);
  }
  // trees along the line, near enough to be dark, lit at the top
  for (let i = 0; i < 9000; i++) {
    const az = AZ0 + rand() * 120, clump = Math.sin(az * 1.7) + Math.sin(az * 0.63 + 2) + 0.4 * Math.sin(az * 5.1); if (clump < 0) continue;
    const top = 0.35 + clump * 0.62, k = Math.sqrt(rand()), el = -0.8 + (top + 0.8) * k;
    x.fillStyle = rgb(mix3(mix3([46, 56, 52], [96, 96, 78], Math.pow(k, 5) * rand()), HAZE, 0.14), 0.7);
    x.beginPath(); x.ellipse(X(az) + (rand() - 0.5) * 8, Y(el), 2 + rand() * 5, 1.5 + rand() * 3.2, rand() * 3, 0, 7); x.fill();
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return t;
}

// the clear sky by direction, shared with the reflections (core/environment.js)
export const SKY_GLSL = /* glsl */ `
  vec3 morning(vec3 d, vec3 sun) {
    float h = clamp(d.y, 0.0, 1.0), near = max(dot(d, sun), 0.0), low = exp(-h * 7.5);
    vec3 c = mix(vec3(0.085, 0.20, 0.40), vec3(0.30, 0.46, 0.60), exp(-h * 3.0));
    c = mix(c, vec3(0.86, 0.60, 0.42), low * (0.42 + 0.58 * pow(near, 3.0)));
    return c + vec3(1.0, 0.62, 0.34) * (0.24 * pow(near, 14.0) + 0.7 * pow(near, 110.0));
  }`;

export function createSky() {
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { time: { value: 0 }, tHorizon: { value: horizon() }, sun: { value: bearing(SUN.az, SUN.el) }, span: { value: new THREE.Vector4(AZ0, AZ1, EL0, EL1) } },
    vertexShader: /* glsl */ `
      varying vec3 vDir;
      void main() { vDir = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = p.xyww; }`,
    fragmentShader: /* glsl */ `
      uniform float time; uniform vec3 sun; uniform vec4 span; uniform sampler2D tHorizon;
      varying vec3 vDir;
      ${SKY_GLSL}
      float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
        return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
      float fbm(vec2 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 6; i++) { s += a * noise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p + 3.1; a *= 0.5; } return s; }
      void main() {
        vec3 d = normalize(vDir);
        float az = degrees(atan(d.z, d.x)), el = degrees(asin(clamp(d.y, -1.0, 1.0)));
        vec3 c = morning(d, sun);
        float near = max(dot(d, sun), 0.0);
        if (el > 0.0) {
          // cloud on a flat layer overhead: rows of it running to the horizon, bright on the side the sun is on
          vec2 q = d.xz / (d.y + 0.13); q = vec2(q.x * 0.62 + time * 0.003, q.y * 0.95);
          float warp = noise(q * 0.8 + 7.0);
          vec2 s = q * 1.25 + warp * 1.1;
          float f = fbm(s) + 0.1 * noise(q * 0.45), toward = fbm(s + normalize(vec2(sun.x, sun.z)) * 0.17) + 0.1 * noise(q * 0.45);
          float body = smoothstep(0.49, 0.70, f), lit = smoothstep(-0.09, 0.13, f - toward);
          vec3 shade = mix(vec3(0.38, 0.42, 0.50), vec3(0.66, 0.50, 0.44), exp(-d.y * 5.0));
          vec3 bright = mix(vec3(0.98, 0.84, 0.72), vec3(1.5, 1.0, 0.62), pow(near, 6.0));
          vec3 cloud = mix(shade, bright, clamp(lit * 0.75 + (1.0 - body) * 0.4, 0.0, 1.0));
          c = mix(c, cloud, body * 0.88 * smoothstep(1.0, 9.0, el));
          // the sun itself, veiled by whatever's passing
          float disc = smoothstep(0.99985, 0.99994, dot(d, sun));
          c += vec3(14.0, 10.0, 6.0) * disc * (1.0 - body * 0.6);
        }
        if (el < span.w) {
          vec2 u = vec2((az - span.x) / (span.y - span.x), (el - span.z) / (span.w - span.z));
          vec4 t = texture2D(tHorizon, vec2(1.0 - abs(1.0 - fract(u.x * 0.5) * 2.0), clamp(u.y, 0.004, 1.0)));
          // morning haze: thicker low down, and bright toward the sun
          vec3 veil = mix(vec3(0.50, 0.50, 0.52), vec3(1.05, 0.72, 0.46), pow(near, 7.0));
          float k = 0.06 + 0.26 * exp(-max(el, 0.0) * 0.55) + 0.24 * pow(near, 14.0);
          c = mix(c, mix(t.rgb * 0.9, veil, k), t.a);
        }
        gl_FragColor = vec4(c, 1.0);
      }`,
  });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), mat);
  dome.frustumCulled = false;
  dome.renderOrder = 60; // after the solid things, so only the sky you can see is worked out
  dome.userData.tick = t => { mat.uniforms.time.value = t; };
  return dome;
}
