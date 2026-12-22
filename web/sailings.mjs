export const endpoint = "https://bcferriesapi.ca/v2/capacity/";
const pacific = new Intl.DateTimeFormat("en-CA", {
  timeZone: "America/Vancouver", year: "numeric", month: "2-digit", day: "2-digit",
});
const observed = new Intl.DateTimeFormat("en-CA", {
  timeZone: "America/Vancouver", month: "short", day: "numeric", hour: "numeric",
  minute: "2-digit", timeZoneName: "short",
});
const maxAge = 30 * 60 * 1000;

export function capacityReading(sailing, now = Date.now()) {
  if (sailing.sailingStatus !== "future" || sailing.status !== "scheduled" ||
      sailing.carCapacityKnown !== true || !Number.isFinite(sailing.carFill) ||
      sailing.carFill < 0 || sailing.carFill > 100) return "Unavailable";
  const age = now - Date.parse(sailing.observedAt);
  if (!Number.isFinite(age) || age < -60000 || age > maxAge) return "Observation is stale";
  return `${sailing.carFill}% shown filled`;
}

export function checkedRoute(feed, code, now = Date.now(), today = pacific.format(now)) {
  const route = feed.routes?.find(candidate => candidate.routeCode === code);
  const checked = Date.parse(route?.checkedAt);
  if (!route || route.dataStatus !== "available" || route.serviceDate !== today) {
    throw new Error("The feed has no current information for that direction.");
  }
  if (feed.meta?.stale !== false || !Number.isFinite(checked) || now - checked > maxAge || checked - now > 60000) {
    throw new Error("The ferry feed has not reported a recent check. Use official current conditions below.");
  }
  if (!Array.isArray(route.sailings)) throw new Error("The ferry feed has no sailing list for this direction.");
  return {checked, today, route};
}

export function currentSailings(feed, code, now = Date.now()) {
  const {checked, today, route} = checkedRoute(feed, code, now);
  const sailings = route.sailings.filter(row => row.serviceDate === today) ?? [];
  return { checked, today, sailings };
}

const section = globalThis.document?.getElementById("sailings");
if (section) {
  const form = section.querySelector("form");
  const direction = section.querySelector("select");
  const source = section.querySelector("#sailing-official");
  const status = section.querySelector("#sailing-status");
  const table = section.querySelector("table");
  const rows = table.tBodies[0];
  const button = form.querySelector("button");

  function showOfficial() {
    source.href = `https://www.bcferries.com/current-conditions/${direction.selectedOptions[0].dataset.official}`;
    rows.replaceChildren();
    table.hidden = true;
    status.textContent = "";
  }

  direction.addEventListener("change", showOfficial);
  showOfficial();
  form.addEventListener("submit", async event => {
    event.preventDefault();
    showOfficial();
    status.textContent = "Checking the ferry feed…";
    button.disabled = true;
    direction.disabled = true;
    try {
      const response = await fetch(endpoint, {
        credentials: "omit", referrerPolicy: "no-referrer", signal: AbortSignal.timeout(12000),
      });
      if (!response.ok) throw new Error(`The ferry feed returned HTTP ${response.status}.`);
      const now = Date.now();
      const result = currentSailings(await response.json(), direction.value, now);
      status.textContent = `${result.today} · Checked ${observed.format(result.checked)} · ${result.sailings.length} listed sailings`;
      for (const sailing of result.sailings) {
        const row = rows.insertRow();
        for (const value of [sailing.scheduledTime ?? "—", sailing.actualDepartureTime ?? "—",
          sailing.vesselName || "—", sailing.status || "Unavailable", capacityReading(sailing, now)]) {
          row.insertCell().textContent = value;
        }
      }
      table.hidden = !rows.rows.length;
    } catch (error) {
      status.textContent = `${error.message} Check the operator’s page below.`;
    } finally {
      button.disabled = false;
      direction.disabled = false;
    }
  });
}
