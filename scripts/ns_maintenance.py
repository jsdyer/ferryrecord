"""Publish the closing summaries from seven Nova Scotia fleet releases, offline."""
import csv
from decimal import Decimal
from html import escape
import json
import re

SERVICES = ("Country Harbour", "Englishtown", "Grand Passage", "LaHave",
            "Little Narrows", "Petit Passage", "Tancook", "Spares")
# Sums of the eight displayed components minus the printed fleet figure (CAD, hours).
DIFFERENCES = {2013: (1, 0), 2015: (2, 1), 2016: (0, 2), 2017: (0, 2.5)}
NOTES = {
    2015: "The published work order counts differ from the visible entries for LaHave, Grand Passage and the spares.",
    2016: "Tancook has 38 visible entries on pages 9–10. The summary reports 78 orders, with higher costs and hours than the visible entries explain.",
    2017: "The counts for Little Narrows, Country Harbour and spares differ from the visible entries. The Scotian subtotal on page 7 gives 2,155 hours, while the listed hours add to 719.5.",
}


def histories(sources):
    """Keep fleet totals separate, checking even the known rounding differences."""
    if [s["year"] for s in sources] != list(range(2011, 2018)):
        raise ValueError("Expected one Nova Scotia maintenance release for each year 2011–2017")
    series = {name: [] for name in (*SERVICES, "Fleet")}
    for source in sources:
        year, key = source["year"], source["id"]
        if (not re.fullmatch(r"[a-z0-9]{4}-[a-z0-9]{4}", key)
                or source["url"] != f"https://openinformation.novascotia.ca/download/{key}/application%2Fpdf"
                or not re.fullmatch(r"20\d\d-\d{5}-TIR", source["request"])
                or not re.fullmatch(r"[0-9a-f]{64}", source["sha256"])):
            raise ValueError(f"Invalid Nova Scotia release for {year}")
        rows = {row["service"]: row for row in source["rows"]}
        if rows.keys() != series.keys() or len(rows) != len(source["rows"]):
            raise ValueError(f"Missing or duplicate maintenance summary for {year}")
        for name, row in rows.items():
            if (any(type(row[k]) is not int or row[k] <= 0 for k in ("cad", "orders", "page"))
                    or type(row["hours"]) not in (int, float) or not 0 < row["hours"] < 100000
                    or len(row.get("vessels", [])) != {"Fleet": 0, "Spares": 2}.get(name, 1)):
                raise ValueError(f"Invalid maintenance figures for {name} in {year}")
            series[name].append((source, row))
        for metric, difference in zip(("orders", "cad", "hours"), (0, *DIFFERENCES.get(year, (0, 0)))):
            parts = sum(Decimal(str(rows[name][metric])) for name in SERVICES)
            if parts - Decimal(str(rows["Fleet"][metric])) != difference:
                raise ValueError(f"Unexpected {year} maintenance discrepancy in {metric}")
    return series


def write_csv(path, data):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["calendar_year", "scope", "service", "vessels", "cost_centre", "reported_orders",
                         "reported_cost_nominal_cad", "reported_work_hours", "release_note", "request",
                         "published", "retrieved", "summary_page", "pdf", "copyright"])
        for source in data["sources"]:
            for row in source["rows"]:
                name = row["service"]
                scope = {"Fleet": "total including spares", "Spares": "pooled spares"}.get(name, "service")
                writer.writerow([source["year"], scope, name, " / ".join(row.get("vessels", [])),
                                 row.get("costCentre", ""), row["orders"], row["cad"], row["hours"],
                                 NOTES.get(source["year"], ""), source["request"], source["publicationDate"],
                                 data["retrieved"], row["page"], source["url"], data["credit"]])


