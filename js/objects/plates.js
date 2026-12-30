// Places made of pictures rendered in Blender (dev/cafe, dev/station): each picture is hung square
// to the camera it was rendered from, so from there it fills the frame exactly.
import * as THREE from "three";
import { waitFor } from "./scans.js";
import { seeded } from "./textures.js";
import { framesOf } from "./frames.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const MARGIN = 1.05; // the pictures reach a little past the frame, for the camera to drift in
const tan = up => Math.tan(THREE.MathUtils.degToRad(up) / 2);
export const portrait = () => innerWidth / innerHeight < 0.85; // as main.js decides it
export const developed = { developed: 1, shade: 0, lift: 0, contrast: 0, glow: 0, tone: 1, vignette: 0, saturation: 1, grain: 0.03, shadowTint: [0, 0, 0], highlightTint: [1, 1, 1] }; // the pictures come developed

const urlOf = path => new URL(`../../assets/${path}`, import.meta.url).href;
export function picture(path) {
  const t = new THREE.Texture(); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const img = new Image(); img.src = urlOf(`${path}.webp`);
  waitFor(img.decode().then(() => { t.image = img; t.needsUpdate = true; }));
  return t;
}

// a view: { from, to, up: degrees seen up and down, aspect }. A picture hung square to its camera,
// `depth` metres off, filling its frame; `part` is a piece of it
export function hang(view, depth, material, order, [x0, x1, y0, y1] = [0, 1, 0, 1]) {
  const h = 2 * depth * tan(view.up) * MARGIN, w = h * view.aspect, m = new THREE.Mesh(new THREE.PlaneGeometry(w * (x1 - x0), h * (y1 - y0)), material);
  m.geometry.translate(w * ((x0 + x1) / 2 - 0.5), h * ((y0 + y1) / 2 - 0.5), 0);
  const eye = new THREE.PerspectiveCamera(); eye.position.copy(view.from); eye.lookAt(view.to);
  m.quaternion.copy(eye.quaternion); m.position.copy(view.from).addScaledVector(V(0, 0, -1).applyQuaternion(eye.quaternion), depth); m.renderOrder = order;
  return m;
}
export const cutout = map => new THREE.MeshBasicMaterial({ map, transparent: true, alphaTest: 0.02 });

// where you stand for a view. You never see past the edge of its picture; on a squarer window you
// turn by `lean`, toward what matters
export function stand(v, lean = null) {
  const a = innerWidth / innerHeight, q = lean ? THREE.MathUtils.clamp((1.7 - a) / 0.8, 0, 1) : 0, k = tan(v.up) * Math.min(1, v.aspect / a) * (1 - 0.09 * q);
  return { position: v.from.clone(), target: lean ? v.to.clone().addScaledVector(lean, q) : v.to.clone(), fov: THREE.MathUtils.radToDeg(Math.atan(k)) * 2 };
}

// something held up to be read: facing the camera, `away` metres off, moved `rise` up and `across`
// to the right, tipped back by `tilt`
export function heldBefore(shot, { away, rise = 0, across = 0, tilt = 0 }) {
  const f = shot.target.clone().sub(shot.position).normalize(), x = f.clone().cross(V(0, 1, 0)).normalize(), up = x.clone().cross(f), n = f.clone().negate().applyAxisAngle(x, -tilt);
  return { position: shot.position.clone().addScaledVector(f, away).addScaledVector(up, rise).addScaledVector(x, across), rotation: new THREE.Euler().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, n, x.clone().cross(n))) };
}

// dust, where the sun comes in and nowhere else: `place(rand)` gives a point, `lit(p)` keeps it
export function dust(n, place, lit) {
  const rand = seeded(12), at = [], seed = [];
  while (at.length < n * 3) { const p = place(rand); if (lit(p)) { at.push(p.x, p.y, p.z); seed.push(rand()); } }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(at, 3)); g.setAttribute("seed", new THREE.Float32BufferAttribute(seed, 1));
  const m = new THREE.Points(g, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { time: { value: 0 }, px: { value: Math.min(2, devicePixelRatio) } },
    vertexShader: /* glsl */ `
      attribute float seed; uniform float time, px; varying float a;
      void main() {
        float s = seed * 6.283; vec3 p = position + vec3(sin(time * 0.11 + s) * 0.09, sin(time * 0.07 + s * 3.0) * 0.07, cos(time * 0.09 + s * 2.0) * 0.08);
        vec4 v = modelViewMatrix * vec4(p, 1.0); gl_Position = projectionMatrix * v; gl_PointSize = px * max(1.0, (1.3 + seed * 1.6) * 2.4 / -v.z);
        a = (0.08 + 0.24 * fract(seed * 7.3)) * (0.55 + 0.45 * sin(time * (0.5 + seed) + s * 5.0));
      }`,
    fragmentShader: "varying float a; void main() { float d = length(gl_PointCoord - 0.5); gl_FragColor = vec4(1.0, 0.86, 0.66, a * (1.0 - smoothstep(0.1, 0.5, d))); }",
  }));
  m.frustumCulled = false; m.renderOrder = 6;
  return m;
}

