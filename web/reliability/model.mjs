// Reconcile the transcribed rows with the operator's quarterly fleet totals.
// A report can contain any subset of quarters. Never fill a missing one with zero.
const seasons = new Map([
  ["03-31", "Jan–Mar"], ["06-30", "Apr–Jun"],
  ["09-30", "Jul–Sep"], ["12-31", "Oct–Dec"],
]);
export const period = end => seasons.get(end.slice(5)) + " " + end.slice(0, 4);
export const timing = route => ["10", "11", "28"].includes(route) ? "arrival" : "departure";
export const causes = ["Crew", "Mechanical", "Other", "Weather"];
export const previousYear = end => String(Number(end.slice(0, 4)) - 1) + end.slice(4);

// Commission reports use ten cause categories. Do not guess how those
// translate into the four categories in the operator's Sailing Statistics.
const detailColumns = ["crew", "emergency", "safety", "terminal_dock", "terminal_mechanical",
  "vessel_maintenance", "vessel_mechanical", "weather", "traffic", "other"];
export const detailedCauses = detailColumns.map(key => key.replaceAll("_", " "));
const count = n => Number.isSafeInteger(n) && n >= 0;
const rate = (n, d) => Math.round(n * 1000 / d) / 10;
function addCommission(report, ids, records) {
  const {url, end, pages, rows, columns, totals} = report;
  const expected = [...detailColumns, "cancelled", "scheduled", "sailed", "on_time", "delayed", "on_time_pct"];
  if (url !== "https://bcferrycommission.ca/bc-ferries-quarterly-reports-ending-june-30-2026/" ||
      end !== "2026-06-30" || records.has(end) || columns.join() !== expected.join() ||
      Object.keys(rows).sort().join() !== ids.join() ||
      !["scheduled", "cancelled", "timing", "notes", "glossary"].every(k => count(pages[k]) && pages[k])) {
    throw Error("Unknown Commission report or columns");
  }
  const entries = new Map();
  const sums = Array(columns.length - 1).fill(0);
  for (const [id, values] of Object.entries(rows)) {
    const details = values.slice(0, detailColumns.length);
    const [cancelled, scheduled, sailed, onTimeCount, delayed, onTime] = values.slice(details.length);
    if (values.length !== columns.length || !values.slice(0,-1).every(count) || !sailed ||
        details.reduce((n, v) => n + v, 0) !== cancelled || cancelled + sailed !== scheduled ||
        onTimeCount + delayed !== sailed || rate(onTimeCount, sailed) !== onTime) {
      throw Error("Commission route figures do not reconcile");
    }
    sums.forEach((sum,i) => { sums[i] = sum + values[i]; });
    entries.set(id, {id, end, cancelled, scheduled, sailed, onTimeCount, delayed, onTime, details,
      breakdown:null, cancelledPct:rate(cancelled, scheduled), pages, cancellationsURL:url, timingURL:url});
  }
  if (sums.join() !== totals.slice(0,-1).join() || rate(totals[13], totals[12]) !== totals.at(-1)) {
    throw Error("Commission fleet totals do not reconcile");
  }
  records.set(end, entries);
}

export function compile(data) {
  const records = new Map();
  const ids = Object.keys(data.names).sort();
  if (data.columns.join() !== "crew,mechanical,other,weather,cancelledPct,onTimePct") {
    throw Error("Unexpected reliability fields");
  }
  const percentage = n => Number.isFinite(n) && n >= 0 && n <= 100;
  for (const report of data.reports) {
    const {pdf, ends, totals, rows} = report;
    if (!/^https:\/\/www\.bcferries\.com\/web_image\/[\w/-]+\.pdf$/.test(pdf) ||
        !ends.length || ends.length !== totals.length) throw Error("Unknown reliability source");
    for (const [i, end] of ends.entries()) {
      if (!/^\d{4}-/.test(end) || !seasons.has(end.slice(5)) || records.has(end)) {
        throw Error("Invalid or duplicate quarter");
      }
      const byRoute = new Map();
      let fleet = 0;
      for (const [id, {page, values}] of Object.entries(rows)) {
        if (!ids.includes(id) || !count(page) || !page || values.length !== ends.length) {
          throw Error("Invalid route or page");
        }
        const row = values[i], breakdown = row.slice(0, 4);
        const [cancelledPct, onTime] = row.slice(4);
        if (row.length !== 6 || !breakdown.every(count) || !percentage(cancelledPct) ||
            !(onTime === null || percentage(onTime))) throw Error("Invalid reliability figures");
        const cancelled = breakdown.reduce((a, b) => a + b, 0);
        byRoute.set(id, {end, id, breakdown, cancelled, cancelledPct, onTime,
          cancellationsURL: pdf + "#page=" + page, timingURL: onTime === null ? null : pdf + "#page=30"});
        fleet += cancelled;
      }
      if (!byRoute.size || fleet !== totals[i]) throw Error("Quarterly cancellations do not reconcile");
      records.set(end, byRoute);
    }
  }
  if (data.commission) addCommission(data.commission, ids, records);
  const covered = [...records.keys()].sort();
  if (!covered.length) throw Error("No quarters");
  const ends = [];
  for (let year = +covered[0].slice(0, 4); year <= +covered.at(-1).slice(0, 4); year++) {
    for (const mmdd of seasons.keys()) {
      const end = year + "-" + mmdd;
      if (end >= covered[0] && end <= covered.at(-1)) ends.push(end);
    }
  }
  return {ids, records, ends, names:data.names, reviewed:data.reviewed};
}

export function difference(current, prior) {
  if (!current || !prior) return "";
  const delta = current.cancelled - prior.cancelled;
  const change = delta === 0 ? "The count was unchanged" :
    Math.abs(delta) + (delta > 0 ? " more" : " fewer") +
    (Math.abs(delta) === 1 ? " cancellation" : " cancellations");
  const previous = period(prior.end);
  const comparison = change + " compared with " + previous + " (" + prior.cancelled + ").";
  if (current.onTime === null || prior.onTime === null) return comparison;
  return comparison + " The on-time rate a year earlier was " + prior.onTime.toFixed(1) + "%.";
}

export function csvRows({names, ends, records}, id) {
  return [["route", "crossing", "quarter_end", "coverage", "cancelled_sailings",
    "crew", "mechanical", "other", "weather", "cancelled_pct", "on_time_pct",
    "timing_basis", "cancellations_source", "timing_source",
    "cancelled_pct_basis", "scheduled", "sailed", "on_time", "delayed", "commission_pdf_pages",
    ...detailColumns.map(key => "commission_" + key)],
    ...ends.map(end => {
      const quarter = records.get(end), r = quarter?.get(id);
      const status = r ? "reported" : quarter ? "route absent" : "quarter absent";
      return [id, names[id], end, status, r?.cancelled, ...(r?.breakdown ?? Array(4).fill(null)),
        r?.cancelledPct, r?.onTime, r?.onTime == null ? null : timing(id), r?.cancellationsURL, r?.timingURL,
        !r ? null : r.details ? "calculated from counts" : "reported",
        r?.scheduled, r?.sailed, r?.onTimeCount, r?.delayed,
        r?.pages ? "scheduled " + r.pages.scheduled + ", cancelled " + r.pages.cancelled + ", timing " + r.pages.timing : null,
        ...(r?.details ?? Array(detailColumns.length).fill(null))];
    })];
}
