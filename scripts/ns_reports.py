"""Validate and present the Nova Scotia disclosures without joining unlike measures."""
import csv
from decimal import Decimal, ROUND_HALF_UP
from html import escape
import json

from ns_import import CABLE, ISLAND
from result_pages import link, slug, table


def money(value, digits=0):
    return f'${value:,.{digits}f}' if value is not None else '—'


def number(value):
    return f'{value:,}' if value is not None else '—'


def rate_check(row, field):
    """A rate labelled vehicle/passenger can only be inferred from the same table."""
    if row[field] is None:
        return 'Not reported'
    amount = row['gross' if field == 'cost' else 'net']
    matches = []
    for key, unit in [('opPassengers', 'passenger'), ('opVehicles', 'vehicle')]:
        if row[key] and amount is not None:
            computed = (Decimal(amount) / row[key]).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            if computed == Decimal(str(row[field])):
                matches.append(unit)
    if row['name'] in CABLE:
        return 'per vehicle' if 'vehicle' in matches else 'per vehicle (check figure)'
    return f'per {matches[0]} (inferred)' if len(matches) == 1 else 'unit unclear'


def verify(data):
    periods = data['periods']
    if [p['year'] for p in periods] != ['2018–19', '2019–20', '2020–21', '2021–22']:
        raise ValueError('Missing or reordered reporting periods')
    for index, period in enumerate(periods):
        rows = period['rows']
        if [r['name'] for r in rows] != CABLE + ISLAND:
            raise ValueError('Check service order and uniqueness')
        for key in ['passengers', 'vehicles']:
            if sum(r[key] or 0 for r in rows) != period[key]:
                raise ValueError('Traffic total changed')
        for row in rows:
            island = row['name'] in ISLAND
            if (row['page'] != 3 + index * 3 + island or
                (row['vehicles'] is None) != (row['name'] in ISLAND[2:]) or
                (row['contribution'] is None) != (index >= 2) or
                (row['net'] is None) != (index == 3 and island) or
                (row['revenue'] is None) != (index >= 2 or row['name'] == 'Pictou Island')):
                raise ValueError('Check units, blanks and original pages')
            if not all(row[field] > 0 for field in ['passengers', 'opPassengers', 'voyages', 'gross', 'cost']):
                raise ValueError('Check operations data')


def audit(row, prior):
    notes = []
    if row['passengers'] != row['opPassengers']:
        notes.append(f'Operations lists {number(row["opPassengers"])} passengers. Ridership lists {number(row["passengers"])}.')
    if row['vehicles'] is not None and row['vehicles'] != row['opVehicles']:
        notes.append(f'Operations lists {number(row["opVehicles"])} vehicles. Ridership lists {number(row["vehicles"])}.')
    if row['vehicles'] is None and row['opVehicles'] is not None:
        notes.append(f'Ridership marks passenger service only. Operations lists {number(row["opVehicles"])} vehicles.')
    if prior and row['voyages'] == prior['voyages']:
        if all(row[k] == prior[k] for k in ['opPassengers', 'opVehicles', 'gross']):
            notes.append('Operations repeats the previous passenger, vehicle, voyage and gross cost entries.')
        else:
            notes.append('Operations repeats the previous voyage count.')
    if row['gross'] != row['components']:
        notes.append(f'Expense items add to {money(row["components"])}. Printed gross is {money(row["gross"])}.')
    if row['revenue'] is not None and row['gross'] - row['revenue'] != row['net']:
        notes.append(f'Gross less revenue differs from printed net by {money(abs(row["gross"] - row["revenue"] - row["net"]))}.')
    for field, label in [('cost', 'Unit cost'), ('contribution', 'Contribution')]:
        unit = rate_check(row, field)
        if unit == 'unit unclear' or 'check figure' in unit:
            amount = row['gross' if field == 'cost' else 'net']
            bases = [('opVehicles', 'vehicle')] if row['name'] in CABLE else [('opPassengers', 'passenger'), ('opVehicles', 'vehicle')]
            checks = [money(amount / row[k], 2) + ' per ' + u for k, u in bases if row[k]]
            notes.append(f'{label} is printed as {money(row[field], 2)}. Division gives {" or ".join(checks)}.')
    return notes


