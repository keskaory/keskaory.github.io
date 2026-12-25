// From rendered scene to finished frame:
//   scene -> depth of field; soft shade in the corners, worked out from depth -> glow round the lights -> tone, grade, a little film grain.
// It is one short chain with its own buffers rather than a stack of stock passes, so there's
// no extra copy or second scene render anywhere.
import * as THREE from "three";
import { FullScreenQuad } from "three/addons/postprocessing/Pass.js";
import { BokehShader } from "three/addons/shaders/BokehShader.js";

const VERT = /* glsl */ `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;
const pass = (uniforms, fragmentShader) => new THREE.ShaderMaterial({ uniforms, vertexShader: VERT, fragmentShader, depthTest: false, depthWrite: false, toneMapped: false });

// ---- shade: corners, creases and undersides get less light. Drawn at half size, then softened.
const shadeMaterial = () => pass({
  tDepth: { value: null }, px: { value: new THREE.Vector2() }, nearFar: { value: new THREE.Vector2(0.03, 140) },
  lens: { value: new THREE.Vector2(1, 1) }, // tan of half the view, across and up
  reach: { value: 0.32 },
}, /* glsl */ `
  uniform sampler2D tDepth; uniform vec2 px, nearFar, lens; uniform float reach; varying vec2 vUv;
  float dist(vec2 uv) { float d = texture2D(tDepth, uv).x; return nearFar.x * nearFar.y / (nearFar.y - d * (nearFar.y - nearFar.x)); }
  // read at the middle of a depth pixel (a half-size pixel's own middle falls exactly between two, hence the nudge): in between, flat walls would shade themselves in stripes
  vec3 at(vec2 uv) { uv = (floor(uv / px - 0.25) + 0.5) * px; float z = dist(uv); return vec3((uv * 2.0 - 1.0) * lens * z, -z); }
  void main() {
    vec3 p = at(vUv);
    if (-p.z > 14.0) { gl_FragColor = vec4(1.0); return; }
    vec3 r = at(vUv + vec2(px.x, 0.0)) - p, l = p - at(vUv - vec2(px.x, 0.0)), u = at(vUv + vec2(0.0, px.y)) - p, d = p - at(vUv - vec2(0.0, px.y));
    vec3 n = normalize(cross(abs(r.z) < abs(l.z) ? r : l, abs(u.z) < abs(d.z) ? u : d));
    float turn = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) * 6.2832;
    float size = min(reach / (-p.z * lens.y * 2.0), 0.22), sum = 0.0;
    for (int i = 0; i < 12; i++) {
      float k = (float(i) + 0.5) / 12.0, a = turn + float(i) * 2.39996;
      vec3 q = at(vUv + vec2(cos(a) * lens.y / lens.x, sin(a)) * size * k) - p;
      float len = length(q);
      sum += max(0.0, dot(q, n) / max(len, 1e-4) - 0.12) * smoothstep(reach * 1.6, reach * 0.4, len);
    }
    gl_FragColor = vec4(vec3(1.0 - min(1.0, sum / 12.0 * 1.9)), 1.0);
  }`);
const softenMaterial = () => pass({ tShade: { value: null }, tDepth: { value: null }, px: { value: new THREE.Vector2() }, nearFar: { value: new THREE.Vector2(0.03, 140) } }, /* glsl */ `
  uniform sampler2D tShade, tDepth; uniform vec2 px, nearFar; varying vec2 vUv;
  float dist(vec2 uv) { float d = texture2D(tDepth, uv).x; return nearFar.x * nearFar.y / (nearFar.y - d * (nearFar.y - nearFar.x)); }
  void main() {
    float z = dist(vUv), sum = 0.0, w = 0.0;
    for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) {
      vec2 uv = vUv + (vec2(float(i), float(j)) - 1.5) * px;
      float k = smoothstep(0.08 * z, 0.0, abs(dist(uv) - z)) + 1e-3;
      sum += texture2D(tShade, uv).r * k; w += k;
    }
    gl_FragColor = vec4(vec3(sum / w), 1.0);
  }`);

// ---- glow
const DOWN = /* glsl */ `
  uniform sampler2D tColor; uniform vec2 px; uniform float cut; varying vec2 vUv;
  vec3 bright(vec2 o) {
    vec3 c = min(texture2D(tColor, vUv + o * px).rgb, vec3(6.0));
    float m = max(c.r, max(c.g, c.b));
    return cut > 0.0 ? c * smoothstep(cut, cut * 2.6, m) : c;
  }
  void main() {
    vec3 c = bright(vec2(0.0)) * 4.0;
    c += bright(vec2(-1.0, -1.0)) + bright(vec2(1.0, -1.0)) + bright(vec2(-1.0, 1.0)) + bright(vec2(1.0, 1.0));
    gl_FragColor = vec4(c / 8.0, 1.0);
  }`;
const UP = /* glsl */ `
  uniform sampler2D tColor, tAdd; uniform vec2 px; uniform float spread; varying vec2 vUv;
  vec3 s(vec2 o) { return texture2D(tColor, vUv + o * px).rgb; }
  void main() {
    vec3 c = (s(vec2(-2.0, 0.0)) + s(vec2(2.0, 0.0)) + s(vec2(0.0, 2.0)) + s(vec2(0.0, -2.0))
      + 2.0 * (s(vec2(-1.0, 1.0)) + s(vec2(1.0, 1.0)) + s(vec2(1.0, -1.0)) + s(vec2(-1.0, -1.0)))) / 12.0;
    gl_FragColor = vec4(c * spread + texture2D(tAdd, vUv).rgb, 1.0);
  }`;

// ---- tone, grade, grain
const finishMaterial = () => pass({
  tColor: { value: null }, tGlow: { value: null }, tShade: { value: null },
  shade: { value: 0 },
  developed: { value: 0 },  // 1: the scene is made of finished pictures; show them as they are
  lift: { value: 0 },       // how far black is raised, like a print
  contrast: { value: 0.38 },
  time: { value: 0 },
  glow: { value: 0.17 },
  tone: { value: 1.15 },
  grain: { value: 0.026 },
  vignette: { value: 0.3 },
  saturation: { value: 1.0 },
  shadowTint: { value: new THREE.Vector3(0.012, 0.012, 0.05) },   // what black becomes: night blue
  highlightTint: { value: new THREE.Vector3(1.03, 1.0, 0.94) },
  exposure: { value: 1 },
  // scene changes: a soft band of passing light; -1 means off
  sweep: { value: -1 },
  sweepGain: { value: 0.3 },   // how bright the band is at its middle
  sweepWidth: { value: 4.5 },  // larger is narrower
}, /* glsl */ `
  uniform sampler2D tColor, tGlow, tShade;
  uniform float developed, shade, lift, contrast, time, glow, tone, grain, vignette, saturation, exposure, sweep, sweepGain, sweepWidth;
  uniform vec3 shadowTint, highlightTint;
  varying vec2 vUv;
  float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
  void main() {
    vec3 c = texture2D(tColor, vUv).rgb;
    float dim = (1.0 - texture2D(tShade, vUv).r) * shade * (1.0 - smoothstep(0.9, 2.5, max(c.r, max(c.g, c.b))));
    c *= mix(vec3(1.0), vec3(0.16, 0.2, 0.25), dim);
    c += texture2D(tGlow, vUv).rgb * glow;
    // a soft shoulder that keeps the hue of bright colours, the way film does
    if (developed > 0.5) c = clamp(c * exposure, 0.0, 1.0), c = mix(c * 12.92, 1.055 * pow(max(c, 1e-6), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
    else {
    c *= tone * exposure;
    vec3 per = 1.0 - exp(-c);
    float m = max(c.r, max(c.g, c.b));
    vec3 kept = c * ((1.0 - exp(-m)) / max(m, 1e-4));
    c = mix(per, kept, 0.45);
    c = pow(c, vec3(1.0 / 2.2));
    }

    float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
    c = max(mix(vec3(l), c, saturation), 0.0);
    c = mix(c, c * c * (3.0 - 2.0 * c), contrast);
    c += shadowTint * (1.0 - smoothstep(0.0, 0.4, l)) * min(exposure, 1.0);
    c = mix(c, c * highlightTint, smoothstep(0.4, 0.95, l));
    c = c * (1.0 - lift) + lift * vec3(0.72, 0.95, 1.1) * min(exposure, 1.0);

    if (sweep > -0.5) {
      float p = vUv.x * 0.85 + (1.0 - vUv.y) * 0.25;
      c += vec3(1.0, 0.8, 0.58) * exp(-pow((p - sweep) * sweepWidth, 2.0)) * sweepGain;
    }
    vec2 d = vUv - 0.5; d.x *= 1.15;
    float v = vignette * smoothstep(0.3, 0.9, length(d));
    c = mix(c, c * vec3(0.32, 0.3, 0.52), v);

    c += (hash(vUv * vec2(1931.0, 1173.0) + fract(time * 23.17)) - 0.5) * grain * (0.4 + 0.6 * (1.0 - abs(l - 0.45) * 2.0));
    gl_FragColor = vec4(c, 1.0);
  }
`);

export function createPost(renderer, scene, camera, { depthOfField = true } = {}) {
  renderer.toneMapping = THREE.NoToneMapping; // the last step does it
  const half = { type: THREE.HalfFloatType, depthBuffer: false };
  const sceneRT = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4, depthTexture: new THREE.DepthTexture(4, 4) });
  const dofRT = new THREE.WebGLRenderTarget(4, 4, half);
  const flat = { depthBuffer: false }, shadeRT = new THREE.WebGLRenderTarget(4, 4, flat), softRT = new THREE.WebGLRenderTarget(4, 4, flat);
  const LEVELS = 5;
  const down = Array.from({ length: LEVELS }, () => new THREE.WebGLRenderTarget(4, 4, half));
  const up = Array.from({ length: LEVELS - 1 }, () => new THREE.WebGLRenderTarget(4, 4, half));

  const bokehUniforms = THREE.UniformsUtils.clone(BokehShader.uniforms);
  bokehUniforms.aperture.value = 0.02;
  bokehUniforms.maxblur.value = 0.012;
  const bokeh = {
    uniforms: bokehUniforms,
    material: new THREE.ShaderMaterial({
      defines: { DEPTH_PACKING: 0, PERSPECTIVE_CAMERA: 1 }, depthTest: false, depthWrite: false, toneMapped: false,
      uniforms: bokehUniforms, vertexShader: BokehShader.vertexShader,
      // pixels in focus (blur under about half a pixel) skip the forty samples and pass through
      fragmentShader: BokehShader.fragmentShader.replace(
        "vec2 dofblur9 = dofblur * 0.9;",
        "if ( abs( dofblur.x ) * 0.4 < 0.00045 ) { gl_FragColor = texture2D( tColor, vUv ); return; }\n\t\t\tvec2 dofblur9 = dofblur * 0.9;",
      ),
    }),
  };
  const downMat = pass({ tColor: { value: null }, px: { value: new THREE.Vector2() }, cut: { value: 0 } }, DOWN);
  const upMat = pass({ tColor: { value: null }, tAdd: { value: null }, px: { value: new THREE.Vector2() }, spread: { value: 1 } }, UP);
  const shadeMat = shadeMaterial(), softMat = softenMaterial();
  const finish = finishMaterial();
  const plain = Object.fromEntries(Object.entries(finish.uniforms).filter(([, u]) => typeof u.value === "number" || u.value?.isVector3).map(([k, u]) => [k, u.value?.clone?.() ?? u.value]));
  const quad = new FullScreenQuad();
  const draw = (material, target) => { quad.material = material; renderer.setRenderTarget(target); quad.render(renderer); };

  let current = scene;
  const api = {
    grade: finish,
    bokeh,
    allowDof: depthOfField,
    useDof: false,
    setFocus(distance, aperture) {
      bokehUniforms.focus.value = distance;
      if (aperture !== undefined) bokehUniforms.aperture.value = aperture;
      // the blur costs the same whether it blurs or not: skip it when there's nothing to blur
      this.useDof = this.allowDof && bokehUniforms.aperture.value > 0.0012;
    },
    setSize(w, h) {
      const r = renderer.getPixelRatio(), W = Math.max(2, Math.floor(w * r)), H = Math.max(2, Math.floor(h * r));
      [sceneRT, dofRT].forEach(t => t.setSize(W, H));
      [shadeRT, softRT].forEach(t => t.setSize(W >> 1, H >> 1));
      shadeMat.uniforms.px.value.set(1 / W, 1 / H); softMat.uniforms.px.value.set(2 / W, 2 / H);
      down.forEach((t, i) => t.setSize(Math.max(1, W >> (i + 2)), Math.max(1, H >> (i + 2)))); // from a quarter size down
      up.forEach((t, i) => t.setSize(down[i].width, down[i].height));
      bokehUniforms.aspect.value = W / H;
    },
    // switch which scene is drawn
    setScene(s) { current = s; },
    // a scene's own grade: any of the numbers and tints above; what it leaves out goes back to normal
    setLook(look = {}) {
      ["developed", "shade", "lift", "contrast", "glow", "tone", "grain", "vignette", "saturation", "shadowTint", "highlightTint"].forEach(k => {
        const v = look[k] ?? plain[k], u = finish.uniforms[k];
        if (Array.isArray(v)) u.value.set(...v); else if (v.isVector3) u.value.copy(v); else u.value = v;
      });
    },
    render(time) {
      sceneRT.resolveDepthBuffer = this.useDof || finish.uniforms.shade.value > 0; // only these two read how far off things are
      renderer.setRenderTarget(sceneRT);
      renderer.clear();
      renderer.render(current, camera);
      let src = sceneRT.texture;
      if (this.useDof) {
        bokehUniforms.tColor.value = src;
        bokehUniforms.tDepth.value = sceneRT.depthTexture;
        bokehUniforms.nearClip.value = camera.near;
        bokehUniforms.farClip.value = camera.far;
        draw(bokeh.material, dofRT);
        src = dofRT.texture;
      }
      if (finish.uniforms.shade.value > 0) {
        [shadeMat, softMat].forEach(m => { m.uniforms.tDepth.value = sceneRT.depthTexture; m.uniforms.nearFar.value.set(camera.near, camera.far); });
        const up = Math.tan(THREE.MathUtils.degToRad(camera.getEffectiveFOV()) / 2);
        shadeMat.uniforms.lens.value.set(up * camera.aspect, up);
        draw(shadeMat, shadeRT);
        softMat.uniforms.tShade.value = shadeRT.texture;
        draw(softMat, softRT);
      }
      let from = src, fw = sceneRT.width, fh = sceneRT.height;
      const glowing = finish.uniforms.glow.value > 0; // the rendered pictures have theirs already
      if (glowing) down.forEach((t, i) => {
        downMat.uniforms.tColor.value = from;
        downMat.uniforms.px.value.set(1 / fw, 1 / fh).multiplyScalar(i ? 1 : 1.5);
        downMat.uniforms.cut.value = i ? 0 : 0.75;
        draw(downMat, t);
        from = t.texture; fw = t.width; fh = t.height;
      });
      for (let i = LEVELS - 2; glowing && i >= 0; i--) {
        upMat.uniforms.tColor.value = from;
        upMat.uniforms.tAdd.value = down[i].texture;
        upMat.uniforms.px.value.set(1 / fw, 1 / fh);
        draw(upMat, up[i]);
        from = up[i].texture; fw = up[i].width; fh = up[i].height;
      }
      finish.uniforms.tColor.value = src;
      finish.uniforms.tGlow.value = glowing ? from : up[0].texture;
      finish.uniforms.tShade.value = softRT.texture;
      finish.uniforms.time.value = time;
      draw(finish, null);
    },
  };
  return api;
}
