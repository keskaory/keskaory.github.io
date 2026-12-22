// The platform's surfaces and fittings: damp paving, glazed tile, a vending machine
// with bottles in it, rails lying in loose stone, the steel of the canopy.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { seeded } from "./textures.js";
import { scanned, grainUV } from "./scans.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z);
function canvas(w, h) { const c = document.createElement("canvas"); c.width = w; c.height = h; return [c, c.getContext("2d")]; }
function texture(c, srgb = true) { const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; }

// a flat piece of ground, its texture coordinates in metres
export function ground(w, d, mat, x, y, z) {
  const g = new THREE.PlaneGeometry(w, d), uv = g.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * w, uv.getY(i) * d);
  const m = new THREE.Mesh(g, mat);
  m.rotation.x = -Math.PI / 2; m.position.set(x, y, z); m.receiveShadow = true;
  return m;
}

// Concrete paving in 60 cm squares, faintly damp after a night's rain. Its sheen takes the sky and,
// worked out from where the ray would land, the train standing alongside, the wall and the canopy.
export function wetPaving({ edge, wall, roof }) {
  const m = scanned("concrete", { exact: true, color: "#a8a094", relief: 0.6 });
  const uniforms = { trainFrom: { value: 999 }, trainTo: { value: 999 } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, uniforms);
    sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vAt;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\nvAt = (modelMatrix * vec4(transformed, 1.0)).xyz;");
    sh.fragmentShader = sh.fragmentShader
      .replace("#include <common>", /* glsl */ `#include <common>
        varying vec3 vAt; uniform float trainFrom, trainTo;
        float h21(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 45758.5453); }
        float n21(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y); }`)
      .replace("#include <map_fragment>", /* glsl */ `#include <map_fragment>
        vec2 slab = vAt.xz / 0.6, cell = abs(fract(slab) - 0.5), wide = fwidth(slab);
        vec2 joint = smoothstep(vec2(0.4935) - wide, vec2(0.4935) + wide * 0.5, cell) * min(vec2(1.0), 0.02 / wide);
        float grout = max(joint.x, joint.y), own = h21(floor(slab));
        // an even, faint damp: enough to catch the sky at a low angle, no patches
        float damp = 0.35 + 0.12 * n21(vAt.xz * 0.5);
        diffuseColor.rgb *= (0.94 + 0.1 * own) * (1.0 - 0.55 * grout) * (1.0 - 0.2 * damp);`)
      .replace("#include <roughnessmap_fragment>", "#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.32, damp);")
      .replace("#include <lights_fragment_maps>", /* glsl */ `#include <lights_fragment_maps>
        {
          vec3 ray = reflect(normalize(vAt - cameraPosition), vec3(0.0, 1.0, 0.0));
          float t = ray.z > 0.0 ? (${edge.toFixed(2)} - vAt.z) / ray.z : (${wall.toFixed(2)} - vAt.z) / min(ray.z, -1e-4);
          vec3 at = vAt + ray * t;
          float soft = 0.03 + roughnessFactor * 0.8;
          if (ray.z > 0.0) { // the side of the train: ribs, windows, the red band
            float hit = smoothstep(trainFrom - soft, trainFrom + soft, at.x) * smoothstep(trainTo, trainTo - 1.0, at.x) * smoothstep(2.62 + soft, 2.62 - soft, at.y);
            vec3 side = vec3(0.23, 0.225, 0.22);
            side = mix(side, vec3(0.30, 0.27, 0.22) * (0.6 + 0.5 * step(0.12, abs(fract(at.x / 1.6) - 0.5))), smoothstep(0.88 - soft, 0.88 + soft, at.y) * smoothstep(1.92 + soft, 1.92 - soft, at.y));
            side = mix(side, vec3(0.30, 0.035, 0.025), smoothstep(2.2 - soft, 2.2 + soft, at.y) * smoothstep(2.52 + soft, 2.52 - soft, at.y));
            radiance = mix(radiance, side, hit);
          } else radiance = mix(radiance, vec3(0.13, 0.125, 0.12), smoothstep(3.3 + soft, 3.3 - soft, at.y));
          float up = (3.2 - vAt.y) / max(ray.y, 1e-3), rx = vAt.x + ray.x * up; // the canopy overhead, a rib every 4.5 m
          float rib = smoothstep(0.35, 0.1, abs(fract((rx + 20.0) / 4.5 + 0.5) - 0.5) * 4.5);
          radiance *= mix(1.0, 0.8 - 0.55 * rib, step(rx, ${roof.toFixed(2)}));
        }`);
  };
  m.customProgramCacheKey = () => "wet-paving";
  m.userData.train = (from, to) => { uniforms.trainFrom.value = from; uniforms.trainTo.value = to; };
  return m;
}

