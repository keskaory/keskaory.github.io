// Shared by the reading pages: header links from the data, the fade in from
// black, and small rendering helpers.
import { loadAll, linkOr, escapeHTML, urls } from "../lib/content.js";
import { departures } from "../lib/depart.js";
import { drawPlaceholder, hashString } from "../lib/placeholder-art.js";

export { escapeHTML };

export async function startPage() {
  const fade = document.getElementById("fade");
  departures(fade);
  let content;
  try {
    content = await loadAll();
  } catch {
    document.getElementById("page").insertAdjacentHTML("beforeend", "<p>This page couldn't load its content. Try reloading.</p>");
    document.querySelector(".loading")?.remove();
    fade?.classList.remove("in");
    return null;
  }
  const resume = linkOr(content.site.links.resume, "work.html#resume");
  document.querySelectorAll("[data-resume]").forEach(a => { a.href = resume; if (/\.pdf$/i.test(resume)) { a.target = "_blank"; a.rel = "noopener"; } });
  document.querySelector(".loading")?.remove();
  return {
    content,
    done: () => {
      const contact = contactLinks(content.site.links); // the same links again at the end, for whoever has read this far
      if (contact) document.getElementById("page").insertAdjacentHTML("beforeend", `<p class="index-actions at-end">${contact}</p>`);
      requestAnimationFrame(() => fade?.classList.remove("in"));
    },
  };
}

// resume, email, LinkedIn and GitHub, leaving out any that aren't filled in
export const contactLinks = links => [
  linkOr(links.resume, "") && `<a class="primary" href="${escapeHTML(links.resume)}">Resume (PDF)</a>`,
  linkOr(links.email, "") && `<a href="mailto:${escapeHTML(links.email)}">${escapeHTML(links.email)}</a>`,
  linkOr(links.linkedin, "") && `<a href="${escapeHTML(links.linkedin)}" target="_blank" rel="noopener">LinkedIn</a>`,
  linkOr(links.github, "") && `<a href="${escapeHTML(links.github)}" target="_blank" rel="noopener">GitHub</a>`,
].filter(Boolean).join("");

// back to the menu if that's where this was opened, otherwise to the work page
export function setBack(el, id, section) {
  let from = "";
  try { const u = new URL(document.referrer); if (u.origin === location.origin) from = u.pathname; } catch { /* no referrer */ }
  const menu = id && /\/(index\.html)?$/.test(from);
  el.href = menu ? urls.back(id) : `work.html#${id || section}`;
  el.textContent = menu ? "Back to the menu" : "Back to work";
}

export const sampleNote = item => (item.sample ? `<p class="sample-note">Sample content</p>` : "");

// a real image if there is one, otherwise the drawn placeholder
export function figure(preview, id, sample) {
  const fig = document.createElement("figure");
  fig.className = "preview";
  if (preview && preview.image) {
    const img = document.createElement("img");
    img.src = preview.image;
    img.alt = preview.caption || "";
    img.loading = "lazy";
    fig.appendChild(img);
  } else {
    const c = document.createElement("canvas");
    c.width = 1500; c.height = 1000;
    c.setAttribute("role", "img");
    c.setAttribute("aria-label", "Placeholder image");
    drawPlaceholder(c, { format: (preview && preview.format) || "chart", seed: hashString(id), label: sample ? "Sample preview" : "" });
    fig.appendChild(c);
  }
  if (preview && preview.caption) {
    const cap = document.createElement("figcaption");
    cap.textContent = preview.caption;
    fig.appendChild(cap);
  }
  return fig;
}

// the proof, drawn small: a few bars to scale, or the steps something goes through
export function evidence(v) {
  if (!v) return "";
  const max = v.type === "bars" ? Math.max(...v.rows.map(r => r.value)) : 1;
  const body = v.type === "bars"
    ? `<dl class="bars">${v.rows.map(r => `<div${r.best ? ' class="best"' : ""}><dt>${escapeHTML(r.label)}</dt><dd><span class="bar" style="width:${(r.value / max * 100).toFixed(1)}%"></span><b>${escapeHTML(r.text)}</b></dd></div>`).join("")}</dl>`
    : `<ol class="flow">${v.rows.map(r => `<li>${escapeHTML(r)}</li>`).join("")}</ol>`;
  return `<figure class="evidence">${v.title ? `<p class="evidence-title">${escapeHTML(v.title)}</p>` : ""}${body}${v.caption ? `<figcaption>${escapeHTML(v.caption)}</figcaption>` : ""}</figure>`;
}

export const sections = cs =>
  cs && cs.sections ? cs.sections.map(s => `<h2>${escapeHTML(s.heading)}</h2>${s.body ? `<p>${escapeHTML(s.body)}</p>` : ""}${list(s.items)}${quotes(s)}`).join("") : "";

const quotes = s => s.quotes ? `<figure class="quotes">${s.quotes.map(q => `<blockquote>“${escapeHTML(q.text)}”</blockquote>`).join("")}<figcaption>${escapeHTML(s.quoteFrom)}</figcaption></figure>` : "";

export const list = items => (items && items.length ? `<ul class="bullets">${items.map(i => `<li>${escapeHTML(i)}</li>`).join("")}</ul>` : "");

export function siblings(items, i, url, label) {
  if (items.length < 2) return "";
  const prev = items[(i - 1 + items.length) % items.length];
  const next = items[(i + 1) % items.length];
  return `<nav class="sibling-nav" aria-label="Other entries">
    <a href="${url(prev.id)}">Previous: ${escapeHTML(label(prev))}</a>
    <a href="${url(next.id)}">Next: ${escapeHTML(label(next))}</a>
  </nav>`;
}

export function notFound(page, what) {
  page.insertAdjacentHTML("beforeend", `<h1>Nothing here</h1><p class="meta">That ${what} may have been renamed or removed. Everything is on the <a href="work.html">work page</a>.</p>`);
}
