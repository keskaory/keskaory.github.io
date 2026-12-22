// work.html: everything I've done on one page, for anyone in a hurry: what it was, what I did,
// and the best result, each with a link to the longer version.
// Built entirely from the content files.
import { startPage, escapeHTML } from "./common.js";
import { urls, linkOr } from "../lib/content.js";

const ready = await startPage();
if (ready) {
  const { site, projects, experience, collections } = ready.content;
  const { person, links } = site;
  const sample = flag => (flag ? ` <span class="tag">Sample</span>` : "");
  const contact = [
    linkOr(links.email, "") && `<a href="mailto:${escapeHTML(links.email)}">${escapeHTML(links.email)}</a>`,
    linkOr(links.linkedin, "") && `<a href="${escapeHTML(links.linkedin)}" target="_blank" rel="noopener">LinkedIn</a>`,
    linkOr(links.github, "") && `<a href="${escapeHTML(links.github)}" target="_blank" rel="noopener">GitHub</a>`,
  ].filter(Boolean);

  // what and when on the left; what I did, how it came out and where to read more on the right
  const entry = ({ href, title, role, sub, scan, links = [], more, image }) => `<article class="entry">
      <div class="entry-head">
        <h3><a href="${href}">${escapeHTML(title)}</a></h3>
        ${role ? `<p>${escapeHTML(role)}</p>` : ""}
        ${sub ? `<p>${escapeHTML(sub)}</p>` : ""}
      </div>
      <div class="entry-body">
        <p>${escapeHTML(scan.did)}</p>
        ${scan.result ? `<p class="entry-result">${escapeHTML(scan.result)}</p>` : ""}
        ${image && image.image ? `<img src="${escapeHTML(image.image)}" alt="${escapeHTML(image.caption || "")}">` : ""}
        <p class="entry-links">${[`<a href="${href}">${more}<span class="visually-hidden">: ${escapeHTML(title)}</span></a>`, ...links].filter(Boolean).join("")}</p>
      </div>
    </article>`;

  const resume = linkOr(links.resume, "");
  document.getElementById("page").insertAdjacentHTML("beforeend", `
    <p class="meta">${escapeHTML(person.school)}. ${escapeHTML(person.graduation)}.</p>
    ${resume || contact.length ? `<p class="index-actions" id="resume">${[resume && `<a class="primary" href="${escapeHTML(resume)}">Resume (PDF)</a>`, ...contact].filter(Boolean).join("")}</p>` : ""}

    ${person.line || person.bio.length ? `<h2 id="about">Who I am</h2>` : ""}
    ${person.line ? `<p>${escapeHTML(person.line)}</p>` : ""}
    ${(person.bio || []).map(p => `<p>${escapeHTML(p)}</p>`).join("")}

    <h2 id="projects">Projects</h2>
    ${projects.map(p => entry({
      href: urls.project(p.id), title: p.title, sub: (p.stack || []).join(" · "), scan: p.scan || { did: p.summary },
      links: [linkOr(p.github, "") && `<a href="${escapeHTML(p.github)}" target="_blank" rel="noopener">Code on GitHub</a>`], more: "Read the full story", image: p.preview,
    })).join("")}

    <h2 id="experience">Experience</h2>
    ${experience.map(e => entry({
      href: urls.experience(e.id), title: e.organization, role: e.role, sub: e.dates, scan: e.scan || { did: e.summary }, more: e.caseStudy ? "Read the full story" : "More on this",
    })).join("")}

    <h2 id="beyond">Beyond the work</h2>
    ${Object.entries(collections || {}).filter(([k, c]) => !k.startsWith("_") && c && c.title && !c.sample).map(([, c]) => `
      <h3 class="index-h3">${escapeHTML(c.title)}${sample(c.sample)}</h3>
      ${c.intro ? `<p class="index-sub">${escapeHTML(c.intro)}</p>` : ""}
      ${c.items && c.items.length && c.items[0].alt ? `<ul class="index-photos">${c.items.map(i => `<li><img src="${escapeHTML(i.image)}" alt="${escapeHTML(i.alt)}" width="560" height="560" loading="lazy"></li>`).join("")}</ul>`
        : c.items && c.items.length ? `<ul class="index-list compact">${c.items.map(i => `<li>${escapeHTML(typeof i === "string" ? i : i.title)}</li>`).join("")}</ul>` : ""}`).join("")}
  `);
  ready.done();
  if (location.hash) document.querySelector(location.hash)?.scrollIntoView();
}