// glazed tile, laid by hand: every one a slightly different depth of colour and set at a slightly
// different angle, so the light breaks up across them. One picture is 1.6 m by 0.5 m.
export function glazedTile(hue) {
  const S = 640, W = 1.6 * S, H = 0.5 * S, tw = 0.2 * S, th = 0.1 * S, G = 3, rand = seeded(331);
  const [c, x] = canvas(W, H), [n, nx] = canvas(W, H), [r, rx] = canvas(W, H);
  x.fillStyle = "#6b685f"; x.fillRect(0, 0, W, H); nx.fillStyle = "rgb(128,128,255)"; nx.fillRect(0, 0, W, H); rx.fillStyle = "rgb(230,230,230)"; rx.fillRect(0, 0, W, H);
  for (let row = 0; row < 5; row++) for (let i = 0; i < 8; i++) for (const wrap of row % 2 && i === 7 ? [0, -W] : [0]) {
    if (!wrap) { glazedTile.v = rand(); glazedTile.a = (rand() - 0.5) * 13; glazedTile.b = (rand() - 0.5) * 13; }
    const { v, a, b } = glazedTile, px = i * tw + (row % 2) * tw / 2 + G / 2 + wrap, py = row * th + G / 2, w = tw - G, h = th - G;
    x.fillStyle = `hsl(${hue[0] + v * 7},${hue[1] + v * 7}%,${hue[2] + (v - 0.5) * 6}%)`; x.fillRect(px, py, w, h);
    const e = x.createLinearGradient(0, py, 0, py + h); e.addColorStop(0, "rgba(255,255,255,0.1)"); e.addColorStop(0.15, "rgba(255,255,255,0)"); e.addColorStop(0.85, "rgba(0,0,0,0)"); e.addColorStop(1, "rgba(0,20,16,0.28)"); x.fillStyle = e; x.fillRect(px, py, w, h);
    nx.fillStyle = `rgb(${128 + a},${128 + b},252)`; nx.fillRect(px, py, w, h);
    [["rgb(70,128,220)", px, py, 3, h], ["rgb(186,128,220)", px + w - 3, py, 3, h], ["rgb(128,186,220)", px, py, w, 3], ["rgb(128,70,220)", px, py + h - 3, w, 3]].forEach(([f, ...q]) => { nx.fillStyle = f; nx.fillRect(...q); });
    rx.fillStyle = `rgb(60,${46 + v * 34},60)`; rx.fillRect(px, py, w, h);
  }
  return new THREE.MeshStandardMaterial({ map: texture(c), normalMap: texture(n, false), roughnessMap: texture(r, false), roughness: 1 });
}

