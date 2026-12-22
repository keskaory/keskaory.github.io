// What's on the table at the noodle shop: the bowl of pho, the plate of herbs, the sauces in
// their steel rack, chopsticks and napkins, Hong Kong milk tea. Everything stands on y = 0.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { seeded } from "./textures.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const TAU = Math.PI * 2;
function cv(w, h) { const c = document.createElement("canvas"); c.width = w; c.height = h; return [c, c.getContext("2d")]; }
function tex(c, srgb = true) { const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; t.anisotropy = 8; return t; }
const lathe = (pts, seg = 64) => new THREE.LatheGeometry(pts.map(([x, y]) => new THREE.Vector2(x, y)), seg);
const std = o => new THREE.MeshStandardMaterial(o);
const glaze = (o = {}) => new THREE.MeshPhysicalMaterial({ color: "#efece4", roughness: 0.32, clearcoat: 0.7, clearcoatRoughness: 0.08, ...o });
const steel = (o = {}) => std({ color: "#b9bbb8", metalness: 0.95, roughness: 0.28, ...o });
const mesh = (g, m, cast = true) => { const o = new THREE.Mesh(g, m); o.castShadow = cast; o.receiveShadow = true; return o; };

// many small pieces as one mesh; `paint(i)` gives each its own shade
const dummy = new THREE.Object3D();
function pieces(n, make, place, mat, { cast = true, paint } = {}) {
  const geos = [];
  for (let i = 0; i < n; i++) {
    let g = make(i);
    dummy.position.set(0, 0, 0); dummy.rotation.set(0, 0, 0); dummy.scale.set(1, 1, 1);
    place(dummy, i); dummy.updateMatrix(); g.applyMatrix4(dummy.matrix);
    if (g.index) g = g.toNonIndexed();
    if (paint) {
      const c = new THREE.Color(paint(i)), a = new Float32Array(g.attributes.position.count * 3), own = g.attributes.color;
      for (let k = 0; k < a.length; k += 3) { const s = own ? own.getX(k / 3) : 1; a[k] = c.r * s; a[k + 1] = c.g * s; a[k + 2] = c.b * s; }
      g.setAttribute("color", new THREE.BufferAttribute(a, 3));
    }
    geos.push(g);
  }
  if (paint) mat.vertexColors = true;
  return mesh(mergeGeometries(geos), mat, cast);
}

// a leaf: folded along its midrib, curling at the tip, darker in the fold. teeth: a serrated edge
function leaf(len, wide, { curl = 0.5, fold = 0.35, teeth = 0, seed = 1 } = {}) {
  const N = 14, pos = [], shade = [], idx = [];
  for (let i = 0; i <= N; i++) {
    const u = i / N, w = wide * Math.pow(Math.sin(Math.PI * Math.pow(u, 0.72)), 0.85) * (1 + teeth * ((i % 2) - 0.5)) + 0.0002;
    const y = Math.sin(u * 2.4) * len * 0.12 - u * u * len * curl * 0.4;
    [-1, -0.5, 0, 0.5, 1].forEach(s => {
      pos.push(u * len, y + Math.abs(s) * w * fold + Math.sin(u * 11 + s * 3 + seed) * w * 0.07, s * w);
      shade.push(...Array(3).fill(s === 0 ? 1.25 : 0.86 + 0.14 * Math.abs(s)));
    });
  }
  for (let i = 0; i < N; i++) for (let k = 0; k < 4; k++) { const a = i * 5 + k; idx.push(a, a + 1, a + 5, a + 1, a + 6, a + 5); }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("color", new THREE.Float32BufferAttribute(shade, 3));
  g.setIndex(idx); g.computeVertexNormals();
  return g;
}
// a cilantro leaf: three lobes, each notched
function frond(r) {
  const s = new THREE.Shape();
  for (let i = 0; i <= 42; i++) { const a = (i / 42) * TAU, k = r * (0.42 + 0.58 * Math.pow(Math.abs(Math.cos(a * 1.5)), 0.7)) * (0.9 + 0.12 * Math.cos(a * 12)); i ? s.lineTo(Math.cos(a) * k, Math.sin(a) * k) : s.moveTo(Math.cos(a) * k, Math.sin(a) * k); }
  const g = new THREE.ShapeGeometry(s, 3); g.rotateX(-Math.PI / 2);
  const p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, Math.sin(p.getX(i) * 420) * r * 0.1 + Math.hypot(p.getX(i), p.getZ(i)) * 0.25);
  g.computeVertexNormals(); g.deleteAttribute("uv"); return g;
}

// ---------------------------------------------------------------- the bowl of pho
const R = 0.1035, LEVEL = 0.0745; // the broth's edge and its height in the bowl

