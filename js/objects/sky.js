// The night outside, painted. A dome that sits behind everything: a graded sky, clouds in
// three flat tones drifting and lit from under by the town, a big low moon, stars, and along
// the horizon the Berkeley hills with their house lights and the Campanile lit up.
import * as THREE from "three";
import { seeded } from "./textures.js";

const AZ0 = -25, AZ1 = 95, EL0 = -5, EL1 = 25; // what the painted horizon covers, in degrees

// the horizon, painted once to a wide canvas (transparent where the sky shows)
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
  const fillRidge = (f, top, bottom, rough = 0) => {
    const g = x.createLinearGradient(0, Y(8), 0, Y(-1)); g.addColorStop(0, top); g.addColorStop(1, bottom);
    x.fillStyle = g; x.beginPath(); x.moveTo(0, H);
    for (let px = 0; px <= W; px += 5) x.lineTo(px, Y(f(AZ0 + px / D) + (rand() - 0.5) * rough));
    x.lineTo(W, H); x.fill();
  };
  const light = (px, py, r, col, a = 1) => {
    x.globalAlpha = a * 0.28; x.fillStyle = col; x.beginPath(); x.arc(px, py, r * 2.6, 0, 7); x.fill();
    x.globalAlpha = a; x.beginPath(); x.arc(px, py, r, 0, 7); x.fill(); x.globalAlpha = 1;
  };
  // far hills, then nearer ones, each a step darker and bluer than the haze in front of it
  const far = ridge(6.2, [[1.5, 0.13], [0.5, 0.41], [0.16, 1.3]], 3);
  const mid = ridge(3.9, [[1.0, 0.19], [0.35, 0.63], [0.12, 2.1]], 8);
  fillRidge(far, "#2c3a78", "#5a4a86", 0.05);
  for (let i = 0; i < 260; i++) { const az = AZ0 + rand() * 120, el = 1 + rand() * (far(az) - 1.4); light(X(az), Y(el), 0.9 + rand() * 1.1, rand() < 0.8 ? "#ffcf8a" : "#cfe6ff", 0.35 + rand() * 0.4); }
  fillRidge(mid, "#1d2a5c", "#38366c", 0.1);
  // roads climbing the hill: strings of lamps
  for (let s = 0; s < 7; s++) {
    let az = AZ0 + rand() * 115, el = 0.6; const dir = rand() < 0.5 ? -1 : 1;
    for (let i = 0; i < 22 && el < mid(az) - 0.2; i++) { light(X(az), Y(el), 1.5, "#ffb765", 0.85); az += dir * (0.16 + rand() * 0.1); el += 0.04 + rand() * 0.12; if (i % 7 === 6) az -= dir * 0.8; }
  }
  // houses on the slope: little gabled blocks with a window or two on
  for (let i = 0; i < 420; i++) {
    const az = AZ0 + rand() * 120, el = 0.4 + Math.pow(rand(), 1.4) * (mid(az) - 0.9); if (el < 0.3) continue;
    const w = 7 + rand() * 9, h = 5 + rand() * 6, px = X(az), py = Y(el);
    x.fillStyle = ["#2a3468", "#34376c", "#24305e"][i % 3]; x.fillRect(px, py - h, w, h);
    x.beginPath(); x.moveTo(px - 1, py - h); x.lineTo(px + w / 2, py - h - 4); x.lineTo(px + w + 1, py - h); x.fill();
    if (rand() < 0.62) { x.fillStyle = rand() < 0.85 ? "#ffcb7d" : "#bfe0ff"; x.fillRect(px + 2, py - h + 2, 2.4, 2.6); if (rand() < 0.4) x.fillRect(px + w - 4.5, py - h + 2, 2.4, 2.6); }
  }
  // far to the right, over the water: a long bridge, its cables strung with lights
  {
    const y0 = Y(1.7), a0 = 46, a1 = 92;
    x.strokeStyle = "#4a4c86"; x.lineWidth = 3; x.beginPath(); x.moveTo(X(a0), y0); x.lineTo(X(a1), y0); x.stroke();
    for (let k = 0; k < 4; k++) {
      const a = a0 + 6 + k * 11, top = Y(5.4);
      x.fillStyle = "#4a4c86"; x.fillRect(X(a) - 3, top, 6, y0 - top + 20);
      light(X(a), top - 3, 2, "#ff5a4a");
      for (let i = 0; i <= 44; i++) { const u = i / 44, sag = 4 * u * (1 - u); light(X(a + u * 11), top + (y0 - top) * 0.92 * sag, 1.1, "#fff0cf", 0.85); }
    }
  }
  // town: flat-roofed blocks standing in front of the hills
  const block = (az, w, el, col, on = 0.34) => {
    const px = X(az), top = Y(el), bw = w * D;
    x.fillStyle = col; x.fillRect(px, top, bw, H - top);
    x.fillStyle = "rgba(150,170,255,0.18)"; x.fillRect(px, top, bw, 2);           // moon on the parapet
    for (let wy = top + 9; wy < Y(-1); wy += 12) for (let wx = px + 6; wx < px + bw - 7; wx += 11) if (rand() < on) { x.fillStyle = rand() < 0.78 ? "#ffc46b" : rand() < 0.5 ? "#a9dcff" : "#ff9d5c"; x.globalAlpha = 0.55 + rand() * 0.45; x.fillRect(wx, wy, 5, 7); x.globalAlpha = 1; }
    if (rand() < 0.4) { x.fillStyle = col; x.fillRect(px + bw * 0.3, top - 9, bw * 0.22, 9); }
  };
  for (let az = AZ0; az < AZ1;) { const w = 0.9 + rand() * 1.9; if (Math.abs(az + 1.9) > 1.9) block(az, w, 0.9 + rand() * 1.5, ["#1a2350", "#1e2658", "#171f48"][Math.floor(rand() * 3)]); az += w + rand() * 0.35; }
  [[24, 2.2, 4.4], [27.4, 1.6, 5.6], [33, 2.4, 3.9], [38, 1.8, 6.3], [41, 2.6, 4.6], [14, 2, 3.6]].forEach(([a, w, e]) => block(a, w, e, "#151c44", 0.4));
  // the Campanile: a white granite shaft, floodlit from below, arches, clock, a pointed roof with a lantern
  {
    const cx = X(-1.9), w = 1.15 * D, y0 = Y(0.2), yT = Y(10.2);
    const g = x.createLinearGradient(0, yT, 0, y0); g.addColorStop(0, "#ffe9bd"); g.addColorStop(0.3, "#f0c48c"); g.addColorStop(0.7, "#a87f92"); g.addColorStop(1, "#5c5590");
    x.fillStyle = g; x.fillRect(cx - w / 2, yT, w, y0 - yT);
    x.fillStyle = "rgba(40,36,90,0.5)"; x.fillRect(cx + w * 0.18, yT, w * 0.32, y0 - yT);     // the shadow side
    x.fillStyle = "rgba(60,44,90,0.45)"; [-0.28, -0.06].forEach(k => x.fillRect(cx + k * w, yT + 40, 2.4, y0 - yT - 40)); // slit windows
    x.fillStyle = "#fff0c8"; x.fillRect(cx - w * 0.6, yT + 30, w * 1.2, 4); x.fillRect(cx - w * 0.6, yT - 3, w * 1.2, 5); // cornices
    x.fillStyle = "#54386a"; [-0.3, 0, 0.3].forEach(k => { x.beginPath(); x.arc(cx + k * w, yT + 13, w * 0.1, Math.PI, 0); x.rect(cx + k * w - w * 0.1, yT + 13, w * 0.2, 15); x.fill(); });
    x.fillStyle = "#fff6dc"; x.beginPath(); x.arc(cx, yT + 47, 6.5, 0, 7); x.fill();
    x.strokeStyle = "#3a2a50"; x.lineWidth = 1.4; x.beginPath(); x.moveTo(cx, yT + 42); x.lineTo(cx, yT + 47); x.lineTo(cx - 3.4, yT + 45); x.stroke();
    x.fillStyle = "#c79c8e"; x.beginPath(); x.moveTo(cx - w * 0.52, yT - 3); x.lineTo(cx, yT - 46); x.lineTo(cx + w * 0.52, yT - 3); x.fill();
    x.fillStyle = "rgba(40,36,90,0.45)"; x.beginPath(); x.moveTo(cx + w * 0.12, yT - 3); x.lineTo(cx, yT - 46); x.lineTo(cx + w * 0.52, yT - 3); x.fill();
    light(cx, yT - 49, 3, "#fff3cf");
  }
  // trees along the line, in loose dabs
  for (let i = 0; i < 900; i++) { const az = AZ0 + rand() * 120, clump = Math.sin(az * 1.7) + Math.sin(az * 0.63 + 2); if (clump < 0.1) continue; x.fillStyle = ["#0f1a3c", "#122146", "#142a4c"][i % 3]; x.beginPath(); x.ellipse(X(az), Y(rand() * (0.4 + clump * 0.55)), 8 + rand() * 13, 6 + rand() * 9, rand() * 3, 0, 7); x.fill(); }
  const base = x.createLinearGradient(0, Y(0.6), 0, H); base.addColorStop(0, "rgba(12,18,46,0)"); base.addColorStop(0.3, "rgba(12,18,46,1)"); x.fillStyle = base; x.fillRect(0, Y(0.6), W, H);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return t;
}

