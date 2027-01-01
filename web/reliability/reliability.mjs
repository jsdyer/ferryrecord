import { byId, choices, downloadCsv, element, sourceLink } from "../ui.mjs";
import { causes, detailedCauses, compile, csvRows, difference, period, previousYear, timing } from "./model.mjs";

const pct = n => n === null ? "—" : n.toFixed(1) + "%";
const select = byId("route"), quarter = byId("period");
const text = (id, value) => { byId(id).textContent = value; };
const crossing = name => name.replaceAll(" - ", " ↔ ");

function renderSummary(data, id, end) {
  const { records, names } = data;
  const r = records.get(end)?.get(id);
  text("stamp", "Route " + id + " · " + period(end));
  text("crossing", crossing(names[id]));
  const headline = byId("headline"), chart = byId("causes"), links = byId("links");
  headline.replaceChildren();
  chart.replaceChildren();
  links.replaceChildren();
  text("timing", "");
  text("change", "");
  if (!r) {
    text("timing", records.has(end)
      ? "This report omits Route " + id + ". No cancellation count is available for this route."
      : "This quarter is missing from the reports reviewed. No rates or counts can be shown.");
    links.append(sourceLink("See the latest quarter", "?route=" + id + "&quarter=" + data.ends.at(-1)));
    return;
  }
  for (const [label, n] of [["Cancelled", r.cancelled], ["Of scheduled", pct(r.cancelledPct)],
    ["On time", pct(r.onTime)]]) {
    const tile = element("div");
    tile.append(element("span", label), element("strong", n));
    headline.append(tile);
  }
  text("timing", r.onTime === null ? "The older cancellation reports have no on-time figures."
    : "On time measures " + timing(id) + " within ten minutes of schedule, among sailings that ran.");
  text("change", difference(r, records.get(previousYear(end))?.get(id)));
  if (r.details) {
    const list = r.details.flatMap((n,i) => n ? [n + " " + detailedCauses[i]] : []);
    if (list.length) chart.append(element("p", "Cancellations by cause · " + list.join(", ")));
    chart.append(element("p", "Rate calculated from " + r.scheduled.toLocaleString("en-CA") +
      " scheduled sailings. This report uses ten cause categories. The CSV keeps all ten."));
    if (id === "22") chart.append(element("p", "During repairs at Denman East, 18 direct Hornby Island–Buckley Bay round trips counted toward Route 22 core service. See p. " + r.pages.notes + "."));
    links.append(sourceLink("BC Ferries quarterly report", r.cancellationsURL), " · PDF pp. " +
      r.pages.scheduled + "–" + r.pages.cancelled + " and " + r.pages.timing);
    return;
  }
  const bar = element("div"), key = element("div");
  bar.className = "segments";
  bar.setAttribute("aria-hidden", "true");
  key.className = "key";
  for (const [i, count] of r.breakdown.entries()) {
    const part = element("span");
    part.style.flexGrow = count;
    bar.append(part);
    const item = element("span");
    item.append(element("b", count + " "), causes[i]);
    key.append(item);
  }
  if (r.cancelled) chart.append(bar);
  chart.append(key);
  links.append(sourceLink("Cancellations PDF", r.cancellationsURL));
  if (r.timingURL) links.append(" · ", sourceLink("On-time PDF", r.timingURL));
}

// The grid includes every calendar quarter, even when the operator's archive
// skips one. The cells update in place to keep keyboard focus on selection.
function makeGrid(ends) {
  const matrix = byId("matrix");
  const labels = ["03-31", "06-30", "09-30", "12-31"];
  const buttons = new Map();
  matrix.append(element("span"), ...labels.map(key => element("strong", period("2000-" + key).split(" ")[0])));
  for (const year of new Set(ends.map(e => e.slice(0, 4)))) {
    matrix.append(element("strong", year));
    for (const label of labels) {
      const end = year + "-" + label;
      if (!ends.includes(end)) { matrix.append(element("span")); continue; }
      const b = element("button");
      b.type = "button";
      b.addEventListener("click", () => {
        quarter.value = end;
        quarter.dispatchEvent(new Event("change"));
        if (matchMedia("(max-width: 840px)").matches) byId("summary").scrollIntoView();
      });
      buttons.set(end, b);
      matrix.append(b);
    }
  }
  return (data, id, when) => {
    for (const [end, b] of buttons) {
      const r = data.records.get(end)?.get(id);
      b.textContent = r ? pct(r.cancelledPct) : "—";
      const note = r ? r.cancelled + " cancelled, " + pct(r.cancelledPct) + " of scheduled" : "No figure";
      b.title = period(end) + " · " + note;
      b.setAttribute("aria-label", b.title);
      b.setAttribute("aria-pressed", String(end === when));
      b.className = !r ? "absent" : "tier" + [0, 0.5, 1, 2, 5].filter(n => r.cancelledPct > n).length;
    }
  };
}

function renderPeers({ records, ids, names }, id, end) {
  text("compare-date", period(end));
  const roster = byId("roster");
  roster.replaceChildren();
  const rows = records.get(end);
  if (!rows) {
    text("scope", "No report for this quarter. Try another quarter above.");
    return;
  }
  text("scope", "Choose a route to compare its cancellation rate and on-time performance. A dash means a figure is unavailable.");
  for (const code of ids) {
    if (id === code) continue;
    const r = rows.get(code);
    const link = sourceLink("", "?route=" + code + "&quarter=" + end);
    link.append(element("strong", code + " · " + crossing(names[code])),
      element("span", r ? pct(r.cancelledPct) + " cancelled · " + pct(r.onTime) + " on time" : "No figure"));
    roster.append(link);
  }
}

async function start() {
  const response = await fetch("../data/reliability.json");
  if (!response.ok) throw Error("Report data unavailable");
  const data = compile(await response.json());
  const { ids, names, ends, records } = data;
  const url = new URL(location.href);
  choices("route", ids.map(code => [code, code + " · " + crossing(names[code])]));
  choices("period", [...ends].reverse().map(end => [end, period(end) + (records.has(end) ? "" : " (gap)")]));
  select.value = ids.includes(url.searchParams.get("route")) ? url.searchParams.get("route") : "08";
  quarter.value = ends.includes(url.searchParams.get("quarter")) ? url.searchParams.get("quarter") : ends.at(-1);
  const paint = makeGrid(ends);
  function render() {
    const id = select.value, end = quarter.value;
    renderSummary(data, id, end);
    paint(data, id, end);
    renderPeers(data, id, end);
    url.search = new URLSearchParams({route:id, quarter:end});
    byId("share").href = url.href;
    byId("profile").href = "../routes/" + id + "/";
    history.replaceState(null, "", url);
  }
  select.addEventListener("change", render);
  quarter.addEventListener("change", render);
  byId("export").addEventListener("click", () => {
    downloadCsv("bc-ferries-reliability-" + select.value + ".csv", csvRows(data, select.value));
  });
  text("review", "Checked " + data.reviewed + " · " + ids.length + " routes · " +
    records.size + " reported quarters. This collection is reviewed manually.");
  render();
  byId("explorer").hidden = false;
  byId("loading").hidden = true;
}
start().catch(() => text("loading", "Unable to load the quarterly series. Open the BC Ferries reports below."));