// Clear beef broth over noodles: pale gold where it's shallow over the porcelain at the edge,
// deeper toward the middle, the noodles showing up through it, beads of fat lying on top.
function brothMaps() {
  const S = 1024, [c, x] = cv(S, S), [h, hx] = cv(S, S), rand = seeded(1421), m = S / 2;
  const g = x.createRadialGradient(m, m, 0, m, m, m);
  [[0, "#7e4f1f"], [0.6, "#87551f"], [0.84, "#a06a2b"], [0.94, "#c08c45"], [1, "#d3a863"]].forEach(([k, col]) => g.addColorStop(k, col));
  x.fillStyle = g; x.fillRect(0, 0, S, S);
  // noodles below the surface, the deeper the dimmer
  x.lineCap = "round";
  for (let pass = 0; pass < 2; pass++) {
    x.filter = pass ? "blur(2px)" : "blur(5px)";
    for (let b = 0; b < 15; b++) {
      const a0 = rand() * TAU, r0 = rand() * m * 0.72, bend = (rand() - 0.5) * 0.012, dir = rand() * TAU, n = 6 + rand() * 8;
      for (let k = 0; k < n; k++) {
        let px = m + Math.cos(a0) * r0 + Math.cos(dir + 1.57) * k * 11, py = m + Math.sin(a0) * r0 + Math.sin(dir + 1.57) * k * 11, a = dir;
        x.strokeStyle = `rgba(${pass ? "226,186,122" : "176,124,62"},${pass ? 0.3 + rand() * 0.25 : 0.5})`; x.lineWidth = 8;
        x.beginPath(); x.moveTo(px, py);
        for (let j = 0; j < 26; j++) { a += bend * 12 + (rand() - 0.5) * 0.05; px += Math.cos(a) * 13; py += Math.sin(a) * 13; x.lineTo(px, py); }
        x.stroke();
      }
    }
  }
  x.filter = "none";
  hx.fillStyle = "#808080"; hx.fillRect(0, 0, S, S);
  // fat: many small beads, a few wide ones, gathering in drifts
  for (let i = 0; i < 620; i++) {
    const a = rand() * TAU, d = Math.sqrt(rand()) * m * 0.99, px = m + Math.cos(a) * d, py = m + Math.sin(a) * d;
    if (Math.sin(px * 0.011) + Math.sin(py * 0.013 + 2) < -0.5) continue;
    const r = 1.5 + Math.pow(rand(), 5) * 26;
    x.fillStyle = `rgba(236,178,84,${0.13 + rand() * 0.12})`; x.beginPath(); x.arc(px, py, r, 0, TAU); x.fill();
    x.strokeStyle = "rgba(92,54,16,0.35)"; x.lineWidth = 1.4; x.beginPath(); x.arc(px, py, r, 0.4, 2.4); x.stroke();
    x.strokeStyle = "rgba(255,226,160,0.5)"; x.beginPath(); x.arc(px, py, r, 3.5, 5.5); x.stroke();
    const b = hx.createRadialGradient(px, py, 0, px, py, r); b.addColorStop(0, "#d0d0d0"); b.addColorStop(0.75, "#bcbcbc"); b.addColorStop(1, "rgba(128,128,128,0)");
    hx.fillStyle = b; hx.beginPath(); hx.arc(px, py, r, 0, TAU); hx.fill();
  }
  for (let i = 0; i < 130; i++) { x.fillStyle = `rgba(28,18,10,${0.4 + rand() * 0.4})`; const a = rand() * TAU, d = Math.sqrt(rand()) * m * 0.9; x.fillRect(m + Math.cos(a) * d, m + Math.sin(a) * d, 2 + rand() * 3, 2 + rand() * 3); } // pepper
  return { map: tex(c), bumpMap: tex(h, false) };
}
// sliced beef: grain running one way, a rim of fat along one side. rare: still rose in the middle
function beefTexture(seed, rare) {
  const [c, x] = cv(256, 160), rand = seeded(seed);
  const g = x.createRadialGradient(128, 80, 8, 128, 80, 140);
  (rare ? [[0, "#a94a36"], [0.35, "#94523b"], [0.7, "#7a5038"], [1, "#664632"]] : [[0, "#7f5236"], [1, "#664029"]]).forEach(([k, col]) => g.addColorStop(k, col));
  x.fillStyle = g; x.fillRect(0, 0, 256, 160);
  for (let i = 0; i < 260; i++) {
    const y = rand() * 160, l = 30 + rand() * 120, px = rand() * 256 - 30;
    x.strokeStyle = `rgba(${rand() < 0.45 ? "226,196,176" : "62,34,26"},${0.05 + rand() * 0.14})`; x.lineWidth = 0.8 + rand() * 1.4;
    x.beginPath(); x.moveTo(px, y); x.quadraticCurveTo(px + l / 2, y + (rand() - 0.5) * 10, px + l, y + (rand() - 0.5) * 6); x.stroke();
  }
  if (!rare) { // brisket: a band of fat, a seam of it further in
    const f = x.createLinearGradient(0, 0, 0, 44); f.addColorStop(0, "#e6d6b8"); f.addColorStop(0.7, "#dbc6a2"); f.addColorStop(1, "rgba(219,198,162,0)"); x.fillStyle = f; x.fillRect(0, 0, 256, 44);
    x.strokeStyle = "rgba(224,205,170,0.7)"; x.lineWidth = 5; x.beginPath(); x.moveTo(0, 92); x.bezierCurveTo(80, 76, 160, 112, 256, 90); x.stroke();
  } else for (let i = 0; i < 9; i++) { x.strokeStyle = `rgba(232,208,188,${0.2 + rand() * 0.25})`; x.lineWidth = 1 + rand() * 2; x.beginPath(); let px = rand() * 256, py = rand() * 160; x.moveTo(px, py); for (let k = 0; k < 4; k++) { px += 8 + rand() * 22; py += (rand() - 0.5) * 18; x.lineTo(px, py); } x.stroke(); }
  return tex(c);
}
// one slice, cut thin: an uneven outline, relaxed into soft ripples over what it lies on
function slice(w, d, rand, ripple) {
  const n = 7, pos = [], uv = [], idx = [];
  const k = [rand() * 9, rand() * 9, rand() * 9], seg = 36;
  for (let i = 0; i <= n; i++) for (let j = 0; j < seg; j++) {
    const a = (j / seg) * TAU, e = 1 + 0.07 * Math.sin(a * 3 + k[0]) + 0.04 * Math.sin(a * 7 + k[1]), sq = Math.pow(Math.pow(Math.abs(Math.cos(a)), 3) + Math.pow(Math.abs(Math.sin(a)), 3), -1 / 3);
    const px = Math.cos(a) * sq * e * w * i / n, pz = Math.sin(a) * sq * e * d * i / n;
    pos.push(px, ripple * (Math.sin(px * 130 + k[0]) * 0.7 + Math.sin(pz * 170 + px * 60 + k[2]) * 0.5) * (0.3 + 0.7 * i / n), pz); uv.push(0.5 + px / w * 0.45, 0.5 + pz / d * 0.45);
  }
  for (let i = 0; i < n; i++) for (let j = 0; j < seg; j++) { const a = i * seg + j, b = i * seg + (j + 1) % seg; idx.push(a, b, a + seg, b, b + seg, a + seg); }
  const o = new THREE.BufferGeometry();
  o.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); o.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); o.setIndex(idx); o.computeVertexNormals();
  return o;
}

