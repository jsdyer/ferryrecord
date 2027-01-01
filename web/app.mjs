import {
  byId,
  choices,
  element,
  facts,
  number,
  sourceLink,
  table,
  downloadCsv,
  loadEdition,
  failed,
} from "./ui.mjs";
import { perRoundTrip, routeHistory, yearEarlier } from "./model.mjs";
const services = [
  [
    "English Bay Launch · Granville Island",
    "Snug Cove and Granville Island",
    "The weekday schedule lists a 6:30 am departure from Snug Cove and 7:15 am and 4:30 pm departures from Granville Island.",
  ],
  [
    "English Bay Launch · Coal Harbour",
    "Snug Cove and Coal Harbour",
    "Monday to Friday, the appendix lists departures from Snug Cove at 8:00 am and 5:15 pm, with a 6:00 pm return from Coal Harbour.",
  ],
  [
    "Cormorant Marine · Horseshoe Bay",
    "Snug Cove and Horseshoe Bay",
    "The appendix lists Snug Cove departures at 11:15 pm Sunday to Thursday and 12:15 am Friday and Saturday. Horseshoe Bay departures follow 15 minutes later.",
  ],
];
try {
  const data = await loadEdition("route-quarter records");
  const routes = new Map();
  for (const q of data.quarters)
    for (const [id, r] of Object.entries(q.routes)) routes.set(id, r.name);
  choices(
    "route",
    [...routes.entries()]
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([id, name]) => [id, id + " · " + name]),
  );
  const query = new URLSearchParams(location.search);
  const requested = query.get("route");
  if (routes.has(requested)) byId("route").value = requested;
  else if (routes.has("08")) byId("route").value = "08";
  let rows = [], csv = [];
  function reportLinks(record) {
    const links = element("span");
    links.append(
      sourceLink("Trips", record.url + "#page=" + record.tripPage),
      " · ",
      sourceLink("Passengers", record.url + "#page=" + record.paxPage),
    );
    return links;
  }
  function drawBars() {
    const scale = Math.max(1, ...rows.map(r => r.passengers ?? 0));
    const bars = [...rows].reverse().map(r => {
      const button = element("button");
      button.type = "button";
      button.value = r.end;
      const track = element("span");
      track.className = "track";
      track.setAttribute("aria-hidden", "true");
      if (r.passengers != null) {
        const fill = element("span");
        fill.style.width = (100 * r.passengers / scale) + "%";
        track.append(fill);
      }
      button.append(element("span", r.end), track, element("strong", number(r.passengers)));
      button.setAttribute("aria-label", "Quarter ending " + r.end + ", passengers " + number(r.passengers));
      button.onclick = () => {
        byId("quarter").value = r.end;
        render();
      };
      return button;
    });
    byId("bars").replaceChildren(...bars);
  }
  function render() {
    const selected = rows.find((r) => r.end === byId("quarter").value),
      past = yearEarlier(rows, selected.end);
    const code = byId("route").value;
    byId("route-number").replaceChildren("Route " + code + " / Quarter ending ", element("time", selected.end));
    byId("route-name").textContent = selected.name.replaceAll(" - ", " ↔ ");
    const link = new URL(location.href);
    link.search = new URLSearchParams({route: code, quarter: selected.end});
    link.hash = "";
    byId("route-finance").href = "./route-finances/?route=" + code + "#compare";
    byId("route-reliability").href = "./reliability/" + link.search;
    byId("share").href = link.href;
    const diversion = code === "07" && selected.end === "2025-12-31";
    byId("jervis-note").hidden = !diversion;
    byId("jervis-link").hidden = code !== "07" || diversion;
    for (const button of byId("bars").children) {
      button.setAttribute("aria-pressed", String(button.value === selected.end));
      button.classList.toggle("previous", button.value === past?.end);
    }
    const currentRate = perRoundTrip(selected), priorRate = perRoundTrip(past);
    const decimal = n => n.toLocaleString("en-CA",{maximumFractionDigits:1});
    byId("trip-change").textContent = currentRate === null ? "No usable passenger and trip totals for this quarter."
      : decimal(currentRate)+" per round trip"+(priorRate === null ? ". No comparable quarter a year earlier." :
        ", compared with "+decimal(priorRate)+" a year earlier ("+(currentRate>priorRate?"+":"")+decimal(currentRate-priorRate)+").");
    const years=rows.filter(r=>r.end.slice(5)===selected.end.slice(5)).sort((a,b)=>a.end.localeCompare(b.end));
    const max=Math.max(1,...years.map(perRoundTrip));
    const plot=byId("trip-years");
    plot.replaceChildren();
    for(const r of years){
      const value=perRoundTrip(r), pick=element("button");
      pick.type="button";
      pick.setAttribute("aria-pressed",String(r.end===selected.end));
      pick.append(element("span",r.end.slice(0,4)));
      const track=element("span"), dot=element("i");
      if(value!==null){dot.style.left=100*value/max+"%";track.append(dot);}
      pick.append(track,element("strong",value===null?"No pair":decimal(value)));
      pick.onclick=()=>{byId("quarter").value=r.end;render();plot.querySelector('[aria-pressed=true]').focus({preventScroll:true});};
      plot.append(pick);
    }
    facts("facts", [
      ["Passengers", number(selected.passengers)],
      ["Round trips", number(selected.trips)],
      [
        "Deck use",
        selected.utilization == null
          ? "Unreported"
          : number(selected.utilization) + "%",
      ],
    ]);
    const route = "Route " + byId("route").value + " (" + selected.name + ")";
    let finding = route + " recorded " + number(selected.passengers) +
      " passengers in the quarter ending " + selected.end;
    if (selected.passengers == null) {
      finding = "Passenger totals were unreported for " + route + " in the quarter ending " + selected.end;
    } else if (past?.passengers != null) {
      const change = selected.passengers - past.passengers;
      const difference = change === 0 ? "unchanged" :
        number(Math.abs(change)) + (change > 0 ? " more" : " fewer");
      finding = "Route " + code + " carried " + number(selected.passengers) + " passengers in the quarter ending " +
        selected.end + ", " + difference + (change === 0 ? " from " : " than ") +
        "the " + number(past.passengers) + " recorded one year earlier (" + past.end + ")";
    } else {
      finding += ". No passenger total is available for the same quarter a year earlier";
    }
    byId("finding").textContent = finding + ".";
    byId("chart-summary").textContent = finding + ".";
    byId("original").replaceChildren(
      "BC Ferries report for " + selected.end + " · ",
      sourceLink(
        "Round trips and vehicle equivalents, PDF p. " + selected.tripPage,
        selected.url + "#page=" + selected.tripPage,
      ),
      " · ",
      sourceLink(
        "Passengers, PDF p. " + selected.paxPage,
        selected.url + "#page=" + selected.paxPage,
      ),
    );
    const hs = [
      "Quarter ending",
      "Round trips",
      "Passengers",
      "AEQs carried",
      "AEQ capacity",
      "Utilization",
      "Report",
    ];
    table(
      "history",
      hs,
      [...rows]
        .reverse()
        .map((r) => [
          r.end,
          number(r.trips),
          number(r.passengers),
          number(r.carried),
          number(r.capacity),
          r.utilization == null ? "—" : number(r.utilization) + "%",
          reportLinks(r),
        ]),
    );
    for (const row of byId("history").tBodies[0].rows) {
      const end = row.cells[0].textContent;
      row.classList.toggle("chosen", end === selected.end);
      row.classList.toggle("previous", end === past?.end);
    }
    csv = [
      [
        "route",
        "quarter_end",
        "round_trips",
        "passengers",
        "AEQs_carried",
        "AEQ_capacity",
        "utilization_percent",
        "source_trips",
        "source_passengers",
      ],
      ...rows.map((r) => [
        byId("route").value,
        r.end,
        r.trips,
        r.passengers,
        r.carried,
        r.capacity,
        r.utilization,
        r.url + "#page=" + r.tripPage,
        r.url + "#page=" + r.paxPage,
      ]),
    ];
  }
  function routeChanged(prev = byId("quarter").value) {
    rows = routeHistory(data.quarters, byId("route").value);
    choices(
      "quarter",
      [...rows].reverse().map((r) => [r.end, r.end]),
    );
    if (rows.some((r) => r.end === prev)) byId("quarter").value = prev;
    drawBars();
    render();
  }
  choices(
    "service",
    services.map(([label], i) => [i, label]),
  );
  function showService() {
    const [, route, text] = services[+byId("service").value];
    byId("service-detail").replaceChildren(
      element("strong", route),
      element("p", text),
    );
  }
  byId("bowen-source").replaceChildren(
    sourceLink(
      "Open the 2013 briefing appendix, disclosure p. 68",
      data.bowen + "#page=17",
    ),
  );
  byId("route").onchange = () => routeChanged();
  byId("quarter").onchange = render;
  byId("service").onchange = showService;
  byId("csv").onclick = () =>
    downloadCsv("bc-ferry-route-" + byId("route").value + ".csv", csv);
  routeChanged(query.get("quarter"));
  showService();
  byId("explore").hidden = false;
  byId("bowen").hidden = false;
} catch {
  failed();
}
