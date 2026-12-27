"""Checks of the site shell: store buttons, clean links, structured data, lastmod, and the built site/ itself.

    python3 build.py && python3 -m unittest discover tests -v
"""
import copy
import json
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import urljoin

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402

SITE = HERE / "site"
# embed/<name>.html and embed/uk/<name>.html are bare calculators for iframes on other sites (pages_embed.py): no shell, noindex, not in the sitemap.
PAGES = sorted(p for p in SITE.rglob("*.html")
               if p.name != "404.html" and not ("embed" in p.relative_to(SITE).parts[:-1] and p.name != "index.html"))


def rel(p):
    return p.relative_to(SITE).as_posix()


def graph(text):
    """The shared @graph of a page: {type: node}."""
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
        data = json.loads(raw)
        if "@graph" in data:
            return {n["@type"]: n for n in data["@graph"]}
    return {}


class StoreButtons(unittest.TestCase):
    """config.json decides what the app button says: a store link once the app is live, "Coming to Google Play" before."""

    def setUp(self):
        self.saved = copy.deepcopy(build.CFG["apps"]["hvac-charge"])
        # HVAC Charge is live on Google Play in config.json now; these tests need it in a closed test.
        build.CFG["apps"]["hvac-charge"].update(google_play_live=False, app_store_url="", status="testing")

    def tearDown(self):
        build.CFG["apps"]["hvac-charge"] = self.saved

    def test_closed_test_says_coming_to_google_play(self):
        # A closed test's public store page is a 404: no store link, no tester sign-up, an honest state instead.
        html = build.store_buttons("hvac-charge", "t")
        self.assertIn('<span class="btn off">Coming to Google Play</span>', html)
        self.assertNotIn("play.google.com/store", html)
        self.assertNotIn("Become a tester", html)
        self.assertNotIn("forms.gle", html)

    def test_apps_in_closed_test_have_no_store_link(self):
        # Fastwise is not marked live on Google Play in config.json: no store link for it. (SlabCalc got
        # Google Play production on 2026-12-21, see test_play_production_2026_12_20.)
        for key in ("fastwise",):
            self.assertFalse(build.CFG["apps"][key]["google_play_live"], key)
            html = build.store_buttons(key, "t")
            self.assertNotIn("play.google.com/store", html, key)
            self.assertIn("Coming to Google Play", html, key)

    def test_play_production_2026_12_20(self):
        # SlabCalc, and the hobby blocks of Ferment and ShiftWise, link to Google Play.
        html = build.store_buttons("slabcalc", "t")
        self.assertIn(f'details?id={build.CFG["apps"]["slabcalc"]["package"]}', html)
        self.assertNotIn("Coming to Google Play", html)
        # Water Buddy: Google still reviews its first production release (its Play page is 404), only the App Store so far.
        html = build.store_buttons("water-buddy", "t")
        self.assertIn("apps.apple.com/app/id6830185492", html)
        self.assertNotIn("play.google.com/store", html)
        import calcs_common
        for key, pkg in (("ferment", "com.andrii.ferment"), ("shiftwise", "com.andrii.shiftcal"),
                         ("growlab", "com.andrii.growlab"), ("levain", "com.andrii.sourdough"),
                         ("tanklog", "com.andrii.tanklog")):
            html = calcs_common.more_store_buttons(key, "t")
            self.assertIn(f"details?id={pkg}&", html, key)
            self.assertNotIn("Coming to Google Play", html, key)
        self.assertIn("apps.apple.com/app/id6845753742", calcs_common.more_store_buttons("ferment", "t"))
        self.assertIn("Coming to Google Play", calcs_common.more_store_buttons("wickcalc", "t"))

    def test_google_play_live_switches_to_the_store_link(self):
        build.CFG["apps"]["hvac-charge"]["google_play_live"] = True
        html = build.store_buttons("hvac-charge", "pt-r-454b")
        self.assertIn("Get it on Google Play", html)
        self.assertIn("https://play.google.com/store/apps/details?id=com.andrii.hvaccharge", html)
        self.assertIn("utm_campaign%3Dpt-r-454b", html)
        self.assertNotIn("Become a tester", html)
        self.assertNotIn("Coming to Google Play", html)

    def test_app_store_url_adds_the_app_store_button(self):
        build.CFG["apps"]["hvac-charge"]["app_store_url"] = "https://apps.apple.com/app/id123456789"
        html = build.store_buttons("hvac-charge", "t")
        self.assertIn('href="https://apps.apple.com/app/id123456789">Download on the App Store', html)
        self.assertIn("Coming to Google Play", html)  # on the App Store, not on Google Play yet
        self.assertNotIn("Become a tester", html)

    def test_compare_line_links_to_existing_kinds(self):
        self.assertEqual(set(build.APP_COMPARE), set(build.COMPARE_KIND))
        html = (SITE / "hvac/superheat-subcooling-calculator.html").read_text()
        self.assertIn('/apps/compare/superheat-calculator-apps-iphone/">superheat calculator apps for iPhone</a>', html)
        self.assertEqual(build.compare_line("slabcalc"), "")

    def test_live_app_on_the_site(self):
        # Electrician Calc is on the App Store in config.json today: its calculator pages must link there.
        html = (SITE / "electrical/voltage-drop-calculator.html").read_text()
        self.assertIn(build.CFG["apps"]["electrician-calc"]["app_store_url"], html)