export function pho() {
  const g = new THREE.Group(), rand = seeded(1411);
  // the bowl: heavy white china on a foot, two blue lines and a small running pattern under the rim
  const [oc, ox] = cv(2048, 256);
  ox.fillStyle = "#efece4"; ox.fillRect(0, 0, 2048, 256);
  ox.strokeStyle = "#2f4f86"; ox.fillStyle = "#2f4f86";
  [[14, 5], [62, 3]].forEach(([y, w]) => { ox.lineWidth = w; ox.beginPath(); ox.moveTo(0, y); ox.lineTo(2048, y); ox.stroke(); });
  for (let i = 0; i < 32; i++) { const px = i * 64 + 32; ox.lineWidth = 3; ox.beginPath(); ox.moveTo(px - 30, 44); ox.bezierCurveTo(px - 14, 22, px + 4, 58, px + 24, 34); ox.stroke(); [[-12, 32, 0.6], [8, 48, -0.6]].forEach(([dx, y, a]) => { ox.beginPath(); ox.ellipse(px + dx, y, 8, 3.6, a, 0, TAU); ox.fill(); }); }
  const outside = [[0.044, 0], [0.05, 0], [0.052, 0.009], [0.072, 0.022], [0.09, 0.042], [0.103, 0.064], [0.111, 0.082], [0.1165, 0.0955]];
  // lathe coordinates run by point, not by height: space them along the wall so the pattern keeps its shape
  const og = lathe(outside, 96), uv = og.attributes.uv, py = og.attributes.position;
  for (let i = 0; i < uv.count; i++) uv.setY(i, py.getY(i) / 0.0955);
  g.add(mesh(og, glaze({ map: tex(oc), color: "#ffffff" })));
  g.add(mesh(lathe([[0.1165, 0.0955], [0.1155, 0.0972], [0.1135, 0.0965], [0.1085, 0.0845], [R + 0.0006, LEVEL], [0.092, 0.05], [0.07, 0.03], [0, 0.02]], 96), glaze()));
  const line = mesh(new THREE.TorusGeometry(0.1106, 0.0007, 5, 96), glaze({ color: "#2f4f86" }), false); line.rotation.x = Math.PI / 2; line.position.y = 0.0893; g.add(line);

  const broth = mesh(new THREE.CircleGeometry(R, 72), new THREE.MeshPhysicalMaterial({ ...brothMaps(), bumpScale: 0.6, roughness: 0.2, clearcoat: 0.3, clearcoatRoughness: 0.03 }), false);
  broth.rotation.x = -Math.PI / 2; broth.position.y = LEVEL; g.add(broth);
  const edge = mesh(new THREE.TorusGeometry(R - 0.0004, 0.0009, 6, 96), std({ color: "#cfa055", roughness: 0.12 }), false); edge.rotation.x = Math.PI / 2; edge.position.y = LEVEL; g.add(edge);

  // rice noodles: lifted and set down in skeins, the strands of each lying side by side
  const strands = [], hump = (x, z) => 0.0125 * Math.exp(-((x + 0.012) ** 2 + (z - 0.01) ** 2) / 0.0021);
  for (let b = 0; b < 12; b++) {
    const a0 = rand() * TAU, r0 = 0.01 + rand() * 0.028, dir = a0 + 1.2 + rand() * 0.9, turn = (rand() < 0.5 ? -1 : 1) * (12 + rand() * 22), n = 7 + Math.floor(rand() * 6), len = 0.075 + rand() * 0.05, lift = b * 0.00045;
    for (let k = 0; k < n; k++) {
      const off = (k - n / 2) * 0.0027 + (rand() - 0.5) * 0.0012, pts = [], wob = rand() * 9, l = len * (0.85 + rand() * 0.3);
      let a = dir, x = Math.cos(a0) * r0 - 0.008 - Math.cos(dir) * l / 2, z = Math.sin(a0) * r0 + 0.008 - Math.sin(dir) * l / 2;
      for (let j = 0; j <= 9; j++) {
        const u = j / 9, px = x + Math.cos(a + 1.57) * off, pz = z + Math.sin(a + 1.57) * off, rr = Math.hypot(px, pz), k2 = rr > 0.094 ? 0.094 / rr : 1;
        pts.push(V(px * k2, LEVEL - 0.002 + hump(px, pz) + lift * 0.6 + Math.sin(u * Math.PI) * 0.0035 - 0.004 * Math.pow(Math.abs(u * 2 - 1), 4) + Math.sin(u * 7 + wob) * 0.0007, pz * k2));
        a += turn * l / 9 + Math.sin(u * 5 + b) * 0.05; x += Math.cos(a) * l / 9; z += Math.sin(a) * l / 9;
      }
      strands.push(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 22, 0.00125 + rand() * 0.0002, 5));
    }
  }
  g.add(mesh(mergeGeometries(strands), new THREE.MeshPhysicalMaterial({ color: "#e9dfca", roughness: 0.38, clearcoat: 0.4, clearcoatRoughness: 0.2 })));

  // beef: brisket fanned at one side, rare slices folded over the noodles
  const wet = map => new THREE.MeshPhysicalMaterial({ map, roughness: 0.55, clearcoat: 0.18, clearcoatRoughness: 0.2, envMapIntensity: 0.6, side: THREE.DoubleSide });
  g.add(pieces(4, () => slice(0.029, 0.016, rand, 0.0009), (d, i) => { d.position.set(0.026 + i * 0.0085, LEVEL + 0.0075 - i * 0.0012, -0.052 + i * 0.017); d.rotation.set(0.1, 0.35 + i * 0.13, -0.17); }, wet(beefTexture(1431, false))));
  g.add(pieces(6, () => slice(0.027, 0.019, rand, 0.0024), (d, i) => { const a = 2.0 + i * 0.52, r = 0.043 + (i % 2) * 0.012; d.position.set(Math.cos(a) * r, LEVEL + 0.0085 + (i % 3) * 0.0022, Math.sin(a) * r - 0.006); d.rotation.set((rand() - 0.5) * 0.35, a + rand(), (rand() - 0.5) * 0.35); }, wet(beefTexture(1433, true))));

  // scallion cut fine, white onion shaved thin, cilantro, two or three slices of red chilli
  const top = (x, z) => LEVEL + 0.0025 + hump(x, z) * 0.95, spot = (r, cx = 0, cz = 0) => { const a = rand() * TAU, k = Math.sqrt(rand()) * r; return [cx + Math.cos(a) * k, cz + Math.sin(a) * k]; };
  const strew = (d, r, cx, cz, up, tilt) => { const [x, z] = spot(r, cx, cz); d.position.set(x, top(x, z) + up + rand() * 0.0025, z); d.rotation.set((rand() - 0.5) * tilt, rand() * TAU, (rand() - 0.5) * tilt); };
  const greens = ["#4f8f2c", "#69a63b", "#3f7a26", "#86b856", "#c9d9a0"];
  g.add(pieces(96, () => { const r = 0.0017 + rand() * 0.0019; return new THREE.CylinderGeometry(r, r, 0.0016 + rand() * 0.002, 9, 1, true); }, (d, i) => (i < 62 ? strew(d, 0.034, 0.006, 0.012, 0.004, 1.6) : strew(d, 0.088, 0, 0, 0.0005, 0.8)), std({ roughness: 0.42, side: THREE.DoubleSide }), { paint: () => greens[Math.floor(rand() * 5)] }));
  g.add(pieces(13, () => new THREE.TorusGeometry(0.011 + rand() * 0.007, 0.0008, 4, 14, 1.5 + rand()), d => { strew(d, 0.05, 0.01, 0.0, 0.0045, 0.5); d.rotation.x += Math.PI / 2; }, new THREE.MeshPhysicalMaterial({ color: "#f3efe4", roughness: 0.25, transparent: true, opacity: 0.82 }), { cast: false }));
  g.add(pieces(20, () => frond(0.0055 + rand() * 0.0035), d => strew(d, 0.042, -0.012, 0.022, 0.0075, 0.9), std({ roughness: 0.5, side: THREE.DoubleSide }), { paint: () => ["#2f6a26", "#3f7d2f", "#255a20"][Math.floor(rand() * 3)] }));
  g.add(pieces(6, () => new THREE.TorusGeometry(0.0043, 0.0011, 5, 14), d => { strew(d, 0.055, 0, 0, 0.005, 0.5); d.rotation.x += Math.PI / 2; }, new THREE.MeshPhysicalMaterial({ color: "#c32418", roughness: 0.2, clearcoat: 0.6 }), { cast: false }));

  // green chopsticks resting across the rim
  const green = new THREE.MeshPhysicalMaterial({ color: "#1f7a4d", roughness: 0.32, clearcoat: 0.5 });
  [0, 1].forEach(i => {
    const c = mesh(new THREE.CylinderGeometry(0.0024, 0.0041, 0.25, 12), green), h = new THREE.Group();
    c.rotation.z = Math.PI / 2; h.add(c); h.rotation.y = 0.95 + i * 0.075; h.position.set(0.034 + i * 0.013, 0.1005, -0.038 + i * 0.004); g.add(h);
  });
  return g;
}

