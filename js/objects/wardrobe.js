// The clothes: a black tube rail on casters, dark knits and coats on wooden hangers, denim and
// trousers clipped at the window end, shoes on the shelf underneath.
// The garments are real cuts, sewn and hung by a cloth simulation; dev/clothes has the patterns
// and the scripts that make assets/clothes/rail.bin. Here they get their fabric and colour.
// Sizes in metres. The rail runs along z; each garment hangs across it, turned a little to the room.
import * as THREE from "three";
import { openPacked } from "./packed.js";
import { loadShoes } from "./shoes.js";
import { scanned, waitFor } from "./scans.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const TAU = Math.PI * 2;

// ---- ribbed knit: the relief of the ribs, four to a tile 2.6 cm wide, worn over a scanned wool
const RIB = (() => {
  const c = document.createElement("canvas"); c.width = 128; c.height = 4;
  const x = c.getContext("2d");
  for (let i = 0; i < 128; i++) { const v = Math.round(255 * Math.pow(0.5 + 0.5 * Math.cos(i / 32 * TAU), 0.6)); x.fillStyle = `rgb(${v},${v},${v})`; x.fillRect(i, 0, 1, 4); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; t.repeat.set(38, 38);
  return t;
})();
const fabric = (scan, color) => {
  if (scan !== "rib") return scanned(scan, { color, vertexColors: true, soft: scan !== "leather", rough: 0.85, relief: scan === "waffle" ? 1.4 : 1 });
  const m = scanned("wool", { color, vertexColors: true, soft: true });
  m.normalMap = null; m.bumpMap = RIB; m.bumpScale = 1.6;
  return m;
};

// ---- the garments: scan and colour of the cloth, then its ribbing and its stitching
const CLOTHES = {
  "jeans-light": { scan: "denim", color: "#93aac6", thread: "#a98a5c" },
  "jeans-indigo": { scan: "denim", color: "#2f3a58", thread: "#a0703c" },
  "jeans-black": { scan: "denim", color: "#35333a", thread: "#5d5548" },
  trousers: { scan: "wool", color: "#4d4c56" },
  "knit-black": { scan: "rib", color: "#2a2932" },
  "knit-navy": { scan: "waffle", color: "#262d42" },
  "tee-white": { scan: "jersey", color: "#cfcbc6" },
  henley: { scan: "jersey", color: "#5f606b" },
  "knit-grey": { scan: "rib", color: "#aeb0b8" },
  "tee-long": { scan: "jersey", color: "#2b2931" },
  jacket: { scan: "leather", color: "#232126" },
  coat: { scan: "wool", color: "#2a2930" },
};
const FILE = new URL("../../assets/clothes/rail.bin", import.meta.url).href;

// ---- the whole thing. `length` along z, standing on y = 0, centred on its own origin. `onHung` runs once the clothes are on it.
export function createWardrobe({ length = 1.3, onHung } = {}) {
  const group = new THREE.Group(), H = 1.62, half = length / 2;
  const black = new THREE.MeshStandardMaterial({ color: "#1c1c26", roughness: 0.4, metalness: 0.4 });
  const shared = {
    metal: new THREE.MeshStandardMaterial({ color: "#a4a7ae", roughness: 0.35, metalness: 0.7, vertexColors: true }),
    wood: new THREE.MeshStandardMaterial({ color: "#a9743f", roughness: 0.45, vertexColors: true }),
  };
  const tube = (pts, r = 0.0125, bend = 0) => { // straight runs with rounded corners
    const path = new THREE.CurvePath();
    let from = pts[0];
    for (let i = 1; i < pts.length; i++) {
      const to = pts[i], next = pts[i + 1];
      if (!next || !bend) { path.add(new THREE.LineCurve3(from, to)); from = to; continue; }
      const a = to.clone().add(from.clone().sub(to).setLength(bend)), b = to.clone().add(next.clone().sub(to).setLength(bend));
      path.add(new THREE.LineCurve3(from, a)); path.add(new THREE.QuadraticBezierCurve3(a, to, b)); from = b;
    }
    const m = new THREE.Mesh(new THREE.TubeGeometry(path, bend ? 72 : 1, r, 8), black); m.castShadow = true; group.add(m); return m;
  };
  tube([V(0, 0.07, -half), V(0, H, -half), V(0, H, half), V(0, 0.07, half)], 0.0135, 0.1);
  [-half, half].forEach(z => {
    tube([V(-0.2, 0.07, z), V(0.2, 0.07, z)]);
    [-0.19, 0.19].forEach(x => { const w = new THREE.Mesh(new THREE.CylinderGeometry(0.026, 0.026, 0.02, 18), black); w.rotation.x = Math.PI / 2; w.position.set(x, 0.027, z); group.add(w); });
  });
  for (let i = 0; i < 6; i++) { const x = -0.18 + i * 0.072; tube([V(x, 0.115, -half), V(x, 0.115, half)], 0.006); }
  [-half, half].forEach(z => tube([V(-0.18, 0.115, z), V(0.18, 0.115, z)], 0.008));

  // the garments arrive as one file; until then their places on the rail are empty
  const garments = Object.keys(CLOTHES).map((_, i, all) => { const g = new THREE.Group(); g.position.set(0, H, (i / (all.length - 1) - 0.5) * (length - 0.2)); group.add(g); return g; });
  waitFor(openPacked(FILE).then(({ index, geometry }) => {
    index.forEach((piece, i) => {
      const look = CLOTHES[piece.name], turn = new THREE.Group(), cloth = fabric(look.scan, look.color);
      const dim = new THREE.Color(look.color).multiplyScalar(0.55);
      const made = {
        cloth, rib: look.scan === "rib" ? cloth : fabric("rib", look.color), wood: shared.wood, metal: shared.metal,
        thread: new THREE.MeshStandardMaterial({ color: look.thread ?? look.color, roughness: 0.9, vertexColors: true }), tone: new THREE.MeshStandardMaterial({ color: dim, roughness: 0.9, vertexColors: true }),
        button: new THREE.MeshStandardMaterial({ color: "#17161a", roughness: 0.35, vertexColors: true }),
      };
      Object.entries(piece.parts).forEach(([k, p]) => {
        made[k].side = k === "cloth" || k === "rib" ? THREE.DoubleSide : THREE.FrontSide;
        const m = new THREE.Mesh(geometry(p), made[k]);
        m.castShadow = k === "cloth" || k === "rib"; m.receiveShadow = true;
        turn.add(m);
      });
      turn.rotation.y = piece.turn;
      garments[i].position.z = piece.z;
      garments[i].add(turn);
    });
    onHung?.();
  }));

  waitFor(loadShoes().then(shoes => { group.add(shoes); onHung?.(); }));
  return { group, garments };
}