class Shell(unittest.TestCase):
    def test_index_links_are_rewritten(self):
        self.assertEqual(build.clean_links('<a href="../index.html">x</a>'), '<a href="../">x</a>')
        self.assertEqual(build.clean_links('<a href="index.html#apps">x</a>'), '<a href="./#apps">x</a>')
        self.assertEqual(build.clean_links('<a href="../hvac/pt-chart/index.html">x</a>'), '<a href="../hvac/pt-chart/">x</a>')
        self.assertEqual(build.clean_links('<a href="https://example.com/index.html">x</a>'), '<a href="https://example.com/index.html">x</a>')
        self.assertEqual(build.clean_links('<a href="reindex.html">x</a>'), '<a href="reindex.html">x</a>')

    def test_breadcrumbs_follow_the_visible_crumbs(self):
        body = '<div class="crumbs"><a href="../">Tools</a> › <a href="../hvac/x.html">HVAC</a> › PT charts</div><h1>R-32 PT <b>Chart</b></h1>'
        ld = build.breadcrumb_ld("hvac/pt-chart/r-32.html", f"{build.BASE}/hvac/pt-chart/r-32.html", body.replace("../", "../../"), "t")
        got = [(i["position"], i["name"], i["item"]) for i in ld["itemListElement"]]
        self.assertEqual(got, [
            (1, "Home", "https://zhukovskyi.space/"),
            (2, "Free tools", "https://zhukovskyi.space/calculators/"),
            (3, "HVAC", "https://zhukovskyi.space/calculators/hvac/x.html"),
            (4, "R-32 PT Chart", "https://zhukovskyi.space/calculators/hvac/pt-chart/r-32.html")])

    def test_app_block_moves_up_before_the_reference_part(self):
        body = ('<div class="hero">h</div><div class="calc card">c</div><section class="guide">g</section>'
                '<!-- app:x --><section class="promo">p</section><section class="faq">f</section>')
        out = build.lift_promo(body)
        self.assertLess(out.index('<!-- app:x --><section class="promo">'), out.index('<section class="guide">'))
        self.assertGreater(out.index('<section class="promo">'), out.index('<div class="calc card">'))
        self.assertEqual(out.count('class="promo"'), 1)
        # Never down: a block already above the reference part stays where it is.
        self.assertEqual(build.lift_promo(out), out)
        # A hub with only lists of links: after the first list.
        hub = ('<div class="hero">h</div><section>a</section><section>b</section><section>c</section>'
               '<section class="promo">p</section>')
        self.assertEqual(build.lift_promo(hub), '<div class="hero">h</div><section>a</section><section class="promo">p</section>\n'
                                                '<section>b</section><section>c</section>')

    def test_free_line_only_for_apps_with_a_checked_line(self):
        self.assertIn("<b>Free here:</b>", build.free_line("hvac-charge"))
        self.assertIn("all refrigerants", build.free_line("hvac-charge"))  # the web calculators stay free in full
        self.assertEqual(build.free_line("no-such-app"), "")

    def test_lastmod_moves_only_when_the_content_changes(self):
        saved, today = copy.deepcopy(build.LASTMOD), build.TODAY
        try:
            url = "https://example.test/page.html"
            build.TODAY = "2026-01-01"
            self.assertEqual(build.lastmod(url, "title", "body"), "2026-01-01")
            build.TODAY = "2026-02-02"
            self.assertEqual(build.lastmod(url, "title", "body"), "2026-01-01")   # same content, a later build
            self.assertEqual(build.lastmod(url, "title", "body!"), "2026-02-02")  # the text changed
        finally:
            build.LASTMOD.clear()
            build.LASTMOD.update(saved)
            build.TODAY = today
            build.page_dates.pop("https://example.test/page.html", None)