// a china soup spoon standing on its flat bottom, the handle lying along +z
export function soupSpoon() {
  const grid = new THREE.PlaneGeometry(1, 1, 16, 40), gp = grid.attributes.position;
  const half = v => { const k = [[-0.034, 0.001], [-0.03, 0.012], [-0.02, 0.0205], [-0.006, 0.0225], [0.01, 0.0195], [0.022, 0.0115], [0.032, 0.0075], [0.075, 0.0065], [0.086, 0.0072], [0.0905, 0.002]]; for (let i = 1; i < k.length; i++) if (v <= k[i][0]) { const t = (v - k[i - 1][0]) / (k[i][0] - k[i - 1][0]); return k[i - 1][1] + (k[i][1] - k[i - 1][1]) * t * t * (3 - 2 * t); } return 0.002; };
  for (let i = 0; i < gp.count; i++) {
    const v = -0.034 + (gp.getY(i) + 0.5) * 0.1245, s = gp.getX(i) * 2, w = half(v), bowl = 1 - THREE.MathUtils.smoothstep(v, 0.008, 0.034);
    gp.setXYZ(i, s * w, bowl * (s * s * 0.011 + THREE.MathUtils.smoothstep(-v, 0.01, 0.034) * 0.007) + (1 - bowl) * (0.0085 + s * s * 0.004 - Math.max(0, v - 0.03) * 0.06) + 0.0008, v);
  }
  grid.computeVertexNormals();
  return mesh(grid, glaze({ side: THREE.DoubleSide }));
}

