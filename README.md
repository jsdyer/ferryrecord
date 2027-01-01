# Ferry Record

Explore [Nova Scotia ferry reports, budgets and repairs](https://coolcode.ca/ferryrecord/nova-scotia/) or choose a BC Ferries route and compare its activity with the same quarter a year earlier. Download its reported history or explore the separate 2013 Bowen Island passenger-service appendix.

[Open Ferry Record](https://coolcode.ca/ferryrecord/)

## Try it

<!-- coolcode:guide -->
Compare Nanaimo ferries with a booking. In the Langley example the Tsawwassen trip arrives 17 minutes earlier. Add 20 minutes of traffic. The Horseshoe Bay booking still fits with five minutes left, while Tsawwassen misses its cutoff.
Select a passenger bar to see that quarter’s figures and the difference from a year earlier. Use Link to this quarter to share the selection. On Route 08, compare the quarters ending June 2025 and June 2026. The operator recorded 1,386 and 1,384 round trips respectively, while passenger totals rose from 374,200 to 387,857.
Above the historical Bowen records, use Today’s sailings for several major routes. The live panel identifies the observation time and reports deck fill only when the feed supplies a fresh reading.
Search the ferry guide by port, province or highway. Try Highway 42 for the Riverhurst ferry or Caribou for the crossing to Prince Edward Island.
Open Which routes make money? and select Route 30 in fiscal 2026. Its regulatory earnings were positive while its IFRS result was negative. Compare the funding lines or try one qualifying cancelled round trip on two routes to see how much the contract rates differ. Compare passengers per reported round trip for the same quarter across years. Each point combines both directions.
In Nova Scotia ferries, compare Petit Passage in 2018–19 and 2019–20. The contribution changes from $15.86 per passenger to $29.48 per vehicle. Open a year to check the units, then compare the original budget with the later forecast.
In Cancellations and punctuality, compare the summers of 2025 and 2026 on Route 08. BC Ferries recorded 27 and 7 cancellations. The on-time rate among trips that ran fell from 77.8% to 77.1%.
<!-- /coolcode:guide -->

[Browse quarterly service figures by ferry route](https://coolcode.ca/ferryrecord/routes/). Each data build publishes the observation history, original source links and a project sitemap from the checked-in edition.

## [Which Nanaimo ferry gets you there sooner?](https://coolcode.ca/ferryrecord/nanaimo/)

Compare the two standard mainland crossings in either direction for a personal vehicle or individual foot passenger. The default example models a drive-up trip from Langley. [With a booking](https://coolcode.ca/ferryrecord/nanaimo/#booked) tests each option separately as if booked. [From Nanaimo](https://coolcode.ca/ferryrecord/nanaimo/#return) reverses the direction. All sample schedules, durations, queue times and road legs are illustrative. Replace them with your own, including any parking, unloading and transfers.

- Check-in rules reviewed 22 December 2026. Check [Horseshoe Bay](https://www.bcferries.com/hsb-travel), [Departure Bay](https://www.bcferries.com/travel-boarding/terminal-directions-parking-food/nanaimo-departure-bay/NAN), [Tsawwassen](https://www.bcferries.com/travel-boarding/terminal-directions-parking-food/tsawwassen/TSA), [Duke Point](https://www.bcferries.com/travel-boarding/terminal-directions-parking-food/nanaimo-duke-point/DUK) and [individual foot passenger rules](https://www.bcferries.com/travel-boarding/foot-passenger-check-in) whenever policies or construction phases change. Update the checks in `web/nanaimo/plan.mjs`, static guide and tests together. The weekly report import does not revise these rules.
- From Horseshoe Bay to Departure Bay, vehicles require advance booking and payment. The return still allows drive-up traffic. Booked vehicles use the posted 120–30 minute window on Route 02 and 60–30 on Route 30. Departure Bay recommends arriving 30–60 minutes ahead. Individual booked passengers on foot use the next-sailing kiosk window. On unbooked walk-ons at Horseshoe Bay we use a clearly labelled 30-minute planning target because the route-specific cutoff is unclear.
- The model allows for an off-site wait if you reach the terminal before booking check-in opens. Add your queue minutes to that opening time or arrival, whichever is later. A replacement sailing needs its own booking assumption. A calculated arrival always assumes boarding, no cancellation and an on-time departure. There is no forecast of vehicle capacity or road traffic.
- Check both routes requests the same optional feed as Today’s sailings. It keeps scheduled future entries dated today or tomorrow on the [coastal BC clock](https://news.gov.bc.ca/releases/2026CITZ0009-001073). A fresh observation must be no more than 30 minutes old. Choosing an entry copies its scheduled time and day only. Check actual dates and duration with BC Ferries. Personal times stay in memory, with no automatic sharing or storage. Copy and print include the displayed trip.

The [Hullo guide](https://coolcode.ca/ferryrecord/routes/sailing-status/#hullo) sits outside the BC Ferries comparison. Checked January 1, 2027. The operator’s [FAQ](https://support.hullo.com/support/solutions/articles/151000216364-what-happens-if-a-sailing-is-cancelled-) describes a refund of a cancelled sailing. [Travel policy §5.1](https://support.hullo.com/support/solutions/articles/151000217720-guest-travel-policies-requirements) describes rebooking. The day-of example about the still-operating return reflects guidance from Hullo support in December 2026 for one round-trip reservation. Confirm each booking separately for two one-way tickets.

## Sources and interpretation

The operating series starts with the quarter ending June 30, 2024. The first edition includes 25 routes and nine quarters through June 30, 2026. Each row links directly to the round-trip or passenger table in Section 1A. Actual round trips can include a half trip. Automobile equivalents (AEQs) measure vehicle deck space. Route 13 publishes zero vehicle capacity and leaves some vehicle measures empty. The overall utilization figure describes the quarter. It cannot tell a passenger whether an individual sailing was full.

The public report index supplies additional quarters. The importer keeps previously indexed quarters, checks that the passenger and round-trip tables agree on route identifiers, and verifies the historical briefing. The latter’s reported 2013 departure times describe services at the time of the briefing.

[BC Ferries operations reports](https://www.bcferries.com/in-the-community/resources) · [Bowen Island briefing, disclosure page 68](https://docs.openinfo.gov.bc.ca/d32738014a_response_package_tra-2014-00083.pdf#page=17)

## Nova Scotia archives

The [provincial ferry explorer](https://coolcode.ca/ferryrecord/nova-scotia/) uses historical editions reviewed on 18 December 2026. The weekly refresh covers BC. Nova Scotia is a fixed archive and does not describe today’s sailings.

- **Ridership and operations.** [2022-01607-DPW, p. 2](https://openinformation.novascotia.ca/download/j2cu-gpra/application%2Fpdf#page=2) supplies reported passengers and vehicles for the four periods labelled 2018–19 through 2021–22. The exact months covered are unspecified. Vehicle totals exclude two passenger-only services. The [funding](https://openinformation.novascotia.ca/download/kka5-6gcb/application%2Fpdf) and [unit cost](https://openinformation.novascotia.ca/download/ccub-49y6/application%2Fpdf) releases have identical rendered pages 2–13. Use the route rows once. Exclude combined summaries, including two different pages headed 2020–21. Both Petit/Petite Passage and the Tancook names are matched explicitly.
- **Units and discrepancies.** Use only related figures from the same operations row to check unit costs against gross and contribution against net. Cable rows specify vehicle. Island rows require a unique match to the cent with the operation’s own passenger or vehicle count. The comparison retains the printed amount when checks disagree and identifies the exception. No service-level contribution is reported for the last two periods. No missing figure is filled from another source.
- **Reproduce the extract.** Download the three linked PDFs as j2cu-gpra.pdf, kka5-6gcb.pdf and ccub-49y6.pdf in a temporary directory. Run `python3 scripts/ns_import.py /path/to/directory` with Poppler installed. Hash checks reject a changed edition. The standard build validates the saved extract offline and generates an annotated CSV. Only numerical records and source references are included here.
- **Budgets.** Read the Ferry Enterprises rows in the [budget archive](https://www.novascotia.ca/budget-documents-archive) and later Estimates and Supplementary Detail editions. The historical file stores nominal CAD converted from thousands. The 2018–19 onward file stores thousands as printed and the builder converts them once. Earlier estimates use the same edition as the actual figure when available. Eight earlier forecasts are paired only after all nine estimate lines and the expense heading agree across both editions. The 2006–07 net forecast is shown separately in the page notes. From 2018–19, an estimate comes from that year’s budget and the following edition supplies its forecast. The printed basis changes in 2006–07. The archive’s 2015 PDF and ZIP were unavailable on review, so 2014–15 has an estimate alone. The last estimate is 2026–27. Twelve fiscal years have actuals. Totals include the relief ferry. Never sum a total row with its components.
- **Fleet maintenance.** The 2011–2017 releases are calendar-year snapshots. The [saved index](web/data/ns-maintenance.json) preserves PDF links, hashes, request IDs and page numbers. Compare the printed summaries for seven services, spares and the fleet separately. Some details disagree with the summaries. Maintenance hours can include work while another vessel operated. They cannot measure downtime.
- **Service patterns.** [Seven crossings in JSON](https://coolcode.ca/ferryrecord/data/ns-service-patterns.json) transcribes the schedules dated 26 September 2023. Select a crossing to see each departure side and the minutes after the hour, where published. Pictou Island has no row in this edition. The schedule stays separate from the 2018–22 traffic and cost data. For travel, use the [provincial ferry page](https://novascotia.ca/tran/hottopics/ferries.asp).
- **Attribution.** [Crown copyright © Government of Nova Scotia](https://www.novascotia.ca/copyright). The source publications remain with the province. This independent, non-commercial analysis has no government affiliation or endorsement. [Fleet types and archived schedules](https://data.novascotia.ca/Roads-Driving-and-Transport/Ferry-Schedules/7izn-s679) · Contains information licensed under the [Open Government Licence – Nova Scotia](https://support.novascotia.ca/services/open-data-portal-licence).

## Quarterly cancellations and punctuality

[Compare BC Ferries route reliability](https://coolcode.ca/ferryrecord/reliability/?route=08&quarter=2026-09-30). A sailing is one direction. The share cancelled uses scheduled sailings. On-time performance uses sailings that ran. It measures departure within ten minutes of schedule, except that routes 10, 11 and 28 use arrival. Alternative services are excluded from the Sailing Statistics tables. The passenger explorer’s round trips and annual contractual penalties measure different things. A removed sailing may have no cancellation code.

The [snapshot](web/data/reliability.json) contains 442 reported route-quarters across 18 consecutive quarters. Five public PDFs come from [BC Ferries operational statistics](https://www.bcferries.com/in-the-community/resources), checked January 1, 2027. Use the issue for each period. Later year-over-year summaries can revise earlier counts. Two cancellation reports cover April 2022 through March 2024, with no Route 13 or on-time rates. Three Sailing Statistics reports add those measures for April 2024 through March 2026 and July–September 2026. The last issue shows July–September alone despite its year-to-date headings. Names follow the traffic series by route number. Early reports label Route 22 Denman West, later ones Denman East.

The [April–June 2026 quarterly report](https://bcferrycommission.ca/bc-ferries-quarterly-reports-ending-june-30-2026/) filed by BC Ferries with the Commissioner supplies the remaining 25 rows. PDF pages 25–26 give 906 cancellations out of 50,480 scheduled sailings. Calculate each route’s cancellation rate to one decimal place from the published counts. Page 29 shows 41,754 on time and 7,820 delayed out of 49,574 operated sailings (84.2% on time). See pp. 37–38 for the ten-minute rule, exclusions, possible year-to-date revisions and the Route 22 ferry substitution. Keep this report’s ten cancellation reasons in the commission_* CSV fields and leave the usual four cause fields blank. Other quarters leave the Commission fields blank. The model reconciles the cause counts, schedule, punctuality and fleet totals without adding duplicated year-to-date figures.

This is a separate manual review. The weekly traffic refresh does not collect these reports. For a new edition, review the route detail pages and the page 30 on-time table against the glossary on page 31. Add the PDF URL, calendar quarter ends and corresponding published fleet cancellation counts to the snapshot. Each route’s page is one-based. Enter per-quarter values in the order given by the columns field. Keep published rates as percentage points and use null for unavailable punctuality. Check the four cause counts against each route’s total and the year totals against the report summary. Never add a fleet, regional or year-to-date total as a route-quarter. Validate that the timing page still matches the URL in model.mjs, update the coverage notes, and run the checks below. Publishing follows the normal main branch build.

## Refresh and verification

Weekly. Install Poppler’s pdftotext program for the quarterly tables. The retrieval date records the last successful source check in UTC. The coverage on the homepage and in the tool describes the underlying records. A changed archive requiring review or a failed download leaves the previous edition available. The scheduled workflow validates the data, runs the tests and publishes the resulting snapshot. For a manual refresh, run `python3 scripts/refresh.py`.

The interface, selections and CSV exports run locally in the browser. Visiting a source or map link opens the publisher’s site. The offline build uses the checked-in edition. To build and preview it, run the following commands.

```sh
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 -m http.server 8000 --directory dist
```

The terminal mark and tab icon share `web/ferry.svg`. The build tests verify its relative path on the explorer, quarterly records and regional guides. Keep the route and quarter query parameters stable when updating the chart.

The Pages workflow also exercises the tool in Chromium at its project subpath and checks the mobile layout. Update the source sentence in `tool.json` and the marked guide above when changing coverage or interpretation.

<!-- schedule-reliability -->
## Schedule reliability

GitHub Actions schedules refreshes through [refresh.yml](.github/workflows/refresh.yml). GitHub can disable public schedules after 60 days of inactivity. The weekly [schedule guard](.github/workflows/schedule-guard.yml) asks GitHub to keep the listed workflows and the guard itself enabled. It can restore workflows disabled for inactivity, respects manual disables and never collects data.

The [CoolCode VPS watchdog](https://github.com/jsdyer/jsdyer.github.io/tree/main/services/refresh-watchdog) checks the central registry every five minutes. With GitHub App access, it can request an overdue run through GitHub Actions after a grace period. A dispatch alone does not confirm publication. Compare the [run history](https://github.com/jsdyer/ferryrecord/actions) with the [published freshness data](https://coolcode.ca/ferryrecord/data/edition.json).
<!-- /schedule-reliability -->

## Ferry sailing status by route

[Check a ferry sailing](https://coolcode.ca/ferryrecord/routes/sailing-status/). The guide works without JavaScript. Marine Atlantic publishes separate passenger timetable tabs and affected departures in its advisories. Bay Ferries lists MV Fundy Rose sailings by departure port in Atlantic time. BC Ferries publishes a conditions board for each direction. The guide also covers Ontario’s Wolfe Island, Glenora and Chi-Cheemaun services, three Québec crossings, Northumberland Ferries between Nova Scotia and PEI, and all 12 provincial ferries plus the Wollaston Lake Barge in Saskatchewan. The provincial pages and all crossing links work offline after the build; timetables and operating status open on the publisher’s site. The manually reviewed crossing references in `web/data/sailing-guide.json` are independent of the weekly BC operating data. Search matches terminals, highways and descriptions locally, with either end of an interprovincial crossing matching its province filter.

[Marine Atlantic travel advisories](https://www.marineatlantic.ca/travel-advisory) · [Bay Ferries sailing status](https://www.ferries.ca/nb-ns-ferry) · [BC Ferries current conditions](https://www.bcferries.com/current-conditions)

The PEI guide calculates check-in and approximate arrival from a visitor-entered Atlantic departure time entirely in the browser. It never treats the example as a live sailing. When Northumberland Ferries revises its [schedule](https://www.ferries.ca/ns-pei-ferry/schedule) or [check-in rules](https://www.ferries.ca/ns-pei-ferry/check-in), review the PE entry in `web/data/sailing-guide.json`, update its minute offsets, wording and review date, and rerun the build and browser checks.

## Today’s sailings

The live panel sends a GET request to the [unofficial BC Ferries API](https://github.com/samuel-pratt/bc-ferries-api) only when the visitor clicks the lookup button. It reads one public capacity feed and selects the direction locally. Stale readings, missing capacity and past sailings show as unavailable. The panel links directly to the operator’s current conditions for safety notices, availability and planning.

## Route 07 and the October 2025 diversion

The [Earls Cove–Saltery Bay history](https://coolcode.ca/ferryrecord/routes/07/#jervis-note) and the [October–December 2025 selection](https://coolcode.ca/ferryrecord/?route=07&quarter=2025-12-31) share a note on the Jervis Inlet diversion. In the [FY2026 annual report](https://bcferrycommission.ca/download/annual-report-to-the-commission-fy2026/), compare the annual minimum on p. 23 with the one-way sailing totals on pp. 27 and 29 and the Route 07 explanation on p. 48. The three round trips omitted from the schedule have no cancellation codes. Keep them separate from the two cancelled sailings in the annual table. Quarterly totals and CSV exports retain the operator’s figures.

## Annual route finances and cancellation reductions

[Which BC Ferries routes make money?](https://coolcode.ca/ferryrecord/route-finances/) links the operating histories to the [annual report to the Commissioner](https://www.bcferries.com/in-the-community/resources) by the operator's two-digit route number. Use `?route=30&year=2026#compare` or `?route=10&trips=1#penalty`. Browser selections and CSV generation are local. The build publishes a canonical, indexed page with readable tables and per-route PDF links even without JavaScript.

The first import uses the [year ended March 31, 2026](https://www.bcferries.com/web_image/h31/h10/9097429057566.pdf#page=38), pages 38–45, including FY2025 comparative columns. The importer stores route statements in thousands of nominal CAD as printed. Parentheses are negative and a dash is zero in these numeric statements. It checks each route's result against operating revenue, expenses, cost of capital and asset adjustments, then against the three identified funding lines. Small discrepancies from rounded thousands are allowed. The corporate total includes unregulated activity, so revenue and expenses need not equal the 25-route sums. Net regulatory and IFRS earnings are separate reported results. Funding totals omit amounts embedded in operating revenue. No annual figure is assigned to a single quarter.

Section 5C uses dollars. Only round trips classified as non-allowable under the service contract enter its calculation. One departure, cancellation cause or live alert alone cannot establish eligibility. The calculator always uses the newest verified annual schedule and labels its year separately. The carried balance is reported independently of route earnings. It does not show an invoice paid.

The existing weekly `python scripts/refresh.py` reads the latest listed annual Commission report with pdftotext, stores its SHA-256, retains prior years and checks coverage, row counts, year order, penalty totals and the carried balance. A changed layout, gap, revised comparative figure or failed annual check leaves the prior annual statements in `web/data/annual.json`, marks them retained and warns separately on the page and in the workflow. The quarterly import can still proceed. Review the linked report, reconcile revisions before replacing affected historical rows, update `scripts/annual.py` and tests if necessary, rerun refresh, tests and build, then publish the reviewed changes. The offline build validates the saved tables. Check the annual page's independent verification date when assessing freshness.
