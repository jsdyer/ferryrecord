import assert from "node:assert/strict";
import test from "node:test";
import { capacityReading, currentSailings } from "../web/sailings.mjs";

const now = Date.parse("2026-11-29T00:29:00Z");
const observedAt = "2026-11-29T00:25:30.636621905Z";
const sailing = { serviceDate: "2026-11-28", sailingStatus: "future", status: "scheduled",
  carCapacityKnown: true, carFill: 100, observedAt };
const feed = { routes: [{ routeCode: "TSASWB", dataStatus: "available",
  serviceDate: "2026-11-28", checkedAt: observedAt, sailings: [sailing] }], meta: { stale: false } };

test("checks the service day in Pacific time and reads fresh car data", () => {
  assert.deepEqual(currentSailings(feed, "TSASWB", now).sailings, [sailing]);
  assert.equal(capacityReading(sailing, now), "100% shown filled");
  assert.equal(capacityReading({ ...sailing, carFill: 0 }, now), "0% shown filled");
  assert.equal(capacityReading({ ...sailing, carCapacityKnown: false }, now), "Unavailable");
});

test("withholds stale feed data, historical fill and a different service day", () => {
  assert.throws(() => currentSailings(feed, "TSASWB", now + 31 * 60000), /recent check/);
  assert.throws(() => currentSailings(feed, "TSASWB", now + 9 * 60 * 60000), /no current information/);
  assert.equal(capacityReading({ ...sailing, sailingStatus: "past" }, now), "Unavailable");
});
