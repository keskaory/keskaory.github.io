// Selected Work, twenty to four in the afternoon. A small family pho shop: a formica table at the
// front window, red booths either side, low sun coming in under the awning. On the table a bowl of
// pho with green chopsticks across it, the herbs, the sauces, milk tea, and the menu. In the wall
// over the far booth, the kitchen pass: bowls stacked, a pot on the boil, somebody's orders clipped up.
// The menu holds the projects and experience.
//
// Coordinates: metres; the floor at y = 0, the table top at y = 0.74, the window wall at
// x = -1.13, the camera looking toward -x.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { RectAreaLightUniformsLib } from "three/addons/lights/RectAreaLightUniformsLib.js";
import { windowShot } from "../core/portal.js";
import { buildStreet, OPENING } from "./street.js";
import { createMenu } from "../objects/menu.js";
import { makeHandle, pose } from "../core/handling.js";
import { seeded } from "../objects/textures.js";
import { scanned, grainUV } from "../objects/scans.js";
import { ground, glazedTile } from "../objects/platform.js";
import { contactShadow } from "../objects/surface.js";
import { pho, herbPlate, sauces, tableware, milkTea, scallionOil, soupSpoon, steam } from "../objects/pho.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const TABLE_Y = 0.74, WIN = -1.13, SIDE = -1.02; // the table top; the window wall; the wall behind the far booth
const SUN = V(-Math.cos(0.61) * Math.cos(0.56), Math.sin(0.61), Math.cos(0.61) * Math.sin(0.56)); // toward the sun: over the roofs across the road

function cv(w, h) { const c = document.createElement("canvas"); c.width = w; c.height = h; return [c, c.getContext("2d")]; }
function tex(c, srgb = true) { const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; }

// formica: pale green with a fine woven print, duller where forty years of bowls have stood
function formica() {
  const S = 1024, [c, x] = cv(S, S), [r, rx] = cv(S, S), rand = seeded(403);
  x.fillStyle = "#92aa90"; x.fillRect(0, 0, S, S);
  for (let i = 0; i < 9000; i++) { x.strokeStyle = `rgba(${rand() < 0.5 ? "70,92,76" : "236,240,222"},${0.08 + rand() * 0.16})`; x.lineWidth = 1; const px = rand() * S, py = rand() * S, l = 4 + rand() * 13; x.beginPath(); x.moveTo(px, py); rand() < 0.5 ? x.lineTo(px + l, py) : x.lineTo(px, py + l); x.stroke(); }
  rx.fillStyle = "rgb(88,88,88)"; rx.fillRect(0, 0, S, S);
  for (let i = 0; i < 420; i++) { rx.strokeStyle = `rgba(150,150,150,${0.1 + rand() * 0.25})`; rx.lineWidth = 0.7 + rand(); const px = rand() * S, py = rand() * S, a = rand() * 6.28, l = 20 + rand() * 120; rx.beginPath(); rx.moveTo(px, py); rx.quadraticCurveTo(px + Math.cos(a) * l * 0.5 + 8, py + Math.sin(a) * l * 0.5, px + Math.cos(a) * l, py + Math.sin(a) * l); rx.stroke(); } // wiped ten thousand times
  const [m, n] = [tex(c), tex(r, false)]; [m, n].forEach(t => t.repeat.set(2, 2));
  return new THREE.MeshStandardMaterial({ map: m, roughnessMap: n, roughness: 1 });
}