// ---------------------------------------------------------------- herbs
export function herbPlate() {
  const g = new THREE.Group(), rand = seeded(1431);
  const plate = mesh(lathe([[0, 0.002], [0.066, 0.002], [0.088, 0.008], [0.105, 0.016], [0.1035, 0.0175], [0.086, 0.01], [0.064, 0.006], [0, 0.0055]]), glaze()); plate.scale.z = 0.82; g.add(plate);
  // bean sprouts, heaped: pale stems, each with its yellow head
  const at = [], stem = [];
  for (let i = 0; i < 74; i++) {
    const a = rand() * TAU, l = 0.032 + rand() * 0.026, r = Math.sqrt(rand()) * 0.03, cx = -0.036 + Math.cos(a * 3.7) * r, cz = 0.004 + Math.sin(a * 3.7) * r * 0.9, y = 0.0075 + (1 - r / 0.032) * 0.02 * rand();
    const p = V(cx - Math.cos(a) * l / 2, y, cz - Math.sin(a) * l / 2), q = V(cx + Math.cos(a) * l / 2, y + (rand() - 0.3) * 0.007, cz + Math.sin(a) * l / 2), mid = p.clone().lerp(q, 0.5).add(V((rand() - 0.5) * 0.016, 0.004, (rand() - 0.5) * 0.016));
    stem.push(new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(p, mid, q), 7, 0.00135 + rand() * 0.0004, 5)); at.push(q);
  }
  g.add(mesh(mergeGeometries(stem), new THREE.MeshPhysicalMaterial({ color: "#eeeadb", roughness: 0.35, clearcoat: 0.3 })));
  g.add(pieces(74, () => new THREE.SphereGeometry(0.0022, 7, 5), (d, i) => { d.position.copy(at[i]); d.scale.set(1.7, 0.8, 0.9); d.rotation.y = rand() * TAU; }, std({ color: "#d8c878", roughness: 0.45 })));
  // Thai basil on its purple stem, saw-leaf coriander under it
  const leafy = () => std({ roughness: 0.62, envMapIntensity: 0.6, side: THREE.DoubleSide });
  g.add(pieces(5, i => leaf(0.085 + rand() * 0.018, 0.0085, { curl: 0.25, fold: 0.2, teeth: 0.28, seed: i }), (d, i) => { d.position.set(0.004, 0.012 + i * 0.0022, -0.036 + i * 0.012); d.rotation.set((rand() - 0.5) * 0.4, -0.35 + i * 0.13, 0.05); }, leafy(), { paint: () => (rand() < 0.5 ? "#3d7a2c" : "#4c8b36") }));
  [[0.0, -0.008, 0.25], [0.012, 0.022, -0.35]].forEach(([x, z, turn]) => {
    const sprig = new THREE.Group(), pts = [V(0, 0.02, 0), V(0.028, 0.03, 0.002), V(0.056, 0.034, -0.002), V(0.078, 0.031, 0)];
    sprig.add(mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 14, 0.0013, 6), std({ color: "#5c3350", roughness: 0.5 })));
    const c = new THREE.CatmullRomCurve3(pts);
    sprig.add(pieces(15, i => leaf(0.024 + rand() * 0.013, 0.0068 + rand() * 0.003, { curl: 0.7, seed: i }), (d, i) => { const u = 0.3 + 0.7 * Math.floor(i / 2) / 7; d.position.copy(c.getPoint(Math.min(1, u))); d.rotation.set((i % 2 ? -1 : 1) * 0.35, (i % 2 ? -1 : 1) * (1.15 - u * 0.65) + (rand() - 0.5) * 0.4, 0.25 + rand() * 0.3, "YXZ"); }, leafy(), { paint: () => ["#2c5a26", "#356a2c", "#24491f", "#3f5a34"][Math.floor(rand() * 4)] }));
    sprig.position.set(x, 0, z); sprig.rotation.y = turn; g.add(sprig);
  });
  // lime in wedges
  const [lc, lx] = cv(256, 128); lx.fillStyle = "#dfe8b0"; lx.fillRect(0, 0, 256, 128);
  for (let k = 0; k < 4; k++) { const a0 = Math.PI + (k + 0.06) * Math.PI / 4, a1 = Math.PI + (k + 0.94) * Math.PI / 4; const q = lx.createRadialGradient(128, 128, 6, 128, 128, 112); q.addColorStop(0, "#d2df8e"); q.addColorStop(1, "#a9c653"); lx.fillStyle = q; lx.beginPath(); lx.moveTo(128, 124); lx.arc(128, 126, 110, a0, a1); lx.fill(); }
  const pulp = new THREE.MeshPhysicalMaterial({ map: tex(lc), roughness: 0.25, clearcoat: 0.5, side: THREE.DoubleSide }), rind = std({ color: "#5f8f28", roughness: 0.4 });
  const disc = new THREE.CircleGeometry(0.0235, 24, 0, Math.PI); // half a slice, its picture laid across it
  { const p = disc.attributes.position, u = disc.attributes.uv; for (let i = 0; i < p.count; i++) u.setXY(i, 0.5 + p.getX(i) / 0.047, p.getY(i) / 0.0235); }
  const P = Math.PI / 3.2; // how wide a wedge
  [[-0.012, 0.056, 0.3, 0.25], [0.03, 0.053, 2.6, -0.2]].forEach(([x, z, turn, tip]) => {
    const w = new THREE.Group(), stand = new THREE.Group();
    w.add(mesh(new THREE.SphereGeometry(0.024, 14, 18, 0, P, 0, Math.PI), rind));
    [0, P].forEach(a => { const f = new THREE.Group(), m = mesh(disc, pulp); m.rotation.z = Math.PI / 2; f.add(m); f.rotation.y = a; w.add(f); });
    w.rotation.set(0, -P / 2, Math.PI / 2, "ZYX"); // on its skin, the cut faces up
    stand.add(w); stand.rotation.set(tip, turn, 0); stand.position.set(x, 0.031, z); g.add(stand);
  });
  // green chilli, sliced
  g.add(pieces(7, () => new THREE.TorusGeometry(0.0072, 0.0021, 7, 18), d => { d.position.set(0.062 + (rand() - 0.5) * 0.03, 0.013 + rand() * 0.004, 0.03 + (rand() - 0.5) * 0.02); d.rotation.set(Math.PI / 2 + (rand() - 0.5) * 0.7, (rand() - 0.5) * 0.4, 0); }, new THREE.MeshPhysicalMaterial({ color: "#4e8a24", roughness: 0.25, clearcoat: 0.5 })));
  return g;
}

