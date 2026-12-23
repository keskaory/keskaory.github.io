// Steam off something hot: a card that faces you, drawn as slow curling wisps.
import * as THREE from "three";

export function steam(w, h, strength = 0.5) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { time: { value: 0 }, strength: { value: strength } },
    vertexShader: "varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
    fragmentShader: /* glsl */ `
      uniform float time, strength; varying vec2 vUv;
      float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
      float fbm(vec2 p) { return n(p) * 0.55 + n(p * 2.1 + 3.7) * 0.28 + n(p * 4.3 + 9.1) * 0.17; }
      void main() {
        vec2 p = vec2((vUv.x - 0.5) * 3.2, vUv.y * 2.4 - time * 0.34);
        vec2 q = vec2(fbm(p + 1.7), fbm(p * 1.1 + 8.3 + time * 0.05)) - 0.5;
        float v = fbm(vec2(p.x * 1.5, p.y * 0.8) + q * 1.1);
        float wisps = 0.3 + 0.45 * smoothstep(0.2, 0.8, v); // thinner here and there, but never a hole in it
        float x = (vUv.x - 0.5 + q.x * 0.22 * vUv.y) / (0.2 + 0.2 * vUv.y);
        float a = wisps * exp(-x * x * 1.8) * smoothstep(0.0, 0.16, vUv.y) * pow(clamp(1.0 - vUv.y, 0.0, 1.0), 1.3) * (1.0 - smoothstep(0.3, 0.5, abs(vUv.x - 0.5)));
        gl_FragColor = vec4(1.0, 0.95, 0.87, clamp(a * strength, 0.0, 1.0));
      }`,
  }));
  m.renderOrder = 5;
  return m;
}
