// The menu at the coffee shop: a binder of laminated pages in a worn vinyl
// cover, the kind that lives propped behind the condiments. Its pages are
// typeset from the content files, set like a real menu: one spread that lists
// every job and every project. Clicking a line opens it on the work page.
//
// Same shape as the magazine it replaced (spreads, turn, go, onChange,
// sectionStart, hits), so the reading bar and routing are unchanged.
import * as THREE from "three";
import { urls, linkOr } from "../lib/content.js";

const PW = 0.21, PH = 0.30;        // a page, in meters
const TW = 840, TH = 1200;         // a page's layout, in units (same 7:10 ratio)
const RES = 1.5;                    // texture pixels per layout unit: sharp enough to read held up close
const SERIF = '"EB Garamond", Garamond, Georgia, serif';
const SANS = '"Helvetica Neue", Helvetica, Arial, sans-serif';
const INK = "#1d1a17", SOFT = "#615a50", CARD = "#f3eddf", RED = "#b3261e", SLEEVE = "#d8d3c6";
const M = 74; // page margin

// ---------------------------------------------------------------- typesetting
// Inside the menu the pages are set for reading at a glance: a small red kicker,
// a large condensed heading, then each entry as name, one line, the result that
// matters, and the tools. The menu is the object; the pages are the portfolio.
const COND = '"Barlow Condensed", "Arial Narrow", "Helvetica Neue", sans-serif';
function page() {
  const c = document.createElement("canvas");
  c.width = TW * RES; c.height = TH * RES;
  const ctx = c.getContext("2d");
  ctx.scale(RES, RES); // everything below is laid out in page units
  ctx.imageSmoothingQuality = "high";
  ctx.fillStyle = SLEEVE;
  ctx.fillRect(0, 0, TW, TH);
  ctx.fillStyle = CARD;
  ctx.fillRect(16, 16, TW - 32, TH - 32);
  for (let i = 0; i < 4000; i++) {
    ctx.fillStyle = `rgba(0,0,0,${Math.random() * 0.018})`;
    ctx.fillRect(16 + Math.random() * (TW - 32), 16 + Math.random() * (TH - 32), 1.5, 1.5);
  }
  return [c, ctx];
}
function text(ctx, str, x, y, maxW, { size = 30, lead = 1.4, font = SERIF, color = INK, weight = 400, style = "", maxLines = 99 } = {}) {
  ctx.font = `${style} ${weight} ${size}px ${font}`;
  ctx.fillStyle = color;
  const words = String(str || "").split(/\s+/).filter(Boolean);
  let line = "", lines = 0;
  for (let i = 0; i < words.length; i++) {
    const test = line ? line + " " + words[i] : words[i];
    if (ctx.measureText(test).width > maxW && line) {
      if (lines === maxLines - 1) { ctx.fillText(line.replace(/\s*\S*$/, "") + "…", x, y); return y + size * lead; }
      ctx.fillText(line, x, y);
      y += size * lead; lines++;
      line = words[i];
    } else line = test;
  }
  if (line) { ctx.fillText(line, x, y); y += size * lead; }
  return y;
}
// the kicker and heading at the top of a page
function head(ctx, kicker, title, y = 128) {
  ctx.font = `700 24px ${COND}`;
  ctx.letterSpacing = "4px";
  ctx.fillStyle = RED;
  ctx.fillText(kicker.toUpperCase(), M, y);
  ctx.letterSpacing = "0px";
  y = text(ctx, title, M, y + 74, TW - M * 2, { size: 72, lead: 0.98, font: COND, weight: 600, maxLines: 3 });
  ctx.fillStyle = "rgba(29,26,23,0.85)";
  ctx.fillRect(M, y - 26, TW - M * 2, 3);
  return y + 24;
}
// one entry in a list: number, name, a line, the result that matters, the tools
function entry(ctx, n, title, line, result, meta, y) {
  const x = M + 64, w = TW - M - x;
  ctx.font = `600 30px ${COND}`;
  ctx.fillStyle = "rgba(29,26,23,0.4)";
  if (n) ctx.fillText(String(n).padStart(2, "0"), M, y);
  y = text(ctx, title, x, y, w, { size: 46, lead: 1.02, font: COND, weight: 600, maxLines: 2 }) + 2;
  y = text(ctx, line, x, y, w, { size: 27, lead: 1.32, maxLines: 2 }) + 4;
  if (result) y = text(ctx, result, x, y, w, { size: 28, lead: 1.2, font: COND, weight: 600, color: RED, maxLines: 1 }) + 2;
  if (meta) y = text(ctx, meta.toUpperCase(), x, y, w, { size: 22, lead: 1.2, font: COND, weight: 500, color: SOFT, maxLines: 1 });
  ctx.fillStyle = "rgba(29,26,23,0.14)";
  ctx.fillRect(x, y + 6, w, 2);
  return y + 46;
}
const tools = p => [(p.stack || []).slice(0, 4).join(" · "), p.year].filter(Boolean).join("   ");

