"""Read paired years from BC Ferries' annual route statements and current penalty schedule."""
from datetime import date
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urljoin, urlsplit

INDEX = 'https://www.bcferries.com/in-the-community/resources'
DATA = Path(__file__).resolve().parents[1] / 'web/data/annual.json'
LABELS = dict(tariff='Tariff Revenue', revenue='Total Operating Revenue', expenses='Total Operating Expenses',
              capital='Cost of Capital', assets='of Capital Assets', before='Safe Restart Funding & Federal Contract',
              transport='Ferry Transportation Fees', affordability='Fare Affordability Funding',
              subsidy='Federal-Provincial Subsidy Agreement', regulatory='Net Regulatory', ifrs='Net IFRS')


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.href = ''
        self.links = {}

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.href = urljoin(INDEX, dict(attrs).get('href') or '')
        if tag == 'header':
            self.inside = False

    def handle_endtag(self, tag):
        if tag == 'a':
            self.href = ''

    def handle_data(self, data):
        if data.strip() == 'Annual reports to the Commissioner':
            self.inside = True
        m = re.fullmatch(r'(20\d\d)\s*[-–]\s*(20\d\d)', data.strip())
        url = urlsplit(self.href)
        if self.inside and m and int(m[2]) == int(m[1])+1 and url.scheme == 'https' and url.netloc == 'www.bcferries.com' and url.path.endswith('.pdf'):
            self.links[int(m[2])] = self.href


def require(ok, message):
    if not ok:
        raise ValueError(message)


def one(items, label):
    require(len(items) == 1, f'Expected one {label}, found {len(items)}')
    return items[0]


def amount(token):
    if token == '-':
        return 0
    require(re.fullmatch(r'(?:[\d,]+|\([\d,]+\))', token), 'Unknown money cell '+token)
    return int(token.replace(',', '').replace('(', '-').replace(')', ''))


def columns(text):
    lines = [' '.join(line.split()) for line in text.splitlines()]
    result = {}
    for key, label in LABELS.items():
        row = one([line for line in lines if line.startswith(label+' ')], label)
        values = row[len(label):].replace('Earnings', '').replace('(Loss)', '').split()
        result[key] = [amount(token) for token in values]
    sizes = {len(v) for v in result.values()}
    require(len(sizes) == 1, 'Ragged route statement')
    return [dict(zip(result, values)) for values in zip(*result.values())]


def penalty_table(text):
    rows = {}
    for line in text.splitlines():
        m = re.fullmatch(r'\s*(\d\d) .+?\s+(\d+\.\d)\s+\$([\d,]+)(?:\s+\$([\d,]+))?\s*', line)
        if m:
            code, count, rate, total = m.groups()
            require(code not in rows, 'Duplicate penalty row')
            rows[code] = dict(count=float(count), rate=amount(rate), total=amount(total or '0'))
            require(rows[code]['count']*amount(rate) == rows[code]['total'], 'Penalty mismatch')
    totals = one(re.findall(r'^\s*Total\s+([\d.]+)\s+\$[\d,]+\s+\$([\d,]+)\s*$', text, re.M), 'penalty total')
    require(sum(r['count'] for r in rows.values()) == float(totals[0]) and sum(r['total'] for r in rows.values()) == amount(totals[1]), 'Penalty total mismatch')
    def dollars(label):
        return amount(one(re.findall(label+r'.*?\$([\d,]+)\s*$', text, re.M), label))
    start, used, end = dollars('Beginning/carried forward'), dollars('Amount drawn'), dollars('Accumulated penalty balance')
    require(start+amount(totals[1])-used == end, 'Carry-forward mismatch')
    return dict(rows=rows, start=start, used=used, end=end)


def validate(year, item):
    require(len(item['routes']) == 25, 'Review changed route coverage')
    for row in [item['corporate'], *item['routes'].values()]:
        require(all(type(row[k]) is int for k in LABELS), 'Invalid amount')
        require(abs(row['revenue']-row['expenses']+row['capital']+row['assets']-row['before']) <= 2, 'Pre-funding reconciliation failed')
        require(abs(row['before']+row['transport']+row['affordability']+row['subsidy']-row['regulatory']) <= 2, 'Funding reconciliation failed')
    for key in ['before','transport','affordability','subsidy','regulatory','ifrs']:
        require(abs(sum(r[key] for r in item['routes'].values())-item['corporate'][key]) <= 10, 'Corporate reconciliation failed for '+key)
    if 'penalties' in item:
        require(set(item['penalties']['rows']) == set(item['routes']), 'Incomplete penalty schedule')


def extract(raw, year, url):
    require(raw.startswith(b'%PDF'), 'Expected annual PDF')
    pages = subprocess.run(['pdftotext','-layout','-','-'],input=raw,stdout=subprocess.PIPE,check=True).stdout.decode().split('\f')
    common = dict(url=url, sha256=hashlib.sha256(raw).hexdigest(), report=year)
    years = {str(y):dict(**common, routes={}) for y in (year,year-1)}
    for page, text in enumerate(pages,1):
        if 'Route Statement' not in text or 'Total Operating Revenue' not in text:
            continue
        require(f'March 31, {year}' in text and "000's" in text, 'Check fiscal year or units')
        header = text.split('Tariff Revenue')[0]
        cols = columns(text)
        require(re.findall(r'\b20\d\d\b', header)[1:] == [str(year),str(year-1)]*(len(cols)//2), 'Unexpected year order')
        if 'Corporate Total' in header:
            for i,item in enumerate(years.values()):
                require('corporate' not in item,'Duplicate total')
                item['corporate'] = dict(cols[i],page=page)
            continue
        codes = re.findall(r'\b(\d\d)-(?=[A-Za-z])',header)
        require(codes and len(cols) in [2*len(codes),2*len(codes)+2], 'Route column count')
        for j,code in enumerate(codes):
            for i,item in enumerate(years.values()):
                require(code not in item['routes'], 'Duplicate route')
                item['routes'][code] = dict(cols[2*j+i],page=page)
    page,text = one([(n,p) for n,p in enumerate(pages,1) if 'Fee Reduction Schedule (Attributed to Annual Cancellations)' in p], 'penalty schedule')
    years[str(year)]['penalties'] = dict(penalty_table(text),page=page)
    for y,item in years.items():
        validate(y,item)
    return years


def update(index, fetch, routes, today, path=DATA):
    previous = json.loads(path.read_text()) if path.exists() else {'years':{}}
    try:
        links = Links()
        links.feed(index)
        year = max(links.links)
        saved = previous['years']
        require(not saved or int(max(saved)) <= year <= int(max(saved))+1, 'Unexpected report year')
        fresh = extract(fetch(links.links[year]),year,links.links[year])
        for y,item in fresh.items():
            require(set(item['routes']) == set(routes), 'Annual and quarterly routes differ')
            if y in saved and saved[y]['report'] != year:
                # Keep the original statement and its penalty table. Flag revisions.
                for key in LABELS:
                    require(all(saved[y]['routes'][code][key] == item['routes'][code][key] for code in routes), 'Comparative figures revised')
                continue
        merged = {**fresh, **saved, str(year):fresh[str(year)]}
        output = dict(checked=today,attempt=today,status='verified',years=merged)
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:
        if not previous['years']:
            raise
        print('::warning::Annual ferry report needs review. Retaining previous statements.',str(exc))
        output = dict(previous,attempt=today,status='retained')
    path.write_text(json.dumps(output, ensure_ascii=False, separators=(',',':'))+'\n')
    return output
