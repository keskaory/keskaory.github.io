// The room as live three.js models. The site shows pictures of it now (js/scenes/apartment.js), but this is
// where my things are made: change one here, export the room again, then run build.py --again.
// To export: with the site served locally, build this scene in the browser, wait for scansReady(), and
// save it with three's GLTFExporter as ~/Library/Caches/room/room.glb.
//
// Beyond the Work, at dusk. A small room with space in it, seen from the door:
//   the back wall    - a big window with the last of the sun in it, a deep sill, curtains drawn back
//   the right        - the bed against the wall, plain bedding, slept in;
//                      at its head the nightstand: the paper lamp, the fragrances, a dish of rings;
//                      Polaroids taped to the wall above
//   the left wall    - wooden crates of manga, covers facing out on top; the CRT on a low stand;
//                      by the door, the clothes rail with shoes under it
//   the middle       - a low table on two tatami mats: the MacBook open and asleep, a mug, a manga left open
//   the floor        - the Molten volleyball by the bed
// Cool light from the window fills the room; the last sun lies across the floor; the lamp is just on.
// Arriving: the match cut opens on this window, then pulls back.
//
// Coordinates: meters; floor y = 0, back wall z = -1.9, left wall x = -2.1,
// right wall x = 2.1, the camera near the door at the front right.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { createWardrobe } from "../../js/objects/wardrobe.js";
import { RectAreaLightUniformsLib } from "three/addons/lights/RectAreaLightUniformsLib.js";
import { scanned, grainUV, pillowGeometry } from "../../js/objects/scans.js";
import { duskView } from "../../js/objects/painted.js";
import { windowShot } from "../../js/core/portal.js";
import { buildBuilding } from "../../js/scenes/building.js";
import { createBottle } from "../../js/objects/bottle.js";
import { seeded } from "../../js/objects/textures.js";
import { drawPlaceholder } from "../../js/lib/placeholder-art.js";
import { linkOr } from "../../js/lib/content.js";
import { contactShadow } from "../../js/objects/surface.js";
import { curledSheet, tapeStrip, sheetShadow, polaroidMaterial } from "../../js/objects/prints.js";
import { moltenGeometry, moltenMaterial } from "../../js/objects/molten.js";
import { pickQuality } from "../../js/core/renderer.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z);
function box(w, h, d, mat, x, y, z, cast = true) {
  // no real edge is perfectly sharp: a hair of rounding catches the light
  const m = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 2, Math.min(0.005, Math.min(w, h, d) * 0.3)), mat);
  m.position.set(x, y, z);
  m.castShadow = cast;
  m.receiveShadow = true;
  return m;
}
const hitMat = new THREE.MeshBasicMaterial({ visible: false });
const hitBox = (w, h, d) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), hitMat);
function canvasTex(w, h, draw, { srgb = true } = {}) {
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  draw(c.getContext("2d"), c);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}
const loader = new THREE.TextureLoader();

// ---------------------------------------------------------------- textures
// an upright manga spine: the series colour, a pale title band (marks, not words), a volume box
function spineTexture(colour, seed) {
  return canvasTex(48, 256, ctx => {
    const rand = seeded(seed);
    ctx.fillStyle = colour; ctx.fillRect(0, 0, 48, 256);
    ctx.fillStyle = "#f2eee4"; ctx.fillRect(0, 36, 48, 150);
    ctx.fillStyle = "rgba(20,20,20,0.75)";
    for (let y = 48; y < 172; y += 12 + rand() * 6) ctx.fillRect(16 + rand() * 4, y, 14, 7 + rand() * 4);
    ctx.fillStyle = "rgba(255,255,255,0.85)"; ctx.fillRect(10, 206, 28, 26);
    ctx.fillStyle = colour; ctx.fillRect(16, 212, 16, 14);
  });
}
// a cover: the real artwork when one is given, otherwise a plain stand-in with the title
function coverTexture(item, colour, seed, onCover) {
  const t = canvasTex(256, 364, ctx => {
    ctx.fillStyle = colour; ctx.fillRect(0, 0, 256, 364);
    const p = document.createElement("canvas"); p.width = 216; p.height = 230;
    drawPlaceholder(p, { format: "photo", seed, label: "" });
    ctx.drawImage(p, 20, 70);
    ctx.fillStyle = "#f4f0e6"; ctx.fillRect(20, 20, 216, 40);
    ctx.fillStyle = "#1c1a18";
    ctx.font = '600 20px "Helvetica Neue", Arial, sans-serif';
    const raw = (item && item.title) || "";
    const title = /^sample\b/i.test(raw) ? "" : raw; // a placeholder title isn't printed on the cover
    ctx.fillText(title.length > 20 ? title.slice(0, 19) + "…" : title, 28, 47);
    ctx.fillStyle = "rgba(255,255,255,0.85)"; ctx.fillRect(196, 318, 40, 30);
    ctx.fillStyle = colour; ctx.fillRect(204, 324, 24, 18);
  });
  if (item && item.cover) loader.load(item.cover, img => {
    t.dispose(); // a different size from the stand-in: start the texture afresh
    t.image = img.image; t.needsUpdate = true;
    onCover(img.image.width / img.image.height);
  });
  return t;
}
// the television: a moulded front with the tube set back in it, and a case that narrows behind
function tvShell() {
  const g = new RoundedBoxGeometry(0.46, 0.39, 0.4, 5, 0.022), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const k = THREE.MathUtils.smoothstep(-p.getZ(i), -0.09, 0.2); p.setXYZ(i, p.getX(i) * (1 - 0.3 * k), p.getY(i) * (1 - 0.24 * k) - 0.02 * k, p.getZ(i) - 0.016); }
  g.computeVertexNormals();
  return g;
}
const rounded = (P, x, y, w, h, r) => { P.moveTo(x + r, y); P.lineTo(x + w - r, y); P.quadraticCurveTo(x + w, y, x + w, y + r); P.lineTo(x + w, y + h - r); P.quadraticCurveTo(x + w, y + h, x + w - r, y + h); P.lineTo(x + r, y + h); P.quadraticCurveTo(x, y + h, x, y + h - r); P.lineTo(x, y + r); P.quadraticCurveTo(x, y, x + r, y); return P; };
function tubeFace() { // bulging, as a tube does
  const g = new THREE.PlaneGeometry(0.352, 0.272, 24, 18), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setZ(i, 0.016 * (1 - (p.getX(i) / 0.18) ** 2) * (1 - (p.getY(i) / 0.14) ** 2));
  g.computeVertexNormals();
  return g;
}
function tvFront() {
  const plastic = new THREE.MeshStandardMaterial({ color: "#2a2a2b", roughness: 0.5 }), dark = new THREE.MeshStandardMaterial({ color: "#0c0d0e", roughness: 0.7 });
  const face = rounded(new THREE.Shape(), -0.23, 0, 0.46, 0.39, 0.024);
  face.holes.push(rounded(new THREE.Path(), -0.19, 0.085, 0.34, 0.26, 0.03));
  const front = new THREE.Mesh(new THREE.ExtrudeGeometry(face, { depth: 0.018, bevelEnabled: true, bevelThickness: 0.006, bevelSize: 0.005, bevelOffset: -0.005, bevelSegments: 4, curveSegments: 10 }), plastic);
  front.position.z = 0.196; front.castShadow = true;
  const parts = [front];
  for (let i = 0; i < 9; i++) parts.push(box(0.028, 0.004, 0.004, dark, 0.19, 0.2 + i * 0.012, 0.22, false)); // the speaker
  for (let i = 0; i < 5; i++) parts.push(box(0.016, 0.008, 0.008, dark, -0.02 + i * 0.026, 0.045, 0.222, false)); // channel buttons
  const knob = new THREE.Mesh(new THREE.CylinderGeometry(0.011, 0.012, 0.014, 24), plastic); knob.rotation.x = Math.PI / 2; knob.position.set(0.19, 0.045, 0.226);
  const light = new THREE.Mesh(new THREE.SphereGeometry(0.0025, 8, 6), new THREE.MeshBasicMaterial({ color: new THREE.Color("#ff4a30").multiplyScalar(1.6) })); light.position.set(-0.19, 0.045, 0.221);
  return [...parts, knob, light];
}

