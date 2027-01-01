"""Build one quarterly service record per BC Ferries route from the operator's reports."""
from html import escape
import json
from urllib.parse import urlencode
from result_pages import link, publish, table
from sailing_guides import publish_guides
from finance_pages import publish_finances
from ns_reports import publish_ns


# Same source note in the live quarter selector and the no-JavaScript route history.
JERVIS_NOTE = (
    '<strong>Why three round trips are missing from the cancellation table</strong>'
    '<p>On October 14–16, 2025, the Jervis Inlet diversion added 40 minutes to each crossing. '
    'BC Ferries dropped one round trip per day from the schedule without a cancellation code.</p>'
    '<p>For the full year ended March 31, 2026, Route 07 recorded <strong>2 cancelled sailings '
    'out of 5,770 scheduled</strong>. These are one-way sailings. The three round trips '
    'are outside that count.</p>'
    '<small>' + link('https://bcferrycommission.ca/download/annual-report-to-the-commission-fy2026/',
                     'Annual report to the Commission') + ' · Tables on pp. 27 and 29 · '
    + link('https://www.bcferries.com/web_image/h31/h10/9097429057566.pdf#page=48',
           'Diversion note, PDF p. 48') + '</small>'
)


def number(value):
    if value is None:
        return "Unreported"
    return f"{value:,.1f}".removesuffix(".0")


def publish_profiles(stage, tool):
    data = json.loads((stage / "data/edition.json").read_text())
    histories = {}
    for quarter in sorted(data["quarters"], key=lambda q: q["end"], reverse=True):
        for code, observation in quarter["routes"].items():
            histories.setdefault(code, []).append((quarter, observation))
    records = []
    for code, history in histories.items():
        q, latest = history[0]
        name = latest["name"]
        title = f"{name} ferry passenger counts and round trips"
        intro = f"BC Ferries Route {code} served {name} in the quarter ending {q['end']}."
        if latest["passengers"] is not None:
            intro += f" The operator recorded {number(latest['passengers'])} passengers."
        rows = [(report["end"], number(row["passengers"]), number(row["trips"]),
                 number(row["capacity"]), number(row["carried"]), number(row["utilization"]))
                for report, row in history]
        body = table("Reported service by quarter", ["Quarter ending", "Passengers", "Actual round trips",
                     "Vehicle capacity (AEQ)", "Vehicles carried (AEQ)", "Deck utilization (%)"], rows)
        if code == "07":
            quarter = urlencode({"route": code, "quarter": "2025-12-31"})
            body = ('<aside class="feature" id="jervis-note">' + JERVIS_NOTE + '<p>'
                    + link(tool["url"] + "?" + quarter, "Explore October–December 2025 on Route 07")
                    + '</p></aside>' + body)
        body += ('<p>AEQ means automobile equivalents. A larger vehicle uses more deck space than one car. '
                 'Reported utilization describes the quarter as a whole. A trip count can include half a round trip.</p>')
        body += '<p>' + link(tool["url"] + "?" + urlencode({"route": code}), "Compare quarters for this route") + '</p>'
        body += (f'<h2>Source reports</h2><p>Snapshot retrieved {escape(data["retrieved"])}. '
                 'Open the round-trip and passenger tables for the latest reporting quarter.</p><p>'
                 + link(q["url"] + "#page=" + str(q["tripPage"]), "BC Ferries round trips and vehicle equivalents")
                 + ' · ' + link(q["url"] + "#page=" + str(q["paxPage"]), "BC Ferries passenger counts") + '</p>')
        body += '<p>' + link('../../route-finances/?route='+code+'#compare', 'See annual revenue, funding and earnings on Route '+code) + ' · ' + link('../../route-finances/?route='+code+'#penalty','Cancellation fee schedule') + '</p>'
        body += '<p>' + link('../../reliability/?route=' + code, 'Cancellations and on-time performance on Route ' + code) + '</p>'
        if code == '08':
            body += '<p>' + link(tool["url"] + "#bowen", "Read the historical Bowen Island passenger-only service records") + '</p>'
        if code in {"02", "30"}:
            body += '<p>' + link('../../nanaimo/', 'Compare Vancouver–Nanaimo ferries door to door') + '</p>'
        if code == "01":
            body += '<p>' + link('../sailing-status/#vancouver-island', 'Open BC Ferries departures in either direction') + '</p>'
        if code in {"01", "02", "03", "08", "30"}:
            body += '<p>' + link(tool["url"] + "#sailings", "Check today’s sailings in supported directions") + '</p>'
        body += '<p>' + link('/ferrycountss/', 'Explore Halifax harbour ferry and Vancouver SeaBus boarding counts') + '</p>'
        records.append((code, f"Route {code} · {name}", title, intro, body))
    finance_url = publish_finances(stage,tool,{code:history[0][1]["name"] for code,history in histories.items()})
    publish(stage, tool, "routes", "BC Ferries passenger counts and round trips by route",
            "Choose a route for the operator’s quarterly passenger counts, round trips and vehicle capacity figures.", records,
            guide=("sailing-status", "Find ferry schedules and operator updates by crossing"),
            extra_urls=publish_guides(stage, tool) + ["https://coolcode.ca" + tool["url"] + "nanaimo/", "https://coolcode.ca" + tool["url"] + "reliability/", finance_url, publish_ns(stage, tool), "https://coolcode.ca" + tool["url"]])