// ------------------------------------------------------------------ the pages
function coverPage({ site }) {
  const c = document.createElement("canvas");
  c.width = TW; c.height = TH;
  const ctx = c.getContext("2d");
  // worn oxblood vinyl, stitched round the edge, foil lettering
  ctx.fillStyle = "#5a1813";
  ctx.fillRect(0, 0, TW, TH);
  for (let i = 0; i < 14000; i++) {
    ctx.fillStyle = `rgba(${Math.random() < 0.5 ? "0,0,0" : "255,190,170"},${Math.random() * 0.05})`;
    ctx.fillRect(Math.random() * TW, Math.random() * TH, 2, 2);
  }
  const wear = ctx.createRadialGradient(TW * 0.8, TH * 0.9, 20, TW * 0.8, TH * 0.9, 420);
  wear.addColorStop(0, "rgba(255,200,170,0.12)"); wear.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = wear; ctx.fillRect(0, 0, TW, TH);
  ctx.setLineDash([10, 8]);
  ctx.strokeStyle = "rgba(20,4,2,0.6)"; ctx.lineWidth = 3;
  ctx.strokeRect(28, 28, TW - 56, TH - 56);
  ctx.setLineDash([]);
  const gold = "#d8b471";
  ctx.strokeStyle = gold; ctx.lineWidth = 3;
  ctx.strokeRect(90, 90, TW - 180, TH - 180);
  ctx.textAlign = "center";
  ctx.fillStyle = gold;
  ctx.font = `600 150px ${COND}`;
  ctx.letterSpacing = "10px";
  ctx.fillText((site.menu?.cover || "Menu").toUpperCase(), TW / 2, TH * 0.46);
  ctx.letterSpacing = "0px";
  ctx.fillRect(TW / 2 - 70, TH * 0.46 + 44, 140, 3);
  ctx.font = `500 34px ${COND}`;
  ctx.letterSpacing = "6px";
  ctx.fillText((site.menu?.line || "Projects · Experience · Resume").toUpperCase(), TW / 2, TH * 0.46 + 112);
  ctx.letterSpacing = "0px";
  ctx.font = `italic 400 34px ${SERIF}`;
  ctx.fillText(site.person.name, TW / 2, TH - 170);
  ctx.textAlign = "left";
  return c;
}

// one spread, all the work at a glance. Each line remembers where it is on the page and where it goes
function listPages({ projects, experience, site }) {
  const rows = [[], []];
  const add = (side, href, from, to) => rows[side].push({ from: from - 46, to: to - 46, href });
  const [l, lc] = page();
  let y = head(lc, "Selected work", "Experience"), y0;
  experience.forEach((e, i) => { y0 = y; y = entry(lc, i + 1, e.organization, e.summary, "", [e.role.split(",")[0], e.dates].filter(Boolean).join("  ·  "), y); add(0, urls.work(e.id), y0, y); });
  const [r, rc] = page();
  y = head(rc, "Selected work", "Projects");
  projects.forEach((p, i) => { y0 = y; y = entry(rc, i + 1, p.title, p.summary, "", tools(p), y); add(1, urls.work(p.id), y0, y); });
  const resume = linkOr(site.links.resume, "");
  if (resume) { y0 = y; y = entry(rc, "", "Resume", "The short version, on one page.", "", "", y); add(1, resume, y0, y); }
  return { pages: [l, r], rows };
}