export function buildApartment(scene, content, { reducedMotion = false } = {}) {
  const { fragrances, site } = content;
  const C = content.collections || {};
  scene.background = new THREE.Color("#9db8c4");
  const rand = seeded(541);

  const SUN_POWER = 10;
  const SUN = V(0.16, -0.5, 0.8).normalize(); // the way the low sun comes in

  // ---- the room: wider and deeper than before, so there's floor to breathe
  const metres = (g, w, h, x = 0, y = 0) => { const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * w + x, uv.getY(i) * h + y); return g; };
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 4.3), scanned("floor", { color: "#c9c2c4", rough: 1.05 }));
  metres(floor.geometry, 4.2, 4.3);
  floor.rotation.x = -Math.PI / 2;
  floor.position.set(0, 0, 0.25);
  floor.receiveShadow = true;
  scene.add(floor);
  // `at` is where this piece starts along its wall and `of` how long the whole wall is: the corners and
  // the edges by the ceiling and floor are a little darker, where less light gets to
  const wall = (w, h, x, y, z, ry, mat, at = 0, of = w) => {
    const g = metres(new THREE.PlaneGeometry(w, h, 20, 14), w, h, at, y - h / 2), uv = g.attributes.uv, c = [];
    for (let i = 0; i < uv.count; i++) {
      const u = uv.getX(i), v = uv.getY(i), near = (d, r) => Math.exp(-d / r);
      const k = (1 - 0.3 * near(u, 0.3)) * (1 - 0.3 * near(of - u, 0.3)) * (1 - 0.34 * near(2.6 - v, 0.28)) * (1 - 0.3 * near(v, 0.2));
      c.push(k * 0.98, k, k * 1.01);
    }
    g.setAttribute("color", new THREE.Float32BufferAttribute(c, 3));
    const m = new THREE.Mesh(g, mat); m.position.set(x, y, z); m.rotation.y = ry; m.receiveShadow = true; scene.add(m); return m;
  };
  const plaster = color => scanned("plaster", { color, relief: 0.8, scale: 0.7, vertexColors: true });
  // back wall around the window opening (x -1.2..0.6, y 0.85..2.15)
  const backWall = plaster("#d9c6ab"), leftWall = plaster("#e9cba6"), sideWall = plaster("#dac8ac"); // one cream paint: the left wall faces the blue of the window, so it's mixed warmer to match
  wall(0.9, 2.6, -1.65, 1.3, -1.9, 0, backWall, 0, 4.2);
  wall(1.5, 2.6, 1.35, 1.3, -1.9, 0, backWall, 2.7, 4.2);
  wall(1.8, 0.85, -0.3, 0.425, -1.9, 0, backWall, 0.9, 4.2);
  wall(1.8, 0.45, -0.3, 2.375, -1.9, 0, backWall, 0.9, 4.2);
  wall(4.3, 2.6, -2.1, 1.3, 0.25, Math.PI / 2, leftWall);
  wall(4.3, 2.6, 2.1, 1.3, 0.25, -Math.PI / 2, sideWall);
  wall(4.2, 2.6, 0, 1.3, 2.4, Math.PI, sideWall); // by the door; the camera looks in through its back
  const ceiling = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 4.3), scanned("plaster", { color: "#cdb6a0" }));
  metres(ceiling.geometry, 4.2, 4.3);
  ceiling.rotation.x = Math.PI / 2;
  ceiling.position.set(0, 2.6, 0.25);
  scene.add(ceiling);
  const trim = scanned("veneer", { color: "#4a4643" });
  scene.add(box(4.2, 0.08, 0.02, trim, 0, 0.04, -1.89, false));
  scene.add(box(0.02, 0.08, 4.3, trim, -2.09, 0.04, 0.25, false));
  scene.add(box(0.02, 0.08, 4.3, trim, 2.09, 0.04, 0.25, false));

  // ---- the window: clear glass, a deep sill, curtains drawn back on a rod
  const frameMat = new THREE.MeshStandardMaterial({ color: "#b9c4c6", roughness: 0.5 });
  const pane = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 1.88), new THREE.MeshBasicMaterial({ map: duskView(), color: new THREE.Color(2.0, 1.95, 1.9) }));
  pane.position.set(-0.3, 1.56, -2.04); // a little behind the frame, so it shifts against it as you move
  scene.add(pane);
  scene.add(box(1.86, 0.04, 0.06, frameMat, -0.3, 2.15, -1.92, false));
  scene.add(box(0.04, 1.34, 0.06, frameMat, -1.21, 1.5, -1.92, false));
  scene.add(box(0.04, 1.34, 0.06, frameMat, 0.61, 1.5, -1.92, false));
  scene.add(box(0.03, 1.3, 0.05, frameMat, -0.3, 1.5, -1.92, false));
  const sill = box(1.83, 0.045, 0.3, scanned("veneer", { color: "#7d878a" }), -0.3, 0.83, -1.78);
  grainUV(sill);
  scene.add(sill); // the sill, deep enough to sit things on; it ends where the curtains begin
  const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 2.6, 10), new THREE.MeshStandardMaterial({ color: "#2b2621", metalness: 0.6, roughness: 0.4 }));
  rod.rotation.z = Math.PI / 2;
  rod.position.set(-0.3, 2.3, -1.855);
  scene.add(rod);
  const curtainMat = scanned("linen", { color: "#57798a", side: THREE.DoubleSide, vertexColors: true });
  curtainMat.defines.SOFT_CLOTH = "";
  // full, simple folds that swell and settle as the air moves: the wave runs down the cloth
  const drape = (x, flip) => {
    const g = metres(new THREE.PlaneGeometry(0.5, 1.95, 48, 18), 0.8, 1.95);
    const home = g.attributes.position.array.slice();
    g.setAttribute("color", new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 3), 3));
    const m = new THREE.Mesh(g, curtainMat);
    m.position.set(x, 1.31, -1.855); // close to the wall, either side of the sill
    m.castShadow = false; // they sway; their shadows would crawl across the floor
    const s = flip ? -1 : 1;
    m.userData.blow = t => {
      const p = g.attributes.position, col = g.attributes.color;
      const gust = 0.5 + 0.5 * Math.sin(t * 0.37 + (flip ? 1 : 0)) * Math.sin(t * 0.13 + 2);
      for (let i = 0; i < p.count; i++) {
        const u = home[i * 3], v = home[i * 3 + 1], down = 1 - (v + 0.975) / 1.95;
        const fold = Math.sin(u * 36 + Math.sin(down * 2 + t * 0.6) * 0.5 * down);
        const swell = down * down * (flip ? 0.012 + 0.023 * gust : 0.02 + 0.1 * gust) * (0.6 + 0.4 * Math.sin(t * 0.9 - down * 2.4 + u * 3));
        p.setXYZ(i, u * (0.72 + 0.28 * down) - s * down * down * gust * (flip ? 0.015 : 0.05) + s * 0.02, v, fold * 0.023 * (0.6 + 0.6 * down) + swell);
        const near = 0.5 + s * u / 0.5, c = (0.62 + 0.3 * THREE.MathUtils.smoothstep(fold, -1, 0.8)) * (1.12 - 0.42 * down) * (0.8 + 0.5 * near * near); // shade in the folds, daylight coming through the edge by the glass
        col.setXYZ(i, c, c, c);
      }
      p.needsUpdate = col.needsUpdate = true;
      g.computeVertexNormals();
      const n = g.attributes.normal; // lit as one soft hanging sheet, the folds only hinted
      for (let i = 0; i < n.count; i++) { const a = n.getX(i) * 0.5, b = n.getY(i) * 0.2, c = Math.abs(n.getZ(i)) + 0.15, l = Math.hypot(a, b, c); n.setXYZ(i, a / l, b / l, c / l); }
    };
    m.userData.blow(0);
    scene.add(m);
    return m;
  };
  const curtains = [drape(-1.49, false), drape(0.875, true)]; // the right one stirs less: the nightstand and lamp stand in front of it
  // the light standing in the air between the window and the floor, and dust turning in it
  {
    const a = [V(-1.2, 2.13, -1.88), V(0.6, 2.13, -1.88), V(0.6, 0.86, -1.88), V(-1.2, 0.86, -1.88)];
    const fall = SUN;
    const reach = p => p.clone().addScaledVector(fall, p.y / -fall.y);
    const pos = [], fade = [];
    const quad = (p, q) => { const P = reach(p), Q = reach(q); [[p, 1], [q, 1], [Q, 0], [p, 1], [Q, 0], [P, 0]].forEach(([v, f]) => { pos.push(v.x, v.y, v.z); fade.push(f); }); };
    for (let i = 0; i < 6; i++) { const k = i / 5; const l = a[0].clone().lerp(a[3], k), r = a[1].clone().lerp(a[2], k); quad(l, r); }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute("fade", new THREE.Float32BufferAttribute(fade, 1));
    scene.add(new THREE.Mesh(g, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      vertexShader: "attribute float fade; varying float vF; void main() { vF = fade; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
      fragmentShader: "varying float vF; void main() { gl_FragColor = vec4(vec3(0.95, 0.80, 0.66) * (0.003 + 0.009 * vF), 1.0); }",
    })));
  }
  const dust = (() => {
    const n = 90, p = new Float32Array(n * 3), k = new Float32Array(n), r = seeded(577);
    for (let i = 0; i < n; i++) { const d = r(); p.set([-1.1 + r() * 1.7 + d * 0.7, 0.2 + (1 - d) * 1.7 * r() + 0.1, -1.7 + d * 2.2], i * 3); k[i] = r(); }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(p, 3)); g.setAttribute("k", new THREE.BufferAttribute(k, 1));
    const m = new THREE.Points(g, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { time: { value: 0 } },
      vertexShader: `attribute float k; uniform float time; varying float vA;
        void main() { vec3 p = position; float t = time * (0.10 + k * 0.12) + k * 40.0;
          p += vec3(sin(t), sin(t * 0.7 + 1.0) * 0.8, cos(t * 0.8)) * 0.14;
          vec4 v = modelViewMatrix * vec4(p, 1.0); gl_Position = projectionMatrix * v; gl_PointSize = (2.0 + k * 3.0) * 2.4 / -v.z; vA = 0.35 + 0.65 * sin(t * 3.0 + k * 9.0); }`,
      fragmentShader: "varying float vA; void main() { float d = length(gl_PointCoord - 0.5); gl_FragColor = vec4(vec3(1.0, 0.9, 0.78) * smoothstep(0.5, 0.1, d) * max(vA, 0.0) * 0.22, 1.0); }",
    }));
    m.frustumCulled = false; scene.add(m); return m;
  })();

  // ---- light: the last sun through the window, the sky's own soft light, the paper lamp
  const street = new THREE.SpotLight("#ffc08a", SUN_POWER, 0, 0.3, 0.1, 0); // no falloff: it's the sun
  const sunAt = V(-0.3, 1.5, -1.9).addScaledVector(SUN, -6.5);
  street.position.copy(sunAt);
  street.target.position.set(-0.3, 1.5, -1.9);
  street.castShadow = true;
  street.shadow.mapSize.set(2048, 2048); street.shadow.radius = 5;
  street.shadow.bias = -0.0003; street.shadow.camera.near = 3; // a near plane close to the light would lift shadows off the floor
  // its shadows only change when something is touched (a bottle turning, a book tipping), so the
  // shadow map is redrawn then and for a moment after, not every frame
  street.shadow.autoUpdate = false;
  street.shadow.needsUpdate = true;
  let shadowHot = 0;
  scene.add(street, street.target);
  // the wall round the window, for the sun's shadow only: the light comes in the shape of the panes
  const block0 = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });
  [[3, 6, -2.7, 1.5], [3, 6, 2.1, 1.5], [1.8, 3, -0.3, -0.65], [1.8, 3, -0.3, 3.65], [0.05, 1.3, -0.3, 1.5], [1.8, 0.04, -0.3, 1.78]].forEach(([w, h, x, y]) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.03), block0); m.position.set(x, y, -1.99); m.castShadow = true; scene.add(m); });
  RectAreaLightUniformsLib.init();
  const skyLight = new THREE.RectAreaLight("#9fcbe2", 4.6, 1.8, 1.3); // the window as one big soft light: the sheen on the wood is its reflection
  skyLight.position.set(-0.3, 1.5, -1.86);
  skyLight.lookAt(-0.3, 1.2, 2);
  scene.add(skyLight);
  scene.add(new THREE.HemisphereLight("#93b9ca", "#5b5450", 0.8));
  const attention = new THREE.SpotLight("#ffe7cc", 0, 4, 0.22, 1, 2);
  attention.position.set(1.2, 1.9, 1.2);
  scene.add(attention, attention.target);

  // contact shadows where furniture meets the floor
  [[1.6, -0.88, 1.0, 2.1, 0], [0.91, -1.58, 0.42, 0.42, 0], [-1.8, 0.02, 0.5, 0.82, 0], [-1.93, -1.28, 0.36, 1.1, 0], [-0.42, -0.32, 0.9, 0.55, 0.045]].forEach(([x, z, w, d, y]) => scene.add(contactShadow(x, y, z, w, d, { opacity: 0.6 }))); // the last is the table, on the tatami
  const artifacts = [];
  const add = a => { a.wordless = true; a.focus = new THREE.Vector3(); (a.hits || [a.hit]).forEach(h => (h.userData.id = a.id)); artifacts.push(a); return a; };
  // Everything in here is only for show: a click brings the camera in on it, with no words beside it.
  const shotAt = (target, from, fov = 38) => portrait => portrait
    ? { position: target.clone().add(from.clone().multiplyScalar(1.45)).add(V(0, 0.08, 0)), target: target.clone(), fov: fov + 10 }
    : { position: target.clone().add(from), target: target.clone(), fov };

  // ---- the bed against the right wall, head to the back wall: plain bedding, slept in
  const bedX = 1.6, bedZ = -0.88;
  const wood = scanned("walnut", { color: "#5a4639", rough: 0.8 });
  scene.add(box(0.96, 0.26, 2.05, wood, bedX, 0.13, bedZ));
  scene.add(box(0.96, 0.55, 0.05, wood, bedX, 0.42, -1.86)); // headboard
  const mattress = new THREE.Mesh(new RoundedBoxGeometry(0.92, 0.18, 1.98, 5, 0.06), scanned("linen", { color: "#c3c7c5", soft: true }));
  grainUV(mattress);
  mattress.position.set(bedX, 0.34, bedZ);
  scene.add(mattress);
  // the duvet: a sheet of cloth over the mattress, its top rumpled, its edges falling over the sides
  const duvetGeo = metres(new THREE.PlaneGeometry(1.12, 1.6, 120, 170), 1.12, 1.6);
  duvetGeo.rotateX(-Math.PI / 2);
  {
    const p = duvetGeo.attributes.position;
    const rnd = seeded(557);
    const folds = Array.from({ length: 5 }, () => ({ a: rnd() * 6.28, f: 4 + rnd() * 5, d: 0.004 + rnd() * 0.006, ph: rnd() * 6 }));
    // creases: long soft ridges lying mostly across the bed, gathered where it was pushed back,
    // each forking off at its own slight angle
    const creases = Array.from({ length: 46 }, (_, i) => {
      const near = i < 30, sag = (rnd() - 0.5) * 1.1;
      return { x: (rnd() - 0.5) * 0.85, z: near ? -0.25 + (rnd() - 0.5) * 0.75 : (rnd() - 0.5) * 1.5, a: sag + (rnd() < 0.25 ? 0.9 : 0), l: 0.12 + rnd() * 0.24, w: 0.011 + rnd() * 0.02, h: (0.005 + rnd() * 0.011) * (rnd() < 0.7 ? 1 : -0.7), bow: (rnd() - 0.5) * 1.2 };
    });
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), z = p.getZ(i);
      let y = 0.012;
      folds.forEach(o => (y += Math.sin((x * Math.cos(o.a) + z * Math.sin(o.a)) * o.f + o.ph) * o.d));
      creases.forEach(c => {
        const dx = x - c.x, dz = z - c.z, along = (dx * Math.cos(c.a) + dz * Math.sin(c.a)) / c.l;
        if (Math.abs(along) > 1.6) return;
        const across = (-dx * Math.sin(c.a) + dz * Math.cos(c.a) - c.bow * along * along * c.l * 0.4) / (c.w * (1 + 0.6 * Math.abs(along)));
        y += c.h * Math.exp(-across * across) * Math.exp(-Math.pow(along, 4));
      });
      y += 0.02 * Math.exp(-((x + 0.1) ** 2 + (z + 0.25) ** 2) / 0.12); // where it was pushed back and bunched
      y += 0.02 * Math.exp(-Math.pow((z + 0.72) / 0.045, 2)) - 0.05 * THREE.MathUtils.smoothstep(-z, 0.755, 0.8); // the turned edge by the pillows
      y = Math.max(y, -0.012); // never down through the mattress
      const over = Math.max(0, Math.abs(x) - 0.43); // past the mattress edge, it falls
      y -= over * over * 6 + over * (1.2 + 0.12 * Math.sin(z * 9 + x) + 0.06 * Math.sin(z * 23)); // to just over the edge of the frame, the hem uneven
      p.setXYZ(i, x - Math.sign(x) * over * 0.55, y, z);
    }
    duvetGeo.computeVertexNormals();
  }
  const duvet = new THREE.Mesh(duvetGeo, scanned("linen", { color: "#a9b3b6", side: THREE.DoubleSide }));
  duvet.material.defines.SOFT_CLOTH = "";
  duvet.position.set(bedX, 0.47, bedZ + 0.2);
  duvet.castShadow = duvet.receiveShadow = true;
  scene.add(duvet);
  // two pillows, plain ivory, soft and dented
  const pillowMat = scanned("linen", { color: "#c9cdca", soft: true });
  [[-0.2, 0.16, 0.05], [0.2, -0.12, -0.05]].forEach(([dx, ry, rz], i) => {
    const pillow = new THREE.Mesh(pillowGeometry(0.56, 0.38, 0.17, { seed: 3 + i * 2 }), pillowMat);
    pillow.position.set(bedX + dx * 0.95, 0.52 + i * 0.035, -1.63 + i * 0.04);
    pillow.rotation.set(0.2, ry, rz);
    pillow.castShadow = pillow.receiveShadow = true;
    scene.add(pillow);
  });

  // ---- the nightstand at the bed's head: the paper lamp, the fragrances, a dish of rings
  const nsX = 0.91, nsZ = -1.58, NS_Y = 0.56; // between the end of the sill and the bed
  scene.add(box(0.4, NS_Y, 0.4, wood, nsX, NS_Y / 2, nsZ));
  scene.add(box(0.34, 0.006, 0.005, new THREE.MeshStandardMaterial({ color: "#1c140e" }), nsX, 0.34, nsZ + 0.202, false));
  const lampShade = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.5, 24, 1, true), new THREE.MeshStandardMaterial({ color: "#f3e3c4", emissive: new THREE.Color("#ffb45c"), emissiveIntensity: 1.15, roughness: 1, side: THREE.DoubleSide }));
  lampShade.position.set(nsX - 0.08, NS_Y + 0.28, nsZ - 0.08);
  const lampBase = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.06, 0.03, 20), new THREE.MeshStandardMaterial({ color: "#2b2621", roughness: 0.4 }));
  lampBase.position.set(nsX - 0.08, NS_Y + 0.015, nsZ - 0.08);
  scene.add(lampShade, lampBase);
  const lamp = new THREE.PointLight("#ffb879", 3.4, 4, 1.7); // warm, and only as far as the bed: the window is the key
  lamp.position.set(nsX - 0.08, NS_Y + 0.32, nsZ - 0.02);
  scene.add(lamp);
  // the 100 ml at the back, the two 50 ml in front of it
  const spots = [{ x: nsX + 0.08, z: nsZ - 0.1, ry: 0.45 }, { x: nsX + 0.11, z: nsZ + 0.03, ry: 0.6 }, { x: nsX + 0.16, z: nsZ + 0.14, ry: 0.35 }]; // labels turned toward the room
  fragrances.slice(0, spots.length).forEach((data, i) => {
    const bottle = createBottle(data, i + 1);
    const s = spots[i];
    bottle.group.position.set(s.x, NS_Y, s.z);
    bottle.group.rotation.y = s.ry;
    bottle.group.traverse(o => { if (o.isMesh) o.castShadow = true; });
    scene.add(bottle.group);
    const hit = hitBox(0.07, bottle.height * 1.1, 0.07);
    hit.position.y = bottle.height / 2;
    bottle.group.add(hit);
    const a = add({
      id: data.id, stop: "rest", hit, object: bottle.group, data, bottle,
      caption: `Pick up ${data.name}`,
      restY: s.ry, spin: s.ry,
      examine: portrait => {
        const c = V(s.x, NS_Y + bottle.height * 0.5, s.z);
        return portrait
          ? { position: c.clone().add(V(-0.2, 0.06, 0.5)), target: c, fov: 30 }
          : { position: c.clone().add(V(-0.22, 0.03, 0.36)), target: c, fov: 28 };
      },
      leave: () => ({ position: V(s.x - 0.1, NS_Y + bottle.height * 0.5, s.z + 0.16), target: V(s.x, NS_Y + bottle.height * 0.5, s.z), fov: 24 }),
      drag: dx => { a.spin += dx * 0.012; },
      release: () => { const turns = Math.round((bottle.group.rotation.y - a.restY) / (Math.PI * 2)); a.spin = a.restY + turns * Math.PI * 2; },
    });
  });
  // rings, two small hoops, a chain, on a dark glazed dish so the silver shows
  const dish = new THREE.Group();
  dish.position.set(nsX - 0.1, NS_Y, nsZ + 0.11);
  dish.add(new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.04, 0.016, 28), new THREE.MeshPhysicalMaterial({ color: "#1d2a2c", roughness: 0.15, clearcoat: 1 })));
  const silver = new THREE.MeshStandardMaterial({ color: "#e4e4e0", metalness: 1, roughness: 0.14 });
  [[0.02, 0.014, 0.008, 0.3, 0.011, 0.003], [-0.018, 0.013, -0.014, 1.2, 0.01, 0.0025], [0.002, 0.016, 0.022, 2.1, 0.0105, 0.0036], [-0.028, 0.012, 0.014, 0.6, 0.007, 0.0011], [-0.02, 0.012, 0.028, 1.9, 0.007, 0.0011]].forEach(([x, y, z, r, R, t]) => {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(R, t, 10, 28), silver);
    ring.rotation.set(Math.PI / 2 - 0.25, 0, r);
    ring.position.set(x, y, z);
    dish.add(ring);
  });
  const chainPts = [];
  for (let i = 0; i < 16; i++) chainPts.push(V(Math.cos(i * 0.8) * 0.03 + 0.008, 0.011 + (i % 2) * 0.002, Math.sin(i * 0.8) * 0.025 - 0.004));
  dish.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(chainPts), 80, 0.0013, 5), silver));
  const dishHit = hitBox(0.14, 0.08, 0.14);
  dish.add(dishHit);
  scene.add(dish);

  // Polaroids taped to the wall above the bed's head, in the lamp's light. Put up one at a time, by hand:
  // [nudge x, nudge y (mm), tilt, how far the bottom stands off (mm), tape: tilt, slide (mm), length (mm)]
  const PW = 0.125, PH = 0.152, wallY = 1.5; // rows of 4, 5 and 4, centred on the bed
  const hung = [
    [-3, 4, -0.05, 5, -0.12, -6, 44], [2, -6, 0.035, 9, 0.2, 5, 38], [5, 2, -0.02, 4, 0.04, 0, 50], [-4, -3, 0.075, 11, 0.3, 9, 41],
    [4, -2, 0.045, 7, -0.25, -9, 46], [-3, 5, -0.03, 4, 0.1, 3, 40], [0, 0, 0.012, 6, -0.05, 0, 52], [5, -6, -0.065, 12, -0.32, -4, 37], [-2, 3, 0.03, 5, 0.16, 7, 45],
    [-5, -4, 0.02, 8, 0.08, -2, 43], [3, 3, -0.055, 5, -0.2, 6, 48], [-2, -5, 0.05, 10, 0.26, -7, 39], [4, 1, -0.025, 6, -0.09, 4, 47],
  ];
  const pins = [4, 5, 4].flatMap((n, row) => Array.from({ length: n }, (_, k) => [bedX + (k - (n - 1) / 2) * 0.145, wallY + (1 - row) * 0.176]));
  const polaroids = (C.photos?.items || []).slice(0, pins.length).map((item, i) => {
    const [nx, ny, tilt, off, tapeTilt, slide, long] = hung[i];
    const g = new THREE.Group();
    const print = new THREE.Mesh(curledSheet(PW, PH, { lift: off / 1000, bow: 0.0015 + (i % 3) * 0.0008, corner: i % 4 === 1 ? 0.007 : 0.002, side: i % 2 ? 1 : -1 }), polaroidMaterial(item.image, 40 + i));
    const strip = tapeStrip(i, long / 1000, 0.016);
    strip.position.set(slide / 1000, PH / 2 - 0.001, 0.0022);
    strip.rotation.z = tapeTilt;
    g.add(sheetShadow(PW, PH, { dx: 0.0045 + off * 0.0006, dy: 0.001 - off * 0.0002, opacity: Math.min(1, 0.85 + off * 0.015) }), print, strip); // the window and the lamp are both to its left
    g.position.set(pins[i][0] + nx / 1000, pins[i][1] + ny / 1000, -1.8985 + (i % 3) * 0.0004);
    g.userData.r = g.rotation.z = tilt;
    scene.add(g);
    return g;
  });
  const polaroidHit = hitBox(0.75, 0.53, 0.05);
  polaroidHit.position.set(bedX, wallY, -1.87);
  scene.add(polaroidHit);

  // posters taped up in a row on the left wall, over the crates and the television
  const POSTER_H = 0.6;
  const posters = (C.posters?.items || []).slice(0, 4).map((item, i) => {
    const g = new THREE.Group();
    const w = POSTER_H * (item.shape || 0.667);
    const map = loader.load(item.image);
    map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
    const mat = new THREE.MeshStandardMaterial({ map, emissiveMap: map, emissive: "#38332f", roughness: 0.48 }); // satin poster paper
    const sheet = new THREE.Mesh(curledSheet(w, POSTER_H, { lift: 0.002, bow: -0.002, ripple: 0.0035, seed: i + 1 }), mat); // held at the corners, slack between them
    sheet.position.z = 0.003;
    g.add(sheetShadow(w, POSTER_H, { dx: 0.006, dy: -0.006, opacity: 0.6 }), sheet);
    [[-1, 1], [1, 1], [-1, -1], [1, -1]].forEach(([sx, sy], k) => {
      const strip = tapeStrip(i + k, 0.05 + ((i * 3 + k * 5) % 4) * 0.004, 0.019);
      strip.position.set(sx * (w / 2 - 0.006), sy * (POSTER_H / 2 - 0.006), 0.0085);
      strip.rotation.z = -sx * sy * (0.62 + ((i * 2 + k * 3) % 5) * 0.07);
      g.add(strip);
    });
    const hit = hitBox(w, POSTER_H, 0.03);
    g.add(hit);
    g.position.set(-2.0985, 1.6 + [0, 0.015, -0.01, 0.01][i], -1.5 + i * 0.52);
    g.rotation.set(0, Math.PI / 2, 0);
    sheet.parent.rotateZ([0.008, -0.012, 0.01, -0.006][i]);
    scene.add(g);
    return { g, hit, item };
  });

  // ---- the left wall: crates of manga, covers out on top
  const crateWood = scanned("veneer", { color: "#a5825f" });
  const crate = (x, y, z) => {
    const g = new THREE.Group();
    const W = 0.32, H = 0.36, D = 0.52, t = 0.016; // open toward the room (+x)
    g.add(box(t, H, D, crateWood, -W / 2, 0, 0));
    g.add(box(W, t, D, crateWood, 0, -H / 2 + t / 2, 0));
    g.add(box(W, t, D, crateWood, 0, H / 2 - t / 2, 0));
    g.add(box(W, H, t, crateWood, 0, 0, -D / 2));
    g.add(box(W, H, t, crateWood, 0, 0, D / 2));
    g.position.set(x, y, z);
    scene.add(g);
    return g;
  };
  const crateX = -1.93;
  const crates = [[crateX, 0.18, -1.55], [crateX, 0.18, -1.0], [crateX, 0.55, -1.55], [crateX, 0.55, -1.0]].map(p => crate(...p));
  // books standing in the crates, spines out: a few colour variants, instanced
  const covers = ["#c43c2c", "#e8e1d2", "#1f2a3c", "#d8a63a", "#3f5f4a", "#7a2f43", "#2c6e8a", "#e07a3a"];
  const pagesMat = new THREE.MeshStandardMaterial({ color: "#ece5d3", roughness: 0.9 });
  const bookGeo = new THREE.BoxGeometry(0.128, 0.18, 0.017); // depth along x, spine on +x
  const slots = [];
  crates.forEach(c => { let z = c.position.z - 0.24; while (z < c.position.z + 0.23) { slots.push([c.position.x, c.position.y - 0.18 + 0.016 + 0.09, z + 0.009]); z += 0.018 + (rand() < 0.08 ? 0.03 : 0); } });
  covers.forEach((col, k) => {
    const mine = slots.filter((_, i) => i % covers.length === k);
    const spine = new THREE.MeshStandardMaterial({ map: spineTexture(col, 600 + k), roughness: 0.6 });
    const cover = new THREE.MeshStandardMaterial({ color: col, roughness: 0.6 });
    const inst = new THREE.InstancedMesh(bookGeo, [spine, pagesMat, pagesMat, pagesMat, cover, cover], mine.length);
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), sc = new THREE.Vector3(1, 1, 1);
    mine.forEach(([x, y, z], i) => { const h = 0.92 + rand() * 0.12; sc.set(1, h, 1); m4.compose(V(x + 0.01, y - (1 - h) * 0.09, z), q, sc); inst.setMatrixAt(i, m4); });
    inst.castShadow = inst.receiveShadow = true;
    scene.add(inst);
  });
  // three on top, facing out, leaning on the wall: the covers (real artwork when given)
  const items = (C.books?.items || []).slice(0, 3).map(i => (typeof i === "string" ? { title: i } : i));
  while (items.length < 3) items.push({ title: "" });
  const faceOut = items.map((item, i) => {
    const g = new THREE.Group();
    const col = covers[(i * 3 + 1) % covers.length];
    const coverMat = new THREE.MeshStandardMaterial({ map: coverTexture(item, col, 700 + i, shape => { b.scale.z = (0.182 * shape) / 0.128; }), roughness: 0.55 });
    if (item.cover) { coverMat.emissiveMap = coverMat.map; coverMat.emissive.set("#8c7c70"); } // lifted a little, so the art reads in the dim corner
    const b = new THREE.Mesh(new THREE.BoxGeometry(0.017, 0.182, 0.128), [coverMat, new THREE.MeshStandardMaterial({ color: col }), pagesMat, pagesMat, pagesMat, pagesMat]);
    b.castShadow = true;
    b.position.y = 0.091;
    g.add(b);
    g.position.set(crateX - 0.07, 0.73, -1.6 + i * 0.2);
    g.rotation.z = -0.12; // leaning back against the wall
    scene.add(g);
    return g;
  });
  const booksHit = hitBox(0.4, 0.95, 1.1);
  booksHit.position.set(crateX, 0.48, -1.28);
  scene.add(booksHit);

  // ---- the CRT on a low stand against the left wall, turned toward the room
  // a low TV cabinet: tapered legs, two doors with brass pulls, an open shelf of film cases
  const cab = new THREE.Group();
  cab.position.set(-1.8, 0, 0.02);
  cab.rotation.y = Math.PI / 2 - 0.45;
  const teak = scanned("walnut", { color: "#6b4f3d", rough: 0.75 });
  const CW = 0.78, CD = 0.42;
  cab.add(box(CW, 0.025, CD, teak, 0, 0.405, 0));                    // top
  cab.add(box(CW, 0.02, CD, teak, 0, 0.13, 0));                      // bottom
  [-1, 1].forEach(sd => cab.add(box(0.02, 0.29, CD, teak, sd * (CW / 2 - 0.01), 0.27, 0))); // sides
  cab.add(box(CW, 0.29, 0.015, teak, 0, 0.27, -CD / 2 + 0.008));    // back
  cab.add(box(0.015, 0.29, CD - 0.02, teak, 0.06, 0.27, 0));         // divider
  // doors on the left bay
  const door = box(0.4, 0.26, 0.015, teak, -0.165, 0.27, CD / 2 - 0.006);
  cab.add(door);
  cab.add(box(0.004, 0.24, 0.004, new THREE.MeshStandardMaterial({ color: "#2a1c10" }), -0.165, 0.27, CD / 2 + 0.002, false));
  [-0.19, -0.14].forEach(x => cab.add(box(0.012, 0.04, 0.012, new THREE.MeshStandardMaterial({ color: "#b8955e", metalness: 0.8, roughness: 0.35 }), x, 0.29, CD / 2 + 0.01, false)));
  // the open bay: film cases on their edges
  const caseCols = ["#1b1b1d", "#2a2c3a", "#3b2420", "#1e2a24", "#2b2b2b", "#4a3a2a"];
  for (let i = 0; i < 9; i++) cab.add(box(0.015, 0.19, 0.135, new THREE.MeshStandardMaterial({ color: caseCols[i % caseCols.length], roughness: 0.4 }), 0.09 + i * 0.019, 0.237, 0.04, true));
  // tapered legs
  [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([a, b]) => {
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.008, 0.13, 8), teak);
    leg.position.set(a * (CW / 2 - 0.05), 0.065, b * (CD / 2 - 0.05));
    leg.rotation.z = -a * 0.08; leg.rotation.x = b * 0.08;
    leg.castShadow = true;
    cab.add(leg);
  });
  scene.add(cab);
  const crt = new THREE.Group();
  crt.position.set(-1.8, 0.4175, 0.02);
  crt.rotation.y = Math.PI / 2 - 0.45;
  const crtBody = new THREE.Mesh(tvShell(), new THREE.MeshStandardMaterial({ color: "#2b2a28", roughness: 0.55 }));
  crtBody.position.y = 0.195;
  crt.add(...tvFront());
  crtBody.castShadow = true;
  // the picture: a drifting loop by default, or a still / clip named in collections.json
  const screenC = document.createElement("canvas");
  screenC.width = 160; screenC.height = 120;
  const screenTex = new THREE.CanvasTexture(screenC);
  screenTex.colorSpace = THREE.SRGBColorSpace;
  const screenMat = new THREE.MeshBasicMaterial({ map: screenTex, color: new THREE.Color(1.25, 1.25, 1.25) });
  const screen = new THREE.Mesh(tubeFace(), screenMat);
  screen.position.set(-0.02, 0.215, 0.2);
  const glass = new THREE.Mesh(tubeFace(), new THREE.MeshStandardMaterial({ color: "#0a1014", roughness: 0.34, transparent: true, opacity: 0.16, depthWrite: false }));
  glass.position.set(-0.02, 0.215, 0.202);
  crt.add(glass);
  crt.add(crtBody, screen);
  const tv = C.tv || { type: "loop" };
  let drawLoop = true;
  if (tv.type === "image" && tv.src) {
    loader.load(tv.src, t => { t.colorSpace = THREE.SRGBColorSpace; screenMat.map = t; screenMat.needsUpdate = true; drawLoop = false; });
  } else if (tv.type === "video" && tv.src) {
    const video = Object.assign(document.createElement("video"), { src: tv.src, muted: true, loop: true, playsInline: true, crossOrigin: "anonymous" });
    video.play().then(() => { const t = new THREE.VideoTexture(video); t.colorSpace = THREE.SRGBColorSpace; screenMat.map = t; screenMat.needsUpdate = true; drawLoop = false; }).catch(() => {});
  }
  const crtHit = hitBox(0.5, 0.42, 0.45);
  crtHit.position.y = 0.2;
  crt.add(crtHit);
  scene.add(crt);
  const crtGlow = new THREE.PointLight("#8fb6c8", 1.3, 2.8, 1.6);
  crtGlow.position.set(-1.45, 0.7, 0.25);
  scene.add(crtGlow);
  let channel = 0, screenT = 0;
  const channelColors = [["#2a4d6e", "#c98a4b"], ["#5b2a33", "#d9b37a"], ["#24453a", "#b9d1c2"]];
  function drawScreen(t) {
    const ctx = screenC.getContext("2d");
    const [a, b] = channelColors[channel % channelColors.length];
    const g = ctx.createLinearGradient(0, 0, 160, 120);
    const k = (Math.sin(t * 0.3) + 1) / 2;
    g.addColorStop(0, a); g.addColorStop(0.4 + k * 0.4, b); g.addColorStop(1, a);
    ctx.fillStyle = g; ctx.fillRect(0, 0, 160, 120);
    ctx.fillStyle = "rgba(0,0,0,0.22)";
    for (let y = 0; y < 120; y += 2) ctx.fillRect(0, y, 160, 1);
    for (let i = 0; i < 160; i++) { ctx.fillStyle = `rgba(255,255,255,${Math.random() * 0.12})`; ctx.fillRect(Math.random() * 160, Math.random() * 120, 1, 1); }
    screenTex.needsUpdate = true;
  }
  drawScreen(0);

  // ---- the clothes rail by the door: what's on it is in objects/wardrobe.js
  const RAIL = V(-1.8, 0, 1.36);
  const { group: wardrobe, garments } = createWardrobe({ length: 1.32, onHung: () => { street.shadow.needsUpdate = true; } });
  wardrobe.position.copy(RAIL);
  scene.add(wardrobe, contactShadow(RAIL.x, 0, RAIL.z, 0.42, 1.36, { opacity: 0.55 }));
  // a small spot from the ceiling by the door, aimed down at the hooks
  const hookSpot = new THREE.SpotLight("#f6e6d2", 18, 3.4, 0.85, 1, 1.5);
  hookSpot.position.set(-0.75, 2.5, 1.7);
  hookSpot.target.position.set(-1.8, 0.7, 1.2);
  scene.add(hookSpot, hookSpot.target);
  const railHit = hitBox(0.5, 1.6, 1.34);
  railHit.position.set(RAIL.x, 0.85, RAIL.z);
  scene.add(railHit);

  // ---- the low table on the rug: the MacBook open and asleep, a mug, a manga left open
  // two tatami mats laid side by side under the low table, edged in dark cloth
  const tatamiMat = scanned("tatami", { color: "#cfd0cc", relief: 1.2 });
  const heri = new THREE.MeshStandardMaterial({ color: "#3b4026", roughness: 0.9 });
  const tatamiSide = new THREE.MeshStandardMaterial({ color: "#9a9880", roughness: 0.9 });
  // one solid piece per mat: the edging is in its top texture and on its long sides, so no
  // separate border pieces share a face with it (that was the flickering edge)
  [-0.852, 0.052].forEach((x, i) => { // a 4 mm seam between them, as between real mats
    const mat = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.045, 1.8), [heri, heri, tatamiMat, tatamiSide, tatamiSide, tatamiSide]);
    { // its top wears one whole scanned mat, the cloth edging down both long sides
      const p = mat.geometry.attributes.position, uv = mat.geometry.attributes.uv;
      for (let k = 8; k < 12; k++) uv.setXY(k, p.getZ(k), p.getX(k) + 0.45 + i * 0.9);
    }
    mat.position.set(x, 0.0225 + i * 0.0004, -0.35 + i * 0.02);
    mat.receiveShadow = true;
    scene.add(mat);
  });
  const MAT_Y = 0.045; // things on the tatami sit this high
  const tableWood = scanned("veneer", { color: "#8f6f54", rough: 0.75 });
  const TX = -0.42, TZ = -0.32;
  scene.add(box(0.9, 0.035, 0.55, tableWood, TX, 0.36 + MAT_Y, TZ));
  [[-0.41, -0.23], [0.41, -0.23], [-0.41, 0.23], [0.41, 0.23]].forEach(([x, z]) => scene.add(box(0.04, 0.34, 0.04, tableWood, TX + x, 0.17 + MAT_Y, TZ + z)));
  const laptop = new THREE.Group();
  laptop.position.set(TX - 0.12, 0.378 + MAT_Y, TZ - 0.03);
  laptop.rotation.y = 0.4;
  const alu = new THREE.MeshStandardMaterial({ color: "#b4b6b6", metalness: 0.85, roughness: 0.32 });
  const shell = new THREE.Mesh(new RoundedBoxGeometry(0.31, 0.009, 0.215, 2, 0.004), alu);
  shell.position.y = 0.0045;
  shell.castShadow = shell.receiveShadow = true;
  laptop.add(shell);
  const deck = canvasTex(512, 356, ctx => {
    ctx.fillStyle = "#a9abab"; ctx.fillRect(0, 0, 512, 356);
    ctx.fillStyle = "#1e1f21"; ctx.fillRect(40, 26, 432, 176);
    ctx.fillStyle = "#2b2c2f";
    for (let r = 0; r < 6; r++) for (let c = 0; c < 14; c++) ctx.fillRect(46 + c * 30.5, 32 + r * 28.5, 26, 24);
    ctx.fillStyle = "#9c9e9e"; ctx.fillRect(150, 222, 212, 118);
  });
  const deckM = new THREE.Mesh(new THREE.PlaneGeometry(0.3, 0.208), new THREE.MeshStandardMaterial({ map: deck, roughness: 0.5, metalness: 0.4 }));
  deckM.rotation.x = -Math.PI / 2;
  deckM.position.y = 0.0092;
  laptop.add(deckM);
  const lid = new THREE.Group();
  lid.position.set(0, 0.009, -0.107);
  lid.rotation.x = -0.29;
  const lidWrap = new THREE.Group();
  lidWrap.rotation.x = Math.PI / 2;
  const lidShell = new THREE.Mesh(new RoundedBoxGeometry(0.31, 0.006, 0.21, 2, 0.003), alu);
  lidShell.position.set(0, 0, -0.105);
  lidWrap.add(lidShell);
  const lcdMat = new THREE.MeshBasicMaterial({ map: canvasTex(512, 340, ctx => {
    const g = ctx.createLinearGradient(0, 0, 512, 340);
    g.addColorStop(0, "#1c2a3a"); g.addColorStop(1, "#3a2a3a");
    ctx.fillStyle = g; ctx.fillRect(0, 0, 512, 340);
    ctx.fillStyle = "rgba(240,240,240,0.9)"; ctx.fillRect(0, 0, 512, 12);
    ctx.fillStyle = "rgba(18,20,24,0.92)"; ctx.fillRect(60, 50, 300, 210);
    ctx.fillStyle = "rgba(255,255,255,0.08)"; ctx.fillRect(60, 50, 300, 18);
    for (let i = 0; i < 12; i++) { ctx.fillStyle = ["#7fb3d5", "#e6b17a", "#c7c7c7", "#9fcf9f"][i % 4]; ctx.fillRect(76 + (i % 3) * 12, 82 + i * 14, 60 + ((i * 37) % 140), 5); }
  }), color: new THREE.Color(0.55, 0.55, 0.6) });
  const lcd = new THREE.Mesh(new THREE.PlaneGeometry(0.29, 0.19), lcdMat);
  lcd.position.set(0, 0.0036, -0.105);
  lcd.rotation.x = -Math.PI / 2;
  lidWrap.add(lcd);
  lid.add(lidWrap);
  laptop.add(lid);
  const laptopHit = hitBox(0.36, 0.26, 0.3);
  laptopHit.position.set(0, 0.1, -0.05);
  laptop.add(laptopHit);
  scene.add(laptop);
  const mug = new THREE.Mesh(new THREE.LatheGeometry([[0, 0], [0.032, 0], [0.036, 0.004], [0.0385, 0.03], [0.04, 0.086], [0.0392, 0.09], [0.0368, 0.0895], [0.036, 0.084], [0.0345, 0.012], [0, 0.009]].map(([x, y]) => new THREE.Vector2(x, y - 0.045)), 40), new THREE.MeshStandardMaterial({ color: "#2f3d3a", roughness: 0.28 }));
  mug.position.set(TX + 0.28, 0.423 + MAT_Y, TZ - 0.12);
  mug.castShadow = true;
  const handle = new THREE.Mesh(new THREE.TorusGeometry(0.024, 0.0052, 12, 28, Math.PI), mug.material);
  handle.scale.y = 1.15; handle.rotation.z = -Math.PI / 2; handle.position.x = 0.036;
  const coffee = new THREE.Mesh(new THREE.CircleGeometry(0.0355, 32).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: "#1c0f08", roughness: 0.1 }));
  coffee.position.y = 0.028;
  mug.add(handle, coffee); mug.rotation.y = -0.7;
  scene.add(mug);
  const openBook = new THREE.Group();
  const halfCover = new THREE.MeshStandardMaterial({ color: covers[6], roughness: 0.55 });
  [-1, 1].forEach(s => {
    const half = new THREE.Mesh(new THREE.BoxGeometry(0.128, 0.006, 0.182), [halfCover, halfCover, halfCover, pagesMat, halfCover, halfCover]);
    half.position.set(s * 0.062, 0.014, 0);
    half.rotation.z = -s * 0.16;
    half.castShadow = true;
    openBook.add(half);
  });
  openBook.position.set(TX + 0.2, 0.378 + MAT_Y, TZ + 0.12);
  openBook.rotation.y = -0.5;
  scene.add(openBook);
  // a floor cushion on the near side of the table
  const cushion = new THREE.Mesh(pillowGeometry(0.54, 0.54, 0.13, { seed: 4, tuft: 0.3 }), scanned("linen", { color: "#3f5d72", soft: true }));
  cushion.position.set(TX + 0.05, 0.055 + MAT_Y, TZ + 0.62);
  cushion.rotation.y = 0.2;
  cushion.castShadow = cushion.receiveShadow = true;
  scene.add(cushion);

  scene.traverse(o => { if (o.isMesh && ["veneer", "walnut"].includes(o.material.userData?.scan)) grainUV(o); });

  // ---- the volleyball on the floor by the bed
  const ball = new THREE.Mesh(moltenGeometry(0.105), moltenMaterial(pickQuality() === "low"));
  // come to rest with the name up and toward the door, a little askew
  ball.geometry.applyMatrix4(new THREE.Matrix4().makeRotationZ(-0.2).premultiply(new THREE.Matrix4().lookAt(V(-0.16, 0.4, 0.8), V(0, 0, 0), V(0, 1, 0))));
  ball.position.set(0.78, 0.105, 0.3);
  ball.castShadow = true;
  scene.add(contactShadow(0.78, 0, 0.3, 0.17, 0.17, { opacity: 0.9, round: true, spread: 1.7 }));
  scene.add(ball);

  // ---- the other artifacts
  add({
    id: "apt-books", stop: "rest", hits: [booksHit], object: faceOut[1], caption: "Look through the manga",
    examine: shotAt(V(-1.88, 0.76, -1.38), V(0.86, 0.12, 0.14), 40),
  });
  add({
    id: "apt-laptop", stop: "rest", hits: [laptopHit], object: laptop, caption: "The laptop",
    examine: shotAt(V(TX - 0.12, 0.47 + MAT_Y, TZ - 0.05), V(0.32, 0.26, 0.5), 38),
    panel: () => ({ actions: linkOr(site.links.github, "") ? [{ label: "GitHub", href: site.links.github }] : [] }),
  });
  add({
    id: "apt-crt", stop: "rest", hits: [crtHit], object: crt, caption: "Watch the television",
    examine: shotAt(V(-1.78, 0.62, 0.05), V(0.95, 0.08, 0.5), 36),
    onExamine: () => { channel++; },
  });
  add({
    id: "apt-jewelry", stop: "rest", hits: [dishHit], object: dish, caption: "Rings and chains",
    examine: shotAt(V(nsX - 0.1, NS_Y + 0.02, nsZ + 0.11), V(-0.16, 0.26, 0.26), 30),
  });
  add({
    id: "apt-photos", stop: "rest", hits: [polaroidHit], object: polaroids[2], caption: "Look at the Polaroids", aperture: 0.003,
    light: { from: V(0.72, 1.28, -1.0), angle: 0.95, power: 4.8 }, // from the lamp's side, across the paper
    examine: portrait => portrait
      ? { position: V(bedX, wallY, -0.62), target: V(bedX, wallY, -1.89), fov: 68 }
      : { position: V(bedX - 0.1, wallY - 0.02, -0.9), target: V(bedX, wallY, -1.89), fov: 41 },
  });
  posters.forEach(({ g, hit, item }) => add({
    id: `apt-poster-${item.id}`, stop: "rest", hit, object: g, caption: item.title,
    examine: shotAt(g.position.clone(), V(1.15, 0, 0.12), 36),
  }));
  add({
    id: "apt-volleyball", stop: "rest", hit: ball, object: ball, caption: "Pick up the volleyball",
    light: { from: V(0.1, 0.75, 1.15), angle: 0.5, power: 2.6 },
    examine: shotAt(V(0.78, 0.12, 0.3), V(-0.25, 0.3, 0.55), 36),
  });
  add({
    id: "apt-rail", stop: "rest", hits: [railHit], object: garments[6], caption: "The clothes rail", aperture: 0.004, // sharp from the hangers to the shoes
    examine: portrait => shotAt(V(-1.8, 0.86, 1.36), V(2.1, 0.42, portrait ? 0.3 : 0.5), portrait ? 52 : 46)(portrait),
  });
  artifacts.forEach(a => { if (!a.leave) a.leave = () => { const s = a.examine(false); return { ...s, position: s.position.clone().lerp(s.target, 0.3), fov: s.fov - 4 }; }; });
  const byId = id => artifacts.find(a => a.id === id);

  // hover: each thing answers a little, the way it would to a hand reaching for it
  const hover = new Map();
  const ease = (k, on, dt, rate = 7) => { const v = (hover.get(k) || 0) + ((on ? 1 : 0) - (hover.get(k) || 0)) * Math.min(1, dt * rate); hover.set(k, v); return v; };

  // ---- home from outside, and the lamp coming on as you get in
  const block = buildBuilding(scene, { reducedMotion });
  const homeLights = [[lamp, lamp.intensity], [hookSpot, hookSpot.intensity]];
  let home = 1, homeTo = 1, switchAt = -1;
  block.glow(1);
  const setHome = k => { homeLights.forEach(([l, base]) => (l.intensity = base * k)); lampShade.material.emissiveIntensity = 1.15 * k; block.glow(k); };

  const restFocusPoint = V(-0.3, 0.5, -0.6);
  return {
    artifacts,
    shots: {
      rest: { position: V(1.75, 1.9, 2.25), target: V(-0.45, 0.5, -0.85), fov: 56 },
      restPortrait: { position: V(1.4, 1.85, 2.3), target: V(0.25, 0.55, -0.95), fov: 74 },
    },
    // the match cut lands here, square on this window, before pulling back into the room
    portal: portrait => ({ ...windowShot(V(-0.3, 1.5, -1.96), V(0, 0, 1), 1.3, portrait), light: "headlights" }),
    // seen from the alley. "arrive": the window dark, then the lamp comes on; "leave": dark
    exterior: {
      shot: block.shot,
      setLit(on) { // from the alley the sun lies across the whole block, not just our window
        block.setLit(on);
        street.angle = on ? 0.8 : 0.3; street.intensity = on ? 3.2 : SUN_POWER;
        if (on) street.position.set(-5, 9, -20); else street.position.copy(sunAt);
        street.shadow.needsUpdate = true;
      },
      cue(kind) {
        if (kind === "arrive") { home = homeTo = 0; setHome(0); switchAt = reducedMotion ? 0 : 1.0; }
        if (kind === "leave") { home = homeTo = 0; setHome(0); switchAt = -1; }
      },
    },
    reset() { home = homeTo = 1; switchAt = -1; setHome(1); },
    restFocus: () => restFocusPoint,
    dof: { rest: 0.0, examine: 0.014 },
    look: { shade: 0.85, lift: 0.035, contrast: 0.36, saturation: 0.92, tone: 1.1, glow: 0.24, vignette: 0.34, shadowTint: [-0.004, 0.012, 0.02], highlightTint: [1.02, 1.0, 0.96] },
    lights: { attention },
    update(t, dt, held, hovered) {
      block.update(t);
      shadowHot = held?.bottle || hovered ? 1.2 : Math.max(0, shadowHot - dt);
      if (shadowHot > 0) street.shadow.needsUpdate = true;
      if (switchAt >= 0) { switchAt -= dt; if (switchAt < 0) homeTo = 1; }
      if (home !== homeTo) { home = homeTo > home ? Math.min(homeTo, home + dt / 0.12) : homeTo; setHome(home); } // a switch, not a fade
      artifacts.forEach(a => {
        if (a.bottle) {
          const g = a.bottle.group;
          g.rotation.y += (a.spin - g.rotation.y) * Math.min(1, dt * 5);
          g.position.y = NS_Y + ease(a, hovered === a, dt) * 0.006; // lifts a few millimetres
        }
        a.object.updateMatrixWorld();
        a.focus.setFromMatrixPosition(a.object.matrixWorld);
        if (a.bottle) a.focus.y += a.bottle.height * 0.5;
      });
      // the Polaroids stir, the front cover tips forward, the ball rolls a little, the laptop wakes, the coats sway
      const hp = ease("photos", hovered === byId("apt-photos"), dt, 4);
      polaroids.forEach((p, i) => (p.rotation.z = p.userData.r + Math.sin(t * 3 + i) * 0.03 * hp));
      const hb = ease("books", hovered === byId("apt-books"), dt);
      faceOut.forEach((b, i) => (b.rotation.z = -0.12 + hb * (i === 1 ? 0.14 : 0.05)));
      const hv = ease("ball", hovered === byId("apt-volleyball"), dt, 3);
      ball.position.x = 0.78 - hv * 0.03;
      ball.rotation.z = hv * 0.28;
      const hl = ease("laptop", hovered === byId("apt-laptop"), dt, 4);
      lcdMat.color.setRGB(0.55 + hl * 0.4, 0.55 + hl * 0.4, 0.6 + hl * 0.4);
      const hc = ease("coat", hovered === byId("apt-rail"), dt, 4);
      garments.forEach((g, i) => (g.rotation.z = Math.sin(t * 2 + i * 0.7) * 0.03 * hc));
      screenT += dt;
      if (drawLoop && screenT > 0.1) { screenT = 0; drawScreen(t); }
      crtGlow.intensity = reducedMotion ? 1.2 : 1.2 + Math.sin(t * 9) * 0.08 + Math.sin(t * 2.3) * 0.15;
      if (!reducedMotion) {
        curtains.forEach(c => c.userData.blow(t));
        dust.material.uniforms.time.value = t;
      }
    },
  };
}
