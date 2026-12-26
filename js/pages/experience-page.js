// experience.html?id=  Built from content/experience.json.
import { startPage, escapeHTML, sampleNote, evidence, sections, list, siblings, notFound, setBack } from "./common.js";
import { urls } from "../lib/content.js";

const ready = await startPage();
if (ready) {
  const { experience } = ready.content;
  const id = new URLSearchParams(location.search).get("id");
  const i = experience.findIndex(e => e.id === id);
  const page = document.getElementById("page");
  const back = document.getElementById("back");

  if (i === -1) {
    setBack(back, "", "experience");
    notFound(page, "entry");
  } else {
    const e = experience[i];
    document.title = `${e.organization} · Kaory Gatmaitan`;
    setBack(back, e.id, "experience");
    const meta = [e.role, e.dates, e.location].filter(Boolean).join(" · ");
    const s = e.slide;
    const lede = `<p class="lede">${escapeHTML(e.scan?.result || e.summary)}</p>${e.problem ? `<h2>The problem</h2><p>${escapeHTML(e.problem)}</p>` : ""}`;
    const side = e.evidence?.workPageOnly ? "" : evidence(e.evidence);
    page.insertAdjacentHTML("beforeend", `
      <h1>${escapeHTML(e.organization)}</h1>
      <p class="meta">${escapeHTML(meta)}</p>
      ${sampleNote(e)}
      ${s ? `<div class="detail-body single"><div class="detail-text">${lede}</div></div>
      <a class="slide" href="${escapeHTML(s.image)}" target="_blank" rel="noopener" aria-label="Open the slide full size"><img src="${escapeHTML(s.image)}" width="${s.width}" height="${s.height}" alt="${escapeHTML(s.alt)}"></a>` : ""}
      <div class="detail-body${side ? "" : " single"}">
        <div class="detail-text">
          ${s ? "" : lede}
          ${e.contributions && e.contributions.length ? `<h2>What I did</h2>${list([...(e.responsibilities || []), ...e.contributions])}` : ""}
          ${sections(e.caseStudy)}
        </div>
        ${side ? `<div class="detail-side">${side}</div>` : ""}
      </div>
      ${siblings(experience, i, urls.experience, x => x.organization)}`);
  }
  ready.done();
}
