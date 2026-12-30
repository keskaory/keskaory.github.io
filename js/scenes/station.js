// Who I Am, early morning, at Berkeley, on the K line.
// An old station hall, the sun low through its tall windows. The train comes in as you arrive and
// opens its doors; the board says what it's doing. The line map hangs over
// the bench, with a ticket (my resume) left on it. Leaving, you ride: the carriage, then the cut.
//
// The place is rendered in Blender (dev/station): a picture for each spot you can stand in, and a
// short film of the train coming in, its doors opening, and closing again. What's live on top: the
// board's letters, the ticket, dust in the sun, the town and the bay going by the carriage window.
// VIEWS repeats the cameras in dev/station/station.py; change them together.
//
// Coordinates: metres; you look along -z, the platform's top at y = 0, the wall with the windows
// at x = -3, the train's side at x = 1.
import * as THREE from "three";
import { ledBoard, ticketTexture } from "../objects/station-textures.js";
import { createLetter } from "../objects/paper.js";
import { developed, dust, film, hang, heldBefore, picture, portrait, stand } from "../objects/plates.js";
import { createCat } from "../objects/cat.js";
import { makeHandle, pose } from "../core/handling.js";
import { linkOr } from "../lib/content.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const WALL = -3, SIDE = 1, CAR = 2.9, BENCH = -1.85, DOOR = -0.2, SEAT = 2.0; // the last three along z
const VIEWS = { // from, to, how much is seen up and down (degrees), width to height
  rest: { from: V(-1.0, 1.58, 6.6), to: V(-0.62, 1.6, -6), up: 42, aspect: 2 },
  "rest-tall": { from: V(-1.2, 1.6, 6.6), to: V(-0.55, 1.75, -6), up: 58, aspect: 0.64 },
  map: { from: V(0.3, 1.66, BENCH - 0.8), to: V(WALL, 1.66, BENCH - 0.8), up: 39, aspect: 2 },
  "map-tall": { from: V(0.1, 0.98, BENCH), to: V(WALL, 0.92, BENCH), up: 64, aspect: 0.64 },
  door: { from: V(-1.48, 1.4, DOOR + 2.3), to: V(1, 1.05, DOOR - 0.2), up: 38, aspect: 2 },
  "door-tall": { from: V(-1.48, 1.4, DOOR + 2.3), to: V(1, 0.85, DOOR - 0.1), up: 54, aspect: 0.64 },
  ride: { from: V(SIDE + 0.5, 1.2, SEAT), to: V(SIDE + CAR, 1.33, SEAT), up: 40, aspect: 2 },
  "ride-tall": { from: V(SIDE + 0.5, 1.2, SEAT), to: V(SIDE + CAR, 1.33, SEAT), up: 56, aspect: 0.64 },
};
const DEPTH = { rest: 9.5, map: 3.4, door: 5, ride: 2.35 }; // how far off each is hung: behind what's live in it
const COMES = 0, OPENS = 6, OPEN = 7.33, CLOSES = 7.375, CLOSED = 8.7; // the film's moments, in seconds

// the sun's way in: up and back through one of the windows
const TO_SUN = V(-0.86, 0.44, -0.27);
const inBeam = p => {
  const s = (WALL - 0.24 - p.x) / TO_SUN.x, y = p.y + TO_SUN.y * s, along = -(p.z + TO_SUN.z * s) + 10.4, bay = Math.floor(along / 3.5), o = along - bay * 3.5;
  return bay !== 3 && y > 1.35 && y < 3.15 && o > 0.6 && o < 2.9;
};

// what goes by the carriage window: Berkeley, the bay, the park by the coffee shop, filmed from this seat
// (dev/station/line.py, which has the same numbers). As slopes from the eye: half its width, its bottom, its top
const OUTSIDE = { wide: 0.8, low: -0.1073, high: 0.2927, far: 2.7 };
// the carriage, with the shadows of what you pass crossing its sunlit side
const carriage = map => new THREE.ShaderMaterial({
  transparent: true, uniforms: { map: { value: map }, at: { value: 0 }, shade: { value: 0 } },
  vertexShader: "varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
  fragmentShader: /* glsl */ `
    uniform sampler2D map; uniform float at, shade; varying vec2 vUv;
    void main() {
      vec4 c = texture2D(map, vUv); if (c.a < 0.02) discard;
      float x = vUv.x * 2.2 + at * 0.55 + vUv.y * 0.5, leaves = 0.5 + 0.28 * sin(x * 2.7) + 0.2 * sin(x * 6.1 + 1.7) + 0.12 * sin(x * 13.0 + vUv.y * 9.0);
      float sun = smoothstep(0.16, 0.55, dot(c.rgb, vec3(0.3, 0.59, 0.11)));
      gl_FragColor = vec4(c.rgb * (1.0 - sun * shade * smoothstep(0.35, 0.85, leaves)), c.a);
    }`,
});
// the carriage behind you, faint in the glass
const reflected = map => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { map: { value: map } },
  vertexShader: "varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
  fragmentShader: "uniform sampler2D map; varying vec2 vUv; void main() { vec4 c = texture2D(map, vec2(0.5 - (vUv.x - 0.5) * 1.55 + 0.12, 0.42 + (vUv.y - 0.5) * 1.5)); gl_FragColor = vec4(c.rgb * c.a * 0.03, 1.0); }",
});

