// Selected Work, mid afternoon. A small coffee shop with the sun coming in: one table at the
// window, a coffee on it, and the menu. The menu holds the projects and experience.
//
// The room is a set of pictures rendered in Blender (dev/cafe), where light behaves: the garden,
// the room round the window, and the furniture, each hung at its own distance so they shift
// against each other as the camera drifts. What moves is live: the menu, steam, dust in the
// sun, the leaves outside. VIEWS repeats the cameras in dev/cafe/cafe.py; change them together.
//
// Coordinates: metres; the floor at y = 0, the window wall at z = 0, the room toward +z.
import * as THREE from "three";
import { createCat } from "../objects/cat.js";
import { createMenu } from "../objects/menu.js";
import { steam } from "../objects/steam.js";
import { makeHandle, pose } from "../core/handling.js";
import { cutout, developed, dust, hang, heldBefore, picture, portrait, stand } from "../objects/plates.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const VIEWS = { // from, to, how much is seen up and down (degrees), width to height, and the patch of table under the menu
  rest: { from: V(0.14, 1.78, 3.3), to: V(0.24, 1.0, 0), up: 42.55, aspect: 2.2, bare: [0.27, 0.41, 0.14, 0.27] },
  "rest-tall": { from: V(-0.22, 1.8, 3.15), to: V(-0.3, 0.93, 0), up: 58, aspect: 0.8, bare: [0.31, 0.54, 0.24, 0.35] },
  street: { from: V(0.75, 1.5, -7.2), to: V(0.75, 1.98, -0.34), up: 37, aspect: 2.2 },
  "street-tall": { from: V(-0.1, 1.6, -7.4), to: V(-0.1, 2.2, -0.34), up: 50, aspect: 0.8 },
};
const TABLE = 0.745, MENU = V(-0.4, TABLE, 1.22), MENU_TURN = THREE.MathUtils.degToRad(-9), CUP = V(-0.13, TABLE, 1.07);
const TO_SUN = V(0.307, 0.656, -0.69);
const tan = up => Math.tan(THREE.MathUtils.degToRad(up) / 2);

// the garden: leaves stir a little, the ground doesn't
const stirring = map => new THREE.ShaderMaterial({
  uniforms: { map: { value: map }, time: { value: 0 } },
  vertexShader: "varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
  fragmentShader: /* glsl */ `
    uniform sampler2D map; uniform float time; varying vec2 vUv;
    float leafy(vec3 c) { return smoothstep(0.0, 0.05, c.g - c.r) * smoothstep(0.03, 0.12, c.g - c.b); } // the house, the trunks and the bench keep still
    void main() {
      float gust = 0.6 + 0.4 * sin(time * 0.37 + vUv.x * 5.0);
      vec2 o = vec2(sin(time * 1.1 + vUv.x * 46.0 + vUv.y * 31.0) + 0.6 * sin(time * 1.9 + vUv.y * 74.0), 0.6 * sin(time * 1.4 + vUv.x * 58.0)) * 0.00075 * gust;
      vec4 still = texture2D(map, vUv), moved = texture2D(map, vUv + o * smoothstep(0.62, 0.8, vUv.y));
      gl_FragColor = mix(still, moved, max(leafy(still.rgb), leafy(moved.rgb)));
    }`,
});

// the sun comes in by the window and nowhere else
const inBeam = p => { const s = (p.z + 0.24) / -TO_SUN.z, x = p.x + TO_SUN.x * s, y = p.y + TO_SUN.y * s; return x > -1.65 && x < 0.65 && y > 0.95 && y < 2.9; };