// what weather and shuttering leave on a concrete wall: panel joints, the holes the ties left,
// streaks from under the canopy, dirt along the foot. 3 m by 3.3 m, laid over the concrete.
export function wallMarks(w) {
  const S = 220, W = 3 * S, H = 3.3 * S, [c, x] = canvas(W, H), rand = seeded(337);
  x.shadowColor = "rgba(30,28,24,0.9)"; x.shadowOffsetX = 5000; // soft marks only: the shape itself is off the canvas
  for (let i = 0; i < 34; i++) { x.shadowBlur = 8 + rand() * 16; x.globalAlpha = 0.05 + rand() * 0.13; x.fillRect(rand() * W - 5000, -30, 2 + rand() * 12, H * (0.1 + Math.pow(rand(), 2) * 0.75)); }
  for (let i = 0; i < 26; i++) { x.shadowBlur = 26; x.globalAlpha = 0.08 + rand() * 0.14; x.fillRect(rand() * W - 5000, H - 26 * rand(), 30 + rand() * 120, 40); }
  x.shadowOffsetX = 0; x.shadowBlur = 0; x.globalAlpha = 1;
  x.fillStyle = "rgba(24,22,20,0.5)"; x.fillRect(0, 0, 2.6, H);
  [0.25, 0.75].forEach(u => [0.34, 0.8].forEach(v => { x.fillStyle = "rgba(20,18,16,0.6)"; x.beginPath(); x.arc(u * W, v * H, 3.2, 0, 7); x.fill(); }));
  const t = texture(c); t.repeat.set(w / 3, 1);
  return new THREE.Mesh(new THREE.PlaneGeometry(w, 3.3), new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 }));
}

// ---- steel: an I-beam lying along z
export function ibeam(len, h = 0.24, w = 0.14) {
  const parts = [[0.018, h, 0], [w, 0.02, h / 2], [w, 0.02, -h / 2]].map(([a, b, y]) => { const g = new THREE.BoxGeometry(a, b, len); g.translate(0, y, 0); return g; });
  return mergeGeometries(parts);
}

// ---- the track: worn-bright railheads on rusty webs, concrete sleepers, loose stone
export function track({ from, to, stonesFrom, stonesTo, z }) {
  const g = new THREE.Group(), rand = seeded(341);
  const s = new THREE.Shape(); [[-0.07, 0], [0.07, 0], [0.07, 0.012], [0.012, 0.03], [0.012, 0.115], [0.034, 0.128], [0.034, 0.158], [-0.034, 0.158], [-0.034, 0.128], [-0.012, 0.115], [-0.012, 0.03], [-0.07, 0.012]].forEach(([a, b], i) => (i ? s.lineTo(a, b) : s.moveTo(a, b)));
  const web = new THREE.ExtrudeGeometry(s, { depth: to - from, bevelEnabled: false });
  const rust = new THREE.MeshStandardMaterial({ color: "#5d4436", roughness: 0.85, metalness: 0.2 }), bright = new THREE.MeshStandardMaterial({ color: "#c8c6c0", roughness: 0.3, metalness: 0.9 });
  [-0.7175, 0.7175].forEach(o => {
    const r = new THREE.Mesh(web, rust); r.rotation.y = Math.PI / 2; r.position.set(from, -1.1, z + o); r.receiveShadow = true;
    const top = new THREE.Mesh(new THREE.BoxGeometry(to - from, 0.004, 0.05), bright); top.position.set((from + to) / 2, -0.941, z + o);
    g.add(r, top);
  });
  const N = Math.floor((to - from) / 0.65), m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler();
  const sleepers = new THREE.InstancedMesh(new THREE.BoxGeometry(0.24, 0.14, 2.5), scanned("concrete", { exact: true, color: "#8e877c" }), N);
  for (let i = 0; i < N; i++) sleepers.setMatrixAt(i, m4.makeTranslation(from + i * 0.65, -1.17, z));
  sleepers.receiveShadow = true; g.add(sleepers);
  // loose stone: knocked-about lumps, thick along the shoulders, some up over the sleepers
  const stone = new THREE.IcosahedronGeometry(1, 0), p = stone.attributes.position, key = new Map();
  for (let i = 0; i < p.count; i++) { const k = [p.getX(i), p.getY(i), p.getZ(i)].map(v => v.toFixed(3)).join(); if (!key.has(k)) key.set(k, 0.72 + rand() * 0.5); p.setXYZ(i, p.getX(i) * key.get(k), p.getY(i) * key.get(k), p.getZ(i) * key.get(k)); }
  stone.computeVertexNormals();
  const count = Math.round((stonesTo - stonesFrom) * 330);
  const stones = new THREE.InstancedMesh(stone, new THREE.MeshStandardMaterial({ roughness: 0.92, flatShading: true }), count), col = new THREE.Color();
  for (let i = 0; i < count; i++) {
    const zz = (rand() * 2 - 1) * 1.62, r = 0.022 + rand() * 0.026;
    m4.compose(V(stonesFrom + rand() * (stonesTo - stonesFrom), -1.135 + rand() * 0.035 - (Math.abs(zz) > 1.3 ? 0.02 : 0), z + zz), q.setFromEuler(e.set(rand() * 6, rand() * 6, rand() * 6)), V(r * (1 + rand() * 0.5), r * 0.8, r));
    stones.setMatrixAt(i, m4); const v = 0.2 + rand() * 0.22; stones.setColorAt(i, col.setRGB(v * 1.05, v, v * (0.88 + rand() * 0.08)));
  }
  stones.receiveShadow = true; stones.material.defines.MATTE = ""; g.add(stones);
  const [c, x] = canvas(512, 512); x.fillStyle = "#4b463f"; x.fillRect(0, 0, 512, 512); // the bed under it, and further off where stones don't show singly
  for (let i = 0; i < 5200; i++) { const v = 62 + rand() * 78, a = rand() * 512, b = rand() * 512, r = 3 + rand() * 5; x.fillStyle = "rgba(20,18,16,0.5)"; x.beginPath(); x.ellipse(a - 1, b + 1.6, r, r * 0.8, rand() * 3, 0, 7); x.fill(); x.fillStyle = `rgb(${v + 6},${v},${v - 8})`; x.beginPath(); x.ellipse(a, b, r, r * 0.75, rand() * 3, 0, 7); x.fill(); }
  const t = texture(c); t.repeat.set((to - from) / 1.4, 2.4);
  const bed = new THREE.Mesh(new THREE.PlaneGeometry(to - from, 3.36), new THREE.MeshStandardMaterial({ map: t, roughness: 1 })); bed.rotation.x = -Math.PI / 2; bed.position.set((from + to) / 2, -1.15, z); bed.receiveShadow = true; g.add(bed);
  return g;
}

