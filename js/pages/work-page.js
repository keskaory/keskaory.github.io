// work.html: everything I've done on one page, for anyone in a hurry: what it was, what I did,
// and the best result, each with a link to the longer version.
// Built entirely from the content files.
import { startPage, escapeHTML, evidence } from "./common.js";
import { urls, linkOr } from "../lib/content.js";
import { leftFrom, places } from "../lib/depart.js";

let moved = false; // the reader has started scrolling
["wheel", "touchstart", "keydown"].forEach(k => addEventListener(k, () => (moved = true), { once: true, passive: true }));
const ready = await startPage();
if (ready) {
  const { site, projects, experience } = ready.content;
  const { person, links, work } = site;
  const from = leftFrom();
  const contact = [
    linkOr(links.email, "") && `<a href="mailto:${escapeHTML(links.email)}">${escapeHTML(links.email)}</a>`,
    linkOr(links.linkedin, "") && `<a href="${escapeHTML(links.linkedin)}" target="_blank" rel="noopener">LinkedIn</a>`,
    linkOr(links.github, "") && `<a href="${escapeHTML(links.github)}" target="_blank" rel="noopener">GitHub</a>`,
  ].filter(Boolean);

  // what and when on the left; what I did, how it came out and where to read more on the right
  const entry = ({ href, title, role, sub, scan, links = [], more, id, proof }) => `<article class="entry" id="${id}">
      <div class="entry-head">
        <h3><a href="${href}">${escapeHTML(title)}</a></h3>
        ${role ? `<p>${escapeHTML(role)}</p>` : ""}
        ${sub ? `<p>${escapeHTML(sub)}</p>` : ""}
      </div>
      <div class="entry-body">
        <p>${escapeHTML(scan.did)}</p>
        ${scan.result ? `<p class="entry-result">${escapeHTML(scan.result)}</p>` : ""}
        ${evidence(proof)}
        <p class="entry-links">${[`<a href="${href}">${more}<span class="visually-hidden">: ${escapeHTML(title)}</span></a>`, ...links].filter(Boolean).join("")}</p>
      </div>
    </article>`;

  const resume = linkOr(links.resume, "");
  // the corner link goes back to whichever place they came from; the station if they came straight here
  if (from) {
    const back = document.querySelector(".site-name");
    back.href = `index.html#${from}`;
    back.textContent = `Back to the ${places[from]}`;
  }
  document.getElementById("page").insertAdjacentHTML("beforeend", `
    <p class="looking">${work.education.map(escapeHTML).join("<br>")}</p>
    ${resume || contact.length ? `<p class="index-actions" id="resume">${[resume && `<a class="primary" href="${escapeHTML(resume)}">Resume (PDF)</a>`, ...contact].filter(Boolean).join("")}</p>` : ""}
    ${(person.bio || []).map(p => `<p>${escapeHTML(p)}</p>`).join("")}

    <h2 id="experience">Experience</h2>
    ${experience.map(e => entry({
      id: e.id, href: urls.experience(e.id), title: e.organization, role: e.role, sub: e.dates, scan: e.scan || { did: e.summary }, proof: e.evidence, more: e.caseStudy ? "Read the full story" : "More on this",
    })).join("")}
    ${work.also?.length ? `<dl class="also"><dt>Also</dt>${work.also.map(j => `<dd>${escapeHTML(j)}</dd>`).join("")}</dl>` : ""}

    <h2 id="projects">Projects</h2>
    ${projects.map(p => entry({
      id: p.id, href: urls.project(p.id), title: p.title, role: p.about, sub: (p.stack || []).join(" · "), scan: p.scan || { did: p.summary }, proof: p.evidence,
      links: [linkOr(p.demo, "") && `<a href="${escapeHTML(p.demo)}" target="_blank" rel="noopener">Live dashboard</a>`, linkOr(p.github, "") && `<a href="${escapeHTML(p.github)}" target="_blank" rel="noopener">Code on GitHub</a>`], more: "Read the full story",
    })).join("")}

    <h2 id="coursework">Relevant coursework</h2>
    <dl class="facts">${work.coursework.map(c => `<div><dt>${escapeHTML(c.area)}</dt><dd>${c.courses.map(escapeHTML).join("<br>")}</dd></div>`).join("")}</dl>

    <h2 id="tools">Tools and skills</h2>
    <dl class="facts">${work.tools.map(c => `<div><dt>${escapeHTML(c.area)}</dt><dd>${escapeHTML(c.items)}</dd></div>`).join("")}</dl>

    <h2 id="beyond">Beyond the work</h2>
    <p>${escapeHTML(work.interests)}</p>
  `);
  ready.done();
  const land = () => document.getElementById(decodeURIComponent(location.hash.slice(1)))?.scrollIntoView();
  if (location.hash) { land(); document.fonts?.ready.then(() => { if (!moved) land(); }); } // again once the type is in, which shifts things
}
