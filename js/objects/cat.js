// The black cat, one in each place. It's rendered in Blender (dev/cat) in that place's own light,
// looking every way it can; here the right look is picked, so its eyes and head follow the cursor.
// Between times it blinks, turns an ear, flicks its tail. With no cursor it looks about by itself.
import * as THREE from "three";
import { hang, picture } from "./plates.js";
import { LOOKS } from "./cat-looks.js";

const { yaws: YAWS, pitches: PITCHES } = LOOKS, clamp = THREE.MathUtils.clamp, between = (a, b) => a + Math.random() * (b - a);
const LEFT = YAWS[0], RIGHT = YAWS.at(-1), DOWN = PITCHES[0], UP = PITCHES.at(-1);
const place = (list, v) => { let i = 0; while (i < list.length - 2 && v > list[i + 1]) i++; return i + clamp((v - list[i]) / (list[i + 1] - list[i]), 0, 1); };

// where the cursor is, on the window (-1 to 1), and when it last moved
const cursor = { x: 0, y: 0, at: -Infinity };
const heard = e => { cursor.x = (e.clientX / innerWidth) * 2 - 1; cursor.y = 1 - (e.clientY / innerHeight) * 2; cursor.at = performance.now(); };
addEventListener("pointermove", heard, { passive: true }); addEventListener("pointerdown", heard, { passive: true });

const coat = (base, looks, tail, L) => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false,
  uniforms: {
    base: { value: base }, looks: { value: looks }, tails: { value: tail }, head: { value: new THREE.Vector4(...L.head) }, rump: { value: new THREE.Vector4(...L.tail) }, tile: { value: new THREE.Vector4(...L.tile, ...L.tailTile) },
    at: { value: new THREE.Vector2(place(YAWS, 0), place(PITCHES, 0)) }, blink: { value: 0 }, ear: { value: 0 }, flick: { value: 2 }, breath: { value: 0 }, fade: { value: 1 },
  },
  vertexShader: "varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
  fragmentShader: /* glsl */ `
    uniform sampler2D base, looks, tails; uniform vec4 head, rump, tile; uniform vec2 at; uniform float blink, ear, flick, breath, fade; varying vec2 vUv;
    const vec2 N = vec2(${YAWS.length}.0, ${PITCHES.length}.0);
    vec4 pm(vec4 c) { return vec4(c.rgb * c.a, c.a); }
    float inside(vec2 q, vec2 size) { vec2 d = min(q, 1.0 - q) * size; return smoothstep(1.0, 5.0, min(d.x, d.y)); } // in from the edge, in the picture's own pixels
    vec4 one(vec2 q, vec2 ij, float s) { return pm(texture2D(looks, (vec2(ij.x, ij.y + s * N.y) + q) / vec2(N.x, N.y * 3.0))); }
    vec4 look(vec2 q, float s) {
      vec2 i = min(floor(at), N - 2.0), f = smoothstep(0.2, 0.8, at - i);
      return mix(mix(one(q, i, s), one(q, i + vec2(1.0, 0.0), s), f.x), mix(one(q, i + vec2(0.0, 1.0), s), one(q, i + 1.0, s), f.x), f.y);
    }
    void main() {
      vec2 d = (vUv - vec2(0.52, 0.42)) / vec2(0.26, 0.24), uv = vUv - d * exp(-dot(d, d)) * breath * 0.0045; // its sides, in and out
      vec4 c = pm(texture2D(base, uv));
      vec2 t = (uv - rump.xz) / (rump.yw - rump.xz); float k = inside(t, tile.zw);
      if (k > 0.0) { float i = min(floor(flick), 3.0); vec4 a = pm(texture2D(tails, (vec2(i, 0.0) + t) / vec2(5.0, 1.0))), b = pm(texture2D(tails, (vec2(i + 1.0, 0.0) + t) / vec2(5.0, 1.0))); c = mix(c, mix(a, b, flick - i), k); }
      vec2 q = (vUv - head.xz) / (head.yw - head.xz); k = inside(q, tile.xy);
      if (k > 0.0) { vec4 h = look(q, 0.0); if (ear > 0.0) h = mix(h, look(q, 2.0), ear); if (blink > 0.0) h = mix(h, look(q, 1.0), blink); c = mix(c, h, k); }
      if (c.a < 0.004) discard;
      gl_FragColor = vec4(c.rgb / c.a, c.a * fade);
    }`,
});

