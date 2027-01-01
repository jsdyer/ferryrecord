"""Exercise the published records explorer at a project subpath in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import json
import os
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright
from browser_nanaimo import check as check_nanaimo

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / "dist", Path(temporary) / "ferryrecord")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=temporary))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN"))
                page = browser.new_page(viewport={"width": 1280, "height": 1000})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}/ferryrecord/")
                page.wait_for_function("document.querySelector('#edition').textContent.includes('UTC')")
                page.locator("#quarter").select_option("2026-06-30")
                assert "280.2" in page.inner_text("#trip-change")
                page.locator("#trip-years button",has_text="2025").click()
                assert page.input_value("#quarter")=="2025-06-30"
                page.locator("#quarter").select_option("2026-06-30")
                assert "387,857" in page.locator("#facts").inner_text()
                assert "374,200" in page.locator("#finding").inner_text()
                assert "13,657 more" in page.locator("#finding").inner_text()
                assert page.locator("#bars button.previous").get_attribute("value") == "2025-06-30"
                page.locator("#bars button.previous").press("Enter")
                assert page.locator("#quarter").input_value() == "2025-06-30"
                assert page.locator("#bars [aria-pressed=true]").count() == 1
                assert "2025-06-30" in page.locator("#history tr.chosen").inner_text()
                href = page.locator("#share").get_attribute("href")
                page.goto(href)
                page.locator("#explore").wait_for()
                assert page.locator("#route").input_value() == "08"
                assert page.locator("#quarter").input_value() == "2025-06-30"
                page.locator("#quarter").select_option("2026-06-30")
                page.locator("#route").select_option("13")
                assert "Unreported" in page.locator("#facts").inner_text()
                page.locator("#route").select_option("08")
                page.locator("#service").select_option("2")
                assert "Horseshoe Bay" in page.locator("#service-detail").inner_text()
                assert "#page=" in page.locator("#original a").first.get_attribute("href")
                with page.expect_download() as capture:
                    page.locator("#csv").click()
                download = capture.value
                assert download.suggested_filename.endswith(".csv")
                assert len(Path(download.path()).read_text().splitlines()) >= 2
                page.screenshot(path=str(screenshots / "desktop.png"), full_page=True)
                page.set_viewport_size({"width": 390, "height": 844})
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.screenshot(path=str(screenshots / "mobile.png"), full_page=True)
                root = f"http://127.0.0.1:{server.server_port}/ferryrecord/"
                page.set_viewport_size({"width": 320, "height": 800})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.goto(root + "?route=07&quarter=2025-12-31")
                page.locator("#jervis-note").wait_for()
                assert page.locator("#jervis-link").is_hidden()
                assert "721" in page.inner_text("#facts") and "75,270" in page.inner_text("#facts")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.select_option("#quarter", "2025-09-30")
                assert page.locator("#jervis-note").is_hidden()
                page.locator("#jervis-link").click()
                assert page.url.endswith("/routes/07/#jervis-note")
                assert "Jervis Inlet" in page.inner_text("#jervis-note")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.get_by_role("link", name="Explore October–December 2025 on Route 07").click()
                page.locator("#jervis-note").wait_for()
                page.select_option("#route", "08")
                assert page.locator("#jervis-note").is_hidden() and page.locator("#jervis-link").is_hidden()
                page.goto(root + "routes/13/")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                href = page.get_by_role('link', name='Compare quarters for this route').get_attribute('href')
                page.goto(root + "?" + urlsplit(href).query)
                page.locator("#explore").wait_for()
                assert page.locator("#route").input_value() == "13"
                assert "Route 13" in page.locator("#finding").inner_text()
                assert page.locator("#quarter").input_value() in page.locator("#finding").inner_text()
                assert page.locator("#finding").bounding_box()["y"] < 844
                guide = browser.new_page(java_script_enabled=False, viewport={"width": 390, "height": 844})
                guide.goto(root)
                guide.get_by_role("link", name="Check a sailing").click()
                assert guide.url.endswith("/routes/sailing-status/")
                for crossing, section in [("North Sydney, NS ↔ Port aux Basques, NL", "newfoundland"),
                                          ("Saint John, NB ↔ Digby, NS", "bay-of-fundy"),
                                          ("Tsawwassen, BC ↔ Swartz Bay, BC", "vancouver-island")]:
                    guide.get_by_role("link", name=crossing).click()
                    assert guide.url.endswith("#" + section)
                    assert guide.locator("#" + section + " h2").is_visible()
                assert guide.locator('#vancouver-island a[href$="/TSA-SWB"]').count() == 1
                assert guide.locator('#vancouver-island a[href$="/SWB-TSA"]').count() == 1
                assert guide.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                guide.get_by_role("link", name="Saskatchewan", exact=True).click()
                assert guide.locator("#riverhurst-ferry").is_visible()
                assert guide.get_by_role("link", name="Highway Hotline crossing status").count() == 1
                assert guide.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                pei = root + "routes/sailing-status/prince-edward-island/"
                guide.goto(pei)
                assert "40 minutes" in guide.locator("main").inner_text()
                page.goto(pei)
                page.get_by_label("Scheduled departure in Atlantic time").fill("11:45")
                assert page.locator(".crossing-clock dd").all_inner_texts() == ["11:05", "11:15", "13:00"]
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.goto(root + "routes/sailing-status/")
                page.get_by_label("Province", exact=True).select_option("BC")
                page.get_by_label("Terminal, crossing or highway").fill("Hullo")
                assert page.inner_text("#crossing-count") == "1 crossing"
                page.locator('#crossing-list a[href="#hullo"]').click()
                assert page.url.endswith("/routes/sailing-status/#hullo")
                assert "two one-way tickets" in page.inner_text("#hullo")
                assert page.locator('#hullo a[href="https://hullo.com/current-conditions/"]').count() == 1
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.get_by_label("Terminal, crossing or highway").fill("")
                page.get_by_label("Province", exact=True).select_option("NS")
                assert page.locator("#crossing-count").inner_text() == "3 crossings"
                page.get_by_role("button", name="Clear filters").click()
                page.get_by_label("Terminal, crossing or highway").fill("levis")
                page.get_by_role("link", name="Québec City and Lévis").click()
                assert page.url.endswith("/quebec/#quebec-levis")
                assert page.get_by_role("link", name="Québec City–Lévis schedule").is_visible()
                page.goto(root+"route-finances/?route=30&year=2026#compare")
                page.wait_for_selector("#account h3")
                assert "gain under one" in page.inner_text("#account")
                assert "$1.363M" in page.inner_text("#account") and "−$1.252M" in page.inner_text("#account")
                assert page.locator("#ranking button").count()==25
                page.select_option("#metric","ifrs")
                page.select_option("#fy","2025")
                assert "−$14.812M" in page.inner_text("#account")
                with page.expect_download() as download:
                    page.click("#csv")
                assert "regulatory_CAD" in download.value.path().read_text()
                page.select_option("#penalty-route","10")
                page.fill("#trips","2")
                years=json.loads((ROOT/"dist/data/annual.json").read_text())["years"]
                rate=years[max(years)]["penalties"]["rows"]["10"]["rate"]
                assert f"${2*rate:,}" in page.inner_text("#bill")
                page.goto(page.locator("#penalty-link").get_attribute("href"))
                page.reload()
                page.wait_for_selector("#bill strong")
                assert f"${2*rate:,}" in page.inner_text("#bill")
                page.fill("#trips","-1")
                assert "Enter 0" in page.inner_text("#bill")
                page.set_viewport_size({"width":320,"height":800})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.click("#history")
                assert page.url.endswith("/routes/10/")
                page.get_by_role("link",name="Cancellation fee schedule").click()
                page.wait_for_selector("#bill strong")
                assert page.input_value("#penalty-route")=="10"
                guide.goto(root+"route-finances/")
                assert guide.locator("#statements tbody tr").count()>=50
                page.goto(root + "nova-scotia/?route=petit-passage&year=2019")
                page.wait_for_selector("#compare")
                assert "$29.48 per vehicle (inferred)" in page.inner_text("#basis")
                assert "Tiverton :00" in page.inner_text("#pattern-lines")
                assert "East Ferry :30" in page.inner_text("#pattern-lines")
                page.select_option("#crossing","pictou-island")
                assert "Pictou Island is absent" in page.inner_text("#pattern-lines")
                page.select_option("#crossing","petit-passage")
                page.locator("#history button", has_text="2018–19").click()
                assert "$15.86 per passenger (inferred)" in page.inner_text("#basis")
                page.select_option("#period","2021")
                page.locator('#ranking [value="englishtown"]').click()
                assert "365,962" in page.inner_text("#traffic")
                assert "On demand" in page.inner_text("#pattern-lines")
                assert "328,983" in page.inner_text("#checks")
                page.select_option("#metric","vehicles")
                page.goto(page.locator("#share").get_attribute("href"))
                page.wait_for_selector("#compare")
                assert page.input_value("#crossing")=="englishtown" and page.input_value("#period")=="2021"
                assert page.input_value("#metric")=="vehicles"
                page.select_option("#crossing","tancook-island")
                page.locator("#budget-link").click()
                assert page.locator('[data-line="tancook-ferry"][open] tbody tr').count()==29
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.goto(root + "nova-scotia/?route=unknown&year=bad&metric=bad")
                page.wait_for_selector("#compare")
                assert page.input_value("#crossing")=="petit-passage" and page.input_value("#period")=="2019"
                page.set_viewport_size({"width":1280,"height":890})
                page.screenshot(path=str(screenshots / "nova-scotia.png"))
                guide.goto(root+"nova-scotia/")
                guide.click("#figures-2022 summary")
                assert guide.locator("#figures-2022 tbody tr").count()==8
                assert guide.locator("#maintenance summary").count()>=8
                assert guide.evaluate("document.documentElement.scrollWidth <= innerWidth")
                guide.goto(root + "nanaimo/")
                assert "paid for in advance" in guide.inner_text("#rules")
                guide.locator('a[href="../routes/sailing-status/#hullo"]').click()
                assert guide.url.endswith("/routes/sailing-status/#hullo")
                assert "100 Port Way" in guide.inner_text("#hullo")
                check_nanaimo(page, root, screenshots)
                page.set_viewport_size({"width":1280,"height":950})
                page.goto(root + "?route=08&quarter=2026-06-30")
                page.locator("#explore").wait_for()
                page.locator("#route-reliability").click()
                page.locator("#explorer").wait_for()
                assert "90.3%" in page.inner_text("#headline")
                assert "10 safety" in page.inner_text("#causes")
                assert "2,781 scheduled" in page.inner_text("#causes")
                assert "25–26 and 29" in page.inner_text("#links")
                assert "bcferrycommission.ca/" in page.locator("#links a").get_attribute("href")
                page.select_option("#period", "2026-09-30")
                page.locator("#explorer").wait_for()
                assert "77.1%" in page.inner_text("#headline")
                assert "20 fewer" in page.inner_text("#change")
                assert "6 Other" in page.inner_text("#causes")
                assert "route=08&quarter=2026-09-30" in page.locator("#share").get_attribute("href")
                with page.expect_download() as export:
                    page.locator("#export").click()
                assert len(Path(export.value.path()).read_text().splitlines()) == 19
                page.evaluate("window.scrollTo(0,0)")
                page.screenshot(path=str(screenshots / "reliability.png"))
                page.locator('#matrix button[aria-label^="Apr–Jun 2026"]').press("Enter")
                assert "0.5%" in page.inner_text("#headline")
                page.select_option("#route", "22")
                assert "18 direct" in page.inner_text("#causes")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.select_option("#period", "2023-12-31")
                page.select_option("#route", "13")
                assert "omits Route 13" in page.inner_text("#timing")
                page.select_option("#period", "2026-09-30")
                page.select_option("#route", "28")
                assert "arrival" in page.inner_text("#timing")
                for width in (320, 390, 1280):
                    page.set_viewport_size({"width":width,"height":844})
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if width == 320:
                        page.screenshot(path=str(screenshots / "reliability-mobile.png"))
                assert not errors, errors
                browser.close()
            print("Browser checks passed: source records, filters, CSV download and mobile layout")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