// ---- the vending machine: an enamelled cabinet, three lit shelves of bottles and cans behind
// glass, buttons under each, the slot and the flap. Its foot is at y = 0, its front faces +z.
export function vendingMachine() {
  const g = new THREE.Group(), rand = seeded(347), W = 1.0, H = 1.86, D = 0.74, F = D / 2;
  const std = o => new THREE.MeshStandardMaterial(o);
  const red = std({ color: "#a82a22", roughness: 0.34 }), dark = std({ color: "#232526", roughness: 0.55 }), white = std({ color: "#d9d5ca", roughness: 0.4 }), metal = std({ color: "#b5b5b0", roughness: 0.3, metalness: 0.85 });
  const add = (geo, mat, x, y, z, cast = false) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = cast; m.receiveShadow = true; g.add(m); return m; };
  add(new RoundedBoxGeometry(W, H - 0.06, D - 0.16, 3, 0.03), red, 0, H / 2 + 0.03, -0.08, true);
  // the front is a frame round the display
  const y0 = 0.78, y1 = 1.72, wide = 0.84;
  [[W, H - y1, 0, (H + y1) / 2], [W, y0 - 0.06, 0, (y0 + 0.06) / 2]].forEach(([w, h, x, y]) => add(new RoundedBoxGeometry(w, h, 0.16, 2, 0.018), red, x, y, F - 0.08, true));
  [-1, 1].forEach(s => add(new THREE.BoxGeometry((W - wide) / 2, y1 - y0, 0.16), red, s * (W + wide) / 4, (y0 + y1) / 2, F - 0.08));
  add(new THREE.BoxGeometry(W - 0.08, 0.06, D - 0.1), dark, 0, 0.03, 0);
  const back = new THREE.MeshBasicMaterial({ color: new THREE.Color("#fff3dc").multiplyScalar(1.15) });
  add(new THREE.PlaneGeometry(wide, y1 - y0), back, 0, (y0 + y1) / 2, F - 0.145);
  // stock: a row of each, the same thing twice or three times running, as they're filled
  const bottle = new THREE.LatheGeometry([[0, 0], [0.031, 0], [0.033, 0.01], [0.033, 0.13], [0.03, 0.15], [0.014, 0.182], [0.013, 0.2]].map(([a, b]) => new THREE.Vector2(a, b)), 14);
  const cap = new THREE.CylinderGeometry(0.0145, 0.0145, 0.017, 12), can = new THREE.CylinderGeometry(0.031, 0.031, 0.13, 14), label = new THREE.CylinderGeometry(0.0337, 0.0337, 0.075, 14, 1, true);
  const drinks = [["#5f8f4e", "#e9e6d6", "#e9e6d6"], ["#b8763a", "#7c2b22", "#e4d3a8"], ["#d7e4e6", "#3f7fa6", "#f1f1ec"], ["#2c1c16", "#c0a05a", "#1f1a18"], ["#e0a13c", "#e87a2a", "#f3eedd"], ["#efe9da", "#6d9fb2", "#3c5c7c"]];
  const inst = {}, put = (k, geo, x, y, z, color) => (inst[k] ||= { geo, list: [] }).list.push([x, y, z, color]);
  [0, 1, 2].forEach(row => {
    const y = y0 + 0.055 + row * 0.305; let d = 0, left = 0;
    add(new THREE.BoxGeometry(wide, 0.05, 0.1), white, 0, y - 0.03, F - 0.09);
    for (let i = 0; i < 9; i++) {
      if (!left--) { d = Math.floor(rand() * drinks.length); left = 1 + Math.floor(rand() * 2); }
      const x = -wide / 2 + 0.055 + i * 0.0913, [body, wrap, top] = drinks[d], isCan = row === 0;
      if (isCan) put("can", can, x, y + 0.065, F - 0.09, wrap);
      else { put("bottle", bottle, x, y, F - 0.09, body); put("label", label, x, y + 0.08, F - 0.09, wrap); put("cap", cap, x, y + 0.205, F - 0.09, top); }
      put("tag", new THREE.BoxGeometry(0.05, 0.02, 0.004), x, y - 0.018, F - 0.038, "#f4f0e2");
      put("button", new THREE.BoxGeometry(0.03, 0.012, 0.006), x, y - 0.042, F - 0.037, rand() < 0.12 ? "#b4302a" : "#4f9c72");
    }
  });
  const stock = std({ roughness: 0.32, emissive: "#ffffff", emissiveIntensity: 0 }), m4 = new THREE.Matrix4();
  Object.entries(inst).forEach(([k, { geo, list }]) => { const m = new THREE.InstancedMesh(geo, k === "button" || k === "tag" ? new THREE.MeshBasicMaterial() : stock, list.length); list.forEach(([x, y, z, c], i) => { m.setMatrixAt(i, m4.makeTranslation(x, y, z)); m.setColorAt(i, new THREE.Color(c)); }); g.add(m); });
  add(new THREE.PlaneGeometry(wide, y1 - y0), new THREE.MeshStandardMaterial({ color: "#0b0f10", roughness: 0.04, transparent: true, opacity: 0.1, depthWrite: false }), 0, (y0 + y1) / 2, F - 0.012);
  // below: note slot, coin slot, a small display, the change cup, the flap you reach into
  add(new RoundedBoxGeometry(0.2, 0.3, 0.02, 2, 0.008), dark, 0.32, 0.56, F + 0.004);
  add(new THREE.BoxGeometry(0.12, 0.012, 0.008), metal, 0.32, 0.655, F + 0.016); add(new THREE.BoxGeometry(0.05, 0.03, 0.008), metal, 0.29, 0.59, F + 0.016); add(new THREE.CylinderGeometry(0.014, 0.014, 0.02, 14).rotateX(Math.PI / 2), metal, 0.37, 0.59, F + 0.016);
  add(new THREE.PlaneGeometry(0.09, 0.022), new THREE.MeshBasicMaterial({ color: new THREE.Color("#ff7a3a").multiplyScalar(0.8) }), 0.32, 0.625, F + 0.0155);
  add(new THREE.BoxGeometry(0.09, 0.07, 0.02), metal, 0.32, 0.47, F + 0.008);
  add(new RoundedBoxGeometry(0.62, 0.2, 0.03, 2, 0.012), dark, -0.06, 0.24, F + 0.004); add(new RoundedBoxGeometry(0.56, 0.13, 0.02, 2, 0.008), std({ color: "#3a3d3e", roughness: 0.25, metalness: 0.3 }), -0.06, 0.225, F + 0.022).rotation.x = 0.08;
  add(new THREE.BoxGeometry(0.9, 0.05, 0.006), white, 0, 1.79, F + 0.002);
  return g;
}

