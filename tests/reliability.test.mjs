import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { compile, csvRows, difference, period, timing } from "../web/reliability/model.mjs";

const raw = JSON.parse(readFileSync(new URL("../web/data/reliability.json", import.meta.url)));
const data = compile(raw);
const row = end => data.records.get(end)?.get("08");

test("Quarterly route counts sum to published fleet totals across all 18 quarters", () => {
  assert.equal(data.ids.length, 25);
  assert.equal(data.records.size, 18);
  assert.equal(data.ends.length, 18);
  assert.equal([...data.records.values()].reduce((n, rows) => n + rows.size, 0), 442);
  assert.deepEqual(data.ends.filter(end => !data.records.has(end)), []);
  assert.deepEqual(data.ends.map(end => {
    const rows = data.records.get(end);
    return rows && [...rows.values()].reduce((n,r) => n + r.cancelled, 0);
  }), [481,523,1147,733,665,507,675,481,410,396,1269,734,152,188,428,664,906,304]);
});

test("Seasonal comparison uses the same calendar quarter and independent measures", () => {
  const now = row("2026-09-30"), before = row("2025-09-30");
  assert.deepEqual(now.breakdown, [1,0,6,0]);
  assert.equal(now.cancelled, 7);
  assert.equal(now.cancelledPct, 0.2);
  assert.equal(now.onTime, 77.1);
  assert.equal(before.onTime, 77.8);
  assert.equal(before.cancelled, 27);
  assert.equal(period(now.end), "Jul–Sep 2026");
  assert.ok(now.timingURL.endsWith("9119385059358.pdf#page=30"));
  assert.match(difference(now, before), /20 fewer cancellations/);
  assert.equal(difference(now, undefined), "");
  assert.deepEqual(data.ids.filter(code => timing(code) === "arrival"), ["10", "11", "28"]);
  assert.equal(timing("08"), "departure");
});

test("CSV preserves a reported zero and distinguishes missing route, timing and quarter", () => {
  const csv = csvRows(data, "08");
  assert.equal(csv.length, 19);
  const lookup = end => csv.find(r => r[2] === end);
  assert.deepEqual(lookup("2026-03-31").slice(3, 12), ["reported",0,0,0,0,0,0,98,"departure"]);
  assert.deepEqual(lookup("2023-03-31").slice(10,12), [null,null]);
  const partial = compile({...raw, commission:null});
  const absent = csvRows(partial, "08").find(r => r[2] === "2026-06-30");
  assert.equal(absent[3], "quarter absent");
  assert.ok(absent.slice(4).every(n => n == null));
  const old = csvRows(data, "13")[1];
  assert.equal(old[3], "route absent");
  assert.ok(old.slice(4).every(n => n == null));
});

test("Fail closed on transcription errors, unexpected sources and duplicate quarters", () => {
  for (const change of [
    r => r.rows["08"].values[0][0]++,
    r => r.rows["08"].values[0][4] = -5,
    r => r.pdf = "https://example.org/report.pdf",
    r => r.ends[0] = r.ends[1],
  ]) {
    const copy = structuredClone(raw);
    change(copy.reports[0]);
    assert.throws(() => compile(copy));
  }
});

test("Commission figures retain the original causes and publish derived rates separately", () => {
  const q = row("2026-06-30");
  assert.equal(q.cancelled, 13);
  assert.equal(q.cancelledPct, 0.5);
  assert.equal(q.onTime, 90.3);
  assert.equal(q.scheduled, 2781);
  assert.equal(q.sailed, 2768);
  assert.equal(q.onTimeCount, 2500);
  assert.deepEqual(q.details, [2,0,10,0,0,0,1,0,0,0]);
  assert.equal(q.breakdown, null);
  const [header,...lines] = csvRows(data, "08");
  const record = lines.find(r => r[2] === q.end);
  assert.ok(lines.every(r => r.length === header.length));
  assert.ok(record.slice(5,9).every(x => x === null));
  assert.equal(record[header.indexOf("commission_safety")], 10);
  assert.equal(record[header.indexOf("commission_vessel_mechanical")], 1);
  assert.equal(record[header.indexOf("cancelled_pct_basis")], "calculated from counts");
  assert.equal(record[header.indexOf("commission_pdf_pages")], "scheduled 25, cancelled 26, timing 29");
  assert.equal(lines.at(-1)[header.indexOf("commission_safety")], null);
  assert.match(q.timingURL, /^https:\/\/bcferrycommission[.]ca\//);
  assert.equal(data.records.get(q.end).get("22").details[3], 83);
  assert.equal(data.records.get(q.end).get("04").cancelled, 0);
  for (const idx of [0,10,11,12,13,14,15]) {
    const copy = structuredClone(raw);
    copy.commission.rows["08"][idx]++;
    assert.throws(() => compile(copy), /reconcile/);
  }
});
