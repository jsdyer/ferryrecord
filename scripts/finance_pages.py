"""Publish the annual comparison with a readable, linked table for each fiscal year."""
from html import escape
import json
from annual import validate
from result_pages import link, page


def money(n):
    return ('−' if n < 0 else '') + f'${abs(n)/1000:,.3f}M'


def funding(row):
    return sum(row[k] for k in ('transport','affordability','subsidy'))


def publish_finances(stage,tool,names):
    data=json.loads((stage/'data/annual.json').read_text())
    years=data['years']
    newest=max(years)
    title='Which BC Ferries routes make money?'
    intro='Compare revenue, operating costs, provincial fees, subsidies and earnings by route. See how much a qualifying cancelled round trip can cost BC Ferries.'
    url='https://coolcode.ca'+tool['url']+'route-finances/'
    summaries=[]
    tables=[]
    for year,item in sorted(years.items(),reverse=True):
        validate(year,item)
        rows=item['routes']
        if not set(rows).issubset(names):
            raise ValueError('Review annual route links')
        corp=item['corporate']
        positive=sum(r['regulatory']>0 for r in rows.values())
        source=item['url']+'#page='
        summaries.append(f'<p><strong>Year ended March 31, {year}</strong> · {positive} of {len(rows)} routes had positive net regulatory earnings. '
                         f'The {link(source+str(corp["page"]),"corporate route statement")} reports {money(corp["regulatory"])} on that basis and {money(corp["ifrs"])} under IFRS.</p>')
        parts=[f'<h3>Year ended March 31, {year}</h3><table><caption>CAD millions · Select a route for its quarterly traffic or open its source page.</caption><thead><tr><th>Route</th><th>Operating revenue</th><th>Operating expenses</th><th>Before listed funding</th><th>Listed funding</th><th>Regulatory</th><th>IFRS</th><th>Report</th></tr></thead><tbody>']
        for code,r in sorted(rows.items()):
            cells=''.join('<td>'+money(n)+'</td>' for n in (r['revenue'],r['expenses'],r['before'],funding(r),r['regulatory'],r['ifrs']))
            parts.append(f'<tr><th scope="row">{link("../routes/"+code+"/",code+" "+names[code])}</th>{cells}<td>{link(source+str(r["page"]),"p. "+str(r["page"]))}</td></tr>')
        tables.append(''.join(parts)+'</tbody></table>')
    penalty=years[newest]['penalties']
    total=sum(r['total'] for r in penalty['rows'].values())
    penalty_rows=''.join(
        f'<tr><th scope="row">{escape(c+" "+names[c])}</th><td>${r["rate"]:,}</td><td>{r["count"]:g}</td><td>${r["total"]:,}</td></tr>'
        for c,r in sorted(penalty['rows'].items()))
    notice='' if data['status']=='verified' else f'<p role="status">The check on {escape(data["attempt"])} could not verify a replacement. The last verified statements remain here.</p>'
    body=f'''<link rel="stylesheet" href="../finance.css">
<div class="actions"><a href="#penalty">What can a cancellation cost?</a><a href="#statements">All route statements</a></div>
{notice}{''.join(summaries[:2])}
<section id="compare" hidden><h2>Follow the money on one crossing</h2>
<div class="controls"><label>Fiscal year ending March 31<select id="fy"></select></label>
<label>Route<select id="line"></select></label></div>
<div class="actions" id="picks"></div>
<div id="account" aria-live="polite"></div>
<div class="actions"><a id="history">Quarterly passengers and trips</a><a id="proof">Open the route statement (PDF)</a><a id="copy">Link to these figures</a><a href="#penalty">Cancellation fee for this route ↓</a></div>
<h2>Rank the routes</h2>
<label>Compare by<select id="metric"><option value="regulatory">Net regulatory earnings</option><option value="ifrs">Net IFRS earnings</option><option value="before">Result before listed funding</option><option value="funding">Listed funding</option><option value="revenue">Operating revenue</option><option value="expenses">Operating expenses</option></select></label>
<p>Select a bar to inspect the route. Losses extend left of zero. All bars use the same scale in Canadian dollars.</p>
<div id="ranking"></div><p><a id="csv" download="bc-ferries-route-statements.csv">Download this year’s figures (.csv)</a></p></section>
<section id="penalty"><h2>What does BC Ferries owe for a cancelled trip?</h2>
<p>The {newest} schedule counts only <strong>non-allowable cancelled round trips</strong> under the service contract. A cancelled departure alone does not establish that a reduction applies. The published rate varies by route.</p>
<div id="calculator" hidden><div class="controls"><label>Crossing<select id="penalty-route"></select></label>
<label>Qualifying round trips to try<input id="trips" type="number" min="0" max="10000" step="0.5" value="1"></label></div>
<div id="bill" aria-live="polite"></div></div>
<p>In the year ended March 31, {newest}, the schedule counts {sum(r['count'] for r in penalty['rows'].values()):g} qualifying round trips across all routes. It adds ${total:,} to a ${penalty['start']:,} opening balance and shows ${penalty['used']:,} drawn, leaving ${penalty['end']:,} carried forward. The balance alone cannot establish a cash payment. We keep it separate from the earnings calculation.</p>
<details><summary>All cancellation rates and recorded reductions for fiscal {newest}</summary>
<table><caption>Canadian dollars · One round trip covers both directions.</caption>
<thead><tr><th>Route</th><th>Rate per qualifying round trip</th><th>Qualifying round trips</th><th>Recorded reduction</th></tr></thead>
<tbody>{penalty_rows}</tbody></table></details>
<p>{link(years[newest]['url']+'#page='+str(penalty['page']),'Read the cancellation fee reduction schedule (PDF, p. '+str(penalty['page'])+')')}</p></section>
<section id="statements"><h2>Read the accounts</h2>
<p>Operating revenue includes tariffs, ancillary revenue and social program fees. Deduct operating expenses, depreciation, amortization and financing, then account for asset disposals and impairment. This gives the result before the three funding lines below. Some public money already appears in operating revenue.</p>
<p><strong>Listed funding</strong> adds ferry transportation fees, fare affordability funding and the federal–provincial subsidy allocation. Adding these to the preceding result gives net regulatory earnings. IFRS stands for International Financial Reporting Standards. This financial reporting basis treats items such as deferred fuel costs differently. Neither measure tells you cash collected on a crossing.</p>
<p>The corporate total also includes unregulated routes. Individual allocations and totals can differ by rounding. All amounts are nominal Canadian dollars. M means million.</p>
{''.join(tables)}
<p>Source · {link("https://www.bcferries.com/in-the-community/resources","BC Ferries annual reports to the Commissioner")}. Last verified {escape(data["checked"])}. Earlier figures can come from a later report’s comparative column. Page links open the statement used for each value.</p></section>
<script id="accounts" type="application/json">{json.dumps(dict(years=years,names={c:names[c] for c in years[newest]["routes"]}),ensure_ascii=True).replace('<',chr(92)+'u003c')}</script>
<script type="module" src="../finance.mjs"></script>'''
    html=page(url,title,intro,link('../','Ferry Record')+' '+link('../routes/','Route histories'),body,'../')
    target=stage/'route-finances'
    target.mkdir()
    (target/'index.html').write_text(html,encoding='utf-8')
    return url