// ---- the bench: rounded slats on cast legs
export function bench(len = 1.9) {
  const g = new THREE.Group(), iron = new THREE.MeshStandardMaterial({ color: "#2f3533", roughness: 0.5, metalness: 0.5 });
  const wood = () => scanned("walnut", { color: "#8a6a4a", rough: 0.85 });
  const slat = (h, d, y, z, tilt = 0) => { const m = new THREE.Mesh(new RoundedBoxGeometry(len, h, d, 2, 0.01), wood()); m.position.set(0, y, z); grainUV(m); m.rotation.x = tilt; m.castShadow = m.receiveShadow = true; g.add(m); };
  [-0.17, -0.07, 0.03, 0.13].forEach(z => slat(0.034, 0.088, 0.45, z));
  slat(0.09, 0.03, 0.66, -0.235, -0.14); slat(0.09, 0.03, 0.79, -0.253, -0.14);
  [-0.78, 0.78].forEach(x => {
    const leg = new THREE.CatmullRomCurve3([V(x, 0.01, 0.19), V(x, 0.24, 0.13), V(x, 0.42, 0.15), V(x, 0.425, -0.16), V(x, 0.62, -0.25), V(x, 0.86, -0.285)]), foot = new THREE.CatmullRomCurve3([V(x, 0.42, -0.14), V(x, 0.2, -0.18), V(x, 0.01, -0.27)]);
    [leg, foot].forEach(c => { const m = new THREE.Mesh(new THREE.TubeGeometry(c, 22, 0.017, 7), iron); m.castShadow = true; g.add(m); });
    [[0.19], [-0.27]].forEach(([z]) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.045, 0.014, 14), iron); m.position.set(x, 0.007, z); g.add(m); });
  });
  return g;
}

// the canopy's glass: a wash of grime, heaviest against the bars, and last night's drops still on it
export function canopyGlass(w, d) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide,
    vertexShader: "varying vec2 vP; void main() { vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
    fragmentShader: /* glsl */ `
      varying vec2 vP;
      float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
      void main() {
        float dirt = n(vP * vec2(1.3, 0.7)) * 0.6 + n(vP * vec2(9.0, 3.0)) * 0.4;
        vec2 g = vP * 16.0, c = floor(g), o = fract(g) - 0.5 - (vec2(h(c), h(c + 9.0)) - 0.5) * 0.6;
        float r = 0.08 + 0.2 * h(c + 4.0), drop = step(0.5, h(c + 2.0)) * smoothstep(r, r * 0.7, length(o));
        vec3 col = mix(vec3(0.40, 0.40, 0.37), vec3(0.85, 0.78, 0.68), drop * 0.7 * smoothstep(-r, r, o.x));
        gl_FragColor = vec4(col, 0.08 + dirt * 0.18 + drop * 0.12);
      }` }));
  m.rotation.x = Math.PI / 2;
  return m;
}