// An upholstered cushion: rounded, stitched into pleats down its face, pressed in where people sit.
// Its face is +y for a seat (pleats run front to back) or the ±z side for a back (they run up and down).
function cushion(w, h, d, { face = "y", side = 1, pleats = 8, puff = 0.007, sag = 0, seed = 1 } = {}) {
  const nx = pleats * 10, g = new THREE.BoxGeometry(w, h, d, nx, 14, 14), p = g.attributes.position, uv = g.attributes.uv, n = g.attributes.normal, rand = seeded(seed);
  const r = Math.min(h, d) * 0.3, dent = Array.from({ length: 3 }, (_, i) => [(-0.3 + i * 0.3 + (rand() - 0.5) * 0.1) * w, 0.6 + rand() * 0.5]);
  const at = new THREE.Vector3(), core = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    at.fromBufferAttribute(p, i);
    uv.setXY(i, Math.abs(n.getX(i)) > 0.5 ? at.z : at.x, Math.abs(n.getY(i)) > 0.5 ? at.z : at.y);
    core.set(THREE.MathUtils.clamp(at.x, -w / 2 + r, w / 2 - r), THREE.MathUtils.clamp(at.y, -h / 2 + r, h / 2 - r), THREE.MathUtils.clamp(at.z, -d / 2 + r, d / 2 - r));
    const out = at.clone().sub(core).normalize(); if (out.lengthSq()) at.copy(core).addScaledVector(out, r);
    const u = (at.x / w + 0.5) * pleats, seam = Math.pow(Math.abs(Math.sin(u * Math.PI)), 0.55); // full between the seams, pinched at them
    const front = face === "y" ? THREE.MathUtils.smoothstep(at.y, -h * 0.1, h * 0.42) : THREE.MathUtils.smoothstep(at.z * side, -d * 0.1, d * 0.42);
    const bulge = front * (puff * (seam - 0.6) + 0.0012 * Math.sin(at.x * 71 + at.z * 53 + at.y * 47));
    let press = 0; dent.forEach(([x, k]) => { const a = face === "y" ? at.z / d * 1.8 : at.y / h * 1.8 + 0.3; press += k * Math.exp(-((at.x - x) ** 2) / 0.011 - a * a); });
    if (face === "y") at.y += bulge - sag * press * front; else at.z += side * (bulge - sag * press * front);
    p.setXYZ(i, at.x, at.y, at.z);
  }
  g.computeVertexNormals();
  // the box's six sheets meet at the edges: give points that coincide one shared normal
  const sum = new Map(), key = i => `${Math.round(p.getX(i) * 2e4)},${Math.round(p.getY(i) * 2e4)},${Math.round(p.getZ(i) * 2e4)}`;
  for (let i = 0; i < p.count; i++) { const k = key(i), s = sum.get(k) || sum.set(k, [0, 0, 0]).get(k); s[0] += n.getX(i); s[1] += n.getY(i); s[2] += n.getZ(i); }
  for (let i = 0; i < p.count; i++) { const s = sum.get(key(i)), l = Math.hypot(...s) || 1; n.setXYZ(i, s[0] / l, s[1] / l, s[2] / l); }
  return g;
}

function clockFace() {
  const [c, x] = cv(256, 256); x.fillStyle = "#e9e2d0"; x.fillRect(0, 0, 256, 256); x.translate(128, 128);
  x.fillStyle = "#2a2622"; x.font = '600 26px "Helvetica Neue", Arial, sans-serif'; x.textAlign = "center"; x.textBaseline = "middle";
  for (let i = 1; i <= 12; i++) { const a = i / 12 * Math.PI * 2; x.fillText(String(i), Math.sin(a) * 88, -Math.cos(a) * 88); }
  for (let i = 0; i < 60; i++) { x.save(); x.rotate(i / 60 * Math.PI * 2); x.fillRect(-1, -114, 2, i % 5 ? 6 : 10); x.restore(); }
  [[58, 7, (3 + 40 / 60) / 12], [84, 4.5, 40 / 60]].forEach(([l, w, k]) => { x.save(); x.rotate(k * Math.PI * 2); x.fillRect(-w / 2, -l, w, l + 14); x.restore(); });
  x.fillStyle = "#a8322a"; x.save(); x.rotate(0.9); x.fillRect(-1, -92, 2, 112); x.restore(); x.beginPath(); x.arc(0, 0, 5, 0, 7); x.fill();
  return tex(c);
}
// a tear-off calendar, one page a day, the pad thick or thin with the time of year
function calendar() {
  const [c, x] = cv(160, 240); x.fillStyle = "#efe8d8"; x.fillRect(0, 0, 160, 240); x.fillStyle = "#b02d22"; x.fillRect(0, 0, 160, 34);
  x.textAlign = "center"; x.font = '700 104px "Barlow Condensed", Arial, sans-serif'; x.fillText("21", 80, 150); x.fillStyle = "rgba(50,40,34,0.6)"; [178, 192, 206].forEach((y, i) => x.fillRect(30 + i * 8, y, 100 - i * 16, 5));
  return tex(c);
}
function drinksFridge() {
  const [c, x] = cv(256, 512), rand = seeded(419); x.fillStyle = "#dfeae6"; x.fillRect(0, 0, 256, 512);
  for (let s = 0; s < 5; s++) { const y = 96 + s * 98; for (let px = 14; px < 236; px += 22) { const h = 52 + rand() * 18, col = ["#b3372a", "#3c7a4a", "#d9a23a", "#e6e2d2", "#5a3a26", "#3a6f8c"][Math.floor(px / 66 + s * 2) % 6]; x.fillStyle = col; x.beginPath(); x.roundRect(px, y - h, 17, h, 6); x.fill(); x.fillRect(px + 5, y - h - 13, 7, 16); x.fillStyle = "#e8e2d0"; x.fillRect(px, y - h * 0.62, 17, h * 0.3); x.fillStyle = "rgba(255,255,255,0.35)"; x.fillRect(px + 3, y - h + 4, 3, h - 8); } x.fillStyle = "#8f9a96"; x.fillRect(0, y, 256, 5); }
  return tex(c);
}

