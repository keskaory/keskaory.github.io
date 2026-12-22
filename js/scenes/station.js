// Who I Am, early morning, Berkeley on the K line: a personal line through the places I've
// lived. An elevated platform after a night's rain: the sun comes up over the hills straight down
// the line, the paving is still a little damp, and the train pulls in as you arrive and opens its
// doors; the board says where it's going and what it's doing. The line map hangs over the bench.
// Leaving: you step up to one of the train's windows, and the cut matches it to the restaurant's.
//
// Coordinates: meters; the platform runs along x, its top at y = 0, its
// edge at z = 0 with the tracks at +z and the back wall at z = -4.2.
import * as THREE from "three";
import "../core/soft-light.js";
import { ledBoard, ticketTexture, routeMap, stationSign } from "../objects/station-textures.js";
import { bench, canopyGlass, glazedTile, ground, ibeam, track, vendingMachine, wallMarks, wetPaving } from "../objects/platform.js";
import { scanned, grainUV } from "../objects/scans.js";
import { createTrain } from "../objects/train.js";
import { contactShadow } from "../objects/surface.js";
import { createLetter } from "../objects/paper.js";
import { makeHandle, pose } from "../core/handling.js";
import { linkOr } from "../lib/content.js";
import { createSky, bearing, SUN } from "../objects/sky.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z);

function box(w, h, d, mat, x, y, z, { cast = true, receive = true } = {}) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.position.set(x, y, z);
  m.castShadow = cast;
  m.receiveShadow = receive;
  if (mat.userData.scan) grainUV(m); // scanned materials are laid life-size
  return m;
}

// dust in the sun, drifting along the platform
function motes(count = 90) {
  const at = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) at.set([-5.5 + Math.random() * 13, 0.2 + Math.random() * 2.7, -3.9 + Math.random() * 3.4], i * 3);
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(at, 3));
  const m = new THREE.Points(g, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { time: { value: 0 } },
    vertexShader: /* glsl */ `
      uniform float time; varying float a;
      void main() {
        vec3 p = position; float k = fract(p.x * 7.3 + p.z * 3.1) * 6.283;
        p += vec3(sin(time * 0.11 + k) * 0.35, sin(time * 0.17 + k * 2.0) * 0.16, cos(time * 0.13 + k) * 0.2);
        vec4 e = modelViewMatrix * vec4(p, 1.0); gl_Position = projectionMatrix * e;
        a = (0.35 + 0.65 * pow(0.5 + 0.5 * sin(time * 0.6 + k * 5.0), 2.0)) * smoothstep(0.6, 1.8, -e.z);
        gl_PointSize = clamp(9.0 / -e.z, 1.0, 4.0);
      }`,
    fragmentShader: "varying float a; void main() { float r = length(gl_PointCoord - 0.5); gl_FragColor = vec4(vec3(1.0, 0.82, 0.6) * a * smoothstep(0.5, 0.1, r) * 0.42, 1.0); }",
  }));
  m.frustumCulled = false;
  return m;
}

