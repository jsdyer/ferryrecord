import json
from html.parser import HTMLParser
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from xml.etree import ElementTree
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import ROOT, build, metadata


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        shutil.copytree(ROOT / "web", self.root / "web")
        shutil.copyfile(ROOT / "tool.json", self.root / "tool.json")
        shutil.copyfile(ROOT / "README.md", self.root / "README.md")

    def edit(self, **changes):
        tool = json.loads((self.root / "tool.json").read_text())
        tool.update(changes)
        (self.root / "tool.json").write_text(json.dumps(tool))

    def test_build_is_scoped_to_web_and_escapes_metadata(self):
        (self.root / "private.txt").write_text("must not publish")
        self.edit(title='<img src=x onerror="bad()">')
        build(self.root)
        page = (self.root / "dist/index.html").read_text()
        self.assertIn('&lt;img', page)
        self.assertNotIn('<img', page)
        self.assertNotIn('{{', page)
        self.assertIn('href="./style.css"', page)
        self.assertFalse((self.root / "dist/private.txt").exists())
        self.assertTrue((self.root / "dist/.nojekyll").exists())

    def test_published_sailing_guide_is_linked_and_indexed_once(self):
        build(self.root)
        dist = self.root / "dist"
        path = "routes/sailing-status/"
        canonical = f"https://coolcode.ca/ferryrecord/{path}"
        self.assertIn(f'href="./{path}"', (dist / "index.html").read_text())
        self.assertIn(f'href="{canonical}"', (dist / "routes/index.html").read_text())
        guide = (dist / path / "index.html").read_text()
        self.assertIn(f'rel="canonical" href="{canonical}"', guide)
        urls = ElementTree.parse(dist / "sitemap.xml").findall(".//{*}loc")
        self.assertEqual(sum(node.text == canonical for node in urls), 1)

    def test_all_provincial_crossings_have_an_indexed_page_and_anchor(self):
        build(self.root)
        dist = self.root / "dist"
        path = "routes/sailing-status/"
        guide = (dist / path / "index.html").read_text()
        sitemap = [entry.text for entry in ElementTree.parse(dist / "sitemap.xml").findall(".//{*}loc")]
        self.assertEqual(len(sitemap), len(set(sitemap)))
        provinces = json.loads((dist / "data/sailing-guide.json").read_text())
        for province in provinces:
            relative = path + province["slug"] + "/"
            canonical = "https://coolcode.ca/ferryrecord/" + relative
            self.assertIn(canonical, sitemap)
            page = (dist / relative / "index.html").read_text()
            self.assertIn(f'rel="canonical" href="{canonical}"', page)
            for row in province["records"]:
                self.assertIn(f'id="{row["id"]}"', page)
                self.assertIn(f'href="{province["slug"]}/#{row["id"]}"', guide)
                for _, source in row["links"]:
                    self.assertIn(f'href="{source}"', page)

    def test_each_page_resolves_the_same_ferry_icon(self):
        class Icons(HTMLParser):
            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                if tag == "link" and attrs.get("rel") == "icon":
                    icons.append((page.parent / attrs["href"]).resolve())
        build(self.root)
        dist = self.root / "dist"
        self.assertTrue((dist / "ferry.svg").is_file())
        for page in dist.rglob("*.html"):
            icons = []
            Icons().feed(page.read_text())
            self.assertEqual(icons, [(dist / "ferry.svg").resolve()], str(page))

    def test_diversion_note_links_the_affected_quarter_and_year_end_report(self):
        build(self.root)
        dist = self.root / "dist"
        profile = (dist / "routes/07/index.html").read_text()
        home = (dist / "index.html").read_text()
        for html in (profile, home):
            self.assertIn("October 14–16, 2025", html)
            self.assertIn("full year ended March 31, 2026", html)
            self.assertIn("2 cancelled sailings out of 5,770 scheduled", html)
            self.assertIn("annual-report-to-the-commission-fy2026/", html)
            self.assertIn("9097429057566.pdf#page=48", html)
        self.assertIn("?route=07&amp;quarter=2025-12-31", profile)
        self.assertNotIn("Jervis Inlet", (dist / "routes/08/index.html").read_text())
        self.assertRegex(home, r'app\.mjs\?v=[0-9a-f]{16}"')

    def test_reliability_page_and_routes(self):
        build(self.root)
        dist = self.root / "dist"
        url = "https://coolcode.ca/ferryrecord/reliability/"
        urls = [n.text for n in ElementTree.parse(dist / "sitemap.xml").findall(".//{*}loc")]
        self.assertEqual(urls.count(url), 1)
        self.assertIn(f'rel="canonical" href="{url}"', (dist / "reliability/index.html").read_text())
        self.assertIn('href="./reliability/"', (dist / "index.html").read_text())
        for code in json.loads((dist / "data/reliability.json").read_text())["names"]:
            self.assertIn("reliability/?route=" + code, (dist / "routes" / code / "index.html").read_text())

    def test_finance_page_index_and_route_links(self):
        build(self.root)
        dist=self.root/'dist'
        url='https://coolcode.ca/ferryrecord/route-finances/'
        urls=[n.text for n in ElementTree.parse(dist/'sitemap.xml').findall('.//{*}loc')]
        self.assertEqual(urls.count(url),1)
        page=(dist/'route-finances/index.html').read_text()
        self.assertIn('rel="canonical" href="'+url+'"',page)
        self.assertIn('../routes/08/',page)
        self.assertIn('route-finances/?route=08#compare',(dist/'routes/08/index.html').read_text())

    def test_nanaimo_planner_has_discovery_links_and_assets(self):
        build(self.root)
        dist=self.root/'dist'
        canonical='https://coolcode.ca/ferryrecord/nanaimo/'
        page=(dist/'nanaimo/index.html').read_text()
        self.assertIn(f'rel="canonical" href="{canonical}"',page)
        self.assertIn('href="./nanaimo/"',(dist/'index.html').read_text())
        for path in ('02','30','sailing-status'):
            self.assertIn('href="../../nanaimo/"',(dist/'routes'/path/'index.html').read_text())
        self.assertEqual([e.text for e in ElementTree.parse(dist/'sitemap.xml').findall('.//{*}loc')].count(canonical),1)
        for asset in ('crossing.svg','preview.png','trip.css','trip.mjs','plan.mjs','board.mjs'):
            self.assertTrue((dist/'nanaimo'/asset).is_file())
        self.assertIn("hsb-travel",page)
        for code in ('NAN-HSB','HSB-NAN','DUK-TSA','TSA-DUK'):
            self.assertIn('current-conditions/'+code,page)

    def test_url_matches_tool_id(self):
        self.edit(url="/different/")
        with self.assertRaises(ValueError): metadata(self.root)

    def test_requires_a_source_sentence_and_a_guide_note(self):
        (self.root / "README.md").write_text("# A tool")
        with self.assertRaisesRegex(ValueError, "README note"):
            metadata(self.root)
        self.edit(data_info={"mode": "local", "detail": ""})
        with self.assertRaisesRegex(ValueError, "homepage card"):
            metadata(self.root)

    def test_browser_access_is_explicit(self):
        self.edit(access="install")
        with self.assertRaisesRegex(ValueError, "immediately usable"):
            metadata(self.root)

    def test_failed_build_keeps_existing_output(self):
        build(self.root)
        existing = (self.root / "dist/index.html").read_bytes()
        self.edit(source="javascript:bad()")
        with self.assertRaises(ValueError): build(self.root)
        self.assertEqual((self.root / "dist/index.html").read_bytes(), existing)


if __name__ == "__main__": unittest.main()
