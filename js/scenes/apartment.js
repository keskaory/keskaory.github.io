// Beyond the Work, at dusk. My room, seen from the door: the last sun coming in low through the
// window, the paper lamp already on.
//
// Everything in it is a picture rendered in Blender (dev/room), from the room and one from close to
// each thing; a click cuts to the close one, with no words beside it. What moves is live: the
// television, dust in the sun, leaves coming down outside. VIEWS repeats the cameras in dev/room/room.py and home.py;
// change them together.
//
// Coordinates: metres; the floor at y = 0, the window wall at z = -1.9, the door toward +z.
import * as THREE from "three";
import { linkOr } from "../lib/content.js";
import { developed, dust, hang, picture, portrait, stand } from "../objects/plates.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const WIDE = 2.0, TALL = 0.62;
const view = (from, to, up, aspect) => ({ from: V(...from), to: V(...to), up, aspect });
const pair = ([a, t, u], [b, s, v]) => ({ wide: view(a, t, u, WIDE), tall: view(b, s, v, TALL) });
// close to a thing: `off` from it, and further back on a phone
const close = (t, off, up, offTall = off) => pair([t.map((v, i) => v + off[i]), t, up], [t.map((v, i) => v + offTall[i] * 1.45 + (i === 1 ? 0.08 : 0)), t, up + 10]);
const bottle = (x, y, z, dx = 0.02) => pair([[x + dx, y + 0.035, z + 0.42], [x, y, z], 25], [[x + dx, y + 0.06, z + 0.52], [x, y, z], 30]);
const POSTER_Y = [1.6, 1.615, 1.59, 1.61];
const VIEWS = {
  rest: pair([[1.66, 1.45, 2.5], [-0.5, 0.76, -1.0], 54], [[1.4, 1.6, 2.5], [0.1, 0.72, -0.95], 72]),
  books: close([-1.93, 0.76, -1.4], [0.66, 0.1, 0.1], 36, [0.86, 0.12, 0.14]),
  laptop: close([-0.54, 0.515, -0.37], [0.32, 0.26, 0.5], 38),
  crt: close([-1.78, 0.62, 0.05], [0.95, 0.08, 0.5], 36),
  jewelry: close([0.81, 0.58, -1.47], [-0.16, 0.26, 0.26], 30),
  photos: pair([[1.5, 1.48, -0.9], [1.6, 1.5, -1.89], 41], [[1.6, 1.5, -0.62], [1.6, 1.5, -1.89], 68]),
  ...Object.fromEntries(POSTER_Y.map((y, i) => [`poster${i}`, close([-2.0985, y, -1.5 + i * 0.52], [1.15, 0, 0.12], 36)])),
  ball: close([0.78, 0.12, 0.3], [-0.25, 0.3, 0.55], 36),
  rail: { wide: close([-1.8, 0.93, 1.36], [1.95, 0.36, 0.42], 47).wide, tall: close([-1.8, 0.86, 1.36], [1.5, 0.3, 0.2], 52).tall },
  bottle0: bottle(0.99, 0.62, -1.68, -0.14), bottle1: bottle(1.02, 0.61, -1.55), bottle2: bottle(1.07, 0.61, -1.44),
  // the lens is shifted up out there, so this only has to look level at the front of the building
  alley: pair([[-4.6, -1.5, -15.2], [1.05, -1.5, -2.06], 32.3], [[-3.6, -1.5, -15.2], [-0.75, -1.5, -2.06], 36.8]),
};
const form = () => (portrait() ? "tall" : "wide");
const file = (name, f) => `room/${name}${f === "tall" ? "-tall" : ""}`;

// a picture that can brighten a little round one spot: what's pointed at answers
const plate = map => new THREE.ShaderMaterial({
  uniforms: { map: { value: map }, spot: { value: new THREE.Vector4(0.5, 0.5, 0.1, 0.1) }, k: { value: 0 }, up: { value: 1 } },
  vertexShader: "varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
  fragmentShader: /* glsl */ `
    uniform sampler2D map; uniform vec4 spot; uniform float k, up; varying vec2 vUv;
    void main() {
      vec2 d = (vUv - spot.xy) / spot.zw;
      gl_FragColor = vec4(texture2D(map, vUv).rgb * up * (1.0 + k * 0.55 * exp(-dot(d, d))), 1.0);
    }`,
  depthWrite: false,
});

