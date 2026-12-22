// The street the noodle shop is on, mid afternoon: seen through the shop's window the whole time
// you're inside, and from across the road as you arrive and leave. A small family place that has
// been here for decades: no name over the door, PHỞ on the glass, the menu in a frame, old paint.
// The shop's window wall is at x = -1.12 (inside face); the street runs along z, out toward -x.
import * as THREE from "three";
import { seeded } from "../objects/textures.js";
import { scanned, grainUV } from "../objects/scans.js";
import { ground, glazedTile } from "../objects/platform.js";
import { nightView, drawCar, STREET } from "../objects/views.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const OPENING = { y0: 0.9, y1: 2.2, z: 0.95 }; // the front window
const OUT = -1.24;                                    // the wall's outside face
const GROUND = -0.15;

function cv(w, h) { const c = document.createElement("canvas"); c.width = w; c.height = h; return [c, c.getContext("2d")]; }
function tex(c, srgb = true) { const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; }

// red vinyl letters cut out by hand, a white edge round them, starting to lift at a corner
function lettering() {
  const [c, x] = cv(512, 256);
  x.font = '700 200px "Barlow Condensed", "Arial Narrow", Arial, sans-serif'; x.textAlign = "center"; x.textBaseline = "middle"; x.lineJoin = "round";
  x.strokeStyle = "#efe6d2"; x.lineWidth = 15; x.strokeText("PHỞ", 256, 142); x.fillStyle = "#b3261a"; x.fillText("PHỞ", 256, 142);
  return tex(c);
}
// the menu in a glazed frame by the door: a page of lines and a few faded food photos
function menuBoard() {
  const [c, x] = cv(256, 384), rand = seeded(741);
  x.fillStyle = "#e9ddc2"; x.fillRect(0, 0, 256, 384); x.fillStyle = "#a63324"; x.fillRect(18, 18, 220, 22);
  for (let i = 0; i < 4; i++) { const px = 20 + (i % 2) * 112, py = 56 + Math.floor(i / 2) * 82; x.fillStyle = "#8f7a5c"; x.fillRect(px, py, 102, 70); x.fillStyle = "#e6e0d2"; x.beginPath(); x.ellipse(px + 51, py + 36, 38, 25, 0, 0, 7); x.fill(); x.fillStyle = ["#a9793f", "#b5532f", "#c79a4a", "#7d8a45"][i]; x.beginPath(); x.ellipse(px + 51, py + 34, 30, 18, 0, 0, 7); x.fill(); }
  x.fillStyle = "rgba(50,38,28,0.6)"; for (let y = 236; y < 366; y += 14) { x.fillRect(20, y, 120 + rand() * 50, 5); x.fillRect(206, y, 30, 5); }
  return tex(c);
}
function shutter() {
  const [c, x] = cv(256, 256), rand = seeded(733), g = x.createLinearGradient(0, 0, 0, 32); [[0, "#a3a69c"], [0.35, "#8b8f86"], [0.75, "#6f736b"], [0.9, "#4b4e49"], [1, "#a3a69c"]].forEach(([k, col]) => g.addColorStop(k, col));
  for (let i = 0; i < 8; i++) { x.save(); x.translate(0, i * 32); x.fillStyle = g; x.fillRect(0, 0, 256, 32); x.restore(); }
  for (let i = 0; i < 70; i++) { x.fillStyle = `rgba(60,40,24,${rand() * 0.13})`; x.fillRect(rand() * 256, rand() * 256, 1 + rand() * 8, 10 + rand() * 70); }
  const t = tex(c); t.repeat.set(6, 4); return t;
}
// a spray of leaves to build a tree from
function spray() {
  const [c, x] = cv(256, 256), rand = seeded(751);
  for (let i = 0; i < 44; i++) {
    const a = rand() * 6.28, d = Math.pow(rand(), 0.6) * 96, px = 128 + Math.cos(a) * d, py = 128 + Math.sin(a) * d, l = 13 + rand() * 12, v = 0.72 + rand() * 0.5;
    x.save(); x.translate(px, py); x.rotate(a + (rand() - 0.5) * 1.6); x.fillStyle = `rgb(${128 * v},${158 * v},${62 * v})`; x.beginPath(); x.moveTo(-l, 0); x.quadraticCurveTo(0, -l * 0.62, l, 0); x.quadraticCurveTo(0, l * 0.62, -l, 0); x.fill();
    x.strokeStyle = "rgba(230,240,170,0.5)"; x.lineWidth = 1; x.beginPath(); x.moveTo(-l, 0); x.lineTo(l, 0); x.stroke(); x.restore();
  }
  return tex(c);
}

