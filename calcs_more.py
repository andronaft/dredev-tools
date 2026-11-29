"""Entry point for the hobby and trade calculator pages. build.py calls build(build module) once, before the trust
pages are written, adds HOME_CARDS to its list of calculators and SUBNAV to the category menu."""
import calcs_common
import pages_aquarium
import pages_embed
import pages_hobby
import pages_trades
import trust

HOME_CARDS = pages_trades.HOME_CARDS + pages_hobby.HOME_CARDS + pages_aquarium.HOME_CARDS + pages_embed.HOME_CARDS
app_promo = calcs_common.app_promo
# Categories for the menu under the header: (label, page).
SUBNAV = [
    ("Roofing", "roofing/roof-pitch-multiplier-chart.html"),
    ("Concrete", "concrete/concrete-slab-calculator.html"),
    ("Shifts", "shifts/"),
    ("Brewing", "brewing/mead-abv-calculator.html"),
    ("Hydroponics", "hydroponics/ec-to-ppm-converter.html"),
    ("Candles", "candles/fragrance-load-calculator.html"),
    ("Coffee", "coffee/espresso-ratio-calculator.html"),
    ("Knitting", "knitting/yarn-yardage-calculator.html"),
    ("Aquarium", "aquarium/"),
]
CHANGE = ("2026-11-13", "New", "Calculators for roofing, concrete slabs, garage floor coatings, pool chlorine and shift patterns, and for "
          "mead and cider, hydroponics, candles, espresso and knitting. Each uses the formulas of the matching Dre Dev app. "
          "Some can be embedded on other sites.")

CHANGE_CSI = ("2026-11-29", "New", "Pool CSI and LSI calculator, with the formulas of the PoolPro app. PoolPro is now on the App Store.")

CHANGE_ACID = ("2026-11-29", "New", "Muriatic acid calculator for lowering pool pH, with stabilizer and borates counted (PoolPro's buffer model).")


def build(b):
    calcs_common.init(b)
    # The methodology and the changelog (trust.py) get these calculators' rows; trust.build() runs after this.
    for row in pages_trades.METHODS + pages_hobby.METHODS + pages_aquarium.METHODS:
        if row not in trust.METHODS:
            trust.METHODS.append(row)
    if CHANGE not in trust.CHANGES:
        trust.CHANGES.insert(0, CHANGE)
    if CHANGE_CSI not in trust.CHANGES:
        trust.CHANGES.insert(0, CHANGE_CSI)
    if CHANGE_ACID not in trust.CHANGES:
        trust.CHANGES.insert(0, CHANGE_ACID)
    pages_trades.build()
    pages_hobby.build()
    pages_aquarium.build()


def build_embed():
    """The embed page. build.py calls it after its own calculators (voltage drop, lye, superheat) have registered
    their copies too."""
    pages_embed.build()
    pages_embed.link_full_pages()
