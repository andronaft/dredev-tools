"""Shared pieces for the hobby and trade calculator pages (pages_hobby.py, pages_trades.py, pages_embed.py).

Every page follows the Voltage Drop page: quick answer, calculator, tables of common cases, a worked example,
questions, author and date, and a link to the app. build.py owns the page shell, the sitemap and the home page;
this module only fills the body, so it is wired in with one call: calcs_more.build(build module).
"""
import json
import re
from html import escape as e

import guides

B = None  # the build module (shell, faq, webapp_ld, promo, image, CFG, BASE, OUT), set by init()
CHECKED = "12 November 2026"  # the day the web sources quoted on these pages were read
EMBEDS = []  # (name, title, full page path, height): calculators that also get a bare page for iframes

# Apps that have no entry in build.APPS yet. Names are the store titles (my_space/src/apps.json).
MORE_APPS = {
    "ferment": ("Ferment: Fermentation Tracker", "ferment", "ferment-app"),
    "growlab": ("GrowLab: Hydroponic Nutrients", "growlab", "growlab-app"),
    "wickcalc": ("WickCalc: Candle Calculator", "wickcalc", "wickcalc-app"),
    "dial-in": ("Dial In: Espresso Shot Log", "dial-in", "dialin-coffee-app"),
    "rowkeeper": ("RowKeeper: Row Counter", "rowkeeper", "rowcounter-app"),
    "shiftwise": ("ShiftWise: Shift Work Calendar", "shiftwise", "shift-calendar-app"),
    "levain": ("Levain: Sourdough Starter", "levain", "sourdough-app"),
    "tanklog": ("TankLog: Aquarium Log & Dosing", "tanklog", "tanklog-app"),
}
# MORE_APPS that are public: Google Play package and App Store page. Ferment on the App Store since 2026-12-18; Ferment
# and ShiftWise got Google Play production access on 2026-12-20, GrowLab, Levain and TankLog on 2026-12-21 (keep in
# step with my_space tools/sync_apps.py STORES).
MORE_STORES = {
    "ferment": {"play": "com.andrii.ferment", "appstore": "https://apps.apple.com/app/id6845753742"},
    "shiftwise": {"play": "com.andrii.shiftcal"},
    "growlab": {"play": "com.andrii.growlab"},
    "levain": {"play": "com.andrii.sourdough"},
    "tanklog": {"play": "com.andrii.tanklog"},
}
_icons = {}


def init(b):
    global B
    B = b
    EMBEDS.clear()
    _icons.clear()


def src(text, checked=CHECKED):
    """A table's source line: where the numbers come from and the day the source was read."""
    return f"Source: {text}. Checked {checked}."


def table(caption, head, rows, note=""):
    return guides.table(caption, head, rows, note)


def app_promo(key, source, pitch):
    """The app block under a calculator. Apps known to build.py get its promo(); the others link to their page
    on the developer site, which shows where the app can be installed today."""
    if key in B.APPS:
        return B.promo(key, source, pitch)
    name, slug, repo = MORE_APPS[key]
    if key not in _icons:
        _icons[key] = B.image([f"{repo}/fastlane/metadata/android/en-US/images/icon.png"], f"{key}-icon.jpg", 192)
    icon = f'<img class="icon" src="{{rel}}{_icons[key]}" alt="" width="72" height="72">' if _icons[key] else ""
    url = f'{B.CFG["developer_site"]}/apps/{slug}/'
    return f"""<section class="promo">{icon}<div>
<div class="eyebrow">The whole hobby, on your phone</div>
<h3>{e(name)}</h3>
<p>{e(pitch)} <a href="{url}">See what's inside</a>.</p>
{B.free_line(key)}
{more_store_buttons(key, source)}
{B.compare_line(key)}
</div></section>"""


def more_store_buttons(key, source):
    """Store links of a MORE_APPS app that is public (MORE_STORES). The others are in a closed test on Google Play,
    whose public store page is a 404, so they get a plain "Coming to Google Play" with no link."""
    s = MORE_STORES.get(key, {})
    btns = []
    if s.get("appstore"):
        btns.append(f'<a class="btn" href="{s["appstore"]}">Download on the App Store</a>')
    if s.get("play"):
        ref = f"utm_source%3Ddredev-tools%26utm_campaign%3D{source}"
        btns.append(f'<a class="btn" href="https://play.google.com/store/apps/details?id={s["play"]}&referrer={ref}">Get it on Google Play</a>')
    else:
        btns.append('<span class="btn off">Coming to Google Play</span>')
    return f'<div class="btns">{"".join(btns)}</div>'


def related(title, links):
    """Links to sibling pages: [(path, label)]."""
    chips = "".join(f'<a href="{{rel}}{p}">{e(label)}</a>' for p, label in links)
    return f'<section><h2>{e(title)}</h2><div class="chips">{chips}</div></section>'


CSS = '<link rel="stylesheet" href="{rel}assets/calc-more.css">'