export function buildStreet(scene, { reducedMotion = false } = {}) {
  const g = new THREE.Group(); scene.add(g);
  const put = (geo, mat, x, y, z, cast = true) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = cast; m.receiveShadow = true; if (mat.userData.scan) grainUV(m); g.add(m); return m; };
  const block = (x0, x1, y0, y1, z0, z1, mat, cast) => put(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0), mat, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, cast);
  const facing = (w, h, mat, x, y, z) => { const m = put(new THREE.PlaneGeometry(w, h), mat, x, y, z, false); m.rotation.y = -Math.PI / 2; return m; }; // looks out at the street

  // ---- the shopfront: old cream paint over render, small tiles up to the sill
  const { y0, y1, z: HALF } = OPENING, paint = scanned("plaster", { color: "#bdb298", relief: 1.2 }), IN = -1.13;
  const D0 = 1.24, D1 = 2.2, DH = 2.3; // the door
  [[-6, -HALF, GROUND, 4.9], [-HALF, HALF, GROUND, y0], [-HALF, HALF, y1, 4.9], [HALF, D0, GROUND, 4.9], [D0, D1, DH, 4.9], [D1, 6, GROUND, 4.9]].forEach(([a, b, c, d]) => block(OUT, IN, c, d, a, b, paint));
  const tile = glazedTile([150, 20, 30]);
  [[-1.5, D0 - 0.03], [D1 + 0.03, 3.4]].forEach(([a, b]) => { const m = facing(b - a, y0 - 0.05 - GROUND, tile, OUT - 0.006, (y0 - 0.05 + GROUND) / 2, (a + b) / 2), u = m.geometry.attributes.uv; for (let i = 0; i < u.count; i++) u.setXY(i, u.getX(i) * (b - a) / 1.6, u.getY(i) * 2); });
  const alu = new THREE.MeshStandardMaterial({ color: "#a7aaa4", metalness: 0.75, roughness: 0.42 }), dark = new THREE.MeshStandardMaterial({ color: "#2f3432", metalness: 0.5, roughness: 0.5 });
  block(OUT - 0.07, OUT + 0.02, y0 - 0.05, y0, -HALF - 0.05, HALF + 0.05, scanned("concrete", { exact: true, color: "#a49c8e" }));
  // the window's frame: an aluminium one put in some time in the eighties, two bars, three panes
  const GX = -1.185, bar = (a, b, c, d) => block(GX - 0.025, GX + 0.025, a, b, c, d, alu);
  bar(y0, y0 + 0.045, -HALF, HALF); bar(y1 - 0.045, y1, -HALF, HALF); [-HALF + 0.02, HALF - 0.02, -0.5, 0.5].forEach(z => bar(y0, y1, z - 0.02, z + 0.02));
  // what the glass shows from outside: the other side of the street, faintly
  const across = nightView("street", { blur: 4 });
  const seen = across.clone(); seen.needsUpdate = true; seen.wrapS = THREE.RepeatWrapping; seen.repeat.set(-0.12, 0.42); seen.offset.set(0.55, 0.12);
  const shine = new THREE.MeshBasicMaterial({ map: seen, transparent: true, opacity: 0.13, depthWrite: false });
  facing(HALF * 2, y1 - y0, shine, GX - 0.004, (y0 + y1) / 2, 0).receiveShadow = false;
  const word = new THREE.MeshStandardMaterial({ map: lettering(), alphaTest: 0.5, roughness: 0.6, side: THREE.DoubleSide });
  const sign = facing(0.4, 0.2, word, GX + 0.004, 1.43, 0.0); sign.castShadow = true;

  // the door: glass in the same aluminium, a push bar, opening hours taped inside
  [[GROUND, GROUND + 0.18], [DH - 0.07, DH], [0.98, 1.05]].forEach(([a, b]) => block(GX - 0.025, GX + 0.025, a, b, D0, D1, alu)); [[D0, D0 + 0.07], [D1 - 0.07, D1]].forEach(([a, b]) => block(GX - 0.025, GX + 0.025, GROUND, DH, a, b, alu));
  facing(D1 - D0, DH - GROUND, shine, GX - 0.004, (DH + GROUND) / 2, (D0 + D1) / 2).receiveShadow = false;
  const push = put(new THREE.CylinderGeometry(0.013, 0.013, 0.7, 12), alu, GX - 0.06, 1.12, (D0 + D1) / 2); push.rotation.x = Math.PI / 2;
  facing(0.14, 0.2, new THREE.MeshStandardMaterial({ color: "#e4dcc8", roughness: 0.8 }), GX + 0.002, 1.62, D1 - 0.2);

  // a canvas awning on its frame, the green gone pale along the top
  const [ac, ax] = cv(512, 128), ag = ax.createLinearGradient(0, 0, 0, 128); ag.addColorStop(0, "#5c8471"); ag.addColorStop(1, "#2f5e4c"); ax.fillStyle = ag; ax.fillRect(0, 0, 512, 128);
  { const r = seeded(757); for (let i = 0; i < 90; i++) { ax.fillStyle = `rgba(${r() < 0.5 ? "210,214,190" : "20,30,26"},${r() * 0.08})`; ax.fillRect(r() * 512, 0, 1 + r() * 10, 128); } for (let i = 0; i <= 512; i += 64) { ax.fillStyle = "rgba(14,28,22,0.45)"; ax.fillRect(i, 0, 2, 128); } }
  const canvasCloth = new THREE.MeshStandardMaterial({ map: tex(ac), roughness: 0.95, side: THREE.DoubleSide }); canvasCloth.defines.SOFT_CLOTH = "";
  const drop = new THREE.PlaneGeometry(3.7, 0.66, 74, 1), dp = drop.attributes.position; for (let i = 0; i < dp.count; i++) dp.setZ(i, -0.012 * Math.abs(Math.sin((dp.getX(i) + 1.85) / 0.4625 * Math.PI)));
  drop.computeVertexNormals();
  const awn = put(drop, canvasCloth, OUT - 0.27, 2.62, 0.6); awn.rotation.set(0, -Math.PI / 2, 0); awn.rotateX(-0.96);
  const hem = new THREE.PlaneGeometry(3.7, 0.15, 148, 1), hp = hem.attributes.position; for (let i = 0; i < hp.count; i++) { if (hp.getY(i) < 0) hp.setY(i, -0.045 - 0.032 * Math.abs(Math.sin((hp.getX(i) + 1.85) / 0.185 * Math.PI))); }
  const val = put(hem, canvasCloth, OUT - 0.545, 2.36, 0.6); val.rotation.y = -Math.PI / 2;

  // the menu by the door, in its frame
  block(OUT - 0.045, OUT, 1.14, 1.76, 2.42, 2.86, dark); facing(0.38, 0.56, new THREE.MeshStandardMaterial({ map: menuBoard(), roughness: 0.35 }), OUT - 0.047, 1.45, 2.64);
  // next door, shut: a roller shutter in its box
  facing(3.3, 2.65, new THREE.MeshStandardMaterial({ map: shutter(), roughness: 0.55, metalness: 0.4 }), OUT - 0.008, 1.17, -3.35); block(OUT - 0.2, OUT, 2.5, 2.8, -5.05, -1.65, dark); [-5.02, -1.68].forEach(z => block(OUT - 0.05, OUT, GROUND, 2.5, z - 0.035, z + 0.035, dark));
  // upstairs: sash windows, curtains, an air conditioner
  const pane = new THREE.MeshStandardMaterial({ color: "#39444a", roughness: 0.08, metalness: 0.3 }), white = new THREE.MeshStandardMaterial({ color: "#cfc9b8", roughness: 0.7 }), curtain = new THREE.MeshStandardMaterial({ color: "#c9b894", roughness: 0.95 });
  [-3.2, -1.0, 0.9, 3.0].forEach((z, i) => {
    block(OUT - 0.05, OUT, 3.12, 3.2, z - 0.52, z + 0.52, white); [[z - 0.5, z - 0.44], [z + 0.44, z + 0.5]].forEach(([a, b]) => block(OUT - 0.02, OUT, 3.2, 4.6, a, b, white)); block(OUT - 0.02, OUT, 3.84, 3.9, z - 0.5, z + 0.5, white);
    facing(0.9, 1.4, pane, OUT - 0.004, 3.9, z); if (i !== 1) facing(0.3, 1.3, curtain, OUT - 0.006, 3.9, z - 0.27);
    if (i === 2) { block(OUT - 0.32, OUT, 3.21, 3.6, z - 0.33, z + 0.33, white); }
  });
  // two pots by the door, looked after
  const leaf = new THREE.MeshStandardMaterial({ map: spray(), alphaTest: 0.4, roughness: 0.7, side: THREE.DoubleSide }), card = new THREE.PlaneGeometry(1, 1), clay = new THREE.MeshStandardMaterial({ color: "#8d4c33", roughness: 0.9 }), rp = seeded(761);
  [[1.06, 0.3], [2.45, 0.36]].forEach(([z, s]) => {
    put(new THREE.CylinderGeometry(s * 0.42, s * 0.32, s * 0.8, 20), clay, OUT - 0.24, GROUND + 0.03 + s * 0.4, z);
    for (let i = 0; i < 12; i++) { const m = put(card, leaf, OUT - 0.24 + (rp() - 0.5) * s * 0.7, GROUND + s * (1.0 + rp() * 0.8), z + (rp() - 0.5) * s * 0.7); m.scale.setScalar(s * 1.1); m.rotation.set(rp() * 1.4 - 0.7, rp() * 6, rp() * 6); }
  });

  // ---- pavement, kerb, road
  g.add(ground(2.5, 26, scanned("concrete", { exact: true, color: "#a39a8b", relief: 0.7 }), OUT - 1.25, 0.0 + GROUND + 0.12, 0));
  for (let z = -7; z < 8; z += 1.5) block(OUT - 2.5, OUT, GROUND + 0.119, GROUND + 0.1212, z, z + 0.012, dark, false);
  block(OUT - 2.66, OUT - 2.5, GROUND - 0.1, GROUND + 0.125, -13, 13, scanned("concrete", { exact: true, color: "#b3aa9b" }), false);
  // from inside the shop the road is out of focus like everything beyond the glass: no grain, only a sheen
  const grain = scanned("asphalt", { exact: true, color: "#6b6a69", rough: 1.2 }), soft = new THREE.MeshStandardMaterial({ color: "#6f6d6a", roughness: 0.62 });
  const road = ground(10, 36, grain, OUT - 7.6, GROUND, 0); g.add(road);
  const worn = new THREE.MeshStandardMaterial({ color: "#c9bf9f", roughness: 0.9, transparent: true, opacity: 0.75 });
  for (let z = -12; z < 12; z += 3) block(-7.45, -7.35, GROUND, GROUND + 0.002, z, z + 1.6, worn, false);
  // the far half of the road lies in the shade of the buildings
  const [sc, sx] = cv(128, 4), sg = sx.createLinearGradient(0, 0, 128, 0); [[0, "rgba(22,28,44,0.62)"], [0.72, "rgba(22,28,44,0.58)"], [0.8, "rgba(22,28,44,0)"]].forEach(([k, col]) => sg.addColorStop(k, col)); sx.fillStyle = sg; sx.fillRect(0, 0, 128, 4);
  const shade = new THREE.Mesh(new THREE.PlaneGeometry(6, 36), new THREE.MeshBasicMaterial({ map: tex(sc), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 })); shade.rotation.x = -Math.PI / 2; shade.position.set(-9.9, GROUND + 0.004, 0); g.add(shade);
  const far = new THREE.Mesh(new THREE.PlaneGeometry(STREET.w, STREET.h), new THREE.MeshBasicMaterial({ map: across, color: new THREE.Color(2.3, 2.12, 1.88) })); far.rotation.y = Math.PI / 2; far.position.set(-12.8, GROUND + STREET.h / 2, 0); g.add(far);

  // ---- a tree at the kerb, the light coming through its leaves
  const tree = new THREE.Group(); tree.position.set(-3.35, GROUND, -2.35); g.add(tree);
  const bark = scanned("concrete", { exact: true, color: "#6a5b4c", relief: 3, scale: 0.25 }), limb = (pts, r0, r1) => { const c = new THREE.CatmullRomCurve3(pts), geo = new THREE.TubeGeometry(c, 18, 1, 9), p = geo.attributes.position; for (let i = 0; i <= 18; i++) { const at = c.getPointAt(i / 18), r = r0 + (r1 - r0) * i / 18; for (let j = 0; j <= 9; j++) { const k = i * 10 + j; p.setXYZ(k, at.x + (p.getX(k) - at.x) * r, at.y + (p.getY(k) - at.y) * r, at.z + (p.getZ(k) - at.z) * r); } } const m = new THREE.Mesh(geo, bark); m.castShadow = true; tree.add(m); };
  limb([V(0, -0.05, 0), V(0.04, 1.2, 0.03), V(-0.05, 2.3, -0.02), V(0.05, 3.6, 0.1)], 0.115, 0.06); limb([V(-0.04, 2.1, 0), V(-0.4, 2.8, 0.3), V(-0.7, 3.6, 0.7)], 0.05, 0.025); limb([V(0, 2.4, 0), V(0.3, 3.0, -0.5), V(0.4, 3.7, -1.0)], 0.05, 0.02);
  const N = 210, crown = new THREE.InstancedMesh(card, new THREE.MeshBasicMaterial({ map: leaf.map, alphaTest: 0.4, side: THREE.DoubleSide }), N), m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), col = new THREE.Color(), rt = seeded(769);
  for (let i = 0; i < N; i++) {
    const a = rt() * 6.28, u = rt() * 2 - 1, r = Math.pow(rt(), 0.4), s = Math.sqrt(1 - u * u), y = u * r;
    m4.compose(V(Math.cos(a) * s * r * 1.25, 3.75 + y * 1.15, Math.sin(a) * s * r * 1.75), q.setFromEuler(e.set(rt() * 6, rt() * 6, rt() * 6)), V(1, 1, 1).multiplyScalar(0.5 + rt() * 0.35)); crown.setMatrixAt(i, m4);
    const lit = 0.5 + 0.5 * y + rt() * 0.6; crown.setColorAt(i, col.setRGB(0.62 + lit * 0.95, 0.66 + lit * 0.9, 0.45 + lit * 0.3)); // brighter toward the top and the sun
  }
  crown.castShadow = true; crown.frustumCulled = false; tree.add(crown);

  // ---- a car going by, blurred by its speed
  const [cc, cx] = cv(1024, 360); { const [one, ox] = cv(1024, 360); drawCar(ox, 180, 310, 150, "#2f5560"); cx.filter = "blur(8px)"; for (let i = 0; i < 24; i++) { cx.globalAlpha = 1 / (i + 1); cx.drawImage(one, (i - 12) * 6, 0); } }
  const car = new THREE.Mesh(new THREE.PlaneGeometry(6.8, 2.4), new THREE.MeshBasicMaterial({ map: tex(cc), transparent: true, depthWrite: false, side: THREE.DoubleSide })); car.rotation.y = -Math.PI / 2; car.position.set(-5.6, GROUND + 0.87, 0); car.visible = false; car.renderOrder = 2; g.add(car);
  let carT = -1, wait = 7;

  return {
    group: g,
    // square on from across the road, the window in the middle of the frame where the carriage
    // window was in the shot before; the door at the right
    shot: portrait => portrait
      ? { position: V(-6.3, 1.4, 0.75), target: V(-1.1, 1.62, 0.35), fov: 54 }
      : { position: V(-6.8, 1.4, 1.05), target: V(-1.1, 1.62, 0.45), fov: 40 },
    setOutside(on) { far.visible = !on; road.material = on ? grain : soft; },
    passCar(delay = 0) { if (!reducedMotion) { carT = -1; wait = delay; } },
    update(t, dt) {
      if (reducedMotion) return;
      wait -= dt;
      if (carT < 0 && wait <= 0) { carT = 0; wait = 11 + Math.random() * 12; }
      if (carT >= 0) { carT += dt; car.position.z = 11 - carT * 10.5; car.visible = true; if (carT > 2.1) { carT = -1; car.visible = false; } }
      tree.rotation.x = Math.sin(t * 0.7) * 0.0025; tree.rotation.z = Math.sin(t * 0.53 + 1) * 0.003;
    },
  };
}