def scroll(label, body):
    return f'<div class="scroll" tabindex="0" role="region" aria-label="{escape(label)}">{body}</div>'


def export(path, rows):
    with path.open('w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def rate_text(row, key):
    if row[key] is None:
        return '—'
    return f'{money(row[key], 2)} {rate_check(row, key)}'


def build_operations(stage):
    data = json.loads((stage / 'data/ns-operations.json').read_text())
    verify(data)
    archive = json.loads((stage / 'data/ns-service-patterns.json').read_text())
    patterns = archive['crossings']
    if archive['edition'] != '2023-09-26' or set(patterns) != set(CABLE + ISLAND) - {'Pictou Island'}:
        raise ValueError('Review schedule edition and service coverage')
    data['patterns'] = patterns
    periods = data['periods']
    urls = {key: meta['url'] for key, meta in data['sources'].items()}
    traffic = urls['traffic'] + '#page=2'
    downloads, reports, annual = [], [], []
    for i, p in enumerate(periods):
        annual.append((p['year'], number(p['passengers']), number(p['vehicles'])))
        rows, issues = [], []
        for j, r in enumerate(p['rows']):
            notes = audit(r, periods[i-1]['rows'][j] if i else None)
            page = f'#page={r["page"]}'
            r['checks'] = notes
            r['id'] = slug(r['name'])
            r['costLabel'] = rate_text(r, 'cost')
            r['grantLabel'] = rate_text(r, 'contribution')
            r['type'] = ('Cable ferry' if r['name'] in CABLE else
                         'Island service' if r['name'] == 'Pictou Island' else 'Self-propelled ferry')
            downloads.append(dict(period=p['year'], service=r['name'], ridership_label=r['trafficLabel'],
                                  ridership_passengers=r['passengers'], ridership_vehicles=r['vehicles'],
                                  operations_passengers=r['opPassengers'], operations_vehicles=r['opVehicles'],
                                  voyages=r['voyages'], gross_CAD=r['gross'], revenue_CAD=r['revenue'], net_CAD=r['net'],
                                  unit_cost_CAD=r['cost'], cost_basis=rate_check(r, 'cost'),
                                  NS_contribution_CAD=r['contribution'], contribution_basis=rate_check(r, 'contribution'),
                                  checks=' '.join(notes), ridership_pdf=traffic, funding_pdf=urls['funding'] + page,
                                  cost_pdf=urls['cost'] + page, credit=data['credit']))
            rows.append((r['name'], number(r['passengers']), number(r['vehicles']), number(r['voyages']),
                         money(r['gross']), money(r['revenue']), money(r['net']), r['costLabel'], r['grantLabel']))
            if notes:
                issues.append(f'<li><strong>{escape(r["name"])}</strong> {escape(" ".join(notes))}</li>')
        refs = [link(traffic, 'Ridership p. 2')] + [
            link(urls['cost'] + f'#page={n}', f'{kind} p. {n}')
            for kind, n in [('Cable', 3 + i * 3), ('Island', 4 + i * 3)]]
        grid = table(p['year'] + ' · Reported figures in Canadian dollars',
                     ['Service', 'Passengers', 'Vehicles', 'Voyages', 'Gross expense', 'Revenue', 'Net cost',
                      'Unit cost', 'NS contribution'], rows)
        reports.append(f'<details id="figures-{2019+i}"><summary>{p["year"]} · {number(p["passengers"])} passengers</summary>'
                       f'<p>{" · ".join(refs)}</p>{scroll(p["year"] + " service figures", grid)}'
                       f'<h3>Checks against the printed figures</h3><ul>{"".join(issues)}</ul></details>')
    export(stage / 'nova-scotia/ferry-record.csv', downloads)
    totals = table('Ridership release totals', ['Reporting period', 'Passengers · 8 services', 'Vehicles · 6 services'], annual)
    sources = ' · '.join(link(meta['url'], f'{label} {meta["request"]} ({meta["published"]})')
                         for label, meta in zip(['Ridership', 'Funding', 'Unit costs'], data['sources'].values()))
    return dict(ARCHIVE=''.join(reports), TOTALS=scroll('Total recorded traffic', totals),
                SOURCES=sources, DATA=json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c'))


def budget_rows(stage):
    """Use each table's printed column label. Never fill a missing actual from a forecast."""
    early, recent = (json.loads((stage / f'data/ns-{suffix}budgets.json').read_text())
                     for suffix in ('early-', ''))
    lines = recent['lines']
    if len(lines) != 9 or len(set(lines)) != 9 or lines != early['lines']:
        raise ValueError('Check budget series labels')
    years = early['years'] + recent['years']
    if [y['fiscalYear'] for y in years] != [f'{y}-{(y+1)%100:02}' for y in range(1998, 2027)]:
        raise ValueError('Check budget coverage')
    rows = []
    for i, item in enumerate(years):
        year = int(item['fiscalYear'][:4])
        estimate, actual, forecast = item['estimate'], item.get('actual'), item.get('forecast')
        if (bool(actual) != (year <= 2008 or year == 2016) or
                bool(forecast) != (year not in (1998, 2006, 2008, 2014, 2016, 2026))):
            raise ValueError('Check forecast and actual coverage')
        if forecast and actual:
            prior = years[i-1]
            if prior['basis'] != item['basis'] or item['forecastUrl'] != prior['url']:
                raise ValueError('Forecast uses another expense basis or edition')
        for entry in filter(None, (estimate, actual, forecast)):
            if len(entry['values']) != 9 or sum(entry['values']) != entry['total']:
                raise ValueError('Budget lines do not reconcile')
        # Historical extracts are already in dollars. Modern extracts retain source thousands.
        scale = 1000 if year >= 2018 else 1
        def dollars(series, j):
            if series is None:
                return None
            return (series['total'] if j == len(lines) else series['values'][j]) * scale

        for j, label in enumerate(lines + ['All services including relief']):
            rows.append(dict(fiscal_year=item['fiscalYear'], service=label,
                             basis=item.get('basis', 'Programs and Services'),
                             estimate_CAD=dollars(estimate, j), forecast_CAD=dollars(forecast, j),
                             actual_CAD=dollars(actual, j), estimate_source=item['url'],
                             forecast_source=(years[i+1]['url'] if year >= 2018 else item.get('forecastUrl', item['url'])) if forecast else '',
                             actual_source=item['url'] if actual else '', credit=recent['copyright']))
    return rows


def build_budgets(stage):
    rows = budget_rows(stage)
    export(stage / 'nova-scotia/budgets.csv', rows)
    labels = list(dict.fromkeys(r['service'] for r in rows))
    sections = []
    for label in reversed(labels):
        records = [r for r in reversed(rows) if r['service'] == label]
        body = []
        for r in records:
            cells = []
            for kind in ('estimate', 'forecast', 'actual'):
                url = r[kind + '_source']
                value = money(r[kind + '_CAD'])
                cells.append('<td>' + (link(url, value) if url else '—') + '</td>')
            year = r['fiscal_year'].replace('-', '–')
            body.append(f'<tr><th scope="row">{year}</th>{"".join(cells)}<td>{escape(r["basis"])}</td></tr>')
        grid = (f'<table><caption>{escape(label)} · CAD</caption><thead><tr><th scope="col">Fiscal year</th>'
                '<th scope="col">Estimate</th><th scope="col">Forecast</th><th scope="col">Actual</th>'
                '<th scope="col">Printed heading</th></tr></thead><tbody>' + ''.join(body) + '</tbody></table>')
        sections.append(f'<details name="budget" data-line="{slug(label)}"><summary>{escape(label)}</summary>'
                        f'{scroll(label, grid)}</details>')
    return ''.join(sections)


def publish_ns(stage, tool):
    from ns_maintenance import publish_maintenance
    page = stage / 'nova-scotia/index.html'
    url = 'https://coolcode.ca' + tool['url'] + 'nova-scotia/'
    html = page.read_text()
    replacements = dict(URL=url, **build_operations(stage), BUDGETS=build_budgets(stage), MAINTENANCE=publish_maintenance(stage))
    for key, value in replacements.items():
        marker = '{{' + key + '}}'
        if html.count(marker) != 1:
            raise ValueError(f'Expected one {marker}')
        html = html.replace(marker, value)
    page.write_text(html)
    return url
