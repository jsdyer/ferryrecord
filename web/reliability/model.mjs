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

export function compile(data) {
  const records = new Map();
  const ids = Object.keys(data.names).sort();
  if (data.columns.join() !== "crew,mechanical,other,weather,cancelledPct,onTimePct") {
    throw Error("Unexpected reliability fields");
  }
  const percentage = n => Number.isFinite(n) && n >= 0 && n <= 100;
  const count = n => Number.isSafeInteger(n) && n >= 0;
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
    "timing_basis", "cancellations_source", "timing_source"],
    ...ends.map(end => {
      const quarter = records.get(end), r = quarter?.get(id);
      const status = r ? "reported" : quarter ? "route absent" : "quarter absent";
      return [id, names[id], end, status, r?.cancelled, ...(r?.breakdown ?? Array(4).fill(null)),
        r?.cancelledPct, r?.onTime, r?.onTime == null ? null : timing(id), r?.cancellationsURL, r?.timingURL];
    })];
}
