// Real materials, scanned: colour, surface relief and shine (Poly Haven, CC0; see assets/scans/README.md).
// Geometry that wears one carries its texture coordinates in metres, so the grain and weave come
// out life-size. Until a file arrives a flat grey stands in for it.
import * as THREE from "three";
import { mergeVertices } from "three/addons/utils/BufferGeometryUtils.js";
import { pickQuality } from "../core/renderer.js";

// how wide the scanned patch is in metres; `neutral` ones were made grey (mean 200) to be tinted;
// `shine` is an even roughness where a map of it (`rough`) wouldn't show;
// `smooth` ones have no relief worth drawing; `mean` is how bright a dark one is on average
const SCANS = {
  plaster: { size: 2, neutral: true, shine: 0.92 }, floor: { size: 1.7, rough: true }, veneer: { size: 1, smooth: true, neutral: true, shine: 0.57 }, walnut: { size: 1, smooth: true, neutral: true, shine: 0.6 },
  tatami: { size: 1.8 }, linen: { size: 0.27, neutral: true }, jersey: { size: 0.264, smooth: true, neutral: true }, waffle: { size: 0.28, neutral: true }, denim: { size: 0.27, neutral: true },
  wool: { size: 0.27, neutral: true }, leather: { size: 0.4, neutral: true, rough: true }, concrete: { size: 3, rough: true, mean: 0.0915 },
};
const NEUTRAL = new THREE.Color().setRGB(200 / 255, 0, 0, THREE.SRGBColorSpace).r;
const small = pickQuality() === "low"; // phones get them at half size
const files = {}, waiting = [];
const films = new Set();
export const waitFor = (p, isFilm) => { const q = p.catch(e => console.warn("didn't load:", e.message)); waiting.push(q); if (isFilm) films.add(q); }; // something else a room should wait for
export const asked = () => waiting.length;
// everything asked for, or only what one room asked for (from `asked()` before to `asked()` after building it)
export const scansReady = (from = 0, to = waiting.length, withFilms = true) => Promise.all(waiting.slice(from, to).filter(q => withFilms || !films.has(q)));

function flat(css) { const c = document.createElement("canvas"); c.width = c.height = 4; const x = c.getContext("2d"); x.fillStyle = css; x.fillRect(0, 0, 4, 4); return c; }
function file(name, stand, srgb) {
  if (files[name]) return files[name];
  const t = new THREE.Texture(flat(stand));
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = srgb ? 4 : 2; t.needsUpdate = true;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  const img = new Image();
  img.src = new URL(`../../assets/scans/${name}.webp`, import.meta.url).href;
  waiting.push(img.decode().then(() => {
    let pic = img;
    if (small) { pic = document.createElement("canvas"); pic.width = pic.height = Math.min(512, img.width); const x = pic.getContext("2d"); x.imageSmoothingQuality = "high"; x.drawImage(img, 0, 0, pic.width, pic.height); }
    t.dispose(); t.image = pic; t.needsUpdate = true;
  }).catch(() => {})); // the stand-in stays
  return (files[name] = t);
}

// a material made from a scan. `color` is the colour it should come out; `relief` how deep the surface reads.
// `exact`: for the dark scans, brighten so `color` is what comes out rather than a tint on top
export function scanned(name, { color, relief = 1, rough = 1, scale = 1, soft = false, exact = false, ...rest } = {}) {
  const s = SCANS[name];
  const dress = t => { t.repeat.setScalar(1 / (s.size * scale)); return t; };
  const m = new THREE.MeshStandardMaterial({
    map: dress(file(name, s.neutral ? "rgb(200,200,200)" : "rgb(110,90,72)", true)),
    roughness: s.rough ? rough : (s.shine ?? 0.95) * rough, ...rest,
  });
  if (!s.smooth) { m.normalMap = dress(file(`${name}-n`, "rgb(128,128,255)", false)); m.normalScale.setScalar(relief); }
  if (s.rough) m.roughnessMap = dress(file(`${name}-r`, "rgb(150,150,150)", false));
  if (color) { m.color.set(color); if (s.neutral) m.color.multiplyScalar(1 / NEUTRAL); else if (exact) m.color.multiplyScalar(1 / s.mean); }
  if (name === "plaster") m.defines.MATTE = "";
  if (soft) m.defines.SOFT_CLOTH = "";
  m.userData.scan = name;
  return m;
}

// lay texture coordinates in metres on a piece of wood, the grain along its length, each piece
// cut from a different part of the board
export function grainUV(mesh) {
  const g = mesh.geometry, p = g.attributes.position, n = g.attributes.normal, uv = g.attributes.uv;
  g.computeBoundingBox();
  const size = g.boundingBox.getSize(new THREE.Vector3()).toArray();
  const h = k => { const v = Math.sin((mesh.position.x * 12.9 + mesh.position.y * 78.2 + mesh.position.z * 37.7 + k) * 43.7) * 43758.5; return v - Math.floor(v); };
  const du = h(1), dv = h(2);
  for (let i = 0; i < p.count; i++) {
    const N = [Math.abs(n.getX(i)), Math.abs(n.getY(i)), Math.abs(n.getZ(i))], P = [p.getX(i), p.getY(i), p.getZ(i)];
    const face = N.indexOf(Math.max(...N)), [a, b] = [0, 1, 2].filter(k => k !== face).sort((u, v) => size[v] - size[u]);
    uv.setXY(i, P[a] + du, P[b] + dv + face * 0.31);
  }
}

// a stuffed thing: a pillow or a floor cushion. Plump in the middle, pinched at the corners, creased
// toward them; `tuft` pulls the centre down.
export function pillowGeometry(w, d, t, { seed = 1, tuft = 0, crease = 1, n = 56 } = {}) {
  const g = new THREE.PlaneGeometry(2, 2, n, n), src = g.attributes.position, pos = [], uv = [], idx = [];
  [1, -1].forEach(side => {
    for (let i = 0; i < src.count; i++) {
      const u = Math.sin(src.getX(i) * Math.PI / 2), v = Math.sin(src.getY(i) * Math.PI / 2);
      const pinch = 1 - 0.07 * u * u - 0, pinch2 = 1 - 0.07 * v * v;
      let y = t / 2 * Math.pow((1 - Math.pow(Math.abs(u), 3.2)) * (1 - Math.pow(Math.abs(v), 3.2)), 0.5);
      const r = Math.hypot(u, v), a = Math.atan2(v, u);
      const toCorner = Math.pow(Math.abs(Math.sin(2 * a)), 1.5) * THREE.MathUtils.smoothstep(r, 0.45, 1.05);
      y *= 1 + crease * (0.06 * toCorner * Math.sin(a * 18 + seed * 3 + r * 3) + 0.05 * Math.sin(u * 5 + seed) * Math.sin(v * 4 - seed * 2));
      if (tuft) y -= tuft * t * Math.exp(-r * r / 0.02) + tuft * 0.16 * t * Math.exp(-r * 4) * (1 + Math.sin(a * 9 + seed));
      pos.push(u * w / 2 * pinch2, side * y, v * d / 2 * pinch);
      uv.push(u * w / 2, v * d / 2);
    }
    const o = side > 0 ? 0 : src.count, s = g.index.array;
    for (let i = 0; i < s.length; i += 3) side > 0 ? idx.push(s[i] + o, s[i + 2] + o, s[i + 1] + o) : idx.push(s[i] + o, s[i + 1] + o, s[i + 2] + o);
  });
  const out = new THREE.BufferGeometry();
  out.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  out.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  out.setIndex(idx);
  const welded = mergeVertices(out, 1e-5);
  welded.computeVertexNormals();
  return welded;
}