export function buildStation(scene, { site }, { reducedMotion = false } = {}) {
  const { person, links } = site;
  const route = site.route || { line: "K" };
  scene.background = new THREE.Color("#060909");

  // ---- the pictures: one set for wide screens, one for tall, fetched when first needed
  const outside = new THREE.Group(); outside.visible = false; scene.add(outside);
  function beyond(material, order) {
    const { wide, low, high, far } = OUTSIDE, m = new THREE.Mesh(new THREE.PlaneGeometry(2 * wide * far, (high - low) * far), material);
    m.position.set(SIDE + 0.5 + far, 1.2 + (low + high) / 2 * far, SEAT); m.rotation.y = -Math.PI / 2; m.renderOrder = order; material.depthWrite = false; outside.add(m); return m; // they hang in the same place, so neither may claim the depth
  }
  const first = beyond(new THREE.MeshBasicMaterial({ map: picture("station/view") }), -3); // its first moment, in case the film isn't here yet
  const line = reducedMotion ? null : film("station/ride", { later: true }), lineScreen = line && beyond(line.material, -2);
  let here = false; // whether you're at the station
  const wind = () => { if (line?.ready && !ride) line.cue(here ? 0 : HOME - LEAD); }; // have it waiting at the moment the next ride starts from
  line?.loaded.then(wind);
  const sets = {};
  let now, view = "rest";
  function setFor(tall) {
    const key = tall ? "tall" : "wide"; if (sets[key]) return sets[key];
    const set = (sets[key] = { V: {}, plates: {} });
    for (const n of ["rest", "map", "door", "ride"]) {
      const name = tall ? `${n}-tall` : n, map = picture(`station/${name}`); set.V[n] = VIEWS[name];
      set.plates[n] = hang(VIEWS[name], DEPTH[n], n === "ride" ? carriage(map) : new THREE.MeshBasicMaterial({ map }), 0);
      set.plates[n].visible = false; scene.add(set.plates[n]);
    }
    set.glass = hang(set.V.ride, DEPTH.ride + 0.02, reflected(set.plates.ride.material.uniforms.map.value), -1); set.glass.visible = false; scene.add(set.glass);
    set.cat = createCat(set.V.rest, `station-${key}`, DEPTH.rest - 0.03, 2, { reducedMotion }); set.cat.mesh.visible = false; scene.add(set.cat.mesh);
    if (!reducedMotion) { set.film = film(tall ? "station/film-tall" : "station/film"); set.screen = hang(set.V.rest, DEPTH.rest - 0.02, set.film.material, 1); set.screen.visible = false; scene.add(set.screen); }
    return set;
  }
  // which spot you're standing in
  function show(name = view) {
    const set = setFor(portrait());
    if (set !== now) { now?.film?.stop(); now = set; if (act) settle(); }
    view = name;
    Object.values(sets).forEach(s => { for (const n in s.plates) s.plates[n].visible = s === now && n === view; s.glass.visible = s === now && view === "ride"; if (s.screen) s.screen.visible = false; s.cat.mesh.visible = false; });
    outside.visible = view === "ride"; live.visible = view === "rest"; mapFace.visible = view === "rest" || view === "map";
  }
  const shot = (name, lean) => stand(setFor(portrait()).V[name], portrait() ? null : lean);
  const rest = () => shot("rest", V(-0.9, 0, 0));

  // ---- the board: the train, and what it's doing
  const live = new THREE.Group(); scene.add(live);
  const say = status => ledBoard({ line: route.line, colour: route.lit, top: "TRAIN", status });
  const boards = { arriving: say("ARRIVING"), open: say("DOORS OPEN"), closing: say("DOORS CLOSING") };
  const board = new THREE.Mesh(new THREE.PlaneGeometry(1.714, 0.358), new THREE.MeshBasicMaterial({ map: boards.open, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false }));
  board.position.set(-1.35, 2.86, -0.995); board.renderOrder = 3; live.add(board);

  // ---- the line map, over the bench. It's in the pictures; this is where you click, and its light coming up a little as you point at it
  const mapFace = new THREE.Mesh(new THREE.PlaneGeometry(1.62, 0.648), new THREE.MeshBasicMaterial({ color: 0, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false }));
  mapFace.position.set(WALL + 0.075, 1.71, BENCH); mapFace.rotation.y = Math.PI / 2; mapFace.renderOrder = 3; scene.add(mapFace);

  // ---- things you can pick up: the ticket, and a letter once there's a bio to type on it. Held up,
  // they come to you; you stay where you are and the hall goes soft behind them
  const hitMat = new THREE.MeshBasicMaterial({ visible: false });
  const box = (w, h, d, x, y, z) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), hitMat); m.position.set(x, y, z); return m; };
  const reading = width => () => { // how far off, so it's `width` metres across the frame, clear of the panel
    const s = rest(), tall = portrait(), k = 2 * Math.tan(THREE.MathUtils.degToRad(s.fov) / 2), across = width / (tall ? 0.8 : 0.36), away = across / (k * innerWidth / innerHeight);
    return heldBefore(s, { away, rise: tall ? away * k * 0.16 : 0, across: tall ? 0 : -across * 0.25 });
  };
  const ticket = new THREE.Group(), ticketMat = new THREE.MeshBasicMaterial({ map: ticketTexture(person, !linkOr(links.resume, "")), side: THREE.DoubleSide });
  const ticketMesh = new THREE.Mesh(new THREE.PlaneGeometry(0.11, 0.055), ticketMat); ticketMesh.rotation.x = -Math.PI / 2; ticketMesh.renderOrder = 5;
  const ticketHit = box(0.45, 0.3, 0.55, 0, 0.05, 0);
  ticket.add(ticketMesh, ticketHit); live.add(ticket);
  const letter = new THREE.Group(); letter.add(createLetter(person, false)); letter.visible = person.bio.length > 0;
  const letterHit = box(0.45, 0.2, 0.45, 0, 0.05, 0); letter.add(letterHit); live.add(letter);
  if (letter.visible) live.add(new THREE.HemisphereLight("#eef2ee", "#a08a70", 2));
  const held = { letter: reading(0.21), ticket: reading(0.11) };
  const handles = {
    letter: makeHandle(letter, { home: pose(WALL + 0.38, 0.475, BENCH + 0.15, 0, 1.2, 0), held: held.letter(), lift: 0.15, duration: 1.2 }),
    ticket: makeHandle(ticket, { home: pose(WALL + 0.4, 0.475, BENCH + 0.62, 0, 0.35, 0), held: held.ticket(), lift: 0.12, duration: 1.1, extra: k => ticketMat.color.setScalar(0.34 + 0.6 * k) }),
  };

  const motes = dust(120, r => V(-3 + r() * 4, 0.1 + r() * 3, -7 + r() * 12), inBeam); live.add(motes);

  const inHand = (k, more) => ({
    stop: "rest", handle: handles[k], examine() { show("rest"); handles[k].setHeld(held[k]()); return { ...rest(), side: portrait() ? "bottom" : "right" }; },
    leave: rest, aperture: 0.008, ...more,
  });
  const lookAt = (name, lean, side, more) => ({ // a cut to where you'd stand to look at it, and back
    stop: "rest", cut: true, examine() { show(name); return { ...shot(name, lean), side: portrait() ? "bottom" : side }; },
    leave: () => shot(name, lean), release() { show("rest"); }, aperture: 0, ...more,
  });
  const artifacts = [
    inHand("letter", {
      id: "station-letter", hit: letterHit, object: letter, caption: "Read the letter",
      panel: () => ({ title: person.name, meta: `${person.school}. ${person.graduation}.`, body: person.bio[0], actions: [{ label: "More about me", href: "work.html#about", page: true }], sample: false }),
    }),
    inHand("ticket", {
      id: "station-ticket", hit: ticketHit, object: ticket, caption: "Open my resume",
      panel: () => ({
        title: "Resume", meta: links.resume ? "PDF" : "The PDF isn't linked yet.",
        actions: [{ label: "Open the resume", href: linkOr(links.resume, "work.html#resume"), page: !links.resume }], sample: !links.resume,
      }),
    }),
    lookAt("map", V(0, 0, 0.9), "right", {
      id: "station-map", hit: mapFace, object: mapFace, caption: "Look at the line map",
      panel: () => ({ title: route.name || `${route.line} Line`, fixed: true, meta: "Berkeley station" }),
    }),
    lookAt("door", V(0, 0, 0), "left", {
      id: "station-train", hits: [box(CAR, 3.4, 60, SIDE + CAR / 2, 1.7, -21.4)], object: board, caption: "Board the train",
      panel: () => ({
        title: `The ${route.line} train`, fixed: true, body: "Projects and experience, over a cup of coffee.",
        actions: [{ label: "Board", href: "#coffee", internal: true }],
      }),
    }),
  ].filter(a => a.object !== letter || letter.visible);
  artifacts.forEach(a => { a.focus = new THREE.Vector3(); (a.hits || [a.hit]).forEach(h => (h.userData.id = a.id)); });
  artifacts.at(-1).hits.forEach(h => live.add(h));

  // ---- the train. It comes in when you arrive, then opens its doors; coming back to the platform it
  // is already in. `act` is the stretch of film under way; with none, it's standing with its doors open
  let act = null, wait = 0;
  function settle() { act = null; now?.film?.stop(); board.material.map = boards.open; }
  const RUNS = { arrive: [COMES, OPEN], open: [OPENS, OPEN], close: [CLOSES, CLOSED] };
  function run(name) {
    if (reducedMotion || !now.film || now.film.failed) { settle(); return; }
    act = name; wait = 0;
    board.material.map = { arrive: boards.arriving, open: boards.open, close: boards.closing }[name];
    now.film.play(...RUNS[name]);
  }
  show("rest");

  let waiting = false; // to be let in, once the film has come
  let ride = null; // { mode: "through" | "arrive", t, rig }
  // seconds into the film. Out to the coffee shop, from a standstill; then, for coming home, the same way
  // back from the houses (`from` metres out) to a stop at the first one. line.py keeps the same pace, but its
  // way home starts a second earlier, at the bay; that second is skipped. `cut`: when the way out is cut, as the
  // bay opens up. The film runs on to `through`, in case the next place's pictures aren't in yet
  const RIDE = { through: 5.95, cut: 3, back: 54 / 24, from: 18, gather: 2.5, brake: 106 / 24, speed: 18.2 };
  // the film has 60 pictures a second and runs at its own speed, so every refresh of the screen gets
  // the next one: at any other speed they're held unevenly, and it stutters. That's RATE times quicker than life
  const RATE = 1.25, HOME = 367 / 60; // where in the film the way home begins
  // the way home begins at speed, and a film needs a moment to get going: it would stick, then jump. So it's
  // started this many seconds early, behind the shot before, and is already running at the cut
  const LEAD = 0.5;
  const ease = k => (k = THREE.MathUtils.clamp(k, 0, 1), k * k * (3 - 2 * k));
  const pace = t => ease(t / RIDE.gather) * (1 - 0.94 * ease((t - RIDE.brake) / 1.5));
  function upNow() { if (line) { const on = !!ride?.filmed && line.showing; lineScreen.visible = on; first.visible = !on; line.material.uniforms.k.value = 1; } }
  const hover = { ticket: 0, letter: 0, map: 0 };
  return {
    artifacts, look: developed,
    shots: { get rest() { return rest(); } },
    restFocus: () => board.position,
    up: () => !(act === "arrive" && !now.film.showing), // whether there's a picture yet
    dof: { rest: 0, examine: 0.008 },
    lights: {},
    enter({ settled = false } = {}) { here = true; show("rest"); waiting = !settled && !reducedMotion; if (waiting) wind(); else settle(); },
    portal: () => ({ shot: shot("ride"), glass: V(SIDE + CAR, 1.4, SEAT), light: "reflection" }),
    // ---- the journey's pieces, for main.js to put in order
    journey: {
      ready(rig) { waiting = false; show("rest"); rig.set(rest()); if (act) settle(); }, // you may be leaving from the train door or the map; and if it's still pulling in, it's in
      get doorsOpen() { return !act; },
      closeDoors() { run("close"); wind(); },
      carriage: () => shot("ride"),
      // you're on your way here: have the ride running and the doors waiting at their first picture, so the cuts are clean
      prepare() { if (line?.ready) line.play(HOME - LEAD, HOME + RIDE.back / RATE, { unseen: HOME }); if (now.film?.ready) now.film.cue(OPENS); },
      get prepared() { return (!line?.ready || line.failed || (line.showing && line.time >= HOME)) && (!now.film?.ready || now.film.showing); },
      // under way. "through": pulling out and running, cut at `rideLength`; left to run it brakes
      // into the next stop, nearly still by the end; "arrive": running in to this platform
      ride(rig, mode) {
        settle(); show("ride"); const filmed = !!line?.ready && !line.failed && (mode === "through" || line.showing); // decided once: a film that turns up on the way is for the next ride
        const began = filmed && mode === "arrive" ? THREE.MathUtils.clamp((line.time - HOME) * RATE, -LEAD * RATE, 1) : 0; // the film is where it is: the rest keeps to it
        ride = { mode, t: began, began, at: mode === "arrive" ? RIDE.from : 0, rig, filmed };
        if (filmed && mode === "through") line.play(0, RIDE.through / RATE); // the way home is already running (prepare)
        upNow();
        if (mode === "arrive" && now.film?.ready) now.film.cue(OPENS); // so the doors are up the moment you're on the platform
      },
      // without its film (still on its way), only a moment in your seat
      get rideLength() { return ride?.filmed ? RIDE.cut / RATE : 1.4; },
      get homeLength() { return ride?.filmed ? (RIDE.back - ride.began) / RATE + 0.1 : 1.2; },
      // arriving: stopped at the platform, the doors opening
      alight(rig) { ride = null; rig.sway = 0; show("rest"); run("open"); if (now.film?.showing) { now.film.material.uniforms.k.value = 1; now.screen.visible = true; } if (!act) wind(); },
    },
    left() { here = false; wind(); }, // you're somewhere else now, however you got there: the next ride here is the one coming in
    reset() { waiting = false; if (ride) ride.rig.sway = 0; ride = null; here = false; settle(); show("rest"); wind(); if (now.film?.ready) now.film.cue(OPENS); },
    update(t, dt, picked, hovered, camera) {
      if (setFor(portrait()) !== now) show();
      if (waiting) { waiting = false; if (now.film?.ready) run("arrive"); } // not here yet: the train is already in
      if (act) {
        const f = now.film; wait += dt;
        if (act === "arrive" && f.showing && f.time >= OPENS) board.material.map = boards.open;
        if (f.failed || wait > RUNS[act][1] - RUNS[act][0] + 2.5) settle(); // it never got going
        else if (f.showing && f.time >= f.end - 0.03) { if (act === "close") f.stop(); else { settle(); wind(); } } // one film at a time: the ride's is wound back once the doors are open
      }
      if (now.film) { // the film over the picture; when it's done the sharper picture comes up through it
        const u = now.film.material.uniforms.k; u.value = act ? (now.film.showing ? 1 : u.value) : Math.max(0, u.value - dt / 0.5);
        now.screen.visible = view === "rest" && u.value > 0;
        now.plates.rest.visible = view === "rest" && !(act === "arrive" && !now.film.showing); // not the train, before it's come
      }
      now.cat.mesh.visible = now.plates.rest.visible || !!now.screen?.visible; if (now.cat.mesh.visible) now.cat.update(t, dt, camera);

      for (const k of ["ticket", "letter"]) {
        const a = artifacts.find(x => x.id === `station-${k}`); if (!a) continue;
        a.handle.update(dt, a === picked, reducedMotion);
        hover[k] += ((hovered === a ? 1 : 0) - hover[k]) * Math.min(1, dt * 8);
        if (a.handle.progress === 0) a.object.position.y = 0.475 + hover[k] * 0.02;
        a.focus.copy(a.object.position);
      }
      hover.map += ((hovered?.id === "station-map" ? 1 : 0) - hover.map) * Math.min(1, dt * 6);
      mapFace.material.color.setScalar(view === "map" ? 0 : hover.map * 0.05);
      artifacts.find(a => a.id === "station-map").focus.copy(mapFace.position); artifacts.at(-1).focus.set(SIDE, 1.3, DOOR);
      motes.material.uniforms.time.value = reducedMotion ? 0 : t; motes.visible = !picked;

      if (ride) {
        dt *= RATE; ride.t += dt;
        const home = ride.mode === "arrive", m = pace(home ? RIDE.back - ride.t : ride.t);
        ride.rig.sway = m * 0.6;
        ride.at += (home ? -m : m) * dt * RIDE.speed; upNow();
        const u = now.plates.ride.material.uniforms, open = THREE.MathUtils.smoothstep(ride.at, 18, 34) * (1 - THREE.MathUtils.smoothstep(ride.at, 58, 70));
        u.at.value = ride.at; u.shade.value = 0.5 * (1 - 0.85 * open); // full sun by the water
      }
    },
  };
}