export function buildSpreads(content) {
  const { projects, experience, site } = content;
  const { pages, rows } = listPages(content);
  const resume = linkOr(site.links.resume, "");
  return { cover: coverPage(content), spreads: [{
    section: "Selected work", title: "Pick anything to read more", pages, rows,
    actions: [{ label: "See all my work", href: "work.html", page: true }, resume && { label: "Resume", href: resume }].filter(Boolean),
    readable: `Experience: ${experience.map(e => `${e.organization}, ${e.role}, ${e.dates}`).join("; ")}. Projects: ${projects.map(p => `${p.title}, ${p.summary}`).join("; ")}.`,
  }] };
}

// ---------------------------------------------------------------- the object
const tex = canvas => {
  const t = new THREE.CanvasTexture(canvas);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  canvas.addEventListener("redraw", () => (t.needsUpdate = true));
  return t;
};

// a page that turns: a grid plane with its left edge on the spine.
// Laminated pages are stiff, so it barely bends.
function leafGeometry() {
  const g = new THREE.PlaneGeometry(PW, PH, 16, 1);
  g.translate(PW / 2, 0, 0);
  g.rotateX(-Math.PI / 2);
  g.userData.base = g.attributes.position.array.slice();
  return g;
}
function swing(g, angle) {
  const p = g.attributes.position.array, base = g.userData.base;
  const lift = Math.sin(angle);
  for (let i = 0; i < p.length; i += 3) {
    const x = base[i], z = base[i + 2];
    const a = angle * (1 - 0.05 * (x / PW) * lift);
    p[i] = Math.cos(a) * x;
    p[i + 1] = Math.sin(a) * x + 0.009;
    p[i + 2] = z;
  }
  g.attributes.position.needsUpdate = true;
  g.computeVertexNormals();
}

