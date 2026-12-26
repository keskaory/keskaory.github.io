// Renderer setup, quality level, resizing and the render loop.
import * as THREE from "three";

export function webglAvailable() {
  try {
    const c = document.createElement("canvas");
    return !!(window.WebGL2RenderingContext && c.getContext("webgl2"));
  } catch {
    return false;
  }
}

// "high" on most laptops and desktops, "low" on phones and weak machines.
export function pickQuality() {
  const coarse = window.matchMedia("(pointer: coarse)").matches;
  const cores = navigator.hardwareConcurrency || 4;
  const saveData = navigator.connection && navigator.connection.saveData;
  return coarse || cores <= 4 || saveData ? "low" : "high";
}

// How sharp to render: the screen's own density, but within a budget of pixels, so a large
// retina window doesn't cost three times what a laptop screen does. The scene is soft and
// grainy by design; past about 1.7 million pixels nobody can see the difference.
// Phones are held close and their screens are two or three times denser, so they get up to 2x.
const touch = window.matchMedia("(pointer: coarse)").matches;
const BUDGET = { high: 1.58e6, low: touch ? 1.45e6 : 1.1e6 };
// Low Power Mode on an iPhone holds every page to 30 fps however little there is to draw, so on
// a phone a steady 30 is not a sign of slowness.
const SLOW = touch ? 1 / 28 : 1 / 40;
export function pixelRatioFor(quality, scale = 1) {
  const maxDpr = quality === "high" ? 1.75 : touch ? 2 : 1.25;
  const fit = Math.sqrt(BUDGET[quality] / Math.max(1, innerWidth * innerHeight));
  return Math.max(0.6, Math.min(window.devicePixelRatio || 1, maxDpr, fit) * scale);
}

export function createRenderer(canvas, quality) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: "high-performance" });
  renderer.setPixelRatio(pixelRatioFor(quality));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  return renderer;
}

// Calls `frame(time, dt)` every frame and pauses while the tab is hidden. It keeps an eye on
// the frame rate the whole time, not just at the start: whenever the last couple of seconds ran
// slower than about 40 fps (28 on a phone) it calls onSlow, so the caller can step quality down (each call one
// step), and it waits a little after each step to see whether that was enough.
export function startLoop(renderer, frame, { onSlow } = {}) {
  const clock = new THREE.Clock();
  let elapsed = 0;
  let samples = [];
  let settleUntil = 1.5, span = 0;
  const recent = []; // the last few frames, to tell a slow machine from one late frame

  const tick = () => {
    const raw = clock.getDelta();
    if (raw < 1.5) { recent.push(raw); if (recent.length > 9) recent.shift(); }
    const usual = recent.length < 9 ? 0 : [...recent].sort((a, b) => a - b)[4];
    // one late frame doesn't make things jump; but where every frame is late, the clock keeps real
    // time, or a journey would take three times as long on a slow machine
    const dt = Math.min(raw, Math.max(0.05, Math.min(0.4, usual * 1.5)));
    elapsed += dt;
    frame(elapsed, dt, usual);

    if (elapsed > settleUntil && raw < 1) { // a long gap is a stall or a hidden tab, not slowness
      samples.push(raw); span += raw;
      if (samples.length >= 100 || (span > 2.5 && samples.length >= 8)) {
        samples.sort((a, b) => a - b);
        const typical = samples[Math.floor(samples.length * 0.6)]; // ignore the odd hitch at a cut
        samples = []; span = 0;
        if (typical > SLOW && onSlow) { onSlow(typical); settleUntil = elapsed + 1.0; }
      }
    }
  };
  renderer.setAnimationLoop(tick);

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      renderer.setAnimationLoop(null);
    } else {
      clock.getDelta(); // drop the time spent hidden
      renderer.setAnimationLoop(tick);
    }
  });
}