export function buildCafe(scene, content, { reducedMotion = false } = {}) {
  scene.background = new THREE.Color("#0b0f0f");

  // ---- the pictures: one set for wide screens, one for tall, fetched when first needed
  const sets = {};
  function setFor(tall) {
    const key = tall ? "tall" : "wide"; if (sets[key]) return sets[key];
    const inName = tall ? "rest-tall" : "rest", outName = tall ? "street-tall" : "street", I = VIEWS[inName], O = VIEWS[outName];
    const inside = new THREE.Group(), outside = new THREE.Group();
    const garden = stirring(picture(`cafe/${inName}-garden`)), bare = cutout(picture(`cafe/${inName}-bare`));
    const patch = hang(I, 2.75, bare, 3, I.bare); patch.visible = false;
    inside.add(hang(I, 8, garden, 0), hang(I, 3.6, cutout(picture(`cafe/${inName}-room`)), 1), hang(I, 2.76, cutout(picture(`cafe/${inName}-things`)), 2), patch);
    const cat = createCat(I, `cafe-${key}`, 3.5, 1.5, { reducedMotion }); inside.add(cat.mesh); // on the sill
    const front = hang(O, 6.8, new THREE.MeshBasicMaterial({ map: picture(`cafe/${outName}`) }), 0); outside.add(front);
    const wisp = steam(0.1, 0.26, 0.5); wisp.position.set(-2.1, 0.96, 3.65); wisp.lookAt(O.from); wisp.material.depthTest = false; outside.add(wisp); // someone's coffee, on the corner table (dev/cafe/back.py)
    inside.visible = outside.visible = false; scene.add(inside, outside);
    return (sets[key] = { I, O, inside, outside, garden, patch, front, wisp, cat });
  }
  let now = setFor(portrait()), lit = false;
  const live = new THREE.Group(); scene.add(live); // what's real inside
  function dress() {
    now = setFor(portrait());
    Object.values(sets).forEach(s => { s.inside.visible = s === now && !lit; s.outside.visible = s === now && lit; });
    live.visible = !lit;
  }

  // on a squarer window you turn toward the table, so the menu stays in frame
  const rest = () => (portrait() ? stand(VIEWS["rest-tall"]) : stand(VIEWS.rest, V(-0.75, 0, 0)));

  // ---- the menu. Closed, it wears a picture of itself taken in the same light, so it belongs on
  // the table; picked up, it leaves the window's shadow behind and is lit evenly
  const menu = createMenu(content); live.add(menu.group);
  const cover = new THREE.ShaderMaterial({
    uniforms: { lying: { value: picture("cafe/menu") }, held: { value: picture("cafe/menu-shade") }, k: { value: 0 } },
    vertexShader: "varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
    fragmentShader: "uniform sampler2D lying, held; uniform float k; varying vec2 vUv; void main() { gl_FragColor = mix(texture2D(lying, vUv), texture2D(held, vUv), k); }",
  });
  const edge = new THREE.MeshBasicMaterial({ color: "#3a1512" }), pages = new THREE.MeshBasicMaterial({ color: "#5b5040" });
  menu.hits[0].material = [pages, edge, cover, edge, pages, edge];
  const LEAD = 0.22, TIP = 0.32, TILT = 0.1;
  let pickTip = 0;
  const heldAt = shot => heldBefore(shot, { away: shot.away, rise: shot.rise, tilt: TILT }); // a touch above the middle, so the reading bar has room
  const readShot = () => { // a step toward the table, the open menu filling as much of the screen as fits
    const r = rest(), tall = portrait(), fov = tall ? r.fov : Math.min(38, r.fov), k = 2 * tan(fov), a = innerWidth / innerHeight, phone = tall && innerWidth < 600;
    menu.fold(phone); // side by side, unless it's a phone
    const { w, h } = menu.size, away = Math.max(h / ((phone ? 0.64 : 0.8) * k), (w + 0.01) / (0.94 * k * a)), f = r.target.clone().sub(r.position).normalize();
    return { side: "reader", position: r.position.clone().addScaledVector(f, 0.3), target: r.target, fov, away, rise: away * k * (phone ? 0.045 : tall ? 0.1 : 0.07) };
  };
  // the far edge tips up off the table, hinged on the near one; then it lifts clear and comes to you
  const handle = makeHandle(menu.group, {
    home: pose(MENU.x, MENU.y, MENU.z, 0, MENU_TURN, 0), held: heldAt(readShot()), duration: 1.0, lead: LEAD, lift: 0.08,
    extra: (k, p) => {
      pickTip = TIP * THREE.MathUtils.smoothstep(p, 0, LEAD) * (1 - THREE.MathUtils.smoothstep(k, 0.05, 0.55));
      cover.uniforms.k.value = THREE.MathUtils.smoothstep(p, LEAD * 0.4, 0.6);
      menu.setOpen(k > 0.72);
    },
  });
  menu.hits[0].userData.id = "magazine"; menu.left.userData.id = "magazine:prev"; menu.right.userData.id = "magazine:next";
  // light for its pages once it's in your hands
  const sun = new THREE.DirectionalLight("#fff0da", 0.5); sun.position.set(-1, 3, 4); live.add(sun, new THREE.HemisphereLight("#eef2ee", "#a08a70", 0.5));

  const vapour = steam(0.13, 0.24, 0.3); vapour.position.set(CUP.x, TABLE + 0.175, CUP.z); live.add(vapour);
  const motes = dust(110, r => V(-1.9 + r() * 2.8, 0.75 + r() * 1.7, 0.15 + r() * 2.1), inBeam); live.add(motes);
  dress();

  const artifact = {
    id: "magazine", stop: "rest", hits: [menu.hits[0]], object: menu.group, handle, reader: menu, caption: "Browse my work",
    examine() { const s = readShot(); handle.setHeld(heldAt(s)); return s; },
    leave: readShot, release() {}, panel: () => ({}), focus: new THREE.Vector3(),
  };

  let hoverTip = 0, push = 0;
  return {
    artifacts: [artifact], magazine: menu,
    look: developed,
    shots: { get rest() { return rest(); } },
    portal: () => ({ shot: rest(), glass: V(-0.5, 1.9, 0) }),
    exterior: {
      shot: () => stand(portrait() ? VIEWS["street-tall"] : VIEWS.street),
      setLit(on) { lit = on; dress(); },
      cue() { push = 0; }, // held, with the slowest of moves in
    },
    restFocus: () => MENU,
    dof: { rest: 0, examine: 0.022 },
    lights: {},
    update(t, dt, held, hovered, camera) {
      if (sets[portrait() ? "tall" : "wide"] !== now) dress();
      push += dt; now.front.scale.setScalar(1 + (reducedMotion ? 0 : Math.min(push, 6) * 0.006));
      handle.update(dt, held === artifact, reducedMotion);
      hoverTip += ((hovered === artifact && handle.progress === 0 ? 1 : 0) - hoverTip) * Math.min(1, dt * 7);
      menu.tip.rotation.x = Math.max(hoverTip * 0.12, pickTip); // pointed at, it lifts as if about to be taken
      const gone = THREE.MathUtils.smoothstep(handle.progress, LEAD, LEAD + 0.35); // its shadow leaves the table with it
      now.patch.visible = gone > 0; now.patch.material.opacity = gone;
      menu.group.updateMatrixWorld(); artifact.focus.setFromMatrixPosition(menu.group.matrixWorld);
      menu.update(dt); if (!lit) now.cat.update(t, dt, camera);
      const st = reducedMotion ? 3 : t;
      vapour.material.uniforms.time.value = now.wisp.material.uniforms.time.value = st * 0.55; now.garden.uniforms.time.value = motes.material.uniforms.time.value = reducedMotion ? 0 : t;
      motes.visible = handle.progress < 0.5;
    },
  };
}
