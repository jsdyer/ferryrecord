import copy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import annual


class AnnualTests(unittest.TestCase):
    def test_checked_route_examples_and_reconciliation(self):
        years=json.loads(annual.DATA.read_text())['years']
        current=years['2026']
        self.assertEqual([sum(r['regulatory']>0 for r in years[y]['routes'].values()) for y in ('2025','2026')],[1,3])
        self.assertEqual(current['routes']['30']['regulatory'],1363)
        self.assertEqual(current['routes']['30']['ifrs'],-1252)
        self.assertEqual(current['penalties']['rows']['10']['rate'],60000)
        self.assertEqual(current['penalties']['rows']['08']['total'],10000)
        self.assertEqual(current['penalties']['end'],125000)
        annual.validate('2026',current)
        broken=copy.deepcopy(current)
        broken['routes']['30']['transport']+=100
        with self.assertRaises(ValueError):
            annual.validate('2026',broken)

    def test_schedule_and_carry_forward(self):
        text='''Beginning/carried forward $1,000
        08 Bowen 1.5 $1,000 $1,500
        10 Northern 0.0 $60,000
        Total 1.5 $61,000 $1,500
        Amount drawn $100
        Accumulated penalty balance $2,400'''
        self.assertEqual(annual.penalty_table(text)['rows']['08']['count'],1.5)
        with self.assertRaises(ValueError):
            annual.penalty_table(text.replace('$2,400','$2,500'))

    def test_report_scope_and_failure_retains_verified_rows(self):
        html='''<header>Annual reports to the Commissioner</header>
        <a href="/official.pdf"><u>2025-2026</u></a>
        <a href="https://example.org/other.pdf">2026-2027</a>
        <header>Other reports</header><a href="/other.pdf">2027-2028</a>'''
        parser=annual.Links()
        parser.feed(html)
        self.assertEqual(parser.links,{2026:'https://www.bcferries.com/official.pdf'})
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'annual.json'
            path.write_bytes(annual.DATA.read_bytes())
            old=json.loads(path.read_text())
            result=annual.update(html,lambda _:b'no report',{},'2030-01-01',path)
            self.assertEqual(result['status'],'retained')
            self.assertEqual(result['checked'],old['checked'])
            self.assertEqual(result['years'],old['years'])
