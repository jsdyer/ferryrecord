export function routeHistory(quarters, route) {
  return quarters
    .filter((q) => Object.hasOwn(q.routes, route))
    .map((q) => ({
      ...q.routes[route],
      end: q.end,
      url: q.url,
      tripPage: q.tripPage,
      paxPage: q.paxPage,
    }));
}
export function yearEarlier(rows, day) {
  const prior = String(Number(day.slice(0, 4)) - 1) + day.slice(4);
  return rows.find((r) => r.end === prior);
}

export function perRoundTrip(row) {
  return Number.isFinite(row?.passengers) && row.passengers >= 0 && Number.isFinite(row.trips) && row.trips > 0
    ? row.passengers / row.trips : null;
}