export function createMenu(content) {
  const { spreads, cover } = buildSpreads(content);
  const group = new THREE.Group();
  // hover tips the closed menu forward about its bottom edge
  const tip = new THREE.Group();
  tip.position.z = PH / 2;
  const body = new THREE.Group();
  body.position.z = -PH / 2;
  tip.add(body);
  group.add(tip);
  // printed card under a plastic sleeve: matte ink, glossy top coat
  const sleeveMat = (map, side = THREE.FrontSide) => {
    const m = new THREE.MeshPhysicalMaterial({
      map, roughness: 0.85, color: new THREE.Color(0.9, 0.9, 0.9), clearcoat: 0.3, clearcoatRoughness: 0.45, side, // a soft sheen, not a glare over the type
    });
    // the pages carry some warm light of their own, so they read as cream paper whatever the room is doing
    m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace("#include <emissivemap_fragment>", "totalEmissiveRadiance += diffuseColor.rgb * vec3( 0.72, 0.64, 0.5 );"); };
    return m;
  };
  const textures = spreads.map(s => s.pages.map(tex));
  // the back of the turning leaf is seen mirrored, so it gets flipped copies
  const flipped = new Map();
  const back = t => {
    if (!flipped.has(t)) {
      const f = t.clone();
      f.wrapS = THREE.RepeatWrapping;
      f.repeat.x = -1;
      f.offset.x = 1;
      f.needsUpdate = true;
      t.image.addEventListener?.("redraw", () => (f.needsUpdate = true));
      flipped.set(t, f);
    }
    return flipped.get(t);
  };
  const coverTex = tex(cover);
  const vinyl = new THREE.MeshPhysicalMaterial({ color: "#4a140f", roughness: 0.55, clearcoat: 0.35, clearcoatRoughness: 0.4 });

  // closed: the binder, cover up
  const closed = new THREE.Group();
  const block = new THREE.Mesh(new THREE.BoxGeometry(PW, 0.012, PH), [vinyl, vinyl, new THREE.MeshPhysicalMaterial({ map: coverTex, roughness: 0.62, clearcoat: 0.16, clearcoatRoughness: 0.4, envMapIntensity: 0.6 }), vinyl, vinyl, vinyl]);
  block.position.y = 0.006;
  block.castShadow = block.receiveShadow = true;
  closed.add(block);
  body.add(closed);

  // open: two pages flat on the open cover, a leaf that turns
  const open = new THREE.Group();
  open.visible = false;
  const boards = new THREE.Mesh(new THREE.BoxGeometry(PW * 2 + 0.012, 0.006, PH + 0.012), vinyl);
  boards.position.y = 0.003;
  boards.castShadow = boards.receiveShadow = true;
  open.add(boards);
  const flatGeo = new THREE.PlaneGeometry(PW, PH);
  flatGeo.rotateX(-Math.PI / 2);
  const leftMat = sleeveMat(textures[0][0]), rightMat = sleeveMat(textures[0][1]);
  const left = new THREE.Mesh(flatGeo, leftMat);
  left.position.set(-PW / 2 - 0.002, 0.0075, 0);
  const right = new THREE.Mesh(flatGeo, rightMat);
  right.position.set(PW / 2 + 0.002, 0.0075, 0);
  [left, right].forEach(m => { m.receiveShadow = true; open.add(m); });
  // the binder rings down the spine
  const ringMat = new THREE.MeshStandardMaterial({ color: "#b9b6ae", metalness: 0.9, roughness: 0.3 });
  [-0.09, 0, 0.09].forEach(z => {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.008, 0.0016, 6, 16, Math.PI), ringMat);
    ring.position.set(0, 0.0075, z);
    ring.rotation.y = Math.PI / 2;
    ring.castShadow = true;
    open.add(ring);
  });
  const leafGeo = leafGeometry();
  const leafFront = new THREE.Mesh(leafGeo, sleeveMat(null));
  const leafBack = new THREE.Mesh(leafGeo, sleeveMat(null, THREE.BackSide));
  leafFront.visible = leafBack.visible = false;
  leafFront.castShadow = true;
  open.add(leafFront, leafBack);
  body.add(open);

  let current = 0;
  let turn = null; // { to, t, dir }
  const listeners = [];
  function show(i) {
    leftMat.map = textures[i][0]; leftMat.needsUpdate = true;
    rightMat.map = textures[i][1]; rightMat.needsUpdate = true;
  }

  return {
    group,
    tip,
    spreads,
    size: { w: PW * 2, h: PH },
    hits: [block, left, right],
    left, right,
    get index() { return current; },
    // where a click on a page goes, if it lands on a line
    linkAt(side, uv) { const y = (1 - uv.y) * TH; return spreads[current].rows[side].find(r => y >= r.from && y < r.to)?.href; },
    get isOpen() { return open.visible; },
    onChange(fn) { listeners.push(fn); },
    setOpen(v) { open.visible = v; closed.visible = !v; },
    go(i) {
      current = Math.max(0, Math.min(spreads.length - 1, i));
      show(current);
      listeners.forEach(f => f(current));
    },
    turn(dir, reduced) {
      const to = current + dir;
      if (to < 0 || to >= spreads.length || turn) return false;
      if (reduced) { this.go(to); return true; }
      if (dir > 0) {
        leafFront.material.map = textures[current][1];
        leafBack.material.map = back(textures[to][0]);
        rightMat.map = textures[to][1];
      } else {
        leafFront.material.map = textures[to][1];
        leafBack.material.map = back(textures[current][0]);
        leftMat.map = textures[to][0];
      }
      leafFront.material.needsUpdate = leafBack.material.needsUpdate = rightMat.needsUpdate = leftMat.needsUpdate = true;
      leafFront.visible = leafBack.visible = true;
      turn = { to, t: 0, dir };
      swing(leafGeo, dir > 0 ? 0 : Math.PI);
      return true;
    },
    update(dt) {
      if (!turn) return;
      turn.t = Math.min(1, turn.t + dt / 0.55);
      const k = turn.t < 0.5 ? 2 * turn.t * turn.t : 1 - Math.pow(-2 * turn.t + 2, 2) / 2;
      swing(leafGeo, turn.dir > 0 ? k * Math.PI : (1 - k) * Math.PI);
      if (turn.t === 1) {
        leafFront.visible = leafBack.visible = false;
        current = turn.to;
        turn = null;
        show(current);
        listeners.forEach(f => f(current));
      }
    },
    sectionStart(name) {
      const i = spreads.findIndex(s => s.section.toLowerCase() === name.toLowerCase());
      return i < 0 ? 0 : i;
    },
  };
}
