// The three pairs on the shelf, modelled from photos of mine (dev/clothes/shoes.py). They come
// already standing in their places, toes to the room.
import * as THREE from "three";
import { openPacked } from "./packed.js";

const at = f => new URL(`../../assets/clothes/${f}`, import.meta.url).href;
async function picture(name, srgb) {
  const img = new Image(); img.src = at(`${name}.webp`); await img.decode();
  const t = new THREE.Texture(img); t.anisotropy = 4; t.needsUpdate = true;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

export async function loadShoes() {
  const group = new THREE.Group(), { index, geometry } = await openPacked(at("shoes.bin"));
  const plain = {
    cloth: { roughness: 0.85 }, rubber: { roughness: 0.6 }, metal: { roughness: 0.25, metalness: 0.45 },
  };
  await Promise.all(Object.entries(index).map(async ([name, p]) => {
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, ...plain[name] });
    if (!plain[name]) {
      const [map, relief, shine] = await Promise.all([picture(name, true), picture(`${name}-n`), picture(`${name}-m`)]);
      Object.assign(m, { map, normalMap: relief, roughnessMap: shine, metalnessMap: shine, roughness: 1, metalness: 1 });
    }
    if (name === "cloth") m.side = THREE.DoubleSide;
    const mesh = new THREE.Mesh(geometry(p), m);
    mesh.castShadow = name !== "metal"; mesh.receiveShadow = true;
    group.add(mesh);
  }));
  return group;
}