def scripts(data=None):
    d = f"<script>window.CALC_DATA = {json.dumps(data, separators=(',', ':'))};</script>" if data is not None else ""
    return d + '<script src="{rel}assets/calc-more.js"></script>'


def page(path, title, desc, crumb, eyebrow, h1, lead, answer, parts, faq_items, theme, app=None, calc=None, form="", result="",
         guide_h2="Charts and worked example", note="", data=None, extra="", embed=None, ld=None, extra_ld=(), checked=CHECKED):
    """One page in the Voltage Drop pattern. [parts] are guides.table() / guides.example() blocks; [app] is
    (key, utm source, pitch); [embed] is (name, iframe height) for calculators offered on the embed page;
    [ld] adds JSON-LD objects (a Dataset) after the page's own."""
    faq_html, faq_ld = B.faq(faq_items)
    card = f'<div class="calc card"><div class="fields">{form}</div><div class="result" aria-live="polite">{result}</div></div>' if calc else ""
    body = f"""
{CSS}
<div class="crumbs"><a href="{{rel}}index.html">Tools</a> › {crumb}</div>
<div class="hero"><div class="eyebrow">{eyebrow}</div><h1>{h1}</h1><p class="lead">{lead}</p>{guides.answer(answer)}</div>
{card}
{note}
{guide(guide_h2, parts, checked)}
{extra}
{app_promo(*app) if app else ""}
{faq_html}
"""
    plain_h1 = re.sub("<[^>]+>", "", h1)
    B.shell(path, title, desc, body, theme, calc,
            ([B.webapp_ld(plain_h1, path, desc), faq_ld] if calc else [article_ld(plain_h1, path, desc), faq_ld]) + (ld or []) + list(extra_ld),
            scripts(data) if calc else "")
    if embed and calc:
        name, height = embed
        embed_page(name, plain_h1, path, theme, calc, card, data)
        EMBEDS.append((name, plain_h1, path, height))


def guide(h2, parts, checked=CHECKED):
    """The charts section with the author line. These calculators are not in the site's checked examples
    (verification.json covers calc.js), so the line says what was checked: the apps' control values and the sources."""
    by = (f'<p class="note byline">Made and checked by <a href="{guides.ABOUT}">{guides.AUTHOR}</a>. The source of each table is named under it; '
          f'assumptions and limits are in the <a href="{{rel}}methodology.html">methodology</a>. The formulas are the same as in the matching '
          f'{e(B.CFG["brand"])} app and are tested against its control values. Web sources were read on {checked}.</p>')
    return f'<section class="guide"><h2>{h2}</h2>{"".join(parts)}{by}</section>'


def article_ld(name, path, desc):
    """Reference pages without a live calculator (charts): an Article with the same author and date."""
    ld = B.webapp_ld(name, path, desc)
    return {"@context": "https://schema.org", "@type": "Article", "headline": name, "url": ld["url"], "description": desc,
            "author": ld["author"], "publisher": ld["publisher"], "dateModified": ld["dateModified"]}


def embed_page(name, title, full_path, theme, calc, card, data, page_scripts=None, lang="en", sub="", head=""):
    """A bare copy of a calculator for iframes on other sites: no header, footer or analytics, a credit line
    with the brand name only, noindex and a canonical link to the full page. Not in the sitemap.
    [page_scripts] replaces calc-more.js for the calculators that run on calc.js ("{rel}" is the site root).
    [sub] is a folder under embed/ ("uk/" for the Ukrainian copies); [head] adds stylesheets."""
    full = f"{B.BASE}/{full_path}"
    rel = "../" * (1 + sub.count("/"))
    credit = "Калькулятор:" if lang == "uk" else "Powered by"
    doc = f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="{full}">
<base target="_blank">
<link rel="stylesheet" href="{rel}assets/style.css">
<link rel="stylesheet" href="{rel}assets/calc-more.css">
{head.replace("{rel}", rel)}</head>
<body class="{theme} embed" data-calc="{calc}">
<main class="wrap">
<h1 class="embed-title">{e(title)}</h1>
{card}
<p class="powered">{credit} <a href="{full}" target="_blank" rel="noopener">{e(B.CFG["brand"])} Tools</a></p>
</main>
<script src="{rel}assets/a11y.js" defer></script>
{(page_scripts or scripts(data)).replace("{rel}", rel)}
</body>
</html>
"""
    dest = B.OUT / "embed" / f"{sub}{name}.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(B.even_headings(doc))


def embed_copy(name, height, title, full_path, theme, calc, card, page_scripts):
    """An embed copy of a calculator that is not built with page() (calc.js: voltage drop, lye, superheat)."""
    embed_page(name, title, full_path, theme, calc, card, None, page_scripts)
    EMBEDS.append((name, title, full_path, height))


def n(x, d=0):
    return guides.fmt(x, d)


def trim(x, d=2):
    """1.50 → 1.5, 2.00 → 2."""
    return f"{x:,.{d}f}".rstrip("0").rstrip(".")