// a short film, fetched whole so it can be cut to any moment at once. play(from, to) runs a stretch
// of it and stops on the last frame; `showing` says whether the right frame is up yet
export const card = { renderer: null }; // set by main.js
let begin; const opened = new Promise(r => (begin = r));
export const fetchLater = () => begin(); // the opening is up and every room has its pictures: now the long films
export function film(path, { later = false } = {}) { // `later`: nothing waits for it, and it's fetched last
  const v = document.createElement("video"); v.muted = true; v.playsInline = true; v.preload = "auto";
  const map = new THREE.VideoTexture(v); // its colours are decoded in the shader below
  const material = new THREE.ShaderMaterial({
    transparent: true, uniforms: { map: { value: map }, k: { value: 0 } },
    vertexShader: "varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
    fragmentShader: "uniform sampler2D map; uniform float k; varying vec2 vUv; void main() { vec3 c = texture2D(map, vUv).rgb; gl_FragColor = vec4(mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)), k); }",
  });
  const f = { material, ready: false, failed: false, showing: false, end: 0, get time() { return pictures ? at : v.currentTime; } };
  let pictures = null, at = 0, still = null; // its pictures one by one (frames.js), where that can be done; the moment, and the picture that's up
  let coming = null; // { from, turn, promise }: a moment asked for that isn't up yet
  let turn = 0, held = null; // `held`: the moment that's up and waiting
  const load = (later ? opened : Promise.resolve()).then(() => fetch(urlOf(`${path}.mp4`))).then(r => { if (!r.ok) throw new Error(path); return r.arrayBuffer(); }).then(async b => (pictures = await framesOf(b)) ? null : new Promise((ok, no) => {
    v.oncanplaythrough = ok; v.onerror = () => no(new Error(path)); v.src = URL.createObjectURL(new Blob([b], { type: "video/mp4" })); v.load();
  })).then(() => { f.ready = true; }).catch(e => { f.failed = true; throw e; });
  f.loaded = load.then(() => true, () => false);
  if (later) load.catch(e => console.warn("didn't load:", e.message)); else waitFor(load, true);
  const put = () => { map.needsUpdate = true; card.renderer?.initTexture(map); };
  const hang = p => { // one picture up
    if (!p) return;
    if (!still) { const t = material.uniforms.map.value = new THREE.Texture(); t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; }
    const t = material.uniforms.map.value; t.image = p; t.needsUpdate = true; card.renderer?.initTexture(t); still?.close(); still = p;
  };
  // put a moment up, ready to run. After a jump the browser can go on handing over the old picture
  // for a while, so it isn't `showing` until the picture itself says it's the right one. The first
  // to ask for it can still be given the one before, so it's put on the graphics card here, twice, and
  // the cut only has to show it
  f.cue = from => {
    if (coming?.from === from && coming.turn === turn && !pictures?.dead) return coming.promise; // starting over would only take longer
    const mine = ++turn;
    if (held === from && !pictures?.dead) { f.showing = true; return Promise.resolve(true); }
    held = null; f.showing = false; v.pause();
    if (pictures) {
      const promise = new Promise(res => {
        const i = Math.round(from * pictures.rate); at = from; pictures.start(i);
        const look = () => {
          if (mine !== turn) return res(false);
          if (pictures.dead) { f.failed = true; return res(false); }
          const p = pictures.take(i); if (!p) return requestAnimationFrame(look);
          coming = null; hang(p); held = from; f.showing = true; res(true);
        };
        look();
      });
      if (held !== from) coming = { from, turn: mine, promise };
      return promise;
    }
    return new Promise(res => {
      let done = false;
      const up = () => { if (done) return; done = true; if (mine === turn) { held = from; put(); f.showing = true; res(true); } else res(false); };
      const ask = () => { put(); setTimeout(up, 60); };
      const seen = (_, frame) => { if (done || mine !== turn) return; if (Math.abs(frame.mediaTime - from) < 0.06) ask(); else v.requestVideoFrameCallback(seen); };
      v.requestVideoFrameCallback?.(seen);
      v.addEventListener("seeked", () => setTimeout(ask, v.requestVideoFrameCallback ? 300 : 20), { once: true }); v.currentTime = from;
    });
  };
  // `unseen`: it's running before it's on screen, up to this moment. Its pictures still go to the graphics card,
  // or the browser hands them over unevenly once it is
  f.play = async (from, to, { unseen = 0 } = {}) => {
    f.end = to; const up = f.cue(from), asked = turn;
    if (!await up || asked !== turn) return; // something else was asked for meanwhile (Skip does that)
    held = null; const mine = ++turn;
    if (pictures) { // by the screen's clock: at 60 a second, every refresh gets the next picture
      let last = null;
      const step = now => {
        if (mine !== turn) return;
        if (pictures.dead) { f.failed = true; return; }
        at = Math.min(to, at + (last === null ? 0 : Math.min(0.1, (now - last) / 1000))); last = now;
        hang(pictures.take(Math.round(at * pictures.rate)));
        if (at < to) requestAnimationFrame(step);
      };
      requestAnimationFrame(step); return;
    }
    const feed = () => { if (mine !== turn || v.currentTime >= unseen) return; put(); requestAnimationFrame(feed); };
    if (unseen) feed();
    await v.play().catch(() => { f.failed = true; });
  };
  f.stop = () => { turn++; v.pause(); };
  return f;
}
