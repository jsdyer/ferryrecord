"""Extract three fixed NS Public Works releases using Poppler. No requests during builds."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
RELEASES = {
    'traffic': ('j2cu-gpra', '2022-01607-DPW', '2023-04-21', 'a5652b2e186b566a2ed6f1428436b890ba6582cfd65343e84d1b68cca8bba07a'),
    'funding': ('kka5-6gcb', '2022-01606-DPW', '2022-11-25', '6aac71610b6a098106d61969a646d5005c40632c2b408fb8915f5330da1b9a58'),
    'cost': ('ccub-49y6', '2022-01604-DPW', '2022-11-25', '5beb261f2942ee9241ebbba1d2dce9d902636c3ac9c2180af7f91745fa0adb6c')
}
CABLE = ['Englishtown', 'Little Narrows', 'Country Harbour', 'LaHave']
ISLAND = ['Petit Passage', 'Grand Passage', 'Tancook Island', 'Pictou Island']
ALIASES = {'Petit Passage': 'Petite Passage', 'Tancook Island': 'Tancook Ferry*', 'Pictou Island': 'Pictou Island*'}


def read_source(directory, release):
    key, request, published, digest = release
    pdf = directory / f'{key}.pdf'
    if sha256(pdf.read_bytes()).hexdigest() != digest:
        raise ValueError(f'Review the changed PDF for {request} before re-importing.')
    pages = subprocess.check_output(['pdftotext', '-layout', str(pdf), '-']).decode().split('\f')
    meta = dict(id=key, request=request, published=published, sha256=digest,
                url=f'https://openinformation.novascotia.ca/download/{key}/application%2Fpdf')
    return meta, [''] + ['\n'.join(' '.join(line.split()) for line in p.splitlines()) for p in pages[:-1]]


def numbers(page, label, count=4, *, optional=False):
    matches = re.findall(r'^' + label + r' +(.+)$', page, re.M | re.I)
    if not matches and optional:
        return [None] * count
    if len(matches) != 1:
        raise ValueError(f'Expected one row for {label}: {matches}')
    values = matches[0].replace(',', '').replace('$', '').split()
    if len(values) != count:
        raise ValueError(f'Unexpected columns for {label}: {values}')
    return [None if v in {'NA', '-'} else float(v) if '.' in v else int(v) for v in values]


def operations(page, services, index):
    if 'FERRY SERVICE ' + ' '.join(services).upper() not in page.upper():
        raise ValueError('Service order changed')
    if f'{2018+index} - {2019+index}' not in page:
        raise ValueError('Period changed')
    island = services == ISLAND
    costs = numbers(page, 'Cost per vehicle/Passenger' if island else 'Cost per vehicle')
    grants = numbers(page, '(?:NS|Nova Scotia) contribution per vehicle(?:/pass)?', optional=True)
    income = numbers(page, 'Revenue(?! per)', 3 if island else 4, optional=True)
    fields = dict(voyages=numbers(page, 'Annual Voyages'), opVehicles=numbers(page, 'Vehicles'),
                  opPassengers=numbers(page, 'Passengers'), gross=numbers(page, 'Gross Expenses'),
                  revenue=income + ([None] if island else []),
                  net=numbers(page, r'Net oper(?:ating|\.) cost', optional=True),
                  cost=costs, contribution=grants)
    parts = [numbers(page, field, 3 if island and index < 2 else 4)
             for field in ('Labor', 'Fuel', 'Operating')]
    if island and index < 2:
        parts.append(numbers(page, 'Standby Ferry(?:/Charter)? Cost'))
    for i, name in enumerate(services):
        row = {k: values[i] for k, values in fields.items()}
        # Preserve the published total even where components disagree.
        row['components'] = sum(part[i] or 0 for part in parts if i < len(part))
        yield name, row


def extract(directory):
    sources, pages = {}, {}
    for kind, release in RELEASES.items():
        sources[kind], pages[kind] = read_source(directory, release)
    # Pages 2–13 also compared as rendered images for these exact PDF revisions.
    if pages['cost'][2:] != pages['funding'][2:] or len(pages['cost']) != 14:
        raise ValueError('Review the operational tables')
    vehicles, passengers = pages['traffic'][2].split('PASSENGERS')
    if not all(f'{y}/{y+1}' in section for section in [vehicles, passengers] for y in range(2018, 2022)):
        raise ValueError('Unexpected traffic labels')
    results = []
    for index in range(4):
        period = dict(year=f'{2018+index}–{19+index}', passengers=numbers(passengers, 'Total')[index],
                      vehicles=numbers(vehicles, 'Total')[index], rows=[])
        for group, services in enumerate([CABLE, ISLAND]):
            page = index * 3 + 3 + group
            for name, row in operations(pages['cost'][page], services, index):
                original = ALIASES.get(name, name)
                vehicle = None if original.endswith('*') else numbers(vehicles, re.escape(original))[index]
                period['rows'].append(dict(name=name, trafficLabel=original, page=page,
                                           passengers=numbers(passengers, re.escape(original))[index],
                                           vehicles=vehicle, **row))
        results.append(period)
    return dict(source='Government of Nova Scotia, Public Works', credit='Crown copyright © Government of Nova Scotia',
                retrieved='2026-12-18', sources=sources, periods=results)


if __name__ == '__main__':
    result = extract(Path(sys.argv[1]))
    (ROOT / 'web/data/ns-operations.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
