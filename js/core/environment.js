// Builds the reflection map from a tiny invisible "room": dark walls, one
// bright window and a warm lamp off to the side. Glass and metal then
// reflect the same light sources the scene actually has.
import * as THREE from "three";
import { SKY_GLSL, SUN, bearing } from "../objects/sky.js";

export function createEnvironment(renderer, { window: win = "#9fb8b2", lamp = "#ffb070" } = {}) {
  const env = new THREE.Scene();
  const box = new THREE.Mesh(
    new THREE.BoxGeometry(6, 4, 6),
    new THREE.MeshBasicMaterial({ color: "#0b0d0c", side: THREE.BackSide })
  );
  box.position.y = 1.5;
  env.add(box);

  const glow = (color, strength, w, h, pos, look) => {
    const mat = new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(strength), side: THREE.DoubleSide });
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat);
    mesh.position.copy(pos);
    mesh.lookAt(look);
    env.add(mesh);
  };
  const center = new THREE.Vector3(0, 0.3, 0);
  // the window behind the bottles
  glow(win, 1.4, 1.4, 1.1, new THREE.Vector3(0, 0.6, -1.2), center);
  // a narrow bright strip, like a streetlight seen through the glass
  glow("#ffd29a", 4, 0.12, 0.6, new THREE.Vector3(0.7, 0.9, -1.1), center);
  // a lamp somewhere in the room, behind and to the right of the viewer
  glow(lamp, 1.2, 0.5, 0.5, new THREE.Vector3(1.6, 0.8, 1.8), center);
  // faint bounce from the ceiling
  glow("#3a3530", 0.6, 3, 3, new THREE.Vector3(0, 2.8, 0), center);

  const pmrem = new THREE.PMREMGenerator(renderer);
  const target = pmrem.fromScene(env, 0.035);
  pmrem.dispose();
  env.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material) o.material.dispose(); });
  return target.texture;
}

// What shiny things on the platform reflect: the morning sky and low sun, the pale ground, and
// the station's own wall along one side.
export function createMorningEnvironment(renderer) {
  const env = new THREE.Scene();
  const dome = new THREE.Mesh(new THREE.SphereGeometry(10, 48, 32), new THREE.ShaderMaterial({
    side: THREE.BackSide, uniforms: { sun: { value: bearing(SUN.az, SUN.el) } },
    vertexShader: "varying vec3 vDir; void main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
    fragmentShader: `uniform vec3 sun; varying vec3 vDir; ${SKY_GLSL}
      void main() {
        vec3 d = normalize(vDir), c = morning(d, sun) * 1.25 + vec3(9.0, 6.4, 4.0) * smoothstep(0.996, 0.9995, dot(d, sun));
        vec3 ground = vec3(0.15, 0.135, 0.12) + vec3(0.16, 0.10, 0.05) * max(d.x, 0.0);
        c = mix(ground, c, smoothstep(-0.04, 0.05, d.y));
        float wall = smoothstep(0.25, 0.6, -d.z) * smoothstep(0.62, 0.4, d.y);
        gl_FragColor = vec4(mix(c, vec3(0.46, 0.39, 0.32), wall * 0.7), 1.0);
      }`,
  }));
  env.add(dome);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const target = pmrem.fromScene(env, 0.0);
  pmrem.dispose(); dome.geometry.dispose(); dome.material.dispose();
  return target.texture;
}

// What shiny things on the noodle shop's table reflect: the bright front window with its bars, the
// jade wall and the warm pass on one side, a pale ceiling with a strip light, the dim room behind you.
export function createShopEnvironment(renderer) {
  const env = new THREE.Scene(), flat = (c, k = 1) => new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: THREE.DoubleSide });
  const card = (w, h, x, y, z, m) => { const o = new THREE.Mesh(new THREE.PlaneGeometry(w, h), m); o.position.set(x, y, z); o.lookAt(0, y > 1 ? 0.2 : y, 0); env.add(o); return o; };
  const walls = ["#8d8272", "#6f8f7e", "#c4beaa", "#8a7f68", "#8d7c66", "#5f8271"].map(c => new THREE.MeshBasicMaterial({ color: c, side: THREE.BackSide }));
  const room = new THREE.Mesh(new THREE.BoxGeometry(4, 2.6, 2.6), walls); room.position.set(1.2, 0.55, 0); env.add(room);
  [-0.66, 0, 0.66].forEach(z => { const o = new THREE.Mesh(new THREE.PlaneGeometry(0.6, 1.25), flat("#e9efe9", 3.2)); o.position.set(-0.78, 0.82, z); o.rotation.y = Math.PI / 2; env.add(o); });
  card(1.0, 0.6, 0.6, 0.85, -1.28, flat("#ffcf94", 1.5)); const strip = new THREE.Mesh(new THREE.PlaneGeometry(1.2, 0.08), flat("#f0fff4", 5)); strip.position.set(1.5, 1.8, 0.6); strip.rotation.x = Math.PI / 2; env.add(strip);
  const pmrem = new THREE.PMREMGenerator(renderer), target = pmrem.fromScene(env, 0.012); pmrem.dispose();
  env.traverse(o => { o.geometry?.dispose(); [].concat(o.material || []).forEach(m => m.dispose()); });
  return target.texture;
}
