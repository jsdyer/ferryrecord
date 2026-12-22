"""Exercise the two Nanaimo routes, simulating the optional feed without network access."""
from datetime import datetime, timedelta, timezone


def check(page, root, screenshots=None):
    requests = []
    page.on('request', lambda r: requests.append(r.url) if 'bcferriesapi.ca' in r.url else None)
    page.goto(root+'nanaimo/')
    page.locator('#answer').wait_for()
    assert page.inner_text('#answer') == 'Only Tsawwassen fits'
    page.click('[data-demo="booked"]')
    assert '17 min earlier' in page.inner_text('#answer')
    assert '10:15' in page.inner_text('#explain') and '10:32' in page.inner_text('#explain')
    page.check('#traffic')
    assert page.inner_text('#answer') == 'Only Horseshoe Bay fits'
    north, south = page.locator('.ticket').all()
    assert '5 min before' in north.inner_text() and '15 min' in south.inner_text()
    north.locator('[data-field="useLater"]').check()
    assert 'Prepayment required' in north.inner_text()
    north.locator('[data-field="laterBooked"]').check()
    assert 'Arrive at 13:02' in north.inner_text()
    north.locator('[data-field="later"]').fill('05:15')
    assert 'Check the times' in page.inner_text('#answer') and page.locator('#copy').is_disabled()
    north.locator('[data-field="laterDay"]').select_option('1')
    assert '07:12 next day' in north.inner_text()
    page.select_option('#direction','mainland')
    assert north.locator('[data-field="departure"]').input_value() == ''
    page.click('[data-demo="return"]')
    assert 'Departure Bay → Horseshoe Bay' in north.inner_text()
    assert 'Duke Point → Tsawwassen' in south.inner_text()
    page.click('[data-demo="drive"]')
    page.select_option('#mode','foot')
    assert 'walk-on target' in north.inner_text()
    page.click('[data-demo="booked"]')
    for width in (1280,390,320):
        page.set_viewport_size({'width':width,'height':940})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        if screenshots:
            page.screenshot(path=str(screenshots/f'nanaimo-{width}.png'))
    page.evaluate('''() => {
      Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>window.copied=text}});
      window.print=()=>window.printed=true;
    }''')
    page.click('#copy')
    assert '10:15' in page.evaluate('window.copied')
    page.click('#print')
    assert page.evaluate('window.printed')
    assert not requests
    now = datetime.now(timezone(timedelta(hours=-7)))
    today = now.date().isoformat()
    tomorrow = (now.date()+timedelta(days=1)).isoformat()
    stamp = now.isoformat()
    fixture = {'meta':{'stale':False}, 'routes':[
        {'routeCode':code,'dataStatus':'available','serviceDate':today,'checkedAt':stamp,
         'sailings':[{'serviceDate':tomorrow,'scheduledTime':'11:35 am','sailingStatus':'future',
                      'status':'scheduled','observedAt':stamp,'carCapacityKnown':True,'carFill':41}]}
        for code in ['HSBNAN','TSADUK']]}
    endpoint='https://bcferriesapi.ca/v2/capacity/'
    def mock(route):
        assert route.request.method=='GET'
        assert 'referer' not in route.request.headers
        route.fulfill(json=fixture,headers={'Access-Control-Allow-Origin':'*'})
    page.route(endpoint,mock)
    page.click('#lookup')
    page.locator('#board button').first.wait_for()
    assert '41% shown filled' in page.inner_text('#board')
    page.select_option('#day-zero',tomorrow)
    page.locator('#board button').last.click()
    assert south.locator('[data-field="departure"]').input_value()=='11:35'
    assert south.locator('[data-field="day"]').input_value()=='0'
    assert not south.locator('[data-field="booked"]').is_checked()
    assert tomorrow in page.inner_text('#timing-note')
    assert requests==[endpoint]
    fixture['meta']['stale']=True
    page.click('#lookup')
    page.get_by_text('No fresh upcoming times', exact=False).wait_for()
    assert page.locator('#board button').count()==0
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.unroute(endpoint,mock)
    page.goto(root+'nanaimo/#return')
    page.reload()
    page.locator('#answer').wait_for()
    assert page.input_value('#direction')=='mainland'
