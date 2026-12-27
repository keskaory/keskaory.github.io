// Beyond the Work, at dusk. My room, seen from the door: the last sun coming in low through the
// window, the paper lamp already on.
//
// Everything in it is a picture rendered in Blender (dev/room), from the room and one from close to
// each thing; a click cuts to the close one, with no words beside it. What moves is live: the
// record going round, dust in the sun, leaves coming down outside. VIEWS repeats the cameras in dev/room/room.py and home.py;
// change them together.
//
// Coordinates: metres; the floor at y = 0, the window wall at z = -1.9, the door toward +z.
import * as THREE from "three";
import { linkOr } from "../lib/content.js";
import { createCat } from "../objects/cat.js";
import { createNowPlaying } from "../ui/now-playing.js";
import { developed, dust, hang, picture, portrait, stand } from "../objects/plates.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const WIDE = 2.0, TALL = 0.62;
const view = (from, to, up, aspect) => ({ from: V(...from), to: V(...to), up, aspect });
const pair = ([a, t, u], [b, s, v]) => ({ wide: view(a, t, u, WIDE), tall: view(b, s, v, TALL) });
// close to a thing: `off` from it, and further back on a phone
const close = (t, off, up, offTall = off) => pair([t.map((v, i) => v + off[i]), t, up], [t.map((v, i) => v + offTall[i] * 1.45 + (i === 1 ? 0.08 : 0)), t, up + 10]);
const bottle = (x, y, z, dx = 0.02) => pair([[x + dx, y + 0.035, z + 0.42], [x, y, z], 25], [[x + dx, y + 0.06, z + 0.52], [x, y, z], 30]);
const POSTER_Y = [1.6, 1.615, 1.59, 1.61];
const RECORD_Z = [0.075, -0.462, -0.978, -1.502]; // on the ledge above them, as in dev/room/records.py
const VIEWS = {
  rest: pair([[1.66, 1.45, 2.5], [-0.5, 0.76, -1.0], 54], [[1.4, 1.6, 2.5], [0.1, 0.72, -0.95], 72]),
  books: { wide: close([-1.93, 0.62, -1.27], [0.98, 0.15, 0.07], 36).wide, tall: close([-1.93, 0.62, -1.24], [1.36, 0.14, 0.03], 36).tall },
  laptop: close([-0.54, 0.515, -0.37], [0.32, 0.26, 0.5], 38),
  record: close([-1.88, 0.62, 0.02], [0.8, 0.5, 0.16], 36),
  jewelry: close([0.81, 0.58, -1.47], [-0.16, 0.26, 0.26], 30),
  photos: pair([[1.5, 1.48, -0.9], [1.6, 1.5, -1.89], 34], [[1.6, 1.5, -0.62], [1.6, 1.5, -1.89], 63]),
  ...Object.fromEntries(POSTER_Y.map((y, i) => [`poster${i}`, close([-2.0985, y, -1.5 + i * 0.52], [1.15, 0, 0.12], 36)])),
  ...Object.fromEntries(RECORD_Z.map((z, i) => [`vinyl${i}`, close([-2.075, 2.155, z], [0.86, -0.04, 0.03], 36)])),
  ball: close([0.78, 0.12, 0.3], [-0.25, 0.3, 0.55], 36),
  rail: { wide: close([-1.8, 0.93, 1.36], [1.95, 0.36, 0.42], 47).wide, tall: close([-1.8, 0.86, 1.36], [1.5, 0.3, 0.2], 52).tall },
  bottle0: bottle(0.99, 0.62, -1.68, -0.14), bottle1: bottle(1.02, 0.61, -1.55), bottle2: bottle(1.07, 0.61, -1.44),
  // the lens is shifted up out there, so this only has to look level at the front of the building
  alley: pair([[-4.6, -1.5, -15.2], [1.05, -1.5, -2.06], 32.3], [[-3.6, -1.5, -15.2], [-0.75, -1.5, -2.06], 36.8]),
};
const form = () => (portrait() ? "tall" : "wide");
const nearForm = name => (name === "photos" && innerWidth / innerHeight < 1.3 ? "tall" : form()); // the wall is wide: a squarish window needs the picture with more round it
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
  const { fragrances, site } = content, posters = (content.collections?.posters?.items || []).slice(0, 4), records = (content.collections?.records?.items || []).slice(0, 4);
  scene.background = new THREE.Color("#0c0b0b");

  const leaf = new THREE.Shape([[0, -0.05], [0.026, -0.008], [0.014, 0.022], [0, 0.05], [-0.014, 0.022], [-0.026, -0.008]].map(([x, y]) => new THREE.Vector2(x, y)));
  const leafShape = new THREE.ShapeGeometry(leaf), leafColors = ["#a8412a", "#8a3224", "#c0632f"].map(color => new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide }));
  const leaves = Array.from({ length: 11 }, (_, i) => { const m = new THREE.Mesh(leafShape, leafColors[i % 3]); m.renderOrder = 2; return m; });

  // ---- the pictures of the room and of the building outside, one set for wide screens and one for tall
  const sets = {};
  function setFor(f) {
    if (sets[f]) return sets[f];
    const R = VIEWS.rest[f], O = VIEWS.alley[f];
    const room = hang(R, 6, plate(picture(file("rest", f))), 0), dark = hang(O, 11, plate(picture(file("alley-off", f))), 0);
    const cat = createCat(R, `room-${f}`, 5.99, 0.5, { reducedMotion });
    [room, dark, cat.mesh].forEach(m => { m.visible = false; scene.add(m); });
    return (sets[f] = { room, dark, cat });
  }

  // ---- the close pictures: fetched once you're in the room, on the graphics card only while you look
  const near = {};
  function closeUp(name, f = nearForm(name)) {
    const key = file(name, f); if (near[key]) return near[key];
    const map = new THREE.Texture(); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
    const p = (near[key] = { mesh: hang(VIEWS[name][f], 6, plate(map), 0), map, ready: false, up: 0 }); p.mesh.material.uniforms.up.value = 0;
    const img = new Image(); img.src = new URL(`../../assets/${key}.webp`, import.meta.url).href;
    p.loaded = img.decode().then(() => { map.image = img; map.needsUpdate = true; p.ready = true; }).catch(() => {});
    return p;
  }
  let fetching = false;
  async function fetchAll() { // one after another, so it never crowds out anything else
    if (fetching) return; fetching = true; playing.refresh();
    for (const name of Object.keys(VIEWS)) if (name !== "rest" && name !== "alley") await closeUp(name).loaded;
  }

  // ---- the record, playing. Its picture has a blank paper label; this is the print on it, going round at 33 a
  // minute and multiplied over the paper, so the light on it stays the room's. Where it lies: dev/room/record.py
  const art = Object.assign(document.createElement("canvas"), { width: 256, height: 256 }), ink = art.getContext("2d");
  const ring = (radius, color) => { ink.fillStyle = color; ink.beginPath(); ink.arc(128, 128, radius, 0, 7); ink.fill(); };
  ink.fillStyle = "#fff"; ink.fillRect(0, 0, 256, 256); ring(121, "#5f8794"); ring(113, "#fff"); ring(110, "#5f8794");
  ink.fillStyle = "#fff"; ink.fillRect(18, 104, 220, 7); ink.font = "600 25px Georgia, serif"; ink.textAlign = "center"; ink.fillText("SIDE A", 128, 82);
  ink.font = "17px Georgia, serif"; ink.fillText("33\u2153 RPM", 128, 184); ink.fillRect(84, 200, 88, 3); ink.fillRect(98, 209, 60, 3); ring(9, "#fff");
  const print = new THREE.CanvasTexture(art); print.colorSpace = THREE.SRGBColorSpace; print.anisotropy = 8;
  const label = new THREE.Mesh(new THREE.CircleGeometry(0.0497, 64), new THREE.MeshBasicMaterial({ map: print, depthWrite: false, toneMapped: false, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor }));
  label.rotation.order = "YXZ"; label.rotation.x = -Math.PI / 2; label.position.set(-1.84, 0.5132, 0.065); label.renderOrder = 2; scene.add(label);

  // what I'm really listening to, if it's connected (dev/spotify): it turns while something's on
  const playing = createNowPlaying(content.collections?.record?.nowPlaying); let turned = 0.6, speed = 1;

  const motes = dust(90, r => V(-1.2 + r() * 3.6, 0.05 + r() * 2.1, -1.8 + r() * 3.4), inSun); scene.add(motes);

  // ---- what can be clicked: plain boxes round each thing
  const artifacts = [], unseen = new THREE.MeshBasicMaterial({ visible: false });
  const add = (id, name, size, pos, more = {}) => {
    const hit = new THREE.Mesh(new THREE.BoxGeometry(...size), unseen); hit.position.set(...pos); hit.rotation.y = more.turn || 0; hit.userData.id = id; scene.add(hit);
    artifacts.push({ id, name, stop: "rest", hit, object: hit, wordless: true, cut: true, focus: hit.position, caption: "", examine: () => { closeUp(name); return stand(VIEWS[name][form()]); }, leave: () => { const s = stand(VIEWS[name][nearForm(name)]); return { ...s, fov: s.fov * 0.92 }; }, ...more });
  };
  const H = [0.12, 0.1, 0.1];
  [[0.99, -1.68], [1.02, -1.55], [1.07, -1.44]].forEach(([x, z], i) => fragrances[i] && add(fragrances[i].id, `bottle${i}`, [0.07, H[i] * 1.1, 0.07], [x, 0.56 + H[i] / 2, z], { caption: fragrances[i].name }));
  add("apt-books", "books", [0.4, 0.95, 1.1], [-1.93, 0.48, -1.28], { caption: "Manga" });
  add("apt-laptop", "laptop", [0.36, 0.26, 0.3], [-0.54, 0.52, -0.37], { turn: 0.4, caption: "The laptop", panel: () => ({ actions: linkOr(site.links.github, "") ? [{ label: "GitHub", href: site.links.github }] : [] }) });
  add("apt-record", "record", [0.38, 0.42, 0.46], [-1.87, 0.62, 0.02], { caption: "The record player", panel: () => ({ card: playing.show() }) });
  add("apt-jewelry", "jewelry", [0.14, 0.08, 0.14], [0.81, 0.57, -1.47], { caption: "Rings and chains" });
  // the Polaroids have writing on them: pick one and you lean in to read it, pick it again and you lean back.
  // They hang in rows of 4, 5 and 4, as in dev/room/live-room.js
  const cards = [4, 5, 4].flatMap((n, row) => Array.from({ length: n }, (_, k) => V(1.6 + (k - (n - 1) / 2) * 0.145, 1.5 + (1 - row) * 0.176, -1.89))).map((at, i) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(0.135, 0.165, 0.01), unseen); m.position.copy(at); m.userData.id = `part:${i}`; scene.add(m); return m;
  });
  let read = null;
  const wall = () => stand(VIEWS.photos[nearForm("photos")]);
  add("apt-photos", "photos", [0.75, 0.53, 0.05], [1.6, 1.5, -1.87], {
    caption: "Polaroids", parts: cards,
    examine: () => { closeUp("photos"); read = null; return wall(); },
    nearer: id => { // no id: back to all of them; null if you were there already
      const m = cards.find(c => c.userData.id === id), was = read; read = m && m !== was ? m : null;
      if (!read) return was ? wall() : null;
      const s = wall(), d = s.position.distanceTo(m.position), k = Math.max(0.096, 0.076 / (innerWidth / innerHeight)); // half of what's seen, up and down: the card and a little round it
      return { ...s, target: m.position.clone(), fov: THREE.MathUtils.radToDeg(Math.atan(k / d)) * 2 };
    },
  });
  posters.forEach((p, i) => add(`apt-poster-${p.id}`, `poster${i}`, [0.03, 0.6, 0.6 * (p.shape || 0.667)], [-2.0985, POSTER_Y[i], -1.5 + i * 0.52], { caption: p.title }));
  records.forEach((r, i) => add(`apt-vinyl-${r.id}`, `vinyl${i}`, [0.06, 0.34, 0.49], [-2.07, 2.16, RECORD_Z[i]], { caption: r.title }));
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

  let outside = false, push = 0, shown = null, pointed = null;
  setFor(form());
  return {
    artifacts,
    look: developed,
    shots: { get rest() { return stand(VIEWS.rest[form()]); } },
    portal: () => ({ shot: stand(VIEWS.rest[form()]), glass: V(-0.3, 1.5, -1.9) }),
    // from across the street, in the last of the daylight
    exterior: {
      shot: () => stand(VIEWS.alley[form()]),
      setLit(on) { outside = on; },
      cue() { push = 0; },
    },
    restFocus: () => V(-0.3, 0.5, -0.6),
    dof: { rest: 0, examine: 0 },
    lights: {},
    update(t, dt, held, hovered, camera) {
      const f = form(), now = setFor(f), tall = f === "tall";
      if (!outside) fetchAll();
      // one picture at a time
      const p = held && !outside ? closeUp(held.name) : null;
      if (p !== shown) {
        if (shown) { scene.remove(shown.mesh); shown.map.dispose(); }
        if (p) { p.up = 0; scene.add(p.mesh); }
        shown = p;
      }
      if (p) { p.up = Math.min(1, p.up + (p.ready ? (reducedMotion ? 1 : dt / 0.22) : 0)); p.mesh.material.uniforms.up.value = p.up; }
      Object.values(sets).forEach(s => { s.room.visible = s.cat.mesh.visible = s === now && !outside && !p; s.dark.visible = s === now && outside; });
      if (now.cat.mesh.visible) now.cat.update(t, dt, camera);
      label.visible = !outside && (p ? ["record", "rail"].includes(held.name) && p.up === 1 : !tall);
      motes.visible = !outside && !p && !reducedMotion;

      if (outside && !reducedMotion) { if (leaves[0].parent !== now.dark) now.dark.add(...leaves); fall(t); }
      push += dt; now.dark.scale.setScalar(1 + (reducedMotion ? 0 : Math.min(push, 6) * 0.006));

      const u = now.room.material.uniforms;
      if (hovered && hovered !== pointed) { pointed = hovered; u.spot.value.copy(spotOn(hovered, f)); u.k.value *= 0.3; }
      if (!hovered) pointed = null;
      u.k.value += ((hovered ? 1 : 0) - u.k.value) * Math.min(1, dt * 7);
      speed += ((playing.stopped ? 0 : 1) - speed) * Math.min(1, dt * 1.6); if (!reducedMotion) turned -= dt * 3.49 * speed; label.rotation.z = turned % (Math.PI * 2); motes.material.uniforms.time.value = t;
    },
  };
}
