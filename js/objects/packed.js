// Reads the models made by the scripts in dev/clothes: one file, a short index, then packed numbers.
import * as THREE from "three";

export async function openPacked(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${r.status} ${url}`);
  const buf = await r.arrayBuffer(), size = new Uint32Array(buf, 0, 1)[0], body = 4 + size;
  const linear = Float32Array.from({ length: 256 }, (_, i) => new THREE.Color().setRGB(i / 255, 0, 0, THREE.SRGBColorSpace).r);
  // `p` holds each point and how much light reaches it; `c`, if there, its own colour
  const geometry = p => {
    const P = new Int16Array(buf, body + p.p, p.n * 4), N = new Int8Array(buf, body + p.nr, p.n * 4), U = new Int16Array(buf, body + p.uv, p.n * 2), C = p.c === undefined ? null : new Uint8Array(buf, body + p.c, p.n * 4);
    const pos = new Float32Array(p.n * 3), nor = new Float32Array(p.n * 3), uv = new Float32Array(p.n * 2), col = new Float32Array(p.n * 3);
    for (let i = 0; i < p.n; i++) {
      const light = P[i * 4 + 3] / 32767;
      for (let k = 0; k < 3; k++) { pos[i * 3 + k] = P[i * 4 + k] / 20000; nor[i * 3 + k] = N[i * 4 + k] / 127; col[i * 3 + k] = C ? light * linear[C[i * 4 + k]] : light; }
      uv[i * 2] = U[i * 2] / 20000; uv[i * 2 + 1] = U[i * 2 + 1] / 20000;
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3)); g.setAttribute("normal", new THREE.BufferAttribute(nor, 3));
    g.setAttribute("uv", new THREE.BufferAttribute(uv, 2)); g.setAttribute("color", new THREE.BufferAttribute(col, 3));
    g.setIndex(new THREE.BufferAttribute(new Uint16Array(buf, body + p.ix, p.i), 1));
    return g;
  };
  return { index: JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, size))), geometry };
}
