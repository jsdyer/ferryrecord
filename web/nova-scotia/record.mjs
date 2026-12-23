const $ = id => document.getElementById(id);
const { periods, sources, patterns } = JSON.parse($("reports").textContent);
const routes = periods[0].rows;
const integer = n => n == null ? "—" : n.toLocaleString("en-CA");
const dollars = n => n == null ? "—" : "$" + integer(n);
const display = (key, value) => key === "gross" ? dollars(value) : integer(value);
const heading = {
  passengers: "Passenger counts include repeat trips.",
  vehicles: "Two services are marked passenger only in the ridership table.",
  gross: "Gross expenses are before revenue. They differ from subsidies.",
  voyages: "Voyages use the operational release’s counts."
};

function node(tag, text, className) {
  const item = document.createElement(tag);
  if (text != null) item.textContent = text;
  if (className) item.className = className;
  return item;
}

function fact(value, label) {
  const item = node("div", null, "fact");
  item.append(node("strong", value), node("span", label));
  return item;
}

function select(control, value, fallback) {
  control.value = value;
  if (control.selectedIndex < 0) control.value = fallback;
}

for (const row of [...routes].sort((a,b) => a.name.localeCompare(b.name))) {
  $("crossing").add(new Option(row.name, row.id));
}
for (const period of periods) {
  $("period").add(new Option(period.year, period.year.slice(0,4)));
}
const query = new URLSearchParams(location.search);
select($("crossing"), query.get("route"), "petit-passage");
select($("period"), query.get("year"), "2019");
select($("metric"), query.get("metric"), "passengers");

function updateAddress(id, year, metric, replace) {
  const url = new URL(location.pathname, location.origin);
  url.search = new URLSearchParams({route:id, year, metric});
  $("share").href = url.href;
  if (replace) {
    url.hash = location.hash === "#compare" ? "#compare" : "";
    history.replaceState(null, "", url);
  }
}

function rank(period, row, metric) {
  const rows = [...period.rows].sort((a, b) => (b[metric] ?? -1) - (a[metric] ?? -1));
  const max = rows[0][metric];
  const warning = period === periods.at(-1) && ["gross","voyages"].includes(metric)
    ? " Check repeated figures against 2020–21." : "";
  $("chart-title").textContent = "Compare crossings · " + period.year;
  $("chart-note").textContent = heading[metric] + warning + " Choose a bar to inspect a crossing.";
  const buttons = rows.map(item => {
    const value = item[metric];
    const button = node("button");
    button.type = "button";
    button.value = item.id;
    button.setAttribute("aria-pressed", String(item.id === row.id));
    const track = node("span", null, "track");
    track.setAttribute("aria-hidden","true");
    const bar = node("span");
    bar.style.width = ((value ?? 0) * 100 / max) + "%";
    track.append(bar);
    button.append(node("span", item.name), track, node("strong", value == null ? "N/A" : display(metric,value)));
    button.addEventListener("click", () => {
      $("crossing").value = item.id;
      render(true);
      if (window.matchMedia("(max-width:970px)").matches) {
        $("crossing").focus({preventScroll:true});
        $("compare").scrollIntoView({block:"start"});
      } else {
        $("ranking").querySelector('[aria-pressed="true"]').focus({preventScroll:true});
      }
    });
    return button;
  });
  $("ranking").replaceChildren(...buttons);
}

function timeline(index, selected, metric) {
  const row = selected.rows[index];
  $("history-title").textContent = row.name + " across four years";
  const first = periods[0].rows[index][metric], last = periods.at(-1).rows[index][metric];
  const label = $("metric").selectedOptions[0].textContent.split(" · ")[0];
  $("change").textContent = first == null ? heading[metric] :
    label + " went from " + display(metric, first) + " in 2018–19 to " + display(metric,last) +
    " in 2021–22." + (["voyages","gross"].includes(metric) ?
      " The final operations tables repeat several earlier values." : "");
  const rows = periods.map(period => {
    const item = period.rows[index];
    const tr = node("tr", null, period === selected ? "chosen" : "");
    const th = node("th");
    th.scope = "row";
    const button = node("button", period.year);
    button.type = "button";
    button.setAttribute("aria-pressed", String(period === selected));
    button.addEventListener("click", () => {
      $("period").value = period.year.slice(0,4);
      render(true);
      $("period").focus();
      $("compare").scrollIntoView({block:"start"});
    });
    th.append(button);
    tr.append(th);
    for (const cell of [integer(item.passengers), integer(item.vehicles), dollars(item.gross), item.costLabel, item.grantLabel]) {
      tr.append(node("td",cell));
    }
    return tr;
  });
  $("history").tBodies[0].replaceChildren(...rows);
}

function servicePattern(name) {
  const lines = $("pattern-lines");
  lines.replaceChildren();
  if (!patterns[name]) {
    lines.append(node("p", name + " is absent from the seven provincial schedules in this edition."));
    return;
  }
  for (const {service, minutes} of patterns[name]) {
    const line = node("p", service);
    if (minutes) {
      for (const [terminal, offsets] of Object.entries(minutes)) {
        const times = offsets.map(m => ":" + String(m).padStart(2, "0"));
        line.append(node("br"), node("strong", terminal + " "), times.join(" and ") + " each hour");
      }
    }
    lines.append(line);
  }
}

function render(replace) {
  const year = $("period").value, id = $("crossing").value, metric = $("metric").value;
  const period = periods.find(p => p.year.startsWith(year));
  const index = routes.findIndex(r => r.id === id);
  const row = period.rows[index];
  $("route-number").textContent = row.type + " · " + period.year;
  $("route-name").textContent = row.name;
  servicePattern(row.name);
  $("traffic").replaceChildren(fact(integer(row.passengers), "Passengers"),
    fact(integer(row.vehicles), row.vehicles == null ? "Passenger service only" : "Vehicles"),
    fact(integer(row.voyages), "Voyages"));
  $("costs").replaceChildren(fact(dollars(row.gross), "Gross expense"),
    fact(dollars(row.revenue), "Revenue"), fact(dollars(row.net), "Net cost"));
  const contribution = row.contribution == null ? "No separate NS contribution rate was published for this service." :
    "NS contribution " + row.grantLabel + ".";
  $("basis").textContent = "Unit cost " + row.costLabel + ". " + contribution;
  $("checks").replaceChildren(...row.checks.map(note => node("p", note)));
  $("budget-link").textContent = row.name + " budget history";
  $("traffic-pdf").href = sources.traffic.url + "#page=2";
  $("op-pdf").href = sources.cost.url + "#page=" + row.page;
  updateAddress(id, year, metric, replace);
  rank(period, row, metric);
  timeline(index, period, metric);
}

for (const id of ["crossing","period","metric"]) $(id).addEventListener("change", () => render(true));
$("budget-link").addEventListener("click", () => {
  const id = $("crossing").value;
  const line = ({"petit-passage":"petite-passage", "tancook-island":"tancook"})[id] || id;
  document.querySelector('[data-line="' + line + '-ferry"]').open = true;
});
render(false);
$("compare").hidden = false;