// ---------------------------------------------------------------- sauces
// a label you recognise by its colours, not its words
function labelTexture() {
  const [c, x] = cv(512, 192), rand = seeded(1441);
  x.fillStyle = "#efebdf"; x.fillRect(0, 0, 512, 192); x.fillStyle = "#c23023"; x.fillRect(0, 0, 512, 16); x.fillRect(0, 176, 512, 16);
  [128, 384].forEach(m => { x.fillStyle = "#c23023"; x.beginPath(); x.ellipse(m, 82, 40, 46, 0, 0, TAU); x.fill(); x.fillStyle = "#efebdf"; x.beginPath(); x.ellipse(m, 82, 30, 36, 0, 0, TAU); x.fill(); x.fillStyle = "#c23023"; x.beginPath(); x.moveTo(m, 52); x.quadraticCurveTo(m + 26, 82, m, 112); x.quadraticCurveTo(m - 26, 82, m, 52); x.fill(); x.fillStyle = "rgba(40,36,32,0.55)"; [138, 150, 161].forEach(y => x.fillRect(m - 60 + rand() * 12, y, 96 + rand() * 20, 4)); });
  return tex(c);
}
export function sauces() {
  // a steel rack with two rows: chilli sauce and the red squeeze bottle behind, hoisin and the
  // chilli oil in front, the handle rising between them
  const g = new THREE.Group(), B = 0.006;
  const plastic = (color, o = {}) => new THREE.MeshPhysicalMaterial({ color, roughness: 0.38, clearcoat: 0.5, clearcoatRoughness: 0.2, ...o });
  const hot = new THREE.Group();
  hot.add(mesh(lathe([[0, 0], [0.027, 0], [0.0305, 0.004], [0.031, 0.012], [0.031, 0.108], [0.029, 0.122], [0.021, 0.143], [0.0135, 0.157], [0.0125, 0.166], [0, 0.166]], 40), plastic("#a3210f", { roughness: 0.25 })));
  const label = mesh(new THREE.CylinderGeometry(0.0314, 0.0314, 0.062, 40, 1, true), std({ map: labelTexture(), roughness: 0.55 })); label.position.y = 0.062; hot.add(label);
  const cap = mesh(lathe([[0, 0], [0.0155, 0], [0.0158, 0.003], [0.0145, 0.022], [0.0085, 0.027], [0.0045, 0.046], [0.0028, 0.048], [0, 0.048]], 28), plastic("#2c8a3a")); cap.position.y = 0.162; hot.add(cap);
  const ribs = pieces(22, () => new THREE.BoxGeometry(0.0009, 0.017, 0.0014), (d, i) => { const a = i / 22 * TAU; d.position.set(Math.cos(a) * 0.0154, 0.173, Math.sin(a) * 0.0154); d.rotation.y = -a; }, cap.material); hot.add(ribs);
  hot.position.set(-0.042, B, -0.036); hot.rotation.y = 0.5; g.add(hot);
  const squeeze = (color, x, z) => { const b = mesh(lathe([[0, 0], [0.022, 0], [0.0255, 0.004], [0.026, 0.05], [0.0248, 0.09], [0.026, 0.128], [0.0215, 0.141], [0.0225, 0.142], [0.0225, 0.153], [0.018, 0.157], [0.007, 0.182], [0.0032, 0.2], [0.002, 0.201], [0, 0.201]], 36), plastic(color, { roughness: 0.48 })); b.position.set(x, B, z); return b; };
  g.add(squeeze("#b3271a", -0.042, 0.036), squeeze("#2e1a11", 0.05, -0.036));
  // chilli oil: dark red with the flakes settled, in a jar with a steel lid
  const [cc, cx] = cv(256, 128), rand = seeded(1443), grd = cx.createLinearGradient(0, 0, 0, 128); [[0, "#a03a10"], [0.3, "#7a1c08"], [1, "#3c0c04"]].forEach(([k, col]) => grd.addColorStop(k, col)); cx.fillStyle = grd; cx.fillRect(0, 0, 256, 128);
  for (let i = 0; i < 520; i++) { cx.fillStyle = ["#c4401a", "#571006", "#d9a04a", "#8a1a0a"][Math.floor(rand() * 4)]; cx.globalAlpha = 0.7; cx.fillRect(rand() * 256, 34 + Math.sqrt(rand()) * 94, 2 + rand() * 5, 1 + rand() * 3); }
  const jar = new THREE.Group(), oil = mesh(new THREE.CylinderGeometry(0.0246, 0.0246, 0.046, 32), std({ map: tex(cc), roughness: 0.12 })); oil.position.y = 0.025;
  const shell = mesh(lathe([[0.024, 0.0], [0.0265, 0.003], [0.0265, 0.054], [0.0235, 0.06], [0.0235, 0.066]], 36), std({ color: "#eef4f2", roughness: 0.04, metalness: 0.1, transparent: true, opacity: 0.22, side: THREE.DoubleSide, depthWrite: false }), false);
  const lid = mesh(lathe([[0, 0.012], [0.0245, 0.012], [0.026, 0.0105], [0.026, 0], [0.0245, 0]], 32), steel()); lid.position.y = 0.0615; jar.add(oil, shell, lid); jar.position.set(0.05, B, 0.036); g.add(jar);
  // the rack: bent wire
  const wire = steel({ roughness: 0.24 }), W = 0.095, D = 0.08, rod = (pts, closed, r = 0.0021) => g.add(mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, closed, "catmullrom", 0.08), 90, r, 7, closed), wire));
  const tray = mesh(new THREE.BoxGeometry(0.19, 0.0022, 0.16), wire); tray.position.set(0.004, 0.0045, 0); g.add(tray);
  [0.012, 0.072].forEach(y => rod([V(0.004 - W, y, -D), V(0.004 + W, y, -D), V(0.004 + W, y, D), V(0.004 - W, y, D)], true));
  [[-W, -D], [W, -D], [-W, D], [W, D]].forEach(([x, z]) => rod([V(0.004 + x, 0.0, z), V(0.004 + x, 0.072, z)], false));
  rod([V(0.004, 0.004, -D), V(0.004, 0.17, -D), V(0.004, 0.212, -D * 0.55), V(0.004, 0.218, 0), V(0.004, 0.212, D * 0.55), V(0.004, 0.17, D), V(0.004, 0.004, D)], false, 0.0026);
  return g;
}