class BuiltSite(unittest.TestCase):
    """Reads site/ as built by `python3 build.py`."""

    @classmethod
    def setUpClass(cls):
        cls.html = {rel(p): p.read_text() for p in PAGES}

    def test_titles_and_descriptions_fit_search_results(self):
        import html as h
        for name, text in self.html.items():
            title = h.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
            self.assertLessEqual(len(title), build.TITLE_MAX, f"{name}: {title}")
            m = re.search(r'<meta name="description" content="([^"]*)"', text)
            if m:
                self.assertLessEqual(len(h.unescape(m.group(1))), build.DESC_MAX, name)

    def test_fit_desc_keeps_whole_sentences(self):
        self.assertEqual(build.fit_desc("A" * 100 + ". " + "B" * 100 + "."), "A" * 100 + ".")
        long = "Free chart for " + ", ".join(f"item {i}" for i in range(40))
        out = build.fit_desc(long)
        self.assertLessEqual(len(out), build.DESC_MAX)
        self.assertTrue(out.endswith("…") and not out.endswith(",…"))

    def test_no_links_to_index_html(self):
        bad = [f"{name}: {m}" for name, text in self.html.items() for m in re.findall(r'href="[^"]*index\.html[^"]*"', text)]
        self.assertEqual(bad, [])

    def test_internal_links_resolve(self):
        missing = []
        for name, text in self.html.items():
            page = f"{build.BASE}/{name}"
            for href in re.findall(r'(?:href|src)="([^"]+)"', text):
                if href.startswith(("mailto:", "data:", "#", "tel:")):
                    continue
                target = urljoin(page, href).split("#")[0].split("?")[0]
                if not target.startswith(build.BASE + "/"):
                    continue
                path = SITE / target[len(build.BASE) + 1:]
                if not (path.is_file() or (path / "index.html").is_file()):
                    missing.append(f"{name} -> {href}")
        self.assertEqual(missing, [])

    def test_every_page_has_the_shared_head_and_graph(self):
        for name, text in self.html.items():
            with self.subTest(page=name):
                self.assertEqual(len(re.findall(r'<link rel="canonical"', text)), 1)
                self.assertIn(f'<meta property="og:image" content="{build.BASE}/assets/og.jpg">', text)
                self.assertIn('<meta name="twitter:card" content="summary_large_image">', text)
                g = graph(text)
                self.assertEqual(g["Organization"]["@id"], "https://zhukovskyi.space/#dredev")
                self.assertEqual(g["Person"]["@id"], "https://zhukovskyi.space/#person")
                crumbs = g["BreadcrumbList"]["itemListElement"]
                self.assertEqual([c["position"] for c in crumbs], list(range(1, len(crumbs) + 1)))
                self.assertRegex((g.get("WebPage") or g["CollectionPage"])["dateModified"], r"^\d{4}-\d\d-\d\d$")
                self.assertNotIn(build.LASTMOD_TOKEN, text)
        self.assertTrue((SITE / "assets/og.jpg").is_file())

    def test_index_pages_carry_the_full_publisher_record(self):
        for name in ("index.html", "hvac/pt-chart/index.html"):
            org = graph(self.html[name])["Organization"]
            self.assertEqual(org["sameAs"], build.CFG["same_as"])
            self.assertEqual(org["founder"], {"@id": "https://zhukovskyi.space/#person"})

    def test_calculator_pages_have_one_disclaimer_and_the_trust_links(self):
        for name, text in self.html.items():
            with self.subTest(page=name):
                plain = name in {"index.html", *build.TRUST_PAGES} or 'data-calc="xmas"' in text
                self.assertEqual(text.count('class="note disclaimer"'), 0 if plain else 1)
                self.assertIn("Знайшли помилку? Напишіть мені" if '<html lang="uk">' in text else "Found an error? Tell me", text)
                for page in build.TRUST_PAGES - {name}:
                    self.assertRegex(text, rf'href="(\.\./)*{page}"')
                self.assertIn('href="https://zhukovskyi.space/about/"', text)
                self.assertIn('href="https://zhukovskyi.space/privacy/"', text)

    def test_app_banner_only_where_an_app_store_app_is_promoted(self):
        with_banner = {name for name, text in self.html.items() if 'name="apple-itunes-app"' in text}
        for name in with_banner:  # the banner's app is the App Store app the page promotes
            app_id = re.search(r'app-id=(\d+)', self.html[name]).group(1)
            app = {"6830185126": "electrician-calc", "6834753626": "poolpro", "6839606272": "hvac-charge",
                   "6842673420": "lye-calc", "6834753255": "roofcalc"}[app_id]
            self.assertIn(f"<!-- app:{app} -->", self.html[name])
        self.assertIn("pool/csi-calculator.html", with_banner)
        self.assertIn("pool/muriatic-acid-calculator.html", with_banner)
        self.assertIn("electrical/voltage-drop-calculator.html", with_banner)
        self.assertIn("hvac/superheat-subcooling-calculator.html", with_banner)
        self.assertNotIn("index.html", with_banner)

    def test_no_app_pages_and_old_addresses_forward(self):
        self.assertFalse((SITE / "apps").exists())
        stub = (HERE / "docs/apps/hvac-charge.html").read_text()
        self.assertIn('<link rel="canonical" href="https://zhukovskyi.space/apps/hvac-charge/">', stub)
        stub = (HERE / "docs/apps/leben-in-deutschland.html").read_text()
        self.assertIn('<link rel="canonical" href="https://zhukovskyi.space/apps/lid-test/uk/">', stub)

    def test_sitemap_lists_every_page_with_its_own_lastmod(self):
        xml = (SITE / "sitemap.xml").read_text()
        entries = dict(re.findall(r"<url><loc>([^<]+)</loc><lastmod>(\d{4}-\d\d-\d\d)</lastmod></url>", xml))
        want = {f"{build.BASE}/{name}".replace("/index.html", "/") for name in self.html}
        self.assertEqual(set(entries), want)
        stored = json.loads((HERE / "lastmod.json").read_text())
        self.assertEqual(entries, {u: v["date"] for u, v in stored.items()})

    def test_robots_names_the_search_bots(self):
        robots = (SITE / "robots.txt").read_text()
        for bot in ("OAI-SearchBot", "Claude-SearchBot", "PerplexityBot", "Bingbot"):
            self.assertIn(f"User-agent: {bot}\n", robots)
        self.assertNotIn("Disallow", robots)

    def test_lye_calculator_has_its_oils(self):
        oils = json.loads(re.search(r"window\.OILS = (\[.*?\]);", self.html["soap/lye-calculator.html"]).group(1))
        self.assertEqual(len(oils), len(build.LYE_OILS))


if __name__ == "__main__":
    unittest.main()


class AssetVersions(unittest.TestCase):
    """Scripts and styles are asked for with the hash of their content, so a cached old calc.js never runs on a new page."""

    def test_every_asset_reference_carries_its_content_hash(self):
        import hashlib
        refs = 0
        for f in SITE.rglob("*.html"):
            text = f.read_text()
            self.assertIsNone(re.search(r'(?:src|href)="(?:\.\./)*assets/[\w.-]+\.(?:js|css)"', text), f"unversioned asset in {f}")
            for name, v in re.findall(r'(?:src|href)="(?:\.\./)*assets/([\w.-]+\.(?:js|css))\?v=([0-9a-f]+)"', text):
                self.assertEqual(v, hashlib.sha256((SITE / "assets" / name).read_bytes()).hexdigest()[:8], f"{f}: {name}")
                refs += 1
        self.assertGreater(refs, 200)
