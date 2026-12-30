// A film's pictures one at a time, so they can be shown by the screen's own clock. A <video> keeps its own
// time, and where the two slip past each other a picture is held twice and the next one lost: a stutter.
// It reads the films made here (dev/station): one track, H.264, evenly timed, no pictures out of order.
// `framesOf` gives null where the browser can't do it, and the film falls back to a <video>.
const AHEAD = 6; // pictures kept ready

function read(buffer) {
  const d = new DataView(buffer), at = {};
  const walk = (o, end) => {
    while (o < end) {
      const size = d.getUint32(o), type = String.fromCharCode(...new Uint8Array(buffer, o + 4, 4));
      if (size < 8) throw new Error("not a film this can read");
      at[type] = o + 8;
      if (["moov", "trak", "mdia", "minf", "stbl"].includes(type)) walk(o + 8, o + size);
      o += size;
    }
  };
  walk(0, buffer.byteLength);
  if (at.ctts) throw new Error("pictures out of order");
  const rate = d.getUint32(at.mdhd + 12) / d.getUint32(at.stts + 12); // pictures a second
  const count = d.getUint32(at.stsz + 8), sizes = i => d.getUint32(at.stsz + 12 + i * 4);
  const keys = Array.from({ length: d.getUint32(at.stss + 4) }, (_, i) => d.getUint32(at.stss + 8 + i * 4) - 1);
  // where each picture is: they come in chunks, and `stsc` says how many to a chunk, from which chunk on
  const chunks = d.getUint32(at.stco + 4), runs = d.getUint32(at.stsc + 4), run = i => d.getUint32(at.stsc + 8 + i * 12);
  const where = [];
  for (let c = 0, r = 0; c < chunks; c++) {
    if (r + 1 < runs && run(r + 1) === c + 1) r++;
    let o = d.getUint32(at.stco + 8 + c * 4);
    for (let k = d.getUint32(at.stsc + 12 + r * 12); k > 0; k--) { const size = sizes(where.length); where.push([o, size]); o += size; }
  }
  const entry = at.stsd + 16; // the picture's own description, then the decoder's
  const avcC = entry + 78, description = new Uint8Array(buffer, avcC + 8, d.getUint32(avcC) - 8);
  const hex = n => n.toString(16).padStart(2, "0");
  const config = { codec: `avc1.${[1, 2, 3].map(i => hex(description[i])).join("")}`, codedWidth: d.getUint16(entry + 24), codedHeight: d.getUint16(entry + 26), description, optimizeForLatency: true };
  if (where.length !== count) throw new Error("not a film this can read");
  return { rate, count, keys, where, config };
}

export async function framesOf(buffer) {
  if (!("VideoDecoder" in window)) return null;
  let film;
  try { film = read(buffer); if (!(await VideoDecoder.isConfigSupported(film.config)).supported) return null; } catch { return null; }
  const { rate, count, keys, where, config } = film;
  let decoder = null, next = 0, from = 0, ready = [];
  const clear = () => { ready.forEach(p => p.close()); ready = []; };
  const number = p => Math.round(p.timestamp * rate / 1e6);
  function fill() {
    if (decoder?.state !== "configured") return;
    while (next < count && decoder.decodeQueueSize + ready.length < AHEAD) {
      const [o, size] = where[next];
      decoder.decode(new EncodedVideoChunk({ type: keys.includes(next) ? "key" : "delta", timestamp: Math.round(next * 1e6 / rate), data: new Uint8Array(buffer, o, size) }));
      if (++next === count) decoder.flush().catch(() => {}); // the last few, unless it's sent elsewhere first
    }
  }
  const f = {
    rate, dead: false, // `dead`: the decoder gave up, or the browser took it back while the page was away; start() makes another
    start(i) {
      clear(); f.dead = false; from = Math.min(i, count - 1);
      if (!decoder || decoder.state === "closed") {
        decoder = new VideoDecoder({ output: p => { if (number(p) < from) p.close(); else ready.push(p); fill(); }, error: () => { f.dead = true; } });
        decoder.ondequeue = fill;
      } else decoder.reset();
      decoder.configure(config);
      next = keys.findLast(k => k <= from) ?? 0; fill();
    },
    // the newest picture that's due by picture `i`, or null if there's no newer one. It's the caller's to close
    take(i) {
      let p = null;
      while (ready.length && number(ready[0]) <= i) { p?.close(); p = ready.shift(); }
      fill(); return p;
    },
  };
  return f;
}