// napkins in their steel box, chopsticks and spoons standing in a cup
export function tableware() {
  const g = new THREE.Group(), rand = seeded(1451);
  const plate = steel({ roughness: 0.34 }), box = new THREE.Group();
  [-1, 1].forEach(s => { const m = mesh(new THREE.BoxGeometry(0.0016, 0.1, 0.112), plate); m.position.set(s * 0.028, 0.05, 0); box.add(m); });
  [-1, 1].forEach(s => { const m = mesh(new THREE.BoxGeometry(0.056, 0.03, 0.0016), plate); m.position.set(0, 0.016, s * 0.0555); box.add(m); });
  box.add(pieces(26, () => new THREE.BoxGeometry(0.0013, 0.1, 0.104), (d, i) => { d.position.set(-0.024 + i * 0.0019, 0.055 + rand() * 0.003, (rand() - 0.5) * 0.004); d.rotation.z = (rand() - 0.5) * 0.02; }, std({ color: "#eae5d9", roughness: 0.95 })));
  box.position.z = -0.02; g.add(box);
  const cup = new THREE.Group(); cup.position.set(0.01, 0, 0.1);
  cup.add(mesh(lathe([[0, 0.002], [0.027, 0.002], [0.029, 0.006], [0.0315, 0.1], [0.033, 0.1015], [0.0315, 0.1025], [0.0298, 0.1], [0.0275, 0.008], [0, 0.006]], 36), steel({ side: THREE.DoubleSide })));
  // each stick stands on the bottom at one side and rests against the rim at the other
  cup.add(pieces(12, () => { const c = new THREE.CylinderGeometry(0.0038, 0.0025, 0.235, 8); c.translate(0, 0.1175, 0); return c; }, (d, i) => { const a = i * 2.4, r = 0.016 + rand() * 0.004; d.position.set(-Math.cos(a) * r * 0.7, 0.007, -Math.sin(a) * r * 0.7); const lean = 0.2 + rand() * 0.05; d.rotation.set(Math.sin(a) * lean, 0, -Math.cos(a) * lean); }, new THREE.MeshPhysicalMaterial({ roughness: 0.34, clearcoat: 0.4 }), { paint: () => (rand() < 0.75 ? "#1f7a4d" : "#2b8a5c") }));
  g.add(cup);
  return g;
}