export function buildStation(scene, { site }, { reducedMotion = false } = {}) {
  const { person, links } = site;
  const route = site.route || { line: "K", stops: [{ name: "Station", here: true }] };
  const here = Math.max(0, route.stops.findIndex(s => s.here));
  const hereName = route.stops[here].name;
  // trains run toward whichever end is further away
  const toEnd = here < route.stops.length / 2 ? route.stops.length - 1 : 0;
  const destination = route.stops[toEnd].name;
  const nextStop = route.stops[here + (toEnd > here ? 1 : -1)]?.name || destination;
  scene.background = null;
  const sky = createSky();
  scene.add(sky);
  scene.fog = new THREE.FogExp2("#cbb096", 0.0105); // the last of the mist, with the sun in it

  const TRAIN_Z = 1.58; // the track's centre line: the train's side stands 8 cm off the platform edge
  const ROOF = 29, ROOF_END = 7.4, ROOF_X = ROOF_END - ROOF / 2; // the canopy covers the near part; past it the platform runs out under the sky
  const paving = wetPaving({ edge: 0.13, wall: -4.2, roof: ROOF_END });
  const concrete = scanned("concrete", { exact: true, color: "#a39d92", relief: 0.6 });
  const pillarMat = scanned("concrete", { exact: true, color: "#aca598", relief: 0.6 });
  const green = new THREE.MeshStandardMaterial({ color: "#5b6b64", roughness: 0.5, metalness: 0.15 }); // the canopy's painted steel
  const steel = new THREE.MeshStandardMaterial({ color: "#8d908d", metalness: 0.85, roughness: 0.38 });

  // ---- the platform: paving, the yellow warning strip with its domes, a worn concrete lip
  scene.add(ground(44, 4.2, paving, 0, 0, -2.1));
  const yellow = scanned("concrete", { exact: true, color: "#f2a622", relief: 0.4, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });
  yellow.defines.MATTE = "";
  scene.add(ground(44, 0.6, yellow, 0, 0.004, -0.5));
  {
    const rows = 10, cols = 290, dome = new THREE.CylinderGeometry(0.0085, 0.0135, 0.006, 8, 1), m4 = new THREE.Matrix4();
    const domes = new THREE.InstancedMesh(dome, new THREE.MeshStandardMaterial({ color: "#d8982a", roughness: 0.55 }), rows * cols);
    for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++) domes.setMatrixAt(i * rows + j, m4.makeTranslation(-6.2 + i * 0.06, 0.006, -0.77 + j * 0.06));
    domes.receiveShadow = true; scene.add(domes);
    const joint = new THREE.MeshBasicMaterial({ color: "#1f1a10", transparent: true, opacity: 0.5, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8 });
    const joints = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.006, 0.6).rotateX(-Math.PI / 2), joint, 48);
    for (let i = 0; i < 48; i++) joints.setMatrixAt(i, m4.makeTranslation(-6.23 + i * 0.6, 0.0052, -0.5));
    scene.add(joints);
  }
  const lip = scanned("concrete", { exact: true, color: "#b9b2a5" }); lip.defines.MATTE = "";
  scene.add(box(44, 0.066, 0.2, lip, 0, -0.027, -0.1, { cast: false })); // the lip, 6 mm proud of the paving
  scene.add(box(44, 1.1, 0.3, concrete, 0, -0.62, -0.16, { cast: false }));                               // the platform's face

  // grime where the back wall meets the floor
  {
    const c = document.createElement("canvas"); c.width = 8; c.height = 64;
    const x = c.getContext("2d"), g = x.createLinearGradient(0, 0, 0, 64); g.addColorStop(0, "rgba(16,13,10,0.62)"); g.addColorStop(1, "rgba(16,13,10,0)"); x.fillStyle = g; x.fillRect(0, 0, 8, 64);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(44, 0.55), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }));
    m.rotation.x = -Math.PI / 2; m.position.set(0, 0.003, -3.925); scene.add(m);
  }

  // ---- the track, running on past the platform's end into town: posts carrying the wire, a signal
  scene.add(track({ from: -22, to: 118, stonesFrom: -6.5, stonesTo: 15, z: TRAIN_Z }));
  const post = new THREE.MeshStandardMaterial({ color: "#4d5150", roughness: 0.6, metalness: 0.4 });
  for (let x = 27; x < 128; x += 13) {
    scene.add(box(0.2, 7.4, 0.2, post, x, 2.4, TRAIN_Z + 2.6, { cast: false }));
    scene.add(box(0.08, 0.1, 4.3, post, x, 5.5, TRAIN_Z + 0.5, { cast: false }));
    scene.add(box(0.05, 0.7, 0.05, post, x, 5.15, TRAIN_Z, { cast: false }));
  }
  scene.add(box(140, 0.02, 0.02, new THREE.MeshBasicMaterial({ color: "#3a3b3c" }), 58, 4.8, TRAIN_Z, { cast: false, receive: false }));
  scene.add(ground(120, 14, scanned("asphalt", { exact: true, color: "#8f897e" }), 82, -1.17, 0));
  // the platform's end: a railing against the drop
  for (let z = -4; z <= -0.4; z += 0.9) scene.add(box(0.045, 1.05, 0.045, steel, 21.9, 0.52, z, { cast: false }));
  [0.55, 1.04].forEach(y => scene.add(box(0.045, 0.045, 3.7, steel, 21.9, y, -2.2, { cast: false })));
  scene.add(box(0.34, 0.8, 0.26, new THREE.MeshStandardMaterial({ color: "#1d1f20", roughness: 0.6 }), 25, 3.0, -0.5, { cast: false }), box(0.1, 4.2, 0.1, post, 25.1, 0.9, -0.5, { cast: false }));
  const aspect = [["#ff4b3a", 3.18], ["#5dffb0", 2.86]].map(([c, y]) => {
    const m = new THREE.Mesh(new THREE.CircleGeometry(0.1, 16), new THREE.MeshBasicMaterial({ color: c, fog: false }));
    m.rotation.y = -Math.PI / 2; m.position.set(24.82, y, -0.5); m.userData.on = new THREE.Color(c); scene.add(m); return m;
  });

  // ---- the far platform, its parapet and railing, lamp posts
  scene.add(ground(44, 3, lip, 0, 0, 5.8));
  scene.add(box(44, 1.1, 0.3, concrete, 0, -0.6, 4.43, { cast: false }), box(44, 0.95, 0.18, concrete, 0, 0.47, 7.3, { cast: false }), box(44, 0.05, 0.05, post, 0, 1.35, 7.3, { cast: false }));
  for (let x = -20; x <= 22; x += 1.5) scene.add(box(0.035, 0.42, 0.035, post, x, 1.14, 7.3, { cast: false }));
  [1.5, 11, 20.5].forEach(x => scene.add(box(0.09, 4.4, 0.09, post, x, 2.2, 6.9, { cast: false }), box(0.09, 0.07, 1.1, post, x, 4.38, 6.4, { cast: false }), box(0.2, 0.06, 0.6, new THREE.MeshStandardMaterial({ color: "#c9c6bd", roughness: 0.4 }), x, 4.33, 6.05, { cast: false })));

  // ---- the canopy: glass on steel ribs, purlins between, gutters along both sides
  const glass = canopyGlass(ROOF, 5.0);
  glass.position.set(ROOF_X, 3.3, -1.7);
  scene.add(glass);
  const rib = ibeam(5.0);
  for (let x = -20; x <= 8; x += 4.5) { const m = new THREE.Mesh(rib, green); m.position.set(x, 3.13, -1.7); m.castShadow = m.receiveShadow = true; scene.add(m); }
  [-3.4, -2.55, -1.7, -0.85, 0].forEach(z => scene.add(box(ROOF, 0.05, 0.04, green, ROOF_X, 3.265, z)));
  for (let x = ROOF_X - ROOF / 2 + 1.1; x < ROOF_END; x += 1.125) scene.add(box(0.022, 0.03, 5, green, x, 3.285, -1.7, { cast: false })); // the glazing bars
  scene.add(box(ROOF, 0.26, 0.1, green, ROOF_X, 3.12, 0.76), box(ROOF, 0.03, 0.16, green, ROOF_X, 3.26, 0.78, { cast: false }), box(0.08, 0.26, 5, green, ROOF_END, 3.12, -1.7));

  // ---- the back wall: concrete, a band of glazed green tile along it, a steel rail at hand height
  scene.add(box(44, 3.3, 0.3, concrete, 0, 1.6, -4.35));
  const marks = wallMarks(44); marks.position.set(0, 1.6, -4.196); scene.add(marks);
  const band = glazedTile([158, 26, 27]);
  [band.map, band.normalMap, band.roughnessMap].forEach(t => t.repeat.set(44 / 1.6, 1));
  scene.add(box(44, 0.5, 0.03, band, 0, 2.35, -4.185, { cast: false }));
  [2.085, 2.615].forEach(y => scene.add(box(44, 0.03, 0.05, scanned("concrete", { exact: true, color: "#c9c2b4" }), 0, y, -4.18, { cast: false })));
  // pillars: steel guards on the corners, a painted foot
  [-13.2, -4.2, 4.8].forEach(x => {
    scene.add(box(0.46, 3.25, 0.46, pillarMat, x, 1.62, -2.9), box(0.475, 0.16, 0.475, green, x, 0.08, -2.9, { cast: false }), contactShadow(x, 0.001, -2.9, 0.5, 0.5, { opacity: 0.6 }));
    [[-1, -1], [-1, 1], [1, -1], [1, 1]].forEach(([a, b]) => scene.add(box(0.05, 1.15, 0.05, steel, x + a * 0.21, 0.73, -2.9 + b * 0.21, { cast: false })));
  });
  // tube fittings under the canopy, still on from the night
  const tube = new THREE.MeshBasicMaterial({ color: new THREE.Color("#fff6e4").multiplyScalar(1.5) }), fitting = new THREE.MeshStandardMaterial({ color: "#c9c8c0", roughness: 0.45 });
  for (let x = -17.7; x <= 7; x += 4.5) scene.add(box(1.34, 0.06, 0.16, fitting, x, 3.0, -1.5), box(1.2, 0.03, 0.05, tube, x, 2.957, -1.5, { cast: false, receive: false }), box(0.015, 0.2, 0.015, steel, x - 0.5, 3.12, -1.5, { cast: false }), box(0.015, 0.2, 0.015, steel, x + 0.5, 3.12, -1.5, { cast: false }));

  // ---- the light: the sun, low and straight down the line, and the sky
  const sun = new THREE.DirectionalLight("#ffbd84", 9);
  sun.position.copy(bearing(SUN.az, SUN.el)).multiplyScalar(45).add(V(1, 1, -1.2));
  sun.target.position.set(1, 1, -1.2);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -7.5, right: 7.5, top: 8, bottom: -8, near: 2, far: 90 });
  sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.015; sun.shadow.radius = 2;
  // its shadows are drawn again only when something in its light moves: the train, the doors, the
  // letter and ticket when you pick them up
  sun.shadow.autoUpdate = false; sun.shadow.needsUpdate = true;
  scene.add(sun, sun.target);
  scene.add(new THREE.HemisphereLight("#b9c9d6", "#8d7560", 0.75));

  // ---- the vending machine, and the bench with the ticket on it
  const vm = vendingMachine();
  vm.position.set(4.6, 0, -3.72);
  scene.add(vm);
  const benchX = 0.3, benchZ = -3.7; // under the map, against the wall
  const seat = bench(); seat.position.set(benchX, 0, benchZ); scene.add(seat);
  scene.add(contactShadow(benchX, 0.002, benchZ - 0.02, 1.9, 0.5, { opacity: 0.45 }));
  scene.add(contactShadow(4.6, 0.002, -3.72, 1.0, 0.75, { opacity: 0.75 }));
  const letter = new THREE.Group();
  letter.add(createLetter(person, false));
  letter.visible = person.bio.length > 0; // no letter on the bench until there's a bio to type on it
  scene.add(letter);
  const ticketMat = new THREE.MeshStandardMaterial({ map: ticketTexture(person, !linkOr(links.resume, "")), roughness: 0.85, side: THREE.DoubleSide });
  const ticketMesh = new THREE.Mesh(new THREE.PlaneGeometry(0.11, 0.055), ticketMat);
  ticketMesh.rotation.x = -Math.PI / 2;
  ticketMesh.castShadow = true;
  const ticket = new THREE.Group();
  ticket.add(ticketMesh);
  scene.add(ticket);
  const hitMat = new THREE.MeshBasicMaterial({ visible: false });
  const letterHit = new THREE.Mesh(new THREE.BoxGeometry(0.45, 0.16, 0.4), hitMat);
  letter.add(letterHit);
  const ticketHit = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.14, 0.28), hitMat);
  ticket.add(ticketHit);

  // ---- the K line map: a backlit lightbox on the back wall, centred between the pillars over
  // the bench, with the station's name signs paired either side under the tile band
  const AXIS = 0.3; // the bay's centre line: halfway between the pillars at -4.2 and 4.8
  const mapX = AXIS, mapY = 1.47, mapZ = -4.2;
  const mapStand = new THREE.Group();
  mapStand.position.set(mapX, 0, mapZ);
  const frameMat = new THREE.MeshStandardMaterial({ color: "#23282a", metalness: 0.5, roughness: 0.45 });
  mapStand.add(box(1.74, 0.78, 0.07, frameMat, 0, mapY, 0.035));
  const mapFace = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 0.64), new THREE.MeshBasicMaterial({ map: routeMap(route), color: new THREE.Color(0.62, 0.61, 0.58) }));
  mapFace.position.set(0, mapY, 0.072);
  mapStand.add(mapFace);
  scene.add(mapStand);
  const enamel = new THREE.MeshStandardMaterial({ map: stationSign(route, hereName), roughness: 0.28 });
  [-2.6, 2.6, -9, 9].forEach(dx => {
    const sign = new THREE.Mesh(new THREE.PlaneGeometry(1.7, 0.27), enamel); // enamelled steel, stood off the wall
    sign.position.set(AXIS + dx, 1.86, -4.148);
    sign.receiveShadow = true;
    scene.add(sign, box(1.72, 0.29, 0.045, frameMat, AXIS + dx, 1.86, -4.172));
  });
  const mapCentre = V(mapX, mapY, mapZ + 0.07);
  const mapNormal = V(0, 0, 1);

  // ---- the departure board, hanging from the canopy: the line, where it's going, what it's doing
  const board = new THREE.Group();
  board.position.set(-0.6, 2.52, -2.55);
  board.rotation.y = -Math.PI / 2; // square to the platform, in line with the roof beams
  const casing = new THREE.MeshStandardMaterial({ color: "#1c1f1e", roughness: 0.45, metalness: 0.4 });
  board.add(box(1.86, 0.44, 0.13, casing, 0, 0, -0.015), box(1.9, 0.02, 0.2, casing, 0, 0.23, 0.02), box(0.02, 0.44, 0.17, casing, -0.94, 0, 0.005), box(0.02, 0.44, 0.17, casing, 0.94, 0, 0.005)); // a hood, so it can be read against the sun
  const say = status => ledBoard({ line: route.line, colour: route.colour, destination, status });
  const boards = { arriving: say("ARRIVING"), open: say("DOORS OPEN"), next: say(`NEXT ${nextStop}`), closing: say("DOORS CLOSING"), blank: say("") };
  const face = new THREE.Mesh(new THREE.PlaneGeometry(1.714, 0.358), new THREE.MeshBasicMaterial({ map: boards.arriving, color: new THREE.Color(2.3, 2.0, 1.7) }));
  face.position.z = 0.052;
  board.add(face);
  // hung from two of the canopy's long bars (z = -3.4 and -1.7), a clamp round each
  [-0.85, 0.85].forEach(dx => board.add(box(0.04, 0.56, 0.04, green, dx, 0.5, 0), box(0.13, 0.1, 0.13, green, dx, 0.745, 0), box(0.12, 0.025, 0.12, green, dx, 0.25, 0)));
  scene.add(board);

  // ---- dust in the light, and the train
  const dust = motes();
  scene.add(dust);
  const FRONT_X = -15; // where the cab stops: past the camera, so the cars run away down the platform
  const train = createTrain({ cars: 4, destination });
  train.group.position.set(FRONT_X, 0, TRAIN_Z);
  scene.add(train.group);
  const door = train.doorsX.map(x => x + FRONT_X).sort((a, b) => Math.abs(a - 0.6) - Math.abs(b - 0.6))[0]; // the door across from the bench

  const attention = new THREE.SpotLight("#ffe7cc", 0, 6, 0.2, 1, 2);
  attention.position.set(-5, 2.6, -0.6);
  scene.add(attention, attention.target);

  // ---- things you can pick up or look at
  const seatY = 0.47;
  // held up to be read: facing the eye, very slightly askew
  const toward = (eye, at, askew) => {
    const y = eye.clone().sub(at).normalize(), x = V(0, 1, 0).cross(y).normalize(), z = x.clone().cross(y);
    const e = new THREE.Euler().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z).multiply(new THREE.Matrix4().makeRotationY(askew)));
    return pose(at.x, at.y, at.z, e.x, e.y, e.z);
  };
  const handles = {
    letter: makeHandle(letter, { home: pose(benchX - 0.35, seatY, benchZ + 0.02, 0, 0.35, 0), held: pose(-0.3, 1.32, -1.75, 0.95, -0.95, 0.05), lift: 0.15, duration: 1.2 }),
    ticket: makeHandle(ticket, { home: pose(benchX + 0.3, seatY, benchZ + 0.08, 0, -0.5, 0), held: toward(V(-0.75, 1.4, -1.15), V(-0.25, 1.34, -1.5), 0.05), lift: 0.12, duration: 1.1 }),
  };
  const closeUp = (pos, look, side = "right") => portrait => portrait
    ? { side: "bottom", position: pos.clone().add(V(-0.1, 0.12, 0.05)), target: look.clone().add(V(0, -0.1, 0)), fov: 40 }
    : { side, position: pos, target: look, fov: 32 };
  const resumeHref = linkOr(links.resume, "contents.html#resume");
  const doorShot = portrait => ({ side: portrait ? "bottom" : "left", position: V(door - 2.3, 1.4, -2.35), target: V(door + 0.2, 1.05, TRAIN_Z - 1.45), fov: portrait ? 52 : 38 });
  const artifacts = [
    {
      id: "station-letter", stop: "rest", hit: letterHit, object: letter, handle: handles.letter,
      caption: "Read the letter",
      examine: closeUp(V(-0.95, 1.42, -1.3), V(-0.25, 1.3, -1.8)),
      leave: () => ({ position: V(-0.55, 1.36, -1.55), target: V(-0.3, 1.32, -1.75), fov: 28 }),
      panel: () => ({
        title: person.name,
        meta: `${person.school}. ${person.graduation}.`,
        body: person.bio[0],
        actions: [{ label: "More about me", href: "contents.html#about", page: true }],
        sample: false,
      }),
    },
    {
      id: "station-ticket", stop: "rest", hit: ticketHit, object: ticket, handle: handles.ticket,
      caption: "Open my resume",
      examine: portrait => ({ ...closeUp(V(-0.75, 1.4, -1.15), V(-0.21, 1.335, -1.44))(portrait), fov: portrait ? 34 : 22 }),
      leave: () => ({ position: V(-0.45, 1.36, -1.3), target: V(-0.25, 1.34, -1.5), fov: 26 }),
      panel: () => ({
        title: "Resume",
        meta: links.resume ? "PDF" : "The PDF isn't linked yet.",
        actions: [{ label: "Open the resume", href: resumeHref, page: !links.resume }],
        sample: !links.resume,
      }),
    },
    {
      id: "station-map", stop: "rest", hit: mapFace, object: mapFace,
      caption: "Read the line map", aperture: 0.004,
      examine: portrait => ({
        side: portrait ? "bottom" : "right",
        position: mapCentre.clone().addScaledVector(mapNormal, portrait ? 2.8 : 3.2).add(V(portrait ? 0 : 0.52, portrait ? -0.25 : 0, 0)),
        target: mapCentre.clone().add(V(portrait ? 0 : 0.52, portrait ? -0.45 : 0, 0)),
        fov: portrait ? 44 : 34,
      }),
      leave: () => ({ position: mapCentre.clone().addScaledVector(mapNormal, 0.9), target: mapCentre.clone(), fov: 30 }),
      panel: () => ({
        title: route.name || `${route.line} Line`,
        fixed: true,
        meta: route.stops.map(s => s.name).join(" · "),
        body: `The places I've lived, in order. ${hereName} is now.`,
      }),
    },
    {
      id: "station-train", stop: "rest", hits: train.hits, object: train.group,
      caption: "Board the train", aperture: 0.004,
      examine: doorShot,
      leave: () => ({ position: V(door - 3.2, 1.45, -2.65), target: V(door, 1.2, TRAIN_Z - 1.45), fov: 38 }),
      panel: () => ({
        title: `The ${route.line} train`,
        fixed: true,
        meta: `Toward ${destination}. Next stop: ${nextStop}.`,
        body: "Projects and experience, over a bowl of noodles.",
        actions: [{ label: "Board", href: "#restaurant", internal: true }],
      }),
    },
  ];
  artifacts.forEach(a => { a.focus = new THREE.Vector3(); (a.hits || [a.hit]).forEach(h => (h.userData.id = a.id)); });

  // the train comes in when you arrive, then opens its doors; coming back to the platform
  // (through the train's window) it is already in, doors open
  let arriving = null, doorWait = -1, boardT = 0;
  const arrive = ({ settled = false } = {}) => {
    train.openDoors(false);
    face.material.map = boards.arriving;
    if (reducedMotion || settled) {
      train.group.position.x = FRONT_X; arriving = null;
      if (settled) { train.openDoors(true); face.material.map = boards.open; boardT = 0; doorWait = -1; } else doorWait = 0;
      return;
    }
    arriving = { t: 0, boost: 1 };
    doorWait = -1;
    train.group.position.x = FRONT_X + 90;
  };
  arrive();

  const op = train.windowOpening;

  // hovering answers physically: paper lifts a little, the map's light comes up
  const hover = { letter: 0, ticket: 0, map: 0 };
  const homes = { letter: handles.letter, ticket: handles.ticket };
  const homeY = { letter: seatY, ticket: seatY };

  // ---- the journey, as held shots (main.js puts them in order): on the platform the doors
  // stand open, then close; inside, a still shot from a seat, across the aisle to the far
  // window, the town going past in the sun; arriving, the same carriage slowing, then the
  // platform as the doors open.
  const windowsWorld = train.windowsX.map(x => x + FRONT_X);
  const nearest = (list, x) => list.reduce((p, q) => (Math.abs(q - x) < Math.abs(p - x) ? q : p));
  const FAR_GLASS = TRAIN_Z + op.far;
  const NEAR_IN = TRAIN_Z + op.side + 0.07;   // the inside face of the platform side
  const seatX = nearest(windowsWorld, -1.4);  // a window over a bench, across from a bench
  const carriage = portrait => ({
    // seated on the near bench, eyes at a seated height, looking straight across
    position: V(seatX, 1.18, NEAR_IN + 0.36),
    target: V(seatX, 1.32, FAR_GLASS),
    fov: portrait ? 54 : 40,
  });
  let ride = null; // { mode: "through" | "arrive", t, rig }
  const RIDE = { through: 3.4, gather: 1.0, brake: 1.5, slow: 2.4 }; // seconds
  const ease = k => k * k * (3 - 2 * k);

  let shadowsAt = null;
  const restFocusPoint = V(0.3, 0.8, -3.6);
  return {
    artifacts: artifacts.filter(a => a.object !== letter || letter.visible),
    shots: {
      rest: { position: V(-6.5, 1.5, -1.05), target: V(0.0, 1.62, -1.0), fov: 42 },
      restPortrait: { position: V(-6.4, 1.5, -2.6), target: V(-0.6, 1.0, -0.6), fov: 52 },
    },
    restFocus: () => restFocusPoint,
    dof: { rest: 0.0, examine: 0.012 }, // no background blur at rest: it frayed the platform edge and softened the train
    lights: { attention },
    morning: 0.62, // lit by the sky: how strongly things reflect it
    look: { shade: 0.8, lift: 0.03, contrast: 0.36, saturation: 0.95, tone: 1.1, glow: 0.26, vignette: 0.36, shadowTint: [0.0, 0.006, 0.02], highlightTint: [1.03, 1.0, 0.95] },
    enter: arrive,
    // scene changes that pass through a window meet this place at the carriage's
    portal: portrait => ({ shot: carriage(portrait), glass: V(seatX, 1.4, FAR_GLASS), light: "reflection" }),
    // ---- the journey's pieces, for main.js to put in order
    journey: {
      // leaving: if it's still pulling in, it stops; the doors open
      ready() {
        if (arriving) { arriving.boost = Math.max(1, (7 - arriving.t) / 0.6); arriving.quick = true; }
        else if (train.doorsOpen < 1 && doorWait < 0) train.openDoors(true);
      },
      get doorsOpen() { return train.doorsOpen === 1 && !arriving; },
      closeDoors() { train.openDoors(false); face.material.map = boards.closing; },
      carriage,
      // under way. "through": pulling out, running, then braking into the next stop, nearly
      // still by the end (the whole journey, compressed); "arrive": running in to this platform
      ride(rig, mode) {
        train.setDoors(false);
        ride = { mode, t: 0, rig };
        const m = mode === "through" ? 0.3 : 1;
        train.motion = m; rig.sway = m * 0.6;
      },
      rideLength: RIDE.through,
      // the passing lamp at its brightest across the window: the moment to cut on
      get lampPeak() { return train.lampPhase > 0.42 && train.lampPhase < 0.58; },
      // arriving: stopped at the platform, the doors opening
      alight(rig) {
        ride = null; train.stop(); rig.sway = 0;
        train.group.position.x = FRONT_X; arriving = null; doorWait = -1;
        train.setDoors(false); train.openDoors(true);
        face.material.map = boards.open; boardT = 0;
      },
    },
    reset() {
      train.group.position.x = FRONT_X; arriving = null; doorWait = -1;
      train.stop();
      if (ride) ride.rig.sway = 0;
      ride = null;
    },
    update(t, dt, held, hovered) {
      artifacts.forEach(a => {
        if (a.handle) {
          const before = a.handle.progress;
          a.handle.update(dt, a === held, reducedMotion);
          if (a.handle.progress !== before) sun.shadow.needsUpdate = true;
        }
        a.object.updateMatrixWorld();
        a.focus.setFromMatrixPosition(a.object.matrixWorld);
      });
      artifacts[3].focus.set(door, 1.3, TRAIN_Z - 1.45);
      // hover: paper lifts a centimetre, the map brightens
      ["letter", "ticket"].forEach(k => {
        const a = artifacts.find(x => x.id === `station-${k}`);
        hover[k] += ((hovered === a ? 1 : 0) - hover[k]) * Math.min(1, dt * 8);
        if (homes[k].progress === 0) {
          const y = homeY[k] + hover[k] * 0.012;
          if (Math.abs(a.object.position.y - y) > 1e-5) sun.shadow.needsUpdate = true;
          a.object.position.y = y;
        }
      });
      hover.map += ((hovered === artifacts[2] ? 1 : 0) - hover.map) * Math.min(1, dt * 6);
      mapFace.material.color.setScalar(0.62 + hover.map * 0.16);

      sky.userData.tick(reducedMotion ? 0 : t);
      dust.material.uniforms.time.value = reducedMotion ? 0 : t;
      { // the signal: red behind a train standing here, green while one runs in
        const go = !!arriving;
        aspect[0].material.color.copy(aspect[0].userData.on).multiplyScalar(go ? 0.12 : 3);
        aspect[1].material.color.copy(aspect[1].userData.on).multiplyScalar(go ? 3 : 0.12);
      }
      if (arriving) {
        arriving.t += dt * arriving.boost;
        const k = Math.min(1, arriving.t / 7);
        train.group.position.x = FRONT_X + 90 * Math.pow(1 - k, 3);
        if (k >= 1) { doorWait = arriving.quick ? 0 : 0.6; arriving = null; }
      }
      if (doorWait >= 0) { doorWait -= dt; if (doorWait < 0) { train.openDoors(true); face.material.map = boards.open; boardT = 0; } }
      if (ride) {
        ride.t += dt;
        let m;
        if (ride.mode === "through") {
          const up = ease(Math.min(1, ride.t / RIDE.gather));
          const down = ease(THREE.MathUtils.clamp((ride.t - (RIDE.through - RIDE.brake)) / RIDE.brake, 0, 1));
          m = (0.3 + 0.7 * up) * (1 - 0.94 * down);
        } else { const k = Math.min(1, ride.t / RIDE.slow); m = Math.max(0.12, 1 - ease(k) * 0.88); }
        train.motion = m;
        ride.rig.sway = m * 0.6;
      } else if (train.doorsOpen === 1 && !reducedMotion) {
        // waiting with the doors open: the board alternates between the doors and the next stop
        boardT += dt;
        face.material.map = Math.floor(boardT / 4) % 2 ? boards.next : boards.open;
      }
      train.update(t, dt, { speed: 0, reduced: reducedMotion });
      const at = train.group.position.x + train.doorsOpen * 0.01;
      if (at !== shadowsAt) { shadowsAt = at; sun.shadow.needsUpdate = true; paving.userData.train(train.group.position.x, train.group.position.x + train.length); }
    },
  };
}
