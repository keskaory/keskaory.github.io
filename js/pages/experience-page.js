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
    page.insertAdjacentHTML("beforeend", `
      <h1>${escapeHTML(e.organization)}</h1>
      <p class="meta">${escapeHTML(meta)}</p>
      ${sampleNote(e)}
      <div class="detail-body">
        <div class="detail-text">
          <p class="lede">${escapeHTML(e.scan?.result || e.summary)}</p>
          ${e.contributions && e.contributions.length ? `<h2>What I did</h2>${list([...(e.responsibilities || []), ...e.contributions])}` : ""}
          ${sections(e.caseStudy)}
        </div>
        <div class="detail-side">${evidence(e.evidence)}</div>
      </div>
      ${siblings(experience, i, urls.experience, x => x.organization)}`);
  }
  ready.done();
}