// where the sun comes in: back along it from a point, does it leave by the window?
const inSun = p => { const s = (p.z + 1.9) / 2, x = p.x - s, y = p.y + s; return x > -1.2 && x < 0.6 && y > 0.88 && y < 2.2; };

export function buildApartment(scene, content, { reducedMotion = false } = {}) {
  const { fragrances, site } = content, posters = (content.collections?.posters?.items || []).slice(0, 4);
  scene.background = new THREE.Color("#0c0b0b");

  const leaf = new THREE.Shape([[0, -0.05], [0.026, -0.008], [0.014, 0.022], [0, 0.05], [-0.014, 0.022], [-0.026, -0.008]].map(([x, y]) => new THREE.Vector2(x, y)));
  const leafShape = new THREE.ShapeGeometry(leaf), leafColors = ["#a8412a", "#8a3224", "#c0632f"].map(color => new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide }));
  const leaves = Array.from({ length: 11 }, (_, i) => { const m = new THREE.Mesh(leafShape, leafColors[i % 3]); m.renderOrder = 2; return m; });

  // ---- the pictures of the room and of the building outside, one set for wide screens and one for tall
  const sets = {};
  function setFor(f) {
    if (sets[f]) return sets[f];
    const R = VIEWS.rest[f], O = VIEWS.alley[f];
    const room = hang(R, 6, plate(picture(file("rest", f))), 0), dark = hang(O, 11, plate(picture(file("alley-off", f))), 0), lamp = hang(O, 10.9, new THREE.MeshBasicMaterial({ map: picture(file("alley-on", f)), transparent: true, depthWrite: false }), 1);
    [room, dark, lamp].forEach(m => { m.visible = false; scene.add(m); });
    return (sets[f] = { room, dark, lamp });
  }

  // ---- the close pictures: fetched once you're in the room, on the graphics card only while you look
  const near = {};
  function closeUp(name, f = form()) {
    const key = file(name, f); if (near[key]) return near[key];
    const map = new THREE.Texture(); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
    const p = (near[key] = { mesh: hang(VIEWS[name][f], 6, plate(map), 0), map, ready: false, up: 0 }); p.mesh.material.uniforms.up.value = 0;
    const img = new Image(); img.src = new URL(`../../assets/${key}.webp`, import.meta.url).href;
    p.loaded = img.decode().then(() => { map.image = img; map.needsUpdate = true; p.ready = true; }).catch(() => {});
    return p;
  }
  let fetching = false;
  async function fetchAll() { // one after another, so it never crowds out anything else
    if (fetching) return; fetching = true;
    for (const name of Object.keys(VIEWS)) if (name !== "rest" && name !== "alley") await closeUp(name).loaded;
  }

  // ---- the television, still on: a slow drift of colour under the lines of the tube
  const tv = new THREE.ShaderMaterial({
    uniforms: { time: { value: 0 }, a: { value: new THREE.Color() }, b: { value: new THREE.Color() } },
    vertexShader: "varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
    fragmentShader: /* glsl */ `
      uniform float time; uniform vec3 a, b; varying vec2 vUv;
      float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
      void main() {
        float d = dot(vUv, vec2(0.6, 0.4)) + 0.10 * sin(vUv.y * 5.0 + time * 0.35);
        vec3 c = mix(a, b, smoothstep(0.0, 0.5 + 0.2 * sin(time * 0.3), d) * (1.0 - smoothstep(0.55, 1.0, d) * 0.8));
        c += (hash(floor(vUv * vec2(160.0, 120.0)) + floor(time * 12.0)) - 0.5) * 0.05;
        c *= 1.0 - 0.22 * (0.5 + 0.5 * sin(vUv.y * 120.0 * 3.14159)) * smoothstep(0.004, 0.001, fwidth(vUv.y));
        vec2 e = abs(vUv - 0.5) * 2.0; c *= 1.0 - 0.5 * pow(max(e.x, e.y), 6.0);
        gl_FragColor = vec4(c * (0.95 + 0.05 * sin(time * 9.0)), 1.0);
      }`,
    depthWrite: false, side: THREE.DoubleSide,
  });
  const CHANNELS = [["#4a7ea6", "#f0b56c"], ["#8d4152", "#f2c88e"], ["#3b7563", "#cfe3d6"]];
  let channel = 0;
  const tune = () => CHANNELS[channel % 3].forEach((c, i) => tv.uniforms["ab"[i]].value.set(c));
  tune();
  const face = new THREE.Shape(), fw = 0.17, fh = 0.13, fr = 0.03; // the opening in its front, round-cornered
  face.moveTo(-fw + fr, -fh); face.lineTo(fw - fr, -fh); face.quadraticCurveTo(fw, -fh, fw, -fh + fr); face.lineTo(fw, fh - fr); face.quadraticCurveTo(fw, fh, fw - fr, fh); face.lineTo(-fw + fr, fh); face.quadraticCurveTo(-fw, fh, -fw, fh - fr); face.lineTo(-fw, -fh + fr); face.quadraticCurveTo(-fw, -fh, -fw + fr, -fh);
  const tube = new THREE.ShapeGeometry(face, 8), at = tube.attributes.position;
  for (let i = 0; i < at.count; i++) tube.attributes.uv.setXY(i, at.getX(i) / (2 * fw) + 0.5, at.getY(i) / (2 * fh) + 0.5);
  const screen = new THREE.Mesh(tube, tv); screen.position.set(-0.02, 0.215, 0.213); screen.renderOrder = 2;
  const set = new THREE.Group(); set.position.set(-1.8, 0.4175, 0.02); set.rotation.y = Math.PI / 2 - 0.45; set.add(screen); scene.add(set);

  const motes = dust(90, r => V(-1.2 + r() * 3.6, 0.05 + r() * 2.1, -1.8 + r() * 3.4), inSun); scene.add(motes);

  // ---- what can be clicked: plain boxes round each thing
  const artifacts = [], unseen = new THREE.MeshBasicMaterial({ visible: false });
  const add = (id, name, size, pos, more = {}) => {
    const hit = new THREE.Mesh(new THREE.BoxGeometry(...size), unseen); hit.position.set(...pos); hit.rotation.y = more.turn || 0; hit.userData.id = id; scene.add(hit);
    artifacts.push({ id, name, stop: "rest", hit, object: hit, wordless: true, cut: true, focus: hit.position, caption: "", examine: () => { closeUp(name); return stand(VIEWS[name][form()]); }, leave: () => { const s = stand(VIEWS[name][form()]); return { ...s, fov: s.fov * 0.92 }; }, ...more });
  };
  const H = [0.12, 0.1, 0.1];
  [[0.99, -1.68], [1.02, -1.55], [1.07, -1.44]].forEach(([x, z], i) => fragrances[i] && add(fragrances[i].id, `bottle${i}`, [0.07, H[i] * 1.1, 0.07], [x, 0.56 + H[i] / 2, z], { caption: fragrances[i].name }));
  add("apt-books", "books", [0.4, 0.95, 1.1], [-1.93, 0.48, -1.28], { caption: "Manga" });
  add("apt-laptop", "laptop", [0.36, 0.26, 0.3], [-0.54, 0.52, -0.37], { turn: 0.4, caption: "The laptop", panel: () => ({ actions: linkOr(site.links.github, "") ? [{ label: "GitHub", href: site.links.github }] : [] }) });
  add("apt-crt", "crt", [0.5, 0.42, 0.45], [-1.8, 0.62, 0.02], { turn: Math.PI / 2 - 0.45, caption: "The television", onExamine: () => { channel++; tune(); } });
  add("apt-jewelry", "jewelry", [0.14, 0.08, 0.14], [0.81, 0.57, -1.47], { caption: "Rings and chains" });
  add("apt-photos", "photos", [0.75, 0.53, 0.05], [1.6, 1.5, -1.87], { caption: "Polaroids" });
  posters.forEach((p, i) => add(`apt-poster-${p.id}`, `poster${i}`, [0.03, 0.6, 0.6 * (p.shape || 0.667)], [-2.0985, POSTER_Y[i], -1.5 + i * 0.52], { caption: p.title }));
  add("apt-volleyball", "ball", [0.21, 0.21, 0.21], [0.78, 0.105, 0.3], { caption: "The volleyball" });
  add("apt-rail", "rail", [0.5, 1.6, 1.34], [-1.8, 0.85, 1.36], { caption: "The clothes rail" });

  // what's pointed at, on the room's picture: its middle, and how far it reaches
  const eye = new THREE.PerspectiveCamera(), corner = V(0, 0, 0), span = new THREE.Box3(), box = new THREE.Box3();
  function spotOn(a, f) {
    const v = VIEWS.rest[f], k = Math.tan(THREE.MathUtils.degToRad(v.up) / 2) * 1.05; // as plates.js hangs it
    eye.position.copy(v.from); eye.lookAt(v.to); eye.fov = THREE.MathUtils.radToDeg(Math.atan(k)) * 2; eye.aspect = v.aspect; eye.updateProjectionMatrix(); eye.updateMatrixWorld();
    a.hit.updateMatrixWorld(); box.setFromObject(a.hit); span.makeEmpty();
    for (let i = 0; i < 8; i++) span.expandByPoint(corner.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).project(eye));
    const w = (span.max.x - span.min.x) / 2, h = (span.max.y - span.min.y) / 2;
    return new THREE.Vector4((span.min.x + span.max.x) / 4 + 0.5, (span.min.y + span.max.y) / 4 + 0.5, Math.max(0.02, w * 0.62), Math.max(0.03, h * 0.62));
  }

  // a few leaves coming down off the maple while you look at the building: they hang in front of its
  // picture, measured from the middle of it, and go round again once they're out of the frame
  const DROP = 8;
  function fall(t) {
    const wide = form() === "wide" ? 1 : 0.4;
    leaves.forEach((m, i) => {
      const k = i * 2.399, y = (t * (0.62 + 0.05 * (i % 4)) + i * 1.37) % DROP; // metres fallen
      m.position.set(((i * 0.618) % 1 * 9 - 3.6) * wide - y * 0.16 + Math.sin(t * 1.3 + k) * 0.22, DROP / 2 - y, 0.6 + (i % 5) * 0.8);
      m.rotation.set(t * (1.1 + 0.2 * (i % 3)) + k, t * 0.8 + k * 2, Math.sin(t * 1.3 + k) * 0.9);
    });
  }

  let outside = false, home = 0, switchAt = -1, push = 0, shown = null, pointed = null;
  setFor(form());
  return {
    artifacts,
    look: developed,
    shots: { get rest() { return stand(VIEWS.rest[form()]); } },
    portal: () => ({ shot: stand(VIEWS.rest[form()]), glass: V(-0.3, 1.5, -1.9) }),
    // from across the street. Arriving, the window is dark, then the lamp comes on; leaving, it's dark
    exterior: {
      shot: () => stand(VIEWS.alley[form()]),
      setLit(on) { outside = on; },
      cue(kind) { push = 0; home = 0; switchAt = kind === "arrive" ? (reducedMotion ? 0 : 1.0) : -1; },
    },
    restFocus: () => V(-0.3, 0.5, -0.6),
    dof: { rest: 0, examine: 0 },
    lights: {},
    update(t, dt, held, hovered) {
      const f = form(), now = setFor(f), tall = f === "tall";
      if (!outside) fetchAll();
      // one picture at a time
      const p = held && !outside ? closeUp(held.name, f) : null;
      if (p !== shown) {
        if (shown) { scene.remove(shown.mesh); shown.map.dispose(); }
        if (p) { p.up = 0; scene.add(p.mesh); }
        shown = p;
      }
      if (p) { p.up = Math.min(1, p.up + (p.ready ? (reducedMotion ? 1 : dt / 0.22) : 0)); p.mesh.material.uniforms.up.value = p.up; }
      Object.values(sets).forEach(s => { s.room.visible = s === now && !outside && !p; s.dark.visible = s.lamp.visible = s === now && outside; });
      set.visible = !outside && (p ? ["crt", "rail"].includes(held.name) && p.up === 1 : !tall);
      motes.visible = !outside && !p && !reducedMotion;

      if (switchAt >= 0) { switchAt -= dt; if (switchAt < 0) home = 0.001; }
      if (home > 0) home = Math.min(1, home + dt / 0.12); // a switch, not a fade
      if (outside && !reducedMotion) { if (leaves[0].parent !== now.dark) now.dark.add(...leaves); fall(t); }
      now.lamp.material.opacity = home; now.lamp.visible &&= home > 0;
      push += dt; now.dark.scale.setScalar(1 + (reducedMotion ? 0 : Math.min(push, 6) * 0.006)); now.lamp.scale.copy(now.dark.scale);

      const u = now.room.material.uniforms;
      if (hovered && hovered !== pointed) { pointed = hovered; u.spot.value.copy(spotOn(hovered, f)); u.k.value *= 0.3; }
      if (!hovered) pointed = null;
      u.k.value += ((hovered ? 1 : 0) - u.k.value) * Math.min(1, dt * 7);
      tv.uniforms.time.value = reducedMotion ? 2 : t; motes.material.uniforms.time.value = t;
    },
  };
}
