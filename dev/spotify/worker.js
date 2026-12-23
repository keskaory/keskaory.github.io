// What's on my record player: the song I'm playing on Spotify, or the last one I played.
// Runs on Cloudflare, which keeps the Spotify login; the site only ever gets the few fields below.
// The three secrets are put there by setup.mjs. SITE and HIDE_EXPLICIT are in wrangler.toml.
const API = "https://api.spotify.com/v1/me/player";
let token = null, tokenUntil = 0, last = null, lastUntil = 0;

async function accessToken(env, fresh = false) {
  if (!fresh && token && Date.now() < tokenUntil) return token;
  const r = await fetch("https://accounts.spotify.com/api/token", {
    method: "POST",
    headers: { Authorization: `Basic ${btoa(`${env.SPOTIFY_CLIENT_ID}:${env.SPOTIFY_CLIENT_SECRET}`)}`, "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ grant_type: "refresh_token", refresh_token: env.SPOTIFY_REFRESH_TOKEN }),
  });
  if (!r.ok) throw new Error(`login ${r.status}`); // after 180 days Spotify asks for setup.mjs again
  const t = await r.json(); token = t.access_token; tokenUntil = Date.now() + (t.expires_in - 60) * 1000;
  return token;
}

async function ask(env, path) {
  const get = async fresh => fetch(API + path, { headers: { Authorization: `Bearer ${await accessToken(env, fresh)}` } });
  let r = await get(false); if (r.status === 401) r = await get(true);
  if (r.status === 204) return null;
  if (!r.ok) throw new Error(`${path} ${r.status}`);
  return r.json();
}

const describe = (track, playing, at) => ({
  playing, title: track.name, artist: track.artists.map(a => a.name).join(", "), url: track.external_urls.spotify,
  cover: ([...track.album.images].sort((a, b) => a.width - b.width).find(i => i.width >= 160) || track.album.images[0])?.url || null, at,
});

async function song(env) {
  const show = t => t && t.type === "track" && !t.is_local && t.external_urls?.spotify && !(env.HIDE_EXPLICIT === "yes" && t.explicit);
  const now = await ask(env, "/currently-playing");
  if (now?.is_playing && show(now.item)) return describe(now.item, true, null);
  const before = (await ask(env, "/recently-played?limit=50"))?.items.find(i => show(i.track));
  return before ? describe(before.track, false, before.played_at) : null;
}

export default {
  async fetch(request, env) {
    const from = request.headers.get("Origin") || "", ok = from === env.SITE || /^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/.test(from);
    const headers = { "Content-Type": "application/json", "Cache-Control": "public, max-age=15", Vary: "Origin", ...(ok && { "Access-Control-Allow-Origin": from }) };
    if (request.method !== "GET" || new URL(request.url).pathname !== "/") return new Response("{}", { status: 404, headers });
    try {
      if (Date.now() >= lastUntil) { last = await song(env); lastUntil = Date.now() + 15000; } // however many people are looking, Spotify is asked a few times a minute
      return new Response(JSON.stringify(last || {}), { headers });
    } catch (e) {
      console.error(e.message); // in Cloudflare's log only
      return new Response("{}", { status: 503, headers: { ...headers, "Cache-Control": "no-store" } });
    }
  },
};