export function buildRestaurant(scene, content, { reducedMotion = false } = {}) {
  scene.background = new THREE.Color("#cfd8d2");
  RectAreaLightUniformsLib.init();
  const add = (m, x, y, z, cast = true) => { m.position.set(x, y, z); m.castShadow = cast; m.receiveShadow = true; if (m.material.userData?.scan) grainUV(m); scene.add(m); return m; };
  const box = (w, h, d, mat, x, y, z, cast) => add(new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat), x, y, z, cast);
  const round = (w, h, d, r, mat, x, y, z, cast) => add(new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 3, r), mat), x, y, z, cast);
  // a flat piece of wall with its picture in metres; `turn` about y
  const sheet = (w, h, mat, x, y, z, turn = 0, per = [1, 1]) => { const m = add(new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat), x, y, z, false), u = m.geometry.attributes.uv; for (let i = 0; i < u.count; i++) u.setXY(i, u.getX(i) * w / per[0], u.getY(i) * h / per[1]); m.rotation.y = turn; return m; };

  const PASS = { x0: -0.5, x1: 0.62, y0: 1.27, y1: 1.93 }, EAST = 3.4, NORTH = 3.4; // the kitchen pass; the far walls
  // ---- the room: cream tile to shoulder height, jade paint over it, a red line between
  const tile = glazedTile([44, 26, 86]), T = [1.2, 0.375], jade = scanned("plaster", { color: "#5c8a75", relief: 0.8 }), RAIL = 1.13;
  const steel = new THREE.MeshStandardMaterial({ color: "#b4b7b3", metalness: 0.92, roughness: 0.32 }), wood = scanned("walnut", { color: "#6b4630", rough: 0.85 }), red = new THREE.MeshStandardMaterial({ color: "#8c2f22", roughness: 0.5 });
  scene.add(ground(EAST - WIN, 4.42, scanned("concrete", { exact: true, color: "#7d6350", rough: 0.8 }), (EAST + WIN) / 2, 0, 1.19));
  sheet(EAST - WIN, RAIL, tile, (EAST + WIN) / 2, RAIL / 2, SIDE, 0, T);
  const rect = (S, a, b, c, d) => { const s = new S(); s.moveTo(a, c); s.lineTo(b, c); s.lineTo(b, d); s.lineTo(a, d); s.closePath(); return s; };
  const wall = rect(THREE.Shape, WIN, EAST, RAIL, 2.75); wall.holes.push(rect(THREE.Path, PASS.x0, PASS.x1, PASS.y0, PASS.y1));
  const cut = new THREE.Mesh(new THREE.ShapeGeometry(wall), jade); cut.position.z = SIDE; cut.receiveShadow = true; scene.add(cut);
  box(EAST - WIN, 0.035, 0.018, red, (EAST + WIN) / 2, RAIL, SIDE + 0.006, false);
  sheet(4.5, OPENING.y0, tile, WIN + 0.003, OPENING.y0 / 2, 1.2, Math.PI / 2, T);
  [[-1.02, -OPENING.z, 0.9, 2.75], [OPENING.z, 1.2, 0.9, 2.75], [2.24, 3.4, 0.9, 2.75], [-OPENING.z, 2.24, OPENING.y1, 2.75]].forEach(([a, b, c, d]) => sheet(b - a, d - c, jade, WIN + 0.003, (c + d) / 2, (a + b) / 2, Math.PI / 2));
  // the far end of the room, only seen from the street: more of the same wall, the drinks fridge
  sheet(5, RAIL, tile, EAST, RAIL / 2, 1.4, -Math.PI / 2, T); sheet(5, 1.7, jade, EAST, RAIL + 0.85, 1.4, -Math.PI / 2);
  sheet(EAST - WIN, 2.75, jade, (EAST + WIN) / 2, 1.375, NORTH, Math.PI);
  box(0.6, 1.9, 0.75, new THREE.MeshStandardMaterial({ color: "#c9ccc6", roughness: 0.5 }), 3.05, 0.95, 1.9);
  const fridge = sheet(0.66, 1.6, new THREE.MeshBasicMaterial({ map: drinksFridge(), color: new THREE.Color(0.95, 1, 0.98) }), 2.745, 1.0, 1.9, -Math.PI / 2, [0.66, 1.6]); fridge.receiveShadow = false;
  box(EAST - WIN, 0.12, 4.42, new THREE.MeshStandardMaterial({ color: "#b9b4a4", roughness: 0.95 }), (EAST + WIN) / 2, 2.81, 1.19); // the ceiling, two strip lights on it
  [0.6, 2.2].forEach(z => { box(1.2, 0.05, 0.12, steel, 1.0, 2.72, z, false); box(1.16, 0.02, 0.05, new THREE.MeshBasicMaterial({ color: new THREE.Color(1.6, 1.75, 1.6) }), 1.0, 2.69, z, false); });
  // the window's ledge inside
  round(0.13, 0.028, OPENING.z * 2 + 0.06, 0.006, wood, WIN + 0.05, OPENING.y0 - 0.008, 0);

  // ---- the kitchen pass, and as much of the kitchen as you see through it
  const { x0, x1, y0, y1 } = PASS, pm = (x0 + x1) / 2, pw = x1 - x0;
  [[pw + 0.08, 0.04, pm, y1 + 0.02], [pw + 0.08, 0.04, pm, y0 - 0.02]].forEach(([w, h, x, y]) => box(w, h, 0.17, steel, x, y, SIDE - 0.06)); [x0 - 0.02, x1 + 0.02].forEach(x => box(0.04, y1 - y0, 0.17, steel, x, (y0 + y1) / 2, SIDE - 0.06));
  round(pw + 0.1, 0.022, 0.34, 0.005, steel, pm, y0 + 0.005, SIDE - 0.04);
  const whiteTile = glazedTile([60, 8, 70]);
  sheet(2.62, 2.6, whiteTile, 0.21, 1.4, -2.75, 0, T); sheet(1.7, 2.6, whiteTile, -1.1, 1.4, -1.9, Math.PI / 2, T); sheet(1.7, 2.6, whiteTile, x1 + 0.9, 1.4, -1.9, -Math.PI / 2, T);
  box(2.6, 0.05, 1.7, steel, 0.21, 2.55, -1.95, false); box(2.5, 0.9, 0.6, steel, 0.16, 0.62, -2.4);
  const china = new THREE.MeshPhysicalMaterial({ color: "#ece8de", roughness: 0.3, clearcoat: 0.6, clearcoatRoughness: 0.1, side: THREE.DoubleSide });
  const plainBowl = new THREE.LatheGeometry([[0, 0.004], [0.046, 0.004], [0.048, 0], [0.052, 0.008], [0.09, 0.042], [0.111, 0.082], [0.1165, 0.0955], [0.1135, 0.0965], [0.1, 0.066], [0.07, 0.03], [0, 0.02]].map(([a, b]) => new THREE.Vector2(a, b)), 40);
  const stacks = new THREE.InstancedMesh(plainBowl, china, 15), m4 = new THREE.Matrix4(); let k = 0;
  [[x0 + 0.17, 7], [x0 + 0.43, 5], [x1 - 0.16, 3]].forEach(([x, n], s) => { for (let i = 0; i < n; i++) stacks.setMatrixAt(k++, m4.makeTranslation(x + Math.sin(i * 7 + s) * 0.002, y0 + 0.016 + i * 0.0235, SIDE - 0.05 + Math.cos(i * 5) * 0.002)); });
  stacks.castShadow = stacks.receiveShadow = true; scene.add(stacks);
  const pot = new THREE.MeshStandardMaterial({ color: "#a9aca8", metalness: 0.9, roughness: 0.38, side: THREE.DoubleSide });
  [[0.02, 0.24, 0.42], [0.62, 0.18, 0.3]].forEach(([x, r, h]) => { add(new THREE.Mesh(new THREE.CylinderGeometry(r, r, h, 40, 1, true), pot), x, 1.07 + h / 2, -2.38); const lip = add(new THREE.Mesh(new THREE.TorusGeometry(r, 0.008, 8, 40), pot), x, 1.07 + h, -2.38); lip.rotation.x = Math.PI / 2; [-1, 1].forEach(s => { const e = add(new THREE.Mesh(new THREE.TorusGeometry(0.05, 0.007, 6, 14, Math.PI), pot), x + s * r, 1.07 + h * 0.8, -2.38); e.rotation.set(Math.PI / 2, 0, -s * Math.PI / 2); }); });
  const boil = steam(1.1, 1.0, 0.42); boil.position.set(0.05, 1.95, -2.2); scene.add(boil);
  const rail = add(new THREE.Mesh(new THREE.CylinderGeometry(0.007, 0.007, 1.6, 8), steel), pm, 2.0, -2.6); rail.rotation.z = Math.PI / 2;
  const hung = []; [-0.45, -0.3, 0.32, 0.45].forEach((x, i) => { const l = new THREE.Group(), stem = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.26, 6), steel), scoop = new THREE.Mesh(new THREE.SphereGeometry(0.045, 16, 8, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), pot); stem.position.y = -0.14; scoop.position.set(0, -0.26, 0.03); l.add(stem, scoop); l.position.set(pm + x, 2.0, -2.58); l.userData.k = i; scene.add(l); hung.push(l); });
  // orders clipped along the top
  const slip = new THREE.MeshStandardMaterial({ color: "#ece3c4", roughness: 0.9, side: THREE.DoubleSide }), slips = [0.16, 0.27, 0.4].map((d, i) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(0.075, 0.13), slip); m.geometry.translate(0, -0.065, 0); m.position.set(x1 - d - 0.12, y1 + 0.004, SIDE + 0.034 + i * 0.001); m.castShadow = true; scene.add(m); return m; });
  box(0.5, 0.022, 0.012, steel, x1 - 0.38, y1 + 0.004, SIDE + 0.03);
  const stove = new THREE.PointLight("#ffd2a0", 3.4, 3.2, 1.7); stove.position.set(pm + 0.1, 2.3, -1.75); scene.add(stove);

  // on the wall between the window and the pass: the clock, and by the pass the calendar
  const clock = add(new THREE.Mesh(new THREE.CircleGeometry(0.115, 40), new THREE.MeshPhysicalMaterial({ map: clockFace(), roughness: 0.5, clearcoat: 0.8, clearcoatRoughness: 0.05 })), -0.83, 1.86, SIDE + 0.026, false);
  const rim = add(new THREE.Mesh(new THREE.TorusGeometry(0.119, 0.011, 10, 48), red), -0.83, 1.86, SIDE + 0.02); clock.renderOrder = 0; rim.scale.z = 1.6;
  const pad = [red, red, red, red, new THREE.MeshStandardMaterial({ map: calendar(), roughness: 0.9 }), red]; const cal = new THREE.Mesh(new THREE.BoxGeometry(0.13, 0.195, 0.016), pad); cal.position.set(-0.83, 1.33, SIDE + 0.011); cal.castShadow = cal.receiveShadow = true; scene.add(cal);

  // ---- the table: formica with a ribbed steel edge, on one steel leg
  const TX = -0.545, TW = 0.95, TD = 0.66;
  const top = round(TW - 0.006, 0.034, TD - 0.006, 0.004, formica(), TX, TABLE_Y - 0.017, 0); grainUV(top);
  const rib = steel.clone(); { const [c, x] = cv(8, 64); x.fillStyle = "#808080"; x.fillRect(0, 0, 8, 64); for (let i = 0; i < 4; i++) { const g = x.createLinearGradient(0, i * 16, 0, i * 16 + 16); g.addColorStop(0, "#202020"); g.addColorStop(0.5, "#ffffff"); g.addColorStop(1, "#202020"); x.fillStyle = g; x.fillRect(0, i * 16, 8, 16); } rib.bumpMap = tex(c, false); rib.bumpScale = 1.2; }
  round(TW, 0.03, TD, 0.005, rib, TX, TABLE_Y - 0.0185, 0);
  const leg = add(new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, TABLE_Y - 0.03, 20), steel), TX, (TABLE_Y - 0.03) / 2, 0); leg.receiveShadow = true; add(new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.23, 0.03, 32), new THREE.MeshStandardMaterial({ color: "#3a3b39", metalness: 0.6, roughness: 0.6 })), TX, 0.015, 0);

  // ---- the booths: red vinyl in pleats, oiled wood round it
  const vinyl = scanned("booth", { color: "#ffb3a6", relief: 0.7, rough: 1.05 }), BW = 1.06, BX = -0.53;
  [-1, 1].forEach(s => {
    const z = s * 0.65, seat = new THREE.Mesh(cushion(BW, 0.13, 0.46, { sag: 0.014, seed: 31 + s }), vinyl), back = new THREE.Mesh(cushion(BW, 0.6, 0.11, { face: "z", side: -s, puff: 0.009, sag: 0.01, seed: 51 + s }), vinyl);
    seat.position.set(BX, 0.44, z); seat.castShadow = seat.receiveShadow = true; scene.add(seat);
    back.position.set(BX, 0.8, z + s * 0.225); back.rotation.x = s * 0.09; back.castShadow = back.receiveShadow = true; scene.add(back);
    round(BW + 0.07, 0.045, 0.085, 0.012, wood, BX + 0.012, 1.118, z + s * 0.262); round(BW, 0.37, 0.4, 0.006, wood, BX, 0.19, z + s * 0.02);
    round(0.03, 1.1, 0.12, 0.01, wood, 0.018, 0.55, z + s * 0.262); round(0.03, 0.46, 0.46, 0.01, wood, 0.018, 0.23, z); // the end panels
    scene.add(contactShadow(BX, 0, z, BW, 0.48, { opacity: 0.8 }));
  });

  // ---- on the table
  const place = (o, x, z, turn = 0) => { o.position.set(x, TABLE_Y, z); o.rotation.y = turn; scene.add(o); return o; };
  place(pho(), -0.56, 0.03, 0.25); place(herbPlate(), -0.76, 0.215, 0.5); place(sauces(), -0.89, -0.2, Math.PI / 2 - 0.08); place(tableware(), -0.955, 0.06, 0.06);
  place(milkTea(), -0.42, -0.19, -0.75); place(scallionOil(), -0.665, -0.205); place(soupSpoon(), -0.51, 0.2, 0.95);
  // soft contact shadows where things stand
  const under = (x, z, w, d, o = 0.55, round = true) => { const m = contactShadow(x, TABLE_Y - 0.0012, z, w, d, { opacity: o, round }); scene.add(m); return m; };
  under(-0.56, 0.03, 0.17, 0.17, 0.7); under(-0.42, -0.19, 0.16, 0.16); under(-0.89, -0.2, 0.17, 0.2, 0.6, false); under(-0.76, 0.215, 0.2, 0.17, 0.5); under(-0.665, -0.205, 0.08, 0.08); under(-0.955, 0.04, 0.07, 0.12, 0.6, false);
  const wisp = steam(0.42, 0.62, 0.5); wisp.position.set(-0.57, TABLE_Y + 0.37, 0.03); scene.add(wisp);
  const warm = steam(0.16, 0.24, 0.22); warm.position.set(-0.42, TABLE_Y + 0.185, -0.19); scene.add(warm);
  [wisp, warm, boil].forEach(m => m.lookAt(0.72, m.position.y, 0.44)); // to face you

  // ---- the menu, lying closed at the near end of the table, away from the food
  const menu = createMenu(content);
  scene.add(menu.group);
  const resting = pose(-0.255, TABLE_Y, 0.125, 0, 0.97, 0); // set down at an angle, its cover the right way up from where you stand
  const menuShadow = under(-0.255, 0.125, 0.27, 0.27, 0.5, false);
  // held up in front of you, facing you, tipped back a little as a menu is when you read it
  const tilt = 0.16;
  const heldBasis = new THREE.Matrix4().makeBasis(V(0, 0, -1), V(Math.cos(tilt), Math.sin(tilt), 0), V(Math.sin(tilt), -Math.cos(tilt), 0));
  const held = { position: V(-0.2, 1.12, 0.0), rotation: new THREE.Euler().setFromRotationMatrix(heldBasis) };
  // Picked up the way a hand takes it: the far edge tips up off the formica, hinged on the near
  // edge, then it lifts clear and turns to you, the tip easing out as it goes. Put down, it
  // comes back to the table and the far edge settles last.
  const LEAD = 0.22, TIP = 0.32;
  let pickTip = 0;
  const menuHandle = makeHandle(menu.group, {
    home: resting, held, duration: 1.0, lead: LEAD,
    lift: 0.1, // straight up off the table first, then toward you; the food is never in its path
    extra: (k, p) => {
      const up = THREE.MathUtils.smoothstep(p, 0, LEAD);       // tipping up, in place
      const out = 1 - THREE.MathUtils.smoothstep(k, 0.05, 0.55); // easing flat again in the air
      pickTip = TIP * up * out;
      menu.setOpen(k > 0.72); // it opens as it reaches you
    },
  });
  menu.hits[0].userData.id = "magazine";
  menu.left.userData.id = "magazine:prev";
  menu.right.userData.id = "magazine:next";

  // ---- an enamel lamp over the table, left on
  const enamel = new THREE.MeshPhysicalMaterial({ color: "#2f6a4e", roughness: 0.3, clearcoat: 0.6, side: THREE.DoubleSide });
  add(new THREE.Mesh(new THREE.LatheGeometry([[0.022, 0.14], [0.03, 0.12], [0.06, 0.1], [0.12, 0.05], [0.165, 0]].map(([a, b]) => new THREE.Vector2(a, b)), 40), enamel), TX, 1.98, 0);
  add(new THREE.Mesh(new THREE.SphereGeometry(0.032, 16, 10), new THREE.MeshBasicMaterial({ color: new THREE.Color("#ffd9a0").multiplyScalar(2.2) })), TX, 2.0, 0, false);
  add(new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.65, 6), new THREE.MeshStandardMaterial({ color: "#1a1a1a" })), TX, 2.44, 0, false);

  // ---- light: the sun under the awning, the sky through the glass, what bounces round the room
  const sun = new THREE.DirectionalLight("#ffce94", 5.4);
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.004; sun.shadow.radius = 3; sun.shadow.autoUpdate = false;
  scene.add(sun, sun.target);
  // the shadow map covers the table and booths from inside, the whole shopfront from the street
  const aim = (at, half) => { sun.target.position.copy(at); sun.position.copy(at).addScaledVector(SUN, 9); const c = sun.shadow.camera; c.left = c.bottom = -half; c.right = c.top = half; c.near = 0.5; c.far = 20; c.updateProjectionMatrix(); sun.shadow.needsUpdate = true; };
  const sky = new THREE.RectAreaLight("#c6d8dc", 2.0, OPENING.z * 2, OPENING.y1 - OPENING.y0);
  sky.position.set(WIN + 0.03, (OPENING.y0 + OPENING.y1) / 2, 0); sky.lookAt(3, 1.0, 0); scene.add(sky);
  const bounce = new THREE.HemisphereLight("#dfe0d2", "#a89c88", 1.25); scene.add(bounce);
  const attention = new THREE.SpotLight("#ffe7cc", 0, 3, 0.2, 1, 2);
  attention.position.set(0.3, 1.6, 0.5);
  scene.add(attention, attention.target);

  const outside = buildStreet(scene, { reducedMotion });
  const setLit = on => { // your eye opens up indoors: the same sun reads softer from out in the street
    outside.setOutside(on);
    sun.intensity = on ? 4.6 : 7.5; bounce.intensity = on ? 1.5 : 1.0; bounce.color.set(on ? "#cfe0ea" : "#dfe0d2");
    on ? aim(V(-2.2, 1.2, 0.3), 5.2) : aim(V(-0.5, 0.95, -0.1), 1.75);
  };
  setLit(false);

  // ---- the menu is the one thing to pick up here
  // Close enough to read: the open menu (42 x 30 cm) framed to fill as much of the screen as fits,
  // whatever its shape, sitting a little high so the reading bar underneath doesn't cover it.
  const readShot = portrait => {
    const fov = portrait ? 58 : 38;
    const k = 2 * Math.tan(THREE.MathUtils.degToRad(fov / 2)), aspect = innerWidth / innerHeight;
    const d = Math.max(0.3 / (0.8 * k), 0.43 / (0.94 * k * aspect)); // fit the height (80%) and the width (94%)
    const drop = d * k * (portrait ? 0.1 : 0.07);                     // look a touch below the middle: the menu rides up
    return { side: "reader", position: V(held.position.x + d, held.position.y - drop * 0.3, 0.0), target: V(held.position.x, held.position.y - drop, 0.0), fov };
  };
  const menuArtifact = {
    id: "magazine", stop: "rest", hits: [menu.hits[0]], object: menu.group, handle: menuHandle,
    caption: "Browse my work",
    reader: menu,
    examine: readShot,
    leave: () => ({ position: V(0.45, 1.24, 0.2), target: V(-0.8, 1.0, -0.14), fov: 42 }),
    onExamine: () => {},
    release: () => {},
    panel: () => ({}),
    focus: new THREE.Vector3(),
  };

  let hoverTip = 0, was = -1;
  const restFocusPoint = V(-0.55, TABLE_Y + 0.06, 0.0);
  return {
    artifacts: [menuArtifact],
    magazine: menu,
    surroundings: { kind: "shop", power: 0.7 },
    look: { shade: 0.85, lift: 0.028, contrast: 0.5, saturation: 1.08, tone: 1.12, glow: 0.12, vignette: 0.32, shadowTint: [0.0, 0.008, 0.012], highlightTint: [1.03, 1.0, 0.95] },
    shots: {
      rest: { position: V(0.65, 1.35, 0.41), target: V(-0.8, 0.945, -0.13), fov: 43 },
      restPortrait: { position: V(0.86, 1.46, 0.3), target: V(-0.6, 0.88, -0.05), fov: 56 },
    },
    // scene changes pass through the window: arriving, the cut lands square on it and the camera
    // comes down onto the table; leaving, it lifts off the table back to it
    portal: portrait => ({ ...windowShot(V(-1.185, (OPENING.y0 + OPENING.y1) / 2, 0), V(1, 0, 0), OPENING.y1 - OPENING.y0, portrait), light: "sun" }),
    exitCue(seconds) { outside.passCar(seconds); },
    // seen from across the street, arriving or leaving: a car goes by
    exterior: { shot: outside.shot, setLit, cue: kind => outside.passCar(kind === "inside" ? 2.5 : 0) },
    restFocus: () => restFocusPoint,
    dof: { rest: 0.0, examine: 0.022 },
    lights: { attention },
    update(t, dt, held, hovered) {
      outside.update(t, dt);
      menuHandle.update(dt, held === menuArtifact, reducedMotion);
      // pointed at, it tips forward out of its place, as if about to be taken
      hoverTip += ((hovered === menuArtifact && menuHandle.progress === 0 ? 1 : 0) - hoverTip) * Math.min(1, dt * 7);
      menu.tip.rotation.x = Math.max(hoverTip * 0.12, pickTip); // the far edge lifts off the table, as a hand would start to
      const now = menuHandle.progress + menu.tip.rotation.x; if (Math.abs(now - was) > 1e-4) { was = now; sun.shadow.needsUpdate = true; }
      // the shadow stays while the near edge is still down, thins as the far edge lifts, then goes
      const off = Math.max(0, menuHandle.progress - LEAD) / (1 - LEAD);
      menuShadow.material.opacity = 0.5 * (1 - pickTip * 0.6) * (1 - Math.min(1, off * 3));
      menu.group.updateMatrixWorld();
      menuArtifact.focus.setFromMatrixPosition(menu.group.matrixWorld);
      menu.update(dt);
      const st = reducedMotion ? 3 : t;
      [wisp, warm, boil].forEach((m, i) => { m.material.uniforms.time.value = st * (i === 1 ? 0.7 : 1) + i * 7; });
      wisp.visible = warm.visible = menuHandle.progress < 0.3;
      if (!reducedMotion) {
        hung.forEach(l => { l.rotation.x = Math.sin(t * 1.7 + l.userData.k) * 0.02; });
        slips.forEach((m, i) => { m.rotation.x = -0.04 - 0.05 * Math.max(0, Math.sin(t * 0.8 + i * 1.3)); });
      }
    },
  };
}