export function createSky({ moon = { az: 9.5, el: 12.5, size: 2.7 } } = {}) {
  const d = (az, el) => { const a = THREE.MathUtils.degToRad(az), e = THREE.MathUtils.degToRad(el); return new THREE.Vector3(Math.cos(e) * Math.cos(a), Math.sin(e), Math.cos(e) * Math.sin(a)); };
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: {
      time: { value: 0 }, tHorizon: { value: horizon() },
      moonDir: { value: d(moon.az, moon.el) }, moonSize: { value: Math.cos(THREE.MathUtils.degToRad(moon.size)) },
      span: { value: new THREE.Vector4(AZ0, AZ1, EL0, EL1) },
    },
    vertexShader: /* glsl */ `
      varying vec3 vDir;
      void main() { vDir = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = p.xyww; }`,
    fragmentShader: /* glsl */ `
      uniform float time, moonSize; uniform vec3 moonDir; uniform vec4 span; uniform sampler2D tHorizon;
      varying vec3 vDir;
      float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
        return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
      float fbm(vec2 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 4; i++) { s += a * noise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p + 3.1; a *= 0.5; } return s; }
      void main() {
        vec3 d = normalize(vDir);
        float az = degrees(atan(d.z, d.x)), el = degrees(asin(clamp(d.y, -1.0, 1.0)));
        float h = clamp(el / 55.0, 0.0, 1.0);
        // deep blue overhead, through teal-violet, to the town's glow on the haze
        vec3 c = mix(vec3(0.115, 0.13, 0.33), vec3(0.018, 0.034, 0.13), smoothstep(0.0, 0.75, h));
        c = mix(vec3(0.52, 0.24, 0.27), c, smoothstep(-0.02, 0.2, h));
        float nearMoon = max(dot(d, moonDir), 0.0);
        c += vec3(0.10, 0.17, 0.30) * pow(nearMoon, 40.0) + vec3(0.24, 0.27, 0.26) * pow(nearMoon, 420.0);
        // stars, few and uneven
        vec2 sp = vec2(az, el) * 1.7; float s = hash(floor(sp));
        float st = step(0.965, s) * smoothstep(0.16, 0.0, length(fract(sp) - 0.5 + (s - 0.98) * 8.0)) * smoothstep(6.0, 20.0, el);
        c += st * vec3(0.8, 0.9, 1.0) * (0.55 + 0.45 * sin(time * (1.0 + s * 3.0) + s * 90.0));
        // the moon: a warm disc with a couple of flat seas
        float md = dot(d, moonDir);
        float disc = smoothstep(moonSize, moonSize + (1.0 - moonSize) * 0.05, md);
        vec3 face = vec3(1.9, 1.72, 1.32) * (0.84 + 0.16 * smoothstep(0.4, 0.52, noise(vec2(az, el) * 1.15 + 4.0)));
        c = mix(c, face, disc);
        // clouds, in three flat tones with torn edges; their undersides hold the town's light
        vec2 q = vec2(az * 0.055, el * 0.17) ; q.x += time * 0.006;
        float f = fbm(q * 1.5 + fbm(q * 2.2 + time * 0.004) * 0.9);
        float bank = smoothstep(46.0, 6.0, el) * 0.12;
        float a1 = smoothstep(0.50, 0.53, f + bank), a2 = smoothstep(0.57, 0.60, f + bank), a3 = smoothstep(0.655, 0.68, f + bank);
        vec3 low = mix(vec3(0.42, 0.21, 0.32), vec3(0.075, 0.105, 0.27), smoothstep(2.0, 24.0, el));
        vec3 edge = low * 1.55 + vec3(0.14, 0.2, 0.3) * pow(nearMoon, 12.0) * 1.6;
        c = mix(c, edge, a1 * 0.72); c = mix(c, low * 1.12, a2 * 0.85); c = mix(c, low * 0.72, a3 * 0.85);
        // the painted horizon
        vec2 u = vec2((az - span.x) / (span.y - span.x), (el - span.z) / (span.w - span.z));
        if (el < span.w) {
          vec4 t = texture2D(tHorizon, vec2(1.0 - abs(1.0 - fract(u.x * 0.5) * 2.0), clamp(u.y, 0.004, 1.0)));
          float lit = smoothstep(0.5, 0.95, t.r);
          float tw = 0.8 + 0.2 * sin(time * 2.0 + hash(floor(vec2(az, el) * 5.0)) * 60.0);
          vec3 p = t.rgb * (0.8 + lit * 1.9 * tw);
          p = mix(p, vec3(0.24, 0.15, 0.32), 0.24 * smoothstep(5.0, 0.0, el) * (1.0 - lit)); // haze pooling low
          c = mix(c, p, t.a);
        }
        gl_FragColor = vec4(c, 1.0);
      }`,
  });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), mat);
  dome.frustumCulled = false;
  dome.renderOrder = 60; // after the solid things, so only the sky you can see is painted
  dome.userData.tick = t => { mat.uniforms.time.value = t; };
  return dome;
}
