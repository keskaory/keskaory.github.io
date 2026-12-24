// Links between the scenes and the reading pages fade to black before the page changes, so it
// reads as one move and not a jump. Also remembers which place you left, for the way back.
const KEY = "place";
export const places = { station: "station", coffee: "coffee shop", apartment: "apartment" };
export const leftFrom = () => { try { const id = sessionStorage.getItem(KEY); return places[id] ? id : null; } catch { return null; } };

export function departures(fade, place) {
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const remember = () => { const id = place?.(); if (id) try { sessionStorage.setItem(KEY, id); } catch { /* private window */ } };
  addEventListener("pagehide", remember);
  addEventListener("pageshow", e => { if (e.persisted) fade?.classList.remove("in", "quick"); });
  document.addEventListener("click", e => {
    const a = e.target.closest?.("a[href]");
    if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if ((a.target && a.target !== "_self") || a.hasAttribute("download") || a.origin !== location.origin || !/(\/|\.html)$/.test(a.pathname)) return;
    if (a.pathname === location.pathname && a.search === location.search) return; // within this page
    if (calm || !fade) return;
    e.preventDefault();
    fade.classList.add("quick", "in");
    setTimeout(() => { location.href = a.href; }, 380);
  });
}
