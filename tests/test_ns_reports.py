"""Regression checks against the original provincial disclosures and budget tables."""
import csv
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build import build
from ns_reports import audit, budget_rows, rate_check, verify
from ns_import import numbers


class NovaScotiaTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / 'web/data/ns-operations.json').read_text())
        self.periods = self.data['periods']
        self.rows = [p['rows'] for p in self.periods]

    def test_totals_match_ridership_table_without_passenger_only_vehicles(self):
        verify(self.data)
        self.assertEqual([p['passengers'] for p in self.periods], [776557,1023253,922283,1021065])
        self.assertEqual([p['vehicles'] for p in self.periods], [415399,488531,530277,595179])
        self.assertEqual([r[6]['opVehicles'] for r in self.rows], [142,148,116,227])
        self.assertTrue(all(r[6]['vehicles'] is None for r in self.rows))
        self.rows[2][7]['passengers'] = 4284
        with self.assertRaisesRegex(ValueError, 'Traffic'):
            verify(self.data)

    def test_archived_departures_keep_direction_and_gaps(self):
        data = json.loads((ROOT / 'web/data/ns-service-patterns.json').read_text())
        routes = data['crossings']
        self.assertEqual(len(routes), 7)
        self.assertNotIn('Pictou Island', routes)
        self.assertEqual(routes['LaHave'][0]['minutes']['East LaHave'], [15, 45])
        self.assertEqual(routes['Grand Passage'][0]['minutes']['Westport'], [15])
        self.assertEqual(routes['Country Harbour'][1]['minutes']['West side'], [30])
        self.assertEqual(routes['Tancook Island'][0]['roundTripsPerDay'], 4)
        for groups in routes.values():
            for entry in groups:
                self.assertTrue(entry['service'])
                for offsets in entry.get('minutes', {}).values():
                    self.assertTrue(offsets and set(offsets) <= {0, 15, 30, 45})

    def test_source_disagreements_preserved(self):
        self.assertEqual([sum(r['opPassengers'] != r['passengers'] for r in rows) for rows in self.rows], [0,0,1,8])
        self.assertEqual(sum(r['opVehicles'] != r['vehicles'] for r in self.rows[3][:6]), 6)
        flags = [audit(r,p) for r,p in zip(self.rows[3],self.rows[2])]
        self.assertEqual(sum(any('previous passenger' in n for n in notes) for notes in flags), 7)
        self.assertIn('328,983', flags[0][0])
        self.assertIn('365,962', flags[0][0])
        self.assertIn('$1,280,955', ' '.join(audit(self.rows[1][3],None)))
        self.assertTrue(all(r['contribution'] is None for rows in self.rows[2:] for r in rows))

    def test_rate_must_match_within_operational_row(self):
        self.assertEqual(rate_check(self.rows[0][4], 'contribution'), 'per passenger (inferred)')
        self.assertEqual(rate_check(self.rows[1][4], 'contribution'), 'per vehicle (inferred)')
        self.assertEqual(rate_check(self.rows[1][3], 'contribution'), 'per vehicle (check figure)')
        self.assertEqual(rate_check(self.rows[1][7], 'cost'), 'unit unclear')
        self.assertEqual(rate_check(self.rows[2][5], 'cost'), 'unit unclear')
        self.assertEqual(rate_check(self.rows[3][6], 'cost'), 'per passenger (inferred)')
        self.assertEqual(rate_check(self.rows[3][5], 'contribution'), 'Not reported')
        self.assertEqual(rate_check(dict(self.rows[0][4], opVehicles=159105), 'cost'), 'unit unclear')

    def test_parsing_preserves_na_and_rejects_mistaken_columns(self):
        self.assertEqual(numbers('Vehicles 5,821 14 227 NA','Vehicles'),[5821,14,227,None])
        with self.assertRaises(ValueError):
            numbers('Vehicles 5821 14','Vehicles')

    def test_historical_and_recent_budget_units_and_gaps(self):
        rows = budget_rows(ROOT / 'web')
        self.assertEqual(len(rows), 290)
        totals = {r['fiscal_year']:r for r in rows if r['service'].startswith('All services')}
        self.assertEqual(sum(r['actual_CAD'] is not None for r in totals.values()),12)
        self.assertEqual(sum(r['forecast_CAD'] is not None for r in totals.values()),23)
        self.assertEqual(sum(bool(r['actual_CAD'] and r['forecast_CAD']) for r in totals.values()),8)
        self.assertIsNone(totals['2006-07']['forecast_CAD'])
        self.assertEqual(totals['2007-08']['forecast_CAD'],7527000)
        self.assertEqual(totals['2007-08']['actual_CAD'],8086000)
        self.assertEqual(totals['2007-08']['forecast_source'],totals['2006-07']['actual_source'])
        self.assertEqual(totals['1998-99']['actual_CAD'],4792000)
        self.assertEqual(totals['2016-17']['actual_CAD'],9264000)
        self.assertIsNone(totals['2014-15']['forecast_CAD'])
        self.assertEqual(totals['2025-26']['forecast_CAD'],12000000)
        self.assertIsNone(totals['2025-26']['actual_CAD'])
        self.assertEqual(totals['2026-27']['estimate_CAD'],9945000)
        self.assertEqual(totals['2025-26']['forecast_source'],totals['2026-27']['estimate_source'])

    def test_build_exports_canonical_and_source_links(self):
        import shutil
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in ('README.md','tool.json'):
                shutil.copyfile(ROOT/name, root/name)
            shutil.copytree(ROOT/'web',root/'web')
            build(root)
            output=root/'dist'
            url='https://coolcode.ca/ferryrecord/nova-scotia/'
            urls=[e.text for e in ElementTree.parse(output/'sitemap.xml').findall('.//{*}loc')]
            self.assertEqual(urls.count(url),1)
            page=(output/'nova-scotia/index.html').read_text()
            self.assertIn('rel="canonical" href="'+url+'"',page)
            self.assertNotIn('{{',page)
            with (output/'nova-scotia/ferry-record.csv').open() as f:
                records=list(csv.DictReader(f))
            self.assertEqual(len(records),32)
            self.assertEqual(records[-1]['net_CAD'],'')
            self.assertEqual(records[-1]['NS_contribution_CAD'],'')
            self.assertEqual(records[-1]['ridership_vehicles'],'')
            self.assertIn('page=13',records[-1]['cost_pdf'])
            self.assertIn('page=2',records[-1]['ridership_pdf'])