// `view` is the place's camera and `name` its pictures ("room-wide"); hung `depth` off like the rest
export function createCat(view, name, depth, order, { reducedMotion = false } = {}) {
  if (!LOOKS[name]) return { mesh: new THREE.Group(), update() {} }; // no pictures of it here: the place does without
  const L = LOOKS[name], maps = [name, `${name}-looks`, `${name}-tail`].map(n => picture(`cat/${n}`)); maps.slice(1).forEach(m => { m.generateMipmaps = false; m.minFilter = THREE.LinearFilter; });
  const mesh = hang(view, depth, coat(...maps, L), order, L.part), u = mesh.material.uniforms, face = new THREE.Vector3(), here = new THREE.Vector3();
  mesh.geometry.computeBoundingBox(); const b = mesh.geometry.boundingBox; // its face, on the picture
  face.set(THREE.MathUtils.lerp(b.min.x, b.max.x, (L.head[0] + L.head[1]) / 2), THREE.MathUtils.lerp(b.min.y, b.max.y, (L.head[2] + L.head[3]) / 2), 0);

  const now = { yaw: 0, pitch: 0 }, speed = { yaw: 0, pitch: 0 }, aim = { yaw: 0, pitch: 0 };
  let glance = 0, shut = -1, slow = 1, nextBlink = between(1.5, 3.5), perk = -1, nextEar = between(4, 8), swish = -1, nextTail = between(2, 5), near = false;
  const wink = (s = 1) => { if (shut < 0) { shut = 0; slow = s; } };
  function update(t, dt, camera) {
    if (reducedMotion) return;
    dt = Math.min(dt, 0.05);
    // what it's looking at: the cursor while it's about; otherwise you, the window, nothing much
    const since = performance.now() - cursor.at;
    if (since < 6000 && camera) {
      here.copy(face); mesh.localToWorld(here).project(camera);
      const x = (cursor.x - here.x) * Math.min(1.6, innerWidth / innerHeight) * 0.62, y = cursor.y - here.y, yaw = clamp(x * 58, LEFT, RIGHT), pitch = clamp(y * 17, DOWN, UP);
      if (Math.hypot(yaw - aim.yaw, (pitch - aim.pitch) * 1.5) > 3) { aim.yaw = yaw; aim.pitch = pitch; }
      const close = Math.hypot((cursor.x - here.x) * innerWidth, (cursor.y - here.y) * innerHeight) < 110;
      if (close && !near) { wink(3.2); if (perk < 0) perk = 0; } // come close and it shuts its eyes at you, slowly, as cats do
      near = close; glance = between(0.5, 1.5);
    } else if ((glance -= dt) < 0) {
      const you = Math.random() < 0.45; near = false;
      aim.yaw = you ? between(-3, 3) : between(LEFT * 0.85, RIGHT); aim.pitch = you ? 0 : between(DOWN * 0.7, UP * 0.7); glance = you ? between(2.5, 5) : between(1.2, 3.2);
    }
    for (const k of ["yaw", "pitch"]) { // a head has weight: it's off quickly and settles
      if (k === "yaw" && Math.abs(aim.yaw - now.yaw) > 34 && Math.abs(speed.yaw) < 4 && Math.random() < 0.05) wink();
      speed[k] += ((aim[k] - now[k]) * 62 - speed[k] * 15.5) * dt; now[k] += speed[k] * dt;
    }
    u.at.value.set(place(YAWS, now.yaw), place(PITCHES, now.pitch));
    if ((nextBlink -= dt) < 0) { wink(); nextBlink = Math.random() < 0.2 ? 0.35 : between(2.4, 6.5); }
    if (shut >= 0) { shut += dt / slow; u.blink.value = shut < 0.09 ? shut / 0.09 : shut < 0.15 ? 1 : Math.max(0, 1 - (shut - 0.15) / 0.13); if (shut > 0.28) { shut = -1; u.blink.value = 0; } }
    if ((nextEar -= dt) < 0) { perk = 0; nextEar = between(5, 12); }
    if (perk >= 0) { perk += dt; u.ear.value = Math.max(0, Math.sin(Math.min(perk / 0.34, 1) * Math.PI * 2 - 0.4)); if (perk > 0.34) { perk = -1; u.ear.value = 0; } }
    if ((nextTail -= dt) < 0) { swish = 0; nextTail = between(4, 9); }
    if (swish >= 0) { swish += dt; const s = swish / 2.4; u.flick.value = 2 + Math.sin(s * Math.PI * 4) * Math.sin(Math.min(1, s) * Math.PI) * 1.9; if (s > 1) { swish = -1; u.flick.value = 2; } }
    u.breath.value = Math.sin(t * 1.9);
  }
  return { mesh, update };
}