def summary_table(label, entries, scale):
    body = []
    for source, row in entries:
        year, page = source["year"], row["page"]
        pdf = f'{source["url"]}#page={page}'
        title = f'{year} {label} summary, {source["request"]}, PDF page {page}'
        hours = f'{row["hours"]:,.2f}'.rstrip("0").rstrip(".")
        width = row["cad"] / scale * 100
        body.append(f'<tr><th scope="row"><a href="{escape(pdf)}" aria-label="{escape(title)}">{year}</a></th>'
                    f'<td>${row["cad"]:,}<div class="track" aria-hidden="true"><span style="width:{width:.2f}%"></span></div></td>'
                    f'<td>{row["orders"]:,}</td><td>{hours}</td></tr>')
    return (f'<div class="scroll" tabindex="0" role="region" aria-label="{escape(label)} maintenance">'
            f'<table><caption>{escape(label)} · published summaries</caption><thead><tr>'
            '<th scope="col">Year</th><th scope="col">Cost (CAD)</th><th scope="col">Orders</th>'
            f'<th scope="col">Hours</th></tr></thead><tbody>{"".join(body)}</tbody></table></div>')


def service_panel(name, entries, scale):
    # The 2017 summary moves Joe Casey from Grand Passage to the pool of spares.
    vessels = " and ".join(entries[0][1]["vessels"])
    latest = " and ".join(entries[-1][1]["vessels"])
    if vessels != latest:
        vessels = f"2011–2016 · {vessels}. 2017 · {latest}."
    label = "Spare ferries" if name == "Spares" else name
    return (f'<details class="trends"><summary><strong>{label}</strong></summary>'
            f'<p>{escape(vessels)}</p>{summary_table(label, entries, scale)}</details>')


def publish_maintenance(stage):
    directory = stage / "data"
    data = json.loads((directory / "ns-maintenance.json").read_text(encoding="utf-8"))
    series = histories(data["sources"])
    write_csv(directory / "ns-maintenance.csv", data)
    fleet = summary_table("Fleet including spares", series["Fleet"], 2_000_000)
    panels = [service_panel(name, series[name], 400_000) for name in SERVICES]
    checks = []
    for source in data["sources"]:
        year = source["year"]
        if year in NOTES:
            detail_page = {2015: 2, 2016: 9, 2017: 7}[year]
            pdf = f'{source["url"]}#page={detail_page}'
            checks.append(f'<p><a href="{escape(pdf)}">{year} detail (PDF)</a> · {NOTES[year]}</p>')
    return f'''<section id="maintenance" aria-labelledby="maintenance-title">
<h2 id="maintenance-title">Fleet maintenance, 2011–2017</h2>
<p>Follow seven ferry services and two spare vessels through seven calendar years. Select a year to open the original PDF at its summary page. Costs are in Canadian dollars of the year shown.</p>
<div class="terminal">
{fleet}
<div class="trends">
<h3>What does an hour mean?</h3>
<p>Crews could work on a vessel while a spare carried passengers. The province cautions against using maintenance hours to measure time out of service.</p>
<p>These costs cover maintenance and upkeep. The later funding and ridership releases cover different years, so they cannot give a maintenance cost per passenger.</p>
<p class="feature"><strong>Read the totals with care.</strong> Some work order details in 2015–2017 disagree with the summaries. We show the published summaries throughout.</p>
<details><summary><strong>Where the figures differ</strong></summary>
{"".join(checks)}
<p>Adding the seven services and the spares can also give slightly different totals from the fleet row, by up to $2 or 2.5 hours. Figures appear at different levels of precision.</p></details>
</div></div>
<h3>Compare services</h3>
<p>Open several crossings to compare them. Each service uses the same $400,000 bar scale. The fleet chart above uses $2 million. Spares are grouped separately and included once in the fleet.</p>
<div class="terminal"><div>{"".join(panels[:4])}</div><div>{"".join(panels[4:])}</div></div>
<p><a href="../data/ns-maintenance.csv" download>Download the reported maintenance summaries (CSV)</a></p>
<p class="hint">{escape(data["source"])} · Open Information releases published 4 January 2019. Retrieved {escape(data["retrieved"])}. {escape(data["credit"])}.</p>
</section>'''
