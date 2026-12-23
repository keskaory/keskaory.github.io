// The song on the record player: a small card with its cover, from dev/spotify/worker.js.
// With no address set, or no answer, there's no card and the record just keeps turning.
const ICON = '<svg viewBox="0 0 24 24" width="21" height="21" aria-hidden="true"><path fill="currentColor" d="M12 0C5.4 0 0 5.4 0 12s5.4 12 12 12 12-5.4 12-12S18.66 0 12 0zm5.521 17.34c-.24.359-.66.48-1.021.24-2.82-1.74-6.36-2.101-10.561-1.141-.418.122-.779-.179-.899-.539-.12-.421.18-.78.54-.9 4.56-1.021 8.52-.6 11.64 1.32.42.18.479.659.301 1.02zm1.44-3.3c-.301.42-.841.6-1.262.3-3.239-1.98-8.159-2.58-11.939-1.38-.479.12-1.02-.12-1.14-.6-.12-.48.12-1.021.6-1.141C9.6 9.9 15 10.561 18.72 12.84c.361.181.54.78.241 1.2zm.12-3.36C15.24 8.4 8.82 8.16 5.16 9.301c-.6.179-1.2-.181-1.38-.721-.18-.601.18-1.2.72-1.381 4.26-1.26 11.28-1.02 15.721 1.621.539.3.719 1.02.419 1.56-.299.421-1.02.599-1.559.3z"/></svg>';
const web = (u, ...hosts) => { try { const { protocol, hostname } = new URL(u); return protocol === "https:" && hosts.some(h => hostname === h || hostname.endsWith(`.${h}`)) ? u : null; } catch { return null; } };
export function ago(iso, now = Date.now()) {
  const m = Math.round((now - Date.parse(iso)) / 60000), say = (n, unit) => `${n} ${unit}${n === 1 ? "" : "s"} ago`;
  return !Number.isFinite(m) ? "" : m < 1 ? "just now" : m < 60 ? say(m, "minute") : m < 1440 ? say(Math.round(m / 60), "hour") : say(Math.round(m / 1440), "day");
}

export function createNowPlaying(address) {
  const card = document.createElement("a"); card.className = "song"; card.target = "_blank"; card.rel = "noopener"; card.hidden = true;
  card.innerHTML = `<img alt="" width="64" height="64"><span class="song-words"><span class="song-when"></span><span class="song-title"></span><span class="song-artist"></span><span class="song-link">${ICON}<span></span></span></span>`;
  const part = c => card.querySelector(c), cover = part("img"); cover.addEventListener("error", () => { cover.hidden = true; });
  let song = null, asked = 0, timer = 0, turn = 0;
  const wait = ms => new Promise(ok => setTimeout(ok, ms)), same = (a, b) => a?.url === b?.url && a?.playing === b?.playing;

  function write() {
    card.hidden = !song; if (!song) return;
    const art = web(song.cover, "scdn.co", "spotifycdn.com"), when = ago(song.at);
    card.href = song.url; if (cover.getAttribute("src") !== art) { cover.hidden = !art; if (art) cover.src = art; else cover.removeAttribute("src"); }
    part(".song-when").textContent = song.playing ? "Now playing" : `Last played${when ? `, ${when}` : ""}`;
    part(".song-title").textContent = song.title; part(".song-artist").textContent = song.artist;
    part(".song-link span").textContent = song.playing ? "Listen on Spotify" : "Play on Spotify";
  }
  // in once the cover is there to show; a change of song goes out before the next comes in
  async function reveal() {
    const mine = ++turn;
    if (card.classList.contains("in")) { card.classList.remove("in"); await wait(420); if (mine !== turn) return; }
    write(); if (!song) return;
    await Promise.race([cover.hidden ? null : cover.decode().catch(() => {}), wait(1500)]); if (mine !== turn) return;
    if (!card.isConnected) await wait(50);
    card.getBoundingClientRect(); card.classList.add("in"); // measured first, so it starts from where it's hidden
  }
  async function refresh() {
    if (!address || Date.now() - asked < 15000) return; asked = Date.now(); const before = song;
    try {
      const r = await fetch(address, { signal: AbortSignal.timeout(8000) }), s = r.ok ? await r.json() : null;
      song = s?.title && web(s.url, "open.spotify.com") ? s : null;
    } catch { song = null; }
    if (same(before, song)) write(); else if (card.isConnected) reveal();
  }
  return {
    refresh,
    get stopped() { return song?.playing === false; }, // nothing on: the record rests
    // asked again every half minute for as long as the card is up
    show() { turn++; card.classList.remove("in"); card.hidden = true; refresh(); if (song) reveal(); clearInterval(timer); timer = setInterval(() => { if (!card.closest(".examine.on")) clearInterval(timer); else if (!document.hidden) refresh(); }, 30000); return card; },
  };
}
