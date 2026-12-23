// Connects the record player to my Spotify. Run it once, and again about every six months when the login runs out:
//     node ~/Desktop/portfolio/dev/spotify/setup.mjs
// It can only read what's playing and what was played last. The keys go straight to Cloudflare; none are written to disk.
import { spawn, spawnSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url)), CONTENT = join(HERE, "../../content/collections.json"), BACK = "http://127.0.0.1:8888/callback";
const stop = why => { console.error(`\n${why}\nNothing on the website was changed.`); process.exit(1); };
function ask(question, hidden = false) {
  return new Promise(done => {
    const rl = createInterface({ input: process.stdin, output: process.stdout, terminal: true });
    rl.question(question, answer => { rl.close(); if (hidden) process.stdout.write("\n"); done(answer.trim()); });
    if (hidden) rl._writeToOutput = () => {};
  });
}
const wrangler = (args, more = {}) => spawnSync("npx", ["--yes", "wrangler@4", ...args], { cwd: HERE, stdio: "inherit", ...more });

console.log(`\nIn your Spotify app's settings, the redirect address must be exactly:  ${BACK}\n`);
const id = await ask("Client ID: "); if (!/^[0-9a-f]{32}$/i.test(id)) stop("That doesn't look like a Client ID (32 letters and numbers).");
const secret = await ask("Client secret (stays hidden as you paste): ", true); if (!/^[0-9a-f]{32}$/i.test(secret)) stop("That doesn't look like a Client secret (32 letters and numbers).");

const state = randomBytes(16).toString("hex");
const code = await new Promise(done => {
  const server = createServer((q, r) => {
    const u = new URL(q.url, BACK); if (u.pathname !== "/callback") { r.writeHead(404).end(); return; }
    const good = u.searchParams.get("state") === state && u.searchParams.get("code");
    r.writeHead(good ? 200 : 400, { "Content-Type": "text/plain" }).end(good ? "Connected. You can close this and go back to the terminal." : "That didn't work. Go back to the terminal.");
    server.close(); server.closeAllConnections?.(); good ? done(good) : stop("Spotify didn't approve it.");
  });
  server.on("error", () => stop("Port 8888 is being used by something else."));
  server.listen(8888, "127.0.0.1", () => {
    const u = `https://accounts.spotify.com/authorize?${new URLSearchParams({ client_id: id, response_type: "code", redirect_uri: BACK, scope: "user-read-currently-playing user-read-recently-played", state })}`;
    console.log(`\nOpening Spotify so you can approve it. If nothing opens, go to:\n${u}\n`); spawn("open", [u]);
  });
});
const r = await fetch("https://accounts.spotify.com/api/token", { method: "POST", headers: { Authorization: `Basic ${Buffer.from(`${id}:${secret}`).toString("base64")}`, "Content-Type": "application/x-www-form-urlencoded" }, body: new URLSearchParams({ grant_type: "authorization_code", code, redirect_uri: BACK }) });
const login = await r.json().catch(() => ({})); if (!login.refresh_token) stop(`Spotify said no: ${login.error_description || r.status}`);

console.log("Spotify is connected. Now Cloudflare: it may open a page for you to sign in, and ask you to pick a web address.\n");
const tmp = mkdtempSync(join(tmpdir(), "record-player-")), out = join(tmp, "out.json"); let where;
try {
  if (wrangler(["deploy"], { env: { ...process.env, WRANGLER_OUTPUT_FILE_PATH: out } }).status !== 0) stop("Cloudflare didn't accept it. The reason is just above.");
  where = readFileSync(out, "utf8").split("\n").filter(Boolean).map(l => JSON.parse(l)).find(l => l.type === "deploy")?.targets?.find(t => t.includes("workers.dev"));
} finally { rmSync(tmp, { recursive: true, force: true }); }
const keys = JSON.stringify({ SPOTIFY_CLIENT_ID: id, SPOTIFY_CLIENT_SECRET: secret, SPOTIFY_REFRESH_TOKEN: login.refresh_token });
if (wrangler(["secret", "bulk"], { input: keys, stdio: ["pipe", "inherit", "inherit"] }).status !== 0) stop("Cloudflare didn't take the keys. The reason is just above.");
where ||= await ask("Paste the workers.dev address shown above: "); where = where.startsWith("http") ? where : `https://${where}`;

const content = readFileSync(CONTENT, "utf8"), c = JSON.parse(content);
c.record.nowPlaying = where; writeFileSync(CONTENT, JSON.stringify(c, null, 2) + "\n");
let song = null; for (let i = 0; i < 6 && !song; i++) { await new Promise(ok => setTimeout(ok, 4000)); song = await fetch(where).then(q => q.ok ? q.json() : null).catch(() => null); }
console.log(song ? `\nDone. ${song.title ? `${song.playing ? "Now playing" : "Last played"}: ${song.title}, ${song.artist}` : "Connected, but Spotify has no recent song to show."}` : "\nSet up, but it hasn't answered yet. Give it a minute, then look at the record player.");
console.log(`The login lasts 180 days: run this again before ${new Date(Date.now() + 180 * 864e5).toDateString()}.\n`);
