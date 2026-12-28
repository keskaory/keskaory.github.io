// The menu at the coffee shop: cream card in a worn red cover. Its pages are
// typeset from the content files, set like a real menu: one spread that lists
// every job and every project. Clicking a line opens it on the work page.
//
// Same shape as the magazine it replaced (spreads, turn, go, onChange,
// sectionStart, hits), so the reading bar and routing are unchanged.
import * as THREE from "three";
import { urls, linkOr } from "../lib/content.js";

const PW = 0.21, PH = 0.30;        // a page, in meters
const TW = 840;                    // a page's layout, in units; 1200 tall, or TALL_H on a phone
const TALL_H = 800;                 // on a phone the menu folds the other way: two wide pages, one above the other
const RES = 1.5;                    // texture pixels per layout unit: sharp enough to read held up close
const SERIF = '"EB Garamond", Garamond, Georgia, serif';
const INK = "#2a1a10", SOFT = "#6a4d38", CARD = "#f1e7d3"; // coffee-brown ink on cream card
const M = 58; // page margin

// ---------------------------------------------------------------- typesetting
// Set like a coffee shop's menu: one serif in brown ink on cream card, names down the left and
// years down the right where the prices would be. It's the short version; the work page is the full one.
function page(TH) {
  const c = document.createElement("canvas");
  c.width = TW * RES; c.height = TH * RES;
  const ctx = c.getContext("2d");
  ctx.scale(RES, RES); // everything below is laid out in page units
  ctx.imageSmoothingQuality = "high";
  ctx.fillStyle = CARD;
  ctx.fillRect(0, 0, TW, TH);
  // the fibres in the card
  for (let i = 0; i < 5000; i++) {
    ctx.fillStyle = Math.random() < 0.6 ? `rgba(96,62,30,${Math.random() * 0.05})` : `rgba(255,255,255,${Math.random() * 0.12})`;
    ctx.fillRect(Math.random() * TW, Math.random() * TH, 1 + Math.random() * 5, 1.2);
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
// the heading at the top of a page, and what the page is
function head(ctx, title, tall) {
  const rule = tall ? 104 : 218;
  ctx.textAlign = "center";
  ctx.font = `500 ${tall ? 72 : 84}px ${SERIF}`;
  ctx.fillStyle = INK;
  ctx.fillText(title, TW / 2, tall ? 76 : 130);
  if (!tall) { // on a phone the bar right under it says so
    ctx.font = `italic 400 34px ${SERIF}`;
    ctx.fillStyle = SOFT;
    ctx.fillText("the short version", TW / 2, 190);
  }
  ctx.textAlign = "left";
  ctx.fillStyle = INK;
  ctx.fillRect(M, rule, TW - M * 2, 4);
  ctx.fillRect(M, rule + 8, TW - M * 2, 1.5);
}
// one entry: its name, dots across to the year, a line about it, then the role or the tools.
// y is its top; gives back its bottom
function entry(ctx, { title, when, line, meta }, y) {
  const w = TW - M * 2;
  y += 40;
  ctx.font = `400 40px ${SERIF}`;
  ctx.fillStyle = INK;
  const right = TW - M - ctx.measureText(when).width;
  ctx.fillText(when, right, y);
  ctx.font = `600 50px ${SERIF}`;
  ctx.fillText(title, M, y);
  ctx.fillStyle = SOFT;
  const from = M + ctx.measureText(title).width + 10;
  if (right - from > 45) for (let x = right - 16; x > from; x -= 13) { ctx.beginPath(); ctx.arc(x, y - 2, 1.9, 0, 7); ctx.fill(); }
  y = text(ctx, line, M, y + 47, w, { size: 37, lead: 1.14, maxLines: 2 });
  if (meta) y = text(ctx, meta, M, y + 2, w, { size: 33, lead: 1.1, style: "italic", color: SOFT, maxLines: 1 });
  return y - 28;
}
// entries spread evenly down the whole page. Gives back where each one is and where it goes
function list(ctx, items, TOP, BOTTOM) {
  const scratch = document.createElement("canvas").getContext("2d");
  const heights = items.map(it => entry(scratch, it, 0));
  const pad = Math.max(8, (BOTTOM - TOP - heights.reduce((a, b) => a + b, 0)) / items.length / 2);
  let y = TOP;
  return items.map((it, i) => {
    const from = y;
    entry(ctx, it, y + pad);
    y += heights[i] + pad * 2;
    return { from, to: y, href: it.href };
  });
}
const tools = p => (p.stack || []).slice(0, 4).join(", ");

// one spread, all the work at a glance
function listPages({ projects, experience, site }, tall) {
  const h = tall ? TALL_H : 1200, area = tall ? [114, h - 20] : [228, h - 34];
  const [l, lc] = page(h), [r, rc] = page(h);
  head(lc, "Experience", tall);
  head(rc, "Projects", tall);
  const meta = str => (tall ? "" : str); // no room on a phone
  const resume = linkOr(site.links.resume, "");
  const rows = [
    list(lc, experience.map(e => ({ title: e.organization, when: (e.dates.match(/\d{4}/g) || []).pop() || "", line: e.summary, meta: meta(e.role.split(",")[0]), href: urls.work(e.id) })), ...area),
    list(rc, [
      ...projects.map(p => ({ title: p.title, when: p.year || "", line: p.summary, meta: meta(tools(p)), href: urls.work(p.id) })),
      !tall && resume && { title: "Resume", when: "PDF", line: "Everything on one page.", href: resume }, // on a phone the bar has it
    ].filter(Boolean), area[0], tall ? h - 105 : area[1]), // and the bar covers the foot of the page
  ];
  return { pages: [l, r], rows };
}

function buildSpreads(content) {
  const { projects, experience, site } = content;
  const resume = linkOr(site.links.resume, "");
  return { spreads: [{
    section: "This is the short version", title: "Pick one to read the full story", // its pages and rows come from fold()
    actions: [{ label: "Go to the full version", href: "work.html", page: true }, resume && { label: "Resume", href: resume }].filter(Boolean),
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
  const { spreads } = buildSpreads(content);
  const group = new THREE.Group();
  // hover tips the closed menu forward about its bottom edge
  const tip = new THREE.Group();
  tip.position.z = PH / 2;
  const body = new THREE.Group();
  body.position.z = -PH / 2;
  tip.add(body);
  group.add(tip);
  // printed card, with a slight sheen
  const sleeveMat = (map, side = THREE.FrontSide) => {
    const m = new THREE.MeshPhysicalMaterial({
      map, roughness: 0.85, color: new THREE.Color(0.9, 0.9, 0.9), clearcoat: 0.3, clearcoatRoughness: 0.45, side, // a soft sheen, not a glare over the type
    });
    // the pages carry some warm light of their own, so they read as cream paper whatever the room is doing
    m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace("#include <emissivemap_fragment>", "totalEmissiveRadiance += diffuseColor.rgb * vec3( 0.72, 0.64, 0.5 );"); };
    return m;
  };
  let textures = [[null, null]];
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
  const vinyl = new THREE.MeshPhysicalMaterial({ color: "#4a140f", roughness: 0.55, clearcoat: 0.35, clearcoatRoughness: 0.4 });

  // closed; the scene puts a picture of the cover on it
  const closed = new THREE.Group();
  const block = new THREE.Mesh(new THREE.BoxGeometry(PW, 0.012, PH), vinyl);
  block.position.y = 0.006;
  block.castShadow = block.receiveShadow = true;
  closed.add(block);
  body.add(closed);

  // open: two pages flat on the open cover, a leaf that turns
  const open = new THREE.Group();
  open.visible = false;
  const boards = new THREE.Mesh(new THREE.BufferGeometry(), vinyl);
  boards.position.y = 0.003;
  boards.castShadow = boards.receiveShadow = true;
  open.add(boards);
  const leftMat = sleeveMat(null), rightMat = sleeveMat(null);
  const left = new THREE.Mesh(new THREE.BufferGeometry(), leftMat), right = new THREE.Mesh(left.geometry, rightMat);
  [left, right].forEach(m => { m.receiveShadow = true; open.add(m); });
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

  // pages side by side, or one above the other on a phone. Each way is drawn once, the first time it's needed
  const folds = new Map(), size = {};
  let folded = null;
  function fold(tall) {
    if (tall === folded) return;
    folded = tall;
    if (!folds.has(tall)) {
      const { pages, rows } = listPages(content, tall), h = tall ? PW * TALL_H / TW : PH;
      const flat = new THREE.PlaneGeometry(PW, h);
      flat.rotateX(-Math.PI / 2);
      folds.set(tall, { pages, rows, h, flat, textures: pages.map(tex), cover: tall ? new THREE.BoxGeometry(PW + 0.012, 0.006, h * 2 + 0.014) : new THREE.BoxGeometry(PW * 2 + 0.012, 0.006, h + 0.012) });
    }
    const f = folds.get(tall);
    Object.assign(spreads[0], { pages: f.pages, rows: f.rows });
    textures = [f.textures];
    boards.geometry = f.cover; left.geometry = right.geometry = f.flat;
    left.position.set(tall ? 0 : -PW / 2 - 0.002, 0.0075, tall ? -f.h / 2 - 0.001 : 0);
    right.position.set(tall ? 0 : PW / 2 + 0.002, 0.0075, tall ? f.h / 2 + 0.001 : 0);
    Object.assign(size, tall ? { w: PW, h: f.h * 2 } : { w: PW * 2, h: f.h });
    show(0);
  }
  fold(false);

  return {
    group,
    tip,
    spreads,
    size, fold,
    hits: [block, left, right],
    left, right,
    get index() { return current; },
    // where a click on a page goes, if it lands on a line
    linkAt(side, uv) { const y = (1 - uv.y) * spreads[current].pages[side].height / RES; return spreads[current].rows[side].find(r => y >= r.from && y < r.to)?.href; },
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