// ---------------------------------------------------------------- Hong Kong milk tea
// a heavy white cup, the tea opaque and brown as brick, paler where it meets the china
export function milkTea() {
  const g = new THREE.Group(), china = glaze({ side: THREE.DoubleSide });
  g.add(mesh(lathe([[0, 0.002], [0.043, 0.002], [0.066, 0.008], [0.0775, 0.0155], [0.076, 0.0172], [0.063, 0.0105], [0.034, 0.007], [0.032, 0.0085], [0, 0.0085]]), china));
  g.add(mesh(lathe([[0, 0.01], [0.022, 0.01], [0.024, 0.0085], [0.027, 0.0095], [0.036, 0.024], [0.042, 0.044], [0.0445, 0.066], [0.0455, 0.074], [0.0442, 0.076], [0.0425, 0.0745], [0.0408, 0.064], [0.038, 0.044], [0.03, 0.026], [0, 0.02]]), china));
  const ear = mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V(0.0415, 0.063, 0), V(0.056, 0.067, 0), V(0.0655, 0.054, 0), V(0.058, 0.036, 0), V(0.0385, 0.029, 0)]), 26, 0.0042, 10), china); ear.scale.z = 1; g.add(ear);
  const [c, x] = cv(256, 256), q = x.createRadialGradient(128, 128, 8, 128, 128, 128); [[0, "#94551f"], [0.82, "#8a4d1b"], [0.93, "#a5682f"], [1, "#c4935a"]].forEach(([k, col]) => q.addColorStop(k, col)); x.fillStyle = q; x.fillRect(0, 0, 256, 256);
  const rand = seeded(1461); for (let i = 0; i < 26; i++) { const a = 1.2 + rand() * 1.6, r = 104 + rand() * 18; x.fillStyle = "rgba(232,202,164,0.55)"; x.beginPath(); x.arc(128 + Math.cos(a) * r, 128 + Math.sin(a) * r, 1.5 + rand() * 4, 0, TAU); x.fill(); } // a few bubbles left at one side
  const tea = mesh(new THREE.CircleGeometry(0.0408, 48), new THREE.MeshPhysicalMaterial({ map: tex(c), roughness: 0.3, clearcoat: 0.6, clearcoatRoughness: 0.05 }), false); tea.rotation.x = -Math.PI / 2; tea.position.y = 0.0645; g.add(tea);
  return g;
}

// the small dish of scallion oil
export function scallionOil() {
  const g = new THREE.Group(), rand = seeded(1471);
  g.add(mesh(lathe([[0, 0.002], [0.026, 0.002], [0.038, 0.013], [0.0415, 0.0205], [0.04, 0.0215], [0.034, 0.012], [0.024, 0.0055], [0, 0.005]], 48), glaze()));
  const oil = mesh(new THREE.CircleGeometry(0.0355, 36), new THREE.MeshPhysicalMaterial({ color: "#8a8a2e", roughness: 0.08, clearcoat: 1 }), false); oil.rotation.x = -Math.PI / 2; oil.position.y = 0.0135; g.add(oil);
  g.add(pieces(80, () => { const r = 0.0014 + rand() * 0.0016; return new THREE.CylinderGeometry(r, r, 0.0016, 8, 1, true); }, d => { const a = rand() * TAU, k = Math.sqrt(rand()) * 0.031; d.position.set(Math.cos(a) * k, 0.0142 + rand() * 0.0012, Math.sin(a) * k); d.rotation.set((rand() - 0.5) * 1.4, 0, (rand() - 0.5) * 1.4); }, std({ roughness: 0.35, side: THREE.DoubleSide }), { cast: false, paint: () => ["#4f8f2c", "#7db04a", "#3a7224", "#c2d28a"][Math.floor(rand() * 4)] }));
  return g;
}

// ---------------------------------------------------------------- steam
// thin, uneven, folding over itself as it climbs; you see it because the light is behind it
export function steam(w, h, strength = 0.5) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { time: { value: 0 }, strength: { value: strength } },
    vertexShader: "varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
    fragmentShader: /* glsl */ `
      uniform float time, strength; varying vec2 vUv;
      float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
      float fbm(vec2 p) { return n(p) * 0.55 + n(p * 2.1 + 3.7) * 0.28 + n(p * 4.3 + 9.1) * 0.17; }
      void main() {
        vec2 p = vec2((vUv.x - 0.5) * 3.2, vUv.y * 2.4 - time * 0.34);
        vec2 q = vec2(fbm(p + 1.7), fbm(p * 1.1 + 8.3 + time * 0.05)) - 0.5;
        float v = fbm(vec2(p.x * 1.5, p.y * 0.8) + q * 2.2);
        float wisps = smoothstep(0.42, 0.78, v) * 0.75 + 0.5 * smoothstep(0.07, 0.0, abs(v - 0.5)) * smoothstep(0.1, 0.6, vUv.y);
        float x = (vUv.x - 0.5 + q.x * 0.22 * vUv.y) / (0.2 + 0.2 * vUv.y);
        float a = wisps * exp(-x * x * 1.8) * smoothstep(0.0, 0.16, vUv.y) * pow(clamp(1.0 - vUv.y, 0.0, 1.0), 1.3) * smoothstep(0.5, 0.3, abs(vUv.x - 0.5));
        gl_FragColor = vec4(vec3(1.25, 1.12, 0.96), a * strength);
      }`,
  }));
  m.renderOrder = 5;
  return m;
}
