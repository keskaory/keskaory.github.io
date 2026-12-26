// project.html?id=  A case study page, built from content/projects.json.
import { startPage, escapeHTML, sampleNote, figure, evidence, sections, siblings, notFound, setBack } from "./common.js";
import { urls, linkOr } from "../lib/content.js";

const ready = await startPage();
if (ready) {
  const { projects } = ready.content;
  const id = new URLSearchParams(location.search).get("id");
  const i = projects.findIndex(p => p.id === id);
  const page = document.getElementById("page");
  const back = document.getElementById("back");

  if (i === -1) {
    setBack(back, "", "projects");
    notFound(page, "project");
  } else {
    const p = projects[i];
    document.title = `${p.title} · Kaory Gatmaitan`;
    setBack(back, p.id, "projects");
    const github = linkOr(p.github, "");
    const demo = linkOr(p.demo, "");
    page.insertAdjacentHTML("beforeend", `
      <h1>${escapeHTML(p.title)}</h1>
      ${p.about ? `<p class="meta">${escapeHTML(p.about)}</p>` : ""}
      <p class="meta">${escapeHTML((p.stack || []).join(" · "))}</p>
      ${sampleNote(p)}
      <div class="detail-body">
        <div class="detail-text">
          <p class="lede">${escapeHTML(p.description)}</p>
          ${p.results && p.results.length ? `<h2>Results</h2><dl class="results">${p.results.map(r => `<div><dt>${escapeHTML(r.value)}</dt><dd>${escapeHTML(r.label)}</dd></div>`).join("")}</dl>` : ""}
          ${sections(p.caseStudy) || `<p class="meta">There is no longer write-up for this project yet.</p>`}
          ${github || demo ? `<p class="links">${[demo && `<a href="${escapeHTML(demo)}" target="_blank" rel="noopener">Live dashboard</a>`, github && `<a href="${escapeHTML(github)}" target="_blank" rel="noopener">Code on GitHub</a>`].filter(Boolean).join(" · ")}</p>` : ""}
        </div>
        <div class="detail-side" id="side"></div>
      </div>
      ${siblings(projects, i, urls.project, x => x.title)}`);
    const side = document.getElementById("side");
    if (!p.evidence?.workPageOnly) side.innerHTML = evidence(p.evidence);
    if (p.preview?.image) side.appendChild(figure(p.preview, p.id, p.sample));
    if (!side.children.length) { side.parentElement.classList.add("single"); side.remove(); }
  }
  ready.done();
}
