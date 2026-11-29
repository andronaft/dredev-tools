"""Trade calculator pages: roofing (RoofCalc), shift patterns (ShiftWise), garage floor coating (CoatCalc),
concrete slabs (SlabCalc) and pool chlorine (PoolPro). Slab sizes and pool volumes are rows of one table on one page
each, not pages of their own: a row's link loads that size into the calculator. Formulas are in calc_math.py; presets the apps own
(coating products, garage sizes) are read from their Dart sources at build time.
"""
import csv
import os
import re
from datetime import date, timedelta

import calc_math as m
import calcs_common as c
import guides
import opendata
from calcs_common import n, src, table, trim
from pages_hobby import inp, rows, seg

SLABS = [(10, 10), (10, 12), (10, 20), (12, 12), (12, 16), (12, 20), (12, 24), (14, 20), (16, 16), (16, 20), (16, 24), (18, 20),
         (20, 20), (20, 24), (20, 30), (20, 40), (24, 24), (24, 30), (24, 36), (24, 40), (30, 30), (30, 40), (30, 50), (30, 60),
         (40, 40), (40, 50), (40, 60), (40, 80), (50, 100), (60, 100)]
POOL_VOLUMES = [5000, 7500, 10000, 15000, 20000, 25000, 30000, 40000]
SLAB_PAGE = "concrete/concrete-slab-calculator.html"
REBAR_PAGE = "concrete/rebar-size-chart.html"

HOME_CARDS = [
    ("roofing/roof-pitch-multiplier-chart.html", "Roofing", "Roof pitch multiplier chart", "Slope factors for 1/12 to 12/12, with roof area and squares.", "t-roof"),
    ("roofing/shingle-bundles-calculator.html", "Roofing", "Shingle bundles calculator", "Squares and bundles from the footprint and pitch.", "t-roof"),
    (SLAB_PAGE, "Concrete", "Concrete slab calculator", f"Yards, bags and rebar, with a table of {len(SLABS)} common slab sizes.", "t-slab"),
    (REBAR_PAGE, "Concrete", "Rebar size chart", "US #3–#18, metric Ø6–Ø40 and Canadian 10M–55M: diameter, area, weight.", "t-slab"),
    ("coating/garage-floor-epoxy-calculator.html", "Coatings", "Garage floor epoxy calculator", "Gallons and kits for a 1, 2 or 3 car garage by system.", "t-coat"),
    ("pool/how-much-chlorine-to-add.html", "Pool", "How much chlorine to add", "Liquid chlorine, cal-hypo or trichlor for your pool's gallons.", "t-pool"),
    ("pool/muriatic-acid-calculator.html", "Pool", "Muriatic acid calculator", "How much acid lowers your pool's pH.", "t-pool"),
    ("pool/csi-calculator.html", "Pool", "Pool CSI and LSI calculator", "Is the water corrosive, balanced or scaling?", "t-pool"),
    ("shifts/index.html", "Shifts", "Shift pattern calendars", "4 on 4 off, 2-2-3, DuPont and more: calendar, hours and days off.", "t-lid"),
]


def sel(i, label, options, small="", full=False):
    opts = "".join(f'<option value="{v}"{" selected" if d else ""}>{t}</option>' for v, t, d in options)
    sm = f" <small>{small}</small>" if small else ""
    return f'<div{" class=full" if full else ""}><label for="{i}">{label}{sm}</label><select id="{i}">{opts}</select></div>'


# ---------- RoofCalc ----------

ROOF_PITCH = "Measure from the ground, get the squares and every material, and send a PDF quote before you leave the driveway."
OC = ('<a href="https://www.owenscorning.com/roofing/tools/diy-roofing">Owens Corning, roofing basics for homeowners</a>: three bundles make one roofing square')
ROOF_NOTE = '<p class="note">Area of a roof whose planes share one pitch = footprint (with overhangs) × slope factor. Check the bundle wrapper: coverage per bundle differs between products.</p>'


def roof_form(length, width):
    pitches = [(r, f"{r}/12", r == 6) for r in range(1, 13)]
    return (inp("rlen", "Footprint length", "(ft, with overhangs)", str(length)) + inp("rwid", "Footprint width", "(ft, with overhangs)", str(width))
            + sel("rpitch", "Pitch", pitches) + sel("rwaste", "Waste", [(10, "10 % · simple gable", True), (15, "15 % · hip roof", False), (20, "20 % · cut-up roof", False)]))


ROOF_RESULT = rows("r-sq", "Roof size", [("r-area", "Roof area"), ("r-plan", "Footprint"), ("r-factor", "Slope factor"),
                                         ("r-bundles", "Shingles, 3 bundles per square, with waste")]) + '<div id="r-note" class="verdict"></div>'


def build_pitch():
    t1 = table("Roof pitch multiplier chart, 1/12 to 12/12", ["Pitch", "Angle", "Slope factor (area, rafter)", "Hip / valley factor", "Grade"],
               [[f"{r}/12", f"{m.pitch_degrees(r):.1f}°", f"{m.pitch_factor(r):.3f}", f"{m.hip_factor(r):.3f}", f"{r / 12 * 100:.0f} %"] for r in range(1, 13)],
               "Exact geometry: slope factor = √(12² + rise²) ÷ 12, hip and valley factor = √(2 × 12² + rise²) ÷ 12, angle = atan(rise ÷ 12). "
               "The same factors are in the RoofCalc app.")
    foot = [1000, 1500, 2000, 2500, 3000]
    t2 = table("Roof area by footprint and pitch", ["Pitch"] + [f"{n(f)} sq ft footprint" for f in foot],
               [[f"{r}/12"] + [f"{n(f * m.pitch_factor(r))} sq ft" for f in foot] for r in (3, 4, 5, 6, 7, 8, 9, 10, 12)],
               "Footprint is the area under the roof seen from above, overhangs included. Divide by 100 for squares.")
    area, sq, bundles = m.roof(2000, 6)
    ex = guides.example("a 50 × 40 ft footprint at 6/12", [
        "Footprint with overhangs: 50 × 40 = 2,000 sq ft.",
        f"Slope factor for 6/12: √(144 + 36) ÷ 12 = {m.pitch_factor(6):.3f}. Roof area: 2,000 × {m.pitch_factor(6):.3f} = {n(area)} sq ft.",
        f"Squares: {n(area)} ÷ 100 = {sq:.1f}. With 10 % waste at 3 bundles per square: {bundles} bundles.",
        f"A hip on the same roof runs {m.hip_factor(6):.1f} ft for every foot of run, so a hip over a 20 ft run is {20 * m.hip_factor(6):.0f} ft long.",
    ], f"Result: {n(area)} sq ft of roof, {sq:.1f} squares, {bundles} bundles of shingles.")
    answer = (f"multiply the footprint by the slope factor: {m.pitch_factor(4):.3f} for 4/12, {m.pitch_factor(6):.3f} for 6/12, {m.pitch_factor(8):.3f} for 8/12, "
              f"{m.pitch_factor(10):.3f} for 10/12 and {m.pitch_factor(12):.3f} for 12/12. A 2,000 sq ft footprint at 6/12 is {n(area)} sq ft of roof, or {sq:.1f} squares.")
    c.page(
        "roofing/roof-pitch-multiplier-chart.html", "Roof Pitch Multiplier Chart (1/12 to 12/12) and Calculator | Free",
        "Roof pitch multiplier chart for 1/12 to 12/12: slope factor, hip and valley factor, angle and grade, with a calculator for roof area, squares and bundles.",
        "Roofing", "Free roofing tool", "Roof pitch multiplier chart",
        "Slope factors for every pitch from 1/12 to 12/12, and a calculator that turns a footprint into roof area, squares and bundles.",
        answer, [t1, t2, ex], [
            ("What is the roof pitch multiplier for a 6/12 roof?",
             f"{m.pitch_factor(6):.3f}. Multiply the footprint area or the horizontal run by it to get the sloped area or the rafter length. The angle is {m.pitch_degrees(6):.1f}°."),
            ("How do I calculate a roof pitch multiplier?",
             "Slope factor = √(12² + rise²) ÷ 12. For 8/12: √(144 + 64) ÷ 12 = 1.202."),
            ("What is the hip and valley factor?",
             f"The length of a hip or valley per foot of common run when both planes have the same pitch: √(288 + rise²) ÷ 12. For 6/12 it is {m.hip_factor(6):.3f}, for 12/12 {m.hip_factor(12):.3f}."),
            ("Does the multiplier work for hip roofs?",
             "Yes, for the area. As long as every plane has the same pitch, roof area = footprint × slope factor, whether the roof is a gable or a hip. "
             "Hips and cut-up roofs need more waste for the cuts."),
            ("How do I measure the pitch?",
             "Hold a level horizontally against the roof or a rafter, mark 12 in along it and measure straight down to the roof. That drop in inches is the rise per 12."),
        ], "t-roof", ("roofcalc", "pitch-chart", ROOF_PITCH), "roof", roof_form(50, 40), ROOF_RESULT, "Pitch charts and worked example", ROOF_NOTE,
        extra=c.related("More roofing tools", [("roofing/shingle-bundles-calculator.html", "Shingle bundles calculator")]),
        embed=("roof-pitch", 660), extra_ld=[opendata.dataset_ld("roof-pitch-multipliers", opendata.ROOF_LD)])


def build_bundles():
    areas = [1000, 1500, 2000, 2500, 3000, 3500]

    def b(area, waste):
        return str(m.ceil_count(area * (1 + waste) / m.BUNDLE_SQFT))

    t1 = table("Squares and bundles by roof area", ["Roof area", "Squares", "Bundles, no waste", "With 10 % waste", "With 15 %", "With 20 %"],
               [[f"{n(a)} sq ft", f"{a / 100:g}", b(a, 0), b(a, 0.10), b(a, 0.15), b(a, 0.20)] for a in areas],
               src(f"one square is 100 sq ft of roof and standard shingles come 3 bundles to the square ({OC}). "
                   "Some heavier shingles are packed differently, so read the wrapper"))
    t2 = table("A 2,000 sq ft footprint by pitch", ["Pitch", "Roof area", "Squares", "Bundles with 10 % waste"],
               [[f"{r}/12", f"{n(m.roof(2000, r)[0])} sq ft", f"{m.roof(2000, r)[1]:.1f}", str(m.roof(2000, r)[2])] for r in (3, 4, 5, 6, 7, 8, 9, 10, 12)],
               "A \"2,000 sq ft house\" is floor area, not roof area: the roof covers the footprint plus overhangs and is larger the steeper it is.")
    area, sq, bundles = m.roof(2000, 6)
    ex = guides.example("how many squares in a 2,000 sq ft roof", [
        "If 2,000 sq ft is the measured roof surface: 2,000 ÷ 100 = 20 squares, 60 bundles before waste, 66 with 10 %.",
        f"If 2,000 sq ft is the footprint under a 6/12 roof: 2,000 × {m.pitch_factor(6):.3f} = {n(area)} sq ft, or {sq:.1f} squares.",
        f"Bundles with 10 % waste: {n(area)} × 1.10 ÷ 33.3 sq ft per bundle = {bundles}.",
    ], f"Result: 20 squares for 2,000 sq ft of roof surface; {sq:.1f} squares and {bundles} bundles for a 2,000 sq ft footprint at 6/12.")
    answer = (f"one roofing square is 100 sq ft and takes 3 bundles of standard shingles. A 2,000 sq ft roof surface is 20 squares, 60 bundles plus waste. "
              f"A 2,000 sq ft footprint at 6/12 is {sq:.1f} squares, about {bundles} bundles with 10 % waste.")
    c.page(
        "roofing/shingle-bundles-calculator.html", "How Many Bundles of Shingles per Square? Roofing Squares Calculator | Free",
        "Free roofing calculator: squares and bundles of shingles from the footprint and pitch, with waste. How many squares in a 2,000 sq ft roof, by pitch.",
        "Roofing", "Free roofing tool", "Shingle bundles and squares calculator",
        "Roofing squares and bundles of shingles from the footprint and the pitch, with waste for gable, hip and cut-up roofs.",
        answer, [t1, t2, ex], [
            ("How many bundles of shingles are in a square?",
             "Three, for standard three-tab and laminated architectural shingles: each bundle covers about 33.3 sq ft. "
             "Coverage per bundle is printed on the wrapper, and some heavier products are packed differently."),
            ("How many squares is a 2,000 sq ft roof?",
             f"20 squares if 2,000 sq ft is the roof surface. If it is the footprint of the house, the roof is larger: {m.roof(2000, 4)[1]:.1f} squares at 4/12, "
             f"{m.roof(2000, 6)[1]:.1f} at 6/12 and {m.roof(2000, 8)[1]:.1f} at 8/12, before overhangs you have not counted."),
            ("How many bundles do I need for 1,500 sq ft?",
             f"45 bundles for 15 squares with no waste, {b(1500, 0.10)} with 10 % and {b(1500, 0.15)} with 15 %."),
            ("How much waste should I add?",
             "RoofCalc starts from 10 % for a simple gable, 15 % for a hip roof and 20 % for a cut-up roof with valleys and dormers. "
             "Manufacturers do not publish one figure, so adjust it to the roof and your own experience."),
            ("Does this include starter and ridge cap?",
             "No. Starter strip, hip and ridge cap, underlayment, drip edge and nails are counted separately from the field shingles. The RoofCalc app works them out from the same measurements."),
        ], "t-roof", ("roofcalc", "bundles", ROOF_PITCH), "roof", roof_form(50, 40), ROOF_RESULT, "Bundle charts and worked example", ROOF_NOTE,
        extra=c.related("More roofing tools", [("roofing/roof-pitch-multiplier-chart.html", "Roof pitch multiplier chart")]))


# ---------- ShiftWise ----------

SHIFT_PITCH = ("Pick your pattern, tap today's day, and every shift for years ahead falls into place, with a pay estimate, swaps, reminders and a widget. No ads.")
NAMES = {"D": "Day", "N": "Night", "M": "Morning", "A": "Afternoon", "X": "Night", "T": "Day", "O": "Off"}
WIKI = '<a href="https://en.wikipedia.org/wiki/Shift_plan">Wikipedia, "Shift plan"</a>'
SOON = "https://soon.works/shift-patterns"
YEAR = 2027
# key: (file, name, h1 lead-in, hours per shift, where the day-by-day sequence was read, one-line description)
SHIFTS = {
    "4on4off": ("4-on-4-off", "4 on 4 off", 12, f"{WIKI}: four 12-hour shifts, then four days off, a 42-hour average week",
                "Four 12-hour shifts, then four days off. Many rotas alternate a block of days with a block of nights, which makes the full cycle 16 days."),
    "pitman": ("2-2-3-pitman", "2-2-3 (Pitman)", 12, f'<a href="{SOON}/pitman">Soon, Pitman shift pattern</a>: work 2, off 2, work 3, off 2, work 2, off 3',
               "Two on, two off, three on, two off, two on, three off: 12-hour shifts over 14 days. When the cycle starts on a Monday, every other weekend is a three-day break."),
    "dupont": ("dupont", "DuPont", 12, f'{WIKI} and <a href="https://www.rosterelf.com/uk/guides/shift-patterns">RosterElf, shift patterns guide</a>: '
               "4 nights, 3 off, 3 days, 1 off, 3 nights, 3 off, 4 days, 7 off",
               "Four crews on 12-hour shifts over 28 days: four nights, three off, three days, one off, three nights, three off, four days, then seven days off."),
    "3on3off": ("3-on-3-off", "3 on 3 off", 12, "the pattern is defined by its name: three shifts, then three days off, repeating every 6 days",
                "Three 12-hour shifts, then three days off, repeating every six days."),
    "4on3off": ("4-on-3-off", "4 on 3 off (4×10)", 10, f'{WIKI} and <a href="{SOON}">Soon, shift patterns</a>: four 10-hour days and a three-day weekend, 40 hours a week',
                "Four 10-hour days and three days off every week, usually the same weekdays."),
    "continental": ("continental", "Continental", 8, f'<a href="{SOON}/continental">Soon, Continental shift pattern</a>: 2 mornings, 2 afternoons, 3 nights, 2 off; '
                    "2-3-2, 2 off; 3-2-2, 3 off",
                    "Four crews on 8-hour shifts over 28 days: mornings, afternoons and nights in runs of two and three, with two or three days off after each week of work."),
}


def shift_path(key):
    return f"shifts/{SHIFTS[key][0]}.html"


def strip(cycle):
    return '<div class="strip">' + "".join(f'<span class="s-{x}" title="Day {i + 1}: {NAMES[x]}">{x if x != "O" else "–"}</span>' for i, x in enumerate(cycle)) + "</div>"


def legend(cycle):
    used = [x for x in "DMTANX" if x in cycle]
    return '<p class="legend">' + "".join(f'<span><i class="s-{x}" style="background:{"#fde9c4" if x in "DMT" else "#fbd5d0" if x == "A" else "#d9d9f7"}"></i>{x} = {NAMES[x]} shift</span>'
                                          for x in used) + "<span>– = day off</span></p>"


def runs(cycle):
    """(longest run of shifts, longest break) in a repeating cycle."""
    def longest(pred):
        best = cur = 0
        for x in cycle * 2:
            cur = cur + 1 if pred(x) else 0
            best = max(best, cur)
        return min(best, len(cycle))
    return longest(lambda x: x != "O"), longest(lambda x: x == "O")


def build_shift(key):
    slug, name, hours, source, about = SHIFTS[key]
    cycle = m.PATTERNS[key]
    days, work, off, _, _, off_year = m.cycle_stats(cycle)
    per_cycle = work * hours
    week = per_cycle / days * 7
    longest_on, longest_off = runs(cycle)
    offsets = [0, days // 4, days // 2, 3 * days // 4] if days % 4 == 0 else (list(range(7)) if days == 7 else [0, days // 2])
    jan1 = date(YEAR, 1, 1)
    yr_rows = []
    for o in offsets:
        start = jan1 + timedelta(days=o)
        s, f, h, we = m.year_stats(cycle, YEAR, start)
        yr_rows.append([f"{start:%A} {start.day} January {YEAR}", str(s), str(f), n(h), str(we)])
    t1 = table(f"The {name} cycle, day by day", ["Day of the cycle", "Shift", "Hours"],
               [[f"Day {i + 1}", NAMES[x] if x != "O" else "Off", str(hours) if x != "O" else "–"] for i, x in enumerate(cycle)],
               src(source) + " ShiftWise uses the same sequence where it has this pattern as a preset; shift times are yours to change.")
    t2 = table(f"{name} in {YEAR}, by the date your cycle starts", ["Day 1 of the cycle falls on", "Shifts in the year", "Days off", "Hours", "Full weekends off"],
               yr_rows, f"Counted day by day through {YEAR} from the cycle above with {hours}-hour shifts. A full weekend off is a Saturday and Sunday both off. "
               "Holidays, leave and overtime are not included.")
    ex = guides.example(f"average hours per week on {name}", [
        f"One cycle is {days} days with {work} shifts of {hours} hours: {work} × {hours} = {per_cycle} hours.",
        f"Per week: {per_cycle} ÷ {days} × 7 = {week:.1f} hours.",
        f"Days off: {off} of every {days} days, which is {off} ÷ {days} × 365.25 = {off_year:.0f} days off in an average year.",
        f"The longest stretch of work is {longest_on} shifts in a row; the longest break is {longest_off} days.",
    ], f"Result: {week:.1f} hours a week on average and about {off_year:.0f} days off a year.")
    answer = (f"{about} That is {work} shifts in a {days}-day cycle: {week:.1f} hours a week on average with {hours}-hour shifts, "
              f"and about {off_year:.0f} days off a year. Pick a date below to see your own calendar.")
    form = (inp("sdate", "A date you know", "", "", attrs='type="date"') + '<div><label for="sday">On that date you are on</label><select id="sday"></select></div>'
            + inp("slen", "Hours per shift", "", str(hours), True))
    result = rows("s-week", "Average week", [("s-year", "Year counted"), ("s-shifts", "Shifts in that year"), ("s-off", "Days off in that year"),
                                             ("s-hours", "Hours in that year"), ("s-weekends", "Full weekends off")]) \
        + '<p class="note">Scheduled hours. Unpaid breaks, leave and overtime change what you are paid for.</p>'
    others = [(shift_path(k), SHIFTS[k][1]) for k in SHIFTS if k != key]
    c.page(
        shift_path(key), f"{name} Shift Pattern: Calendar Generator, Hours and Days Off | Free",
        f"{name} shift pattern explained: a calendar generator for your own start date, average hours per week, days off per year and full weekends off in {YEAR}.",
        f'<a href="{{rel}}shifts/index.html">Shifts</a> › {name}', "Free shift calendar", f"{name} shift pattern",
        f"The {name} rota day by day, a calendar from your own start date, and the hours and days off it adds up to.",
        answer, [f"<h3>One cycle</h3>{strip(cycle)}{legend(cycle)}", t1, t2, ex], [
            (f"How many hours a week is a {name} shift pattern?",
             f"{week:.1f} hours on average with {hours}-hour shifts: {work} shifts × {hours} hours ÷ {days} days × 7. Single weeks are longer or shorter than the average."),
            (f"How many days off a year do you get on {name}?",
             f"About {off_year:.0f}: {off} days off in every {days}-day cycle. In {YEAR} the exact count is between "
             f"{min(int(r[2]) for r in yr_rows)} and {max(int(r[2]) for r in yr_rows)}, depending on the date your cycle starts. Annual leave comes on top."),
            (f"How many weekends off do you get on {name}?",
             f"In {YEAR}, between {min(int(r[4]) for r in yr_rows)} and {max(int(r[4]) for r in yr_rows)} full weekends (Saturday and Sunday both off), depending on where your cycle starts."
             if days != 7 else "With the same four weekdays every week, the weekend is free whenever your three days off include Saturday and Sunday. Set your own days in the generator."),
            ("How do I find where I am in the cycle?",
             "Pick any date you know, for example today, and choose which day of the cycle it is: \"Day 1\" is the first shift of the block. The calendar fills in from there."),
            ("Does the calendar show my pay?",
             "No, only the shifts and hours. The ShiftWise app adds your hourly rate, night and weekend rates and overtime, and estimates gross pay for each pay period."),
        ], "t-lid", ("shiftwise", f"shift-{slug}", SHIFT_PITCH), "shift", form, result, f"{name} by the numbers",
        note='<section class="card" style="margin-top:20px"><h2>Your next 12 weeks</h2><div tabindex="0" class="tablewrap" style="border:0" id="s-cal"></div>'
             '<p class="legend"><span><i style="background:#fde9c4"></i>day shift</span><span><i style="background:#fbd5d0"></i>afternoon</span>'
             '<span><i style="background:#d9d9f7"></i>night</span><span>plain = day off</span></p></section>',
        data={"cycle": "".join(cycle), "names": NAMES}, extra=c.related("Other shift patterns", others + [(REST_PAGE, "Rest between shifts and public holidays")]))


REST_PAGE = "shifts/public-holidays-and-rest.html"
REST_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public-holidays-rest-rules.csv")
REST_CHECKED = "26 November 2026"  # the day the statutes in public-holidays-rest-rules.csv were read
HOLIDAY_YEAR = 2027


def load_rest():
    """The main table of the open dataset public-holidays-rest-rules (copied from experimental/open-data):
    one row per country or UK region, with the daily rest rule, its statute and the 2027 holidays."""
    with open(REST_CSV, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def short_dates(listed):
    """'2027-01-01 New Year's Day; 2027-03-26 Good Friday' -> '1 Jan, 26 Mar'."""
    days = [date.fromisoformat(item.split(" ", 1)[0]) for item in listed.split("; ")]
    return ", ".join(f"{d.day} {d:%b}" for d in days)


def build_rest_page():
    regions = load_rest()
    eleven = [r["region_name"] for r in regions if r["min_daily_rest_hours"] == "11"]
    t1 = table("Minimum rest between two working days, by country", ["Country or region", "Minimum rest", "The rule", "Law"],
               [[r["region_name"], f'{r["min_daily_rest_hours"]} hours' if r["min_daily_rest_hours"] else "no fixed hours", r["rest_rule"],
                 f'<a href="{r["rest_law_url"]}" rel="noopener">{r["rest_law"]}</a>'] for r in regions],
               src("the official text of each law, linked in the table (Great Britain and Northern Ireland have separate regulations "
                   "with the same rule)", REST_CHECKED) + " Adult workers; young workers get more. Collective agreements and sector rules can change the number for a job.")
    t2 = table(f"Public holidays in {HOLIDAY_YEAR}", ["Country or region", "Days", "Dates"],
               [[r["region_name"], r["holidays_in_2027"], short_dates(r["holidays_2027"])] for r in regions],
               src('UK: <a href="https://www.gov.uk/bank-holidays">gov.uk bank holidays</a>, Open Government Licence v3.0; '
                   "other countries: computed from the national rules named in the dataset, the same dates as the ShiftWise app", REST_CHECKED)
               + " National holidays only: states, regions and cities add their own. In Ukraine, while martial law lasts, ShiftWise treats them as ordinary working days (Law 2136-IX).")
    ex = guides.example("a late shift followed by an early", [
        "The late shift ends at 22:00 and the next early starts at 06:00: the rest between them is 8 hours.",
        "That is 3 hours short of the 11-hour rule in the UK, Ireland, Germany, France, Italy, Poland and Brazil, and 4 hours short of Spain's 12.",
        "In the Netherlands 8 hours is allowed once in every 7 days when the work requires it (Arbeidstijdenwet art. 5:3).",
        "Moving the early start to 09:00 gives 11 hours; Spain needs 10:00 for 12.",
    ], "Result: a late-then-early swap is the most common way a rota breaks the daily rest rule; leave a day between them or start later.")
    dataset = opendata.with_doi(opendata.HOLIDAYS_REST_LD, "public-holidays-rest-rules")
    doi = opendata.DOI["public-holidays-rest-rules"]
    cite = (f' Cite it as <a href="https://doi.org/{doi}">doi:{doi}</a>.' if doi else "")
    answer = (f"{len(eleven) - 3} countries in this table and all three parts of the UK give at least 11 hours of rest between two working days; "
              "Spain gives 12. Ukraine asks for twice the length of the previous shift, and Mexico and US federal law set no minimum. "
              f"Below: the law behind each rule and every public holiday in {HOLIDAY_YEAR}.")
    c.page(
        REST_PAGE, f"Minimum Rest Between Shifts by Country, and Public Holidays {HOLIDAY_YEAR}",
        "Minimum daily rest between shifts in the UK, Ireland, Germany, Spain, France, Italy, the Netherlands, Poland, Brazil, Mexico, "
        f"the US and Ukraine, with the law behind each rule, and every public holiday in {HOLIDAY_YEAR}.",
        f'<a href="{{rel}}shifts/index.html">Shifts</a> › Rest and public holidays', "Rules for shift workers",
        "Minimum rest between shifts and public holidays, by country",
        f"How long the law says you must rest between two shifts, where that rule is written, and the public holidays of {HOLIDAY_YEAR}, "
        "for the countries the ShiftWise app covers.",
        answer, [t1, t2, ex,
                 f'<p class="note">Both tables are an open dataset, “Minimum daily rest between shifts by country, and public holidays”, '
                 f"free to reuse under CC BY 4.0 with a credit; it also lists every holiday from 2026 to 2028 (the UK from 2019).{cite}</p>"], [
            ("How many hours of rest do you need between shifts in the UK?",
             "At least 11 consecutive hours in each 24-hour period for workers 18 and over: regulation 10 of the Working Time Regulations 1998 "
             "in Great Britain, regulation 12 of the 2016 regulations in Northern Ireland. Young workers get 12, and the regulations list exceptions for some jobs."),
            ("Is there a minimum rest between shifts in the US?",
             "Not in federal law: the Fair Labor Standards Act sets no limit on the hours of employees 16 and over and has no daily rest rule. "
             "Some states, sectors such as transport, and union contracts set their own."),
            ("Why does Spain need 12 hours?",
             "The Estatuto de los Trabajadores, article 34.3, says at least twelve hours must pass between the end of one working day and the start of the next. "
             "The EU directive asks for 11; Spain gives more."),
            ("Can the 11 hours be shortened?",
             "Each law has its own exceptions, written next to the rule: Germany allows 10 hours in hospitals, care, hotels, transport and a few other sectors if each cut is made up "
             "within a month or four weeks with a rest of at least 12 hours, and the Netherlands allows 8 hours once a week. Read the article linked in the table for your country."),
            ("Do public holidays count for shift workers?",
             "Shifts go on, but whether a holiday is paid extra or gives a day off depends on your contract or collective agreement. "
             "In Ireland a holiday on a day you don't work gives you an entitlement instead, and in Ukraine, under martial law, they are ordinary working days paid at the single rate (Law 2136-IX, as ShiftWise applies it)."),
            ("Can I reuse this table?",
             "Yes. It is an open dataset under CC BY 4.0: copy it, change it and use it in your own product with a credit to Dre Dev Tools. "
             "The UK holiday dates are gov.uk's, under the Open Government Licence v3.0."),
        ], "t-lid", ("shiftwise", "shift-rest", "ShiftWise points out a gap shorter than the legal rest before a shift, marks your country's public holidays "
                                                "on the rota and pays them at your holiday rate in the pay estimate."),
        guide_h2="Rest rules and holidays", checked=REST_CHECKED,
        extra=c.related("Shift patterns", [("shifts/index.html", "All shift patterns")] + [(shift_path(k), SHIFTS[k][1]) for k in SHIFTS]),
        ld=[dataset])


def build_shift_hub():
    comp = []
    for key, (slug, name, hours, _, _) in SHIFTS.items():
        cycle = m.PATTERNS[key]
        days, work, off, _, _, off_year = m.cycle_stats(cycle)
        on, brk = runs(cycle)
        comp.append([f'<a href="{{rel}}{shift_path(key)}">{name}</a>', f"{days} days", f"{hours} h", str(work), f"{work * hours / days * 7:.1f} h",
                     f"{off_year:.0f}", str(on), f"{brk} days"])
    t1 = table("Shift patterns compared", ["Pattern", "Cycle", "Shift length", "Shifts per cycle", "Average week", "Days off a year", "Longest run of shifts", "Longest break"],
               comp, "Computed from each pattern's day-by-day cycle; the pattern pages name the source of each sequence. Days off a year = days off per cycle ÷ cycle length × 365.25.")
    ex = guides.example("why 12-hour patterns average 42 hours", [
        "A year has 8,766 hours on average (365.25 × 24). Four crews covering all of them work 8,766 ÷ 4 = 2,191.5 hours each.",
        "Per week: 2,191.5 ÷ 52.18 weeks = 42 hours.",
        "So every four-crew rota that covers 24 hours a day lands on 42 hours a week, whether the shifts are 8 or 12 hours long. Only the rhythm of work and rest differs.",
    ], "Result: 4 on 4 off, 2-2-3, DuPont and Continental all average 42 hours a week.")
    cards = "".join(f'<a class="card t-lid" href="{{rel}}{shift_path(k)}"><span class="tag">{v[2]} h shifts</span><h3>{v[1]}</h3><p>{v[4]}</p>{strip(m.PATTERNS[k])}</a>' for k, v in SHIFTS.items())
    answer = ("4 on 4 off, 2-2-3 (Pitman), DuPont and Continental are four-crew rotas that average 42 hours a week; 3 on 3 off also averages 42, "
              "and 4 on 3 off is a 40-hour week of four 10-hour days. Each page below has a calendar generator and the days off it adds up to.")
    c.page(
        "shifts/index.html", "Shift Pattern Calendars: 4 on 4 off, 2-2-3, DuPont, Continental | Free",
        "Free shift pattern calendars and calculators: 4 on 4 off, 2-2-3 Pitman, DuPont, 4 on 3 off, 3 on 3 off and Continental, with hours per week and days off per year.",
        "Shifts", "Free shift calendars", "Shift pattern calendars",
        "Six common rotas day by day, with a calendar generator for your own start date, the average week and the days off each one gives.",
        answer, [f'<div class="grid">{cards}</div>', t1, ex], [
            ("Which shift pattern gives the most days off?",
             "Counted in days, the 12-hour patterns: 4 on 4 off, 2-2-3, DuPont and 3 on 3 off all give about 183 days off a year, because you work half the days. "
             "The price is longer shifts."),
            ("Which pattern has the longest break?",
             "DuPont: seven days off in a row once every 28 days. It also has a 72-hour week in the cycle."),
            ("What is the difference between Pitman and 2-2-3?",
             "They are the same sequence: 2 on, 2 off, 3 on, 2 off, 2 on, 3 off over 14 days. \"Panama\" is another name used for it."),
            ("Can I put my rota on my phone?",
             "Yes. ShiftWise has 4 on 4 off, Pitman, DuPont and 3 on 3 off as presets and lets you build any other rota day by day. "
             "It shows your shifts in a calendar and a home screen widget and exports them to your phone's calendar."),
        ], "t-lid", ("shiftwise", "shift-hub", SHIFT_PITCH), guide_h2="Patterns and comparison",
        extra=c.related("Rules for shift workers", [(REST_PAGE, "Minimum rest between shifts and public holidays, by country")]),
        ld=[opendata.with_doi(opendata.SHIFT_PATTERNS_LD, "shift-rota-patterns")])


# ---------- CoatCalc ----------

COAT_PITCH = "Flake, crack filler, cove base, dew point and pot life, then a PDF quote with your client price in one tap."
# Published ranges behind each preset: coatcalc-app/docs/PRESETS.md (manufacturer data sheets, checked October 2026).
COAT_RANGES = {
    "Water-based epoxy": "Water-based sealers and primers: about 50–60 % solids in 3–5 mil coats",
    "100% solids epoxy": "Ecocrete 160 sq ft/gal at 10 mils; Polytitan 150 at 10 mils; Benjamin Moore HP4300 100–150 at 10–15 mils",
    "Polyurea basecoat": "Floorguard 170–200 sq ft/gal at 8–9 mils; UDT Polyurea 1 230–320 at 5–7 mils; Simiron 200–267 at 6–8 mils",
    "Polyaspartic topcoat": "PE-XXX 150–200 sq ft/gal over chip; Poly 85 175–225 over flake; Deco-Crete Polyaspartic 90 150–260",
    "Moisture-vapor primer": "Moisture-vapor epoxy primers: 100 % solids at 12–16 mils",
}


def load_coat():
    src_text = (c.B.ROOT / "coatcalc-app/lib/feature/calc.dart").read_text()
    products = [{"name": name, "solids": float(s), "mils": float(mils), "kit": float(k)} for name, s, mils, k in
                re.findall(r"CoatProduct\(name: '([^']+)', solids: ([\d.]+), mils: ([\d.]+), kitGallons: ([\d.]+)", src_text)]
    garages = [(name, float(v)) for name, v in re.findall(r"'(\d-car)': ([\d.]+)", re.search(r"garages = \{([^}]+)\}", src_text).group(1))]
    for p in products:
        p["def"] = p["name"] == "100% solids epoxy"
    return products, garages


def build_garage():
    products, garages = load_coat()
    by = {p["name"]: p for p in products}
    epoxy, top = by["100% solids epoxy"], by["Polyaspartic topcoat"]

    def gal(sqft, p):
        return m.coat_gallons(sqft, p["mils"], p["solids"], 0.10)

    t1 = table("Gallons for one coat, with 10 % waste", ["Garage (example size)"] + [f'{p["name"]}, {p["mils"]:g} mils' for p in products],
               [[f"{name} · {n(sqft)} sq ft"] + [f"{gal(sqft, p):.1f} gal" for p in products] for name, sqft in garages],
               "Gallons = area × mils ÷ (1,604 × solids by volume) × 1.10. The garage sizes are the presets in CoatCalc, not a standard: measure your own floor.")
    t2 = table("Coverage per gallon by system type", ["System", "Solids by volume", "Typical thickness", "Coverage per gallon", "Published data behind it"],
               [[p["name"], f'{p["solids"] * 100:.0f} %', f'{p["mils"]:g} mils', f'{n(m.coat_rate(p["mils"], p["solids"]))} sq ft', COAT_RANGES.get(p["name"], "")] for p in products],
               src("coverage = 1,604 sq ft per gallon at 1 mil × solids ÷ mils "
                   '(<a href="https://www.neogard.com/news/id/theoretical-vs-actual-coverage-rates">Neogard, "Theoretical vs. actual coverage rates"</a>, checked 12 November 2026); '
                   "solids and thickness are mid-range values from the makers' data sheets named in the last column", "October 2026")
               + " Always use the numbers on your own product's technical data sheet.")
    one, two, three = (dict(garages)[k] for k in ("1-car", "2-car", "3-car"))
    water, urea = by["Water-based epoxy"], by["Polyurea basecoat"]
    w1 = gal(one, water)
    ex1 = guides.example(f"a one-car garage, {n(one)} sq ft, two thin coats of water-based epoxy", [
        f"One coat at {water['solids'] * 100:.0f} % solids and {water['mils']:g} mils: {n(one)} × {water['mils']:g} ÷ (1,604 × {water['solids']:.2f}) = "
        f"{one * water['mils'] / (1604 * water['solids']):.2f} gal, plus 10 % = {w1:.2f} gal.",
        f"Two coats: 2 × {w1:.2f} = {2 * w1:.2f} gal. In {water['kit']:g}-gallon kits: {m.kits(2 * w1, water['kit'])}.",
        f"Dry film left on the floor: 2 × {water['mils']:g} = {2 * water['mils']:g} mils, against {epoxy['mils']:g} mils from one coat of 100 % solids epoxy.",
    ], f"Result: about {2 * w1:.1f} gal for two coats, {m.kits(2 * w1, water['kit'])} kits of {water['kit']:g} gal.")
    u3, t3 = gal(three, urea), gal(three, top)
    ex3 = guides.example(f"a three-car garage, {n(three)} sq ft, polyurea base and polyaspartic topcoat", [
        f"Base coat, polyurea at {urea['solids'] * 100:.0f} % solids and {urea['mils']:g} mils: {n(three)} × {urea['mils']:g} ÷ (1,604 × {urea['solids']:.2f}) × 1.10 = {u3:.2f} gal. "
        f"In {urea['kit']:g}-gallon kits: {m.kits(u3, urea['kit'])}.",
        f"Topcoat, polyaspartic at {top['solids'] * 100:.0f} % solids and {top['mils']:g} mils: {n(three)} × {top['mils']:g} ÷ (1,604 × {top['solids']:.2f}) × 1.10 = {t3:.2f} gal. "
        f"In {top['kit']:g}-gallon kits: {m.kits(t3, top['kit'])}.",
        f"Kits round up: {m.kits(u3, urea['kit'])} kits of base hold {m.kits(u3, urea['kit']) * urea['kit']:g} gal for the {u3:.1f} gal needed.",
    ], f"Result: about {u3:.1f} gal of polyurea base and {t3:.1f} gal of polyaspartic topcoat.")
    g1, g2 = gal(two, epoxy), gal(two, top)
    ex = guides.example(f"a two-car garage, {n(two)} sq ft, flake system", [
        f"Base coat, 100 % solids epoxy at {epoxy['mils']:g} mils: {n(two)} × {epoxy['mils']:g} ÷ 1,604 = {two * epoxy['mils'] / 1604:.2f} gal, plus 10 % = {g1:.2f} gal. "
        f"In {epoxy['kit']:g}-gallon kits: {m.kits(g1, epoxy['kit'])} kit{'s' if m.kits(g1, epoxy['kit']) > 1 else ''}.",
        f"Topcoat, polyaspartic at {top['solids'] * 100:.0f} % solids and {top['mils']:g} mils: {n(two)} × {top['mils']:g} ÷ (1,604 × {top['solids']:.2f}) × 1.10 = {g2:.2f} gal. "
        f"In {top['kit']:g}-gallon kits: {m.kits(g2, top['kit'])}.",
        "Flake, primer and a second topcoat are sized the same way, each from its own data sheet.",
    ], f"Result: about {g1:.1f} gal of epoxy base and {g2:.1f} gal of polyaspartic topcoat.")
    sizes = {name: sqft for name, sqft in garages}
    answer = (f"with a 100 % solids epoxy at 10 mils and 10 % waste, a one-car garage ({n(sizes['1-car'])} sq ft) takes about {gal(sizes['1-car'], epoxy):.1f} gallons, "
              f"a two-car ({n(sizes['2-car'])} sq ft) about {gal(sizes['2-car'], epoxy):.1f} and a three-car ({n(sizes['3-car'])} sq ft) about {gal(sizes['3-car'], epoxy):.1f}. "
              "Thin water-based coats need far less per coat. Measure your floor: garages vary.")
    form = (sel("gsize", "Garage", [(f"{sqft:g}", f"{name} · {n(sqft)} sq ft", name == "2-car") for name, sqft in garages] + [("", "Your own size", False)])
            + inp("garea", "Floor area", "(sq ft)", f"{two:g}")
            + '<div class="full"><label for="gsys">System</label><select id="gsys"></select></div>'
            + inp("gmils", "Thickness", "(mils DFT)", "10") + inp("gsolids", "Solids by volume", "(%)", "100")
            + inp("gwaste", "Waste", "(%)", "10") + inp("gkit", "Kit size", "(gal)", "3"))
    result = rows("ga-gal", "Material for one coat", [("ga-l", "In litres"), ("ga-rate", "Spread rate"), ("ga-kits", "Kits to order")]) \
        + '<p class="note">One coat of one product. Size each layer of the system the same way, from its own data sheet.</p>'
    c.page(
        "coating/garage-floor-epoxy-calculator.html", "How Much Epoxy for a 1, 2 or 3 Car Garage? Calculator | Free",
        "Free garage floor epoxy calculator: gallons and kits for a 1, 2 or 3 car garage by system type, with coverage per gallon for water-based, 100 % solids, polyurea and polyaspartic coatings.",
        "Coatings", "Free coatings tool", "Garage floor epoxy calculator",
        "How many gallons and kits a one, two or three car garage needs, by coating system, thickness and solids.",
        answer, [t1, t2, ex1, ex, ex3], [
            ("How much epoxy do I need for a 2 car garage?",
             f"For {n(sizes['2-car'])} sq ft with a 100 % solids epoxy at 10 mils and 10 % waste: {gal(sizes['2-car'], epoxy):.1f} gallons for the base coat. "
             f"A 500 sq ft floor takes {m.coat_gallons(500, 10, 1, 0.10):.1f} gallons the same way."),
            ("How much epoxy for a 1 car garage?",
             f"About {gal(sizes['1-car'], epoxy):.1f} gallons of 100 % solids epoxy at 10 mils for {n(sizes['1-car'])} sq ft, with 10 % waste."),
            ("How much epoxy for a 3 car garage?",
             f"About {gal(sizes['3-car'], epoxy):.1f} gallons of 100 % solids epoxy at 10 mils for {n(sizes['3-car'])} sq ft, with 10 % waste. "
             f"In {epoxy['kit']:g}-gallon kits that is {m.kits(gal(sizes['3-car'], epoxy), epoxy['kit'])} kits."),
            ("How many square feet does a gallon of epoxy cover?",
             "1,604 sq ft at 1 mil, times the solids by volume, divided by the dry thickness in mils. A 100 % solids epoxy at 10 mils covers about 160 sq ft; "
             "a 50 % solids water-based epoxy at 3 mils covers about 267 sq ft, but leaves a much thinner film."),
            ("Why does a water-based kit cover more than a 100 % solids kit?",
             "Because it goes on thinner and half of it evaporates. Coverage alone does not compare products: compare the dry film thickness you end up with."),
        ], "t-coat", ("coatcalc", "garage-epoxy", COAT_PITCH), "garage", form, result, "Garage charts and three worked examples",
        data={"products": products}, extra=c.related("More coating tools", [("coating/epoxy-coverage-calculator.html", "Epoxy coverage calculator")]),
        embed=("garage-epoxy", 840))


# ---------- SlabCalc ----------

SLAB_PITCH = "Slabs, footings, columns and stairs on a feet-inch keypad, with rebar, mesh and forms. Pay once, no ads."
QUIKRETE = ('<a href="https://www.quikrete.com/PDFs/DATA_SHEET-Concrete%20Mix%201101.pdf">QUIKRETE Concrete Mix No. 1101 data sheet</a>: '
            "an 80 lb bag yields about 0.60 cu ft, 60 lb 0.45 cu ft, 40 lb 0.30 cu ft")
THICK = [4, 5, 6, 8]


def slab_form(l, w):
    return (inp("sl", "Length", "(ft)", str(l)) + inp("sw", "Width", "(ft)", str(w)) + inp("st", "Thickness", "(in)", "4") + inp("sextra", "Extra for waste", "(%)", "10")
            + sel("sspace", "Rebar spacing", [(12, '12 in on centre', False), (16, '16 in on centre', True), (18, '18 in on centre', False), (24, '24 in on centre', False)],
                  "(#4 bar, 20 ft sticks)", True))


SLAB_RESULT = rows("sb-yd", "Concrete, with the extra", [("sb-ft3", "In cubic feet"), ("sb-order", "Ready-mix order (next ¼ yd)"), ("sb-80", "80 lb bags"),
                                                         ("sb-60", "60 lb bags"), ("sb-40", "40 lb bags"), ("sb-rebar", "Rebar grid")]) \
    + '<p class="note">Thickness, reinforcement and bar spacing come from your plans, engineer or building department. This sizes the order.</p>'


def slab_example(l, w):
    """A worked example with the order, the bags and the rebar grid for one slab, 4 in thick."""
    area, perim = l * w, 2 * (l + w)
    v4, v4x = m.slab_ft3(l, w, 4), m.slab_ft3(l, w, 4, 10)
    g = m.rebar_grid(l, w, 16)
    b80, b60 = m.bags_for(v4x, 0.60), m.bags_for(v4x, 0.45)
    return guides.example(f"a {l} × {w} ft slab, 4 in thick, with a rebar grid", [
        f"Area: {l} × {w} = {n(area)} sq ft. Perimeter for the forms: 2 × ({l} + {w}) = {perim} ft.",
        f"Volume: {n(area)} sq ft × 4 in ÷ 12 = {v4:.1f} cu ft, ÷ 27 = {v4 / 27:.2f} cu yd.",
        f"With 10 % extra for uneven ground and spillage: {v4x / 27:.2f} cu yd. Ready-mix is ordered by the quarter yard: {trim(m.order_rounded(v4x))} cu yd.",
        f"In bags that would be {v4x:.1f} cu ft ÷ 0.60 = {n(b80)} bags of 80 lb, or ÷ 0.45 = {n(b60)} bags of 60 lb, so ready-mix is usually less work on a slab this size.",
        f"Rebar at 16 in on centre: {g['bars_long']} bars of {g['long_bar']:.1f} ft and {g['bars_short']} bars of {g['short_bar']:.1f} ft, "
        f"cut from {g['pieces']} sticks of 20 ft #4, {n(g['weight_lb'])} lb of steel.",
    ], f"Result: order {trim(m.order_rounded(v4x))} cu yd of ready-mix and {g['pieces']} sticks of #4 rebar.")


def build_slab():
    size_rows = []
    for l, w in SLABS:
        v = m.slab_ft3(l, w, 4, 10)
        size_rows.append([f'<a id="{l}x{w}" href="#{l}x{w}">{l} × {w} ft</a>', f"{n(l * w)} sq ft", f"{v / 27:.2f} cu yd", f"{trim(m.order_rounded(v))} cu yd",
                          n(m.bags_for(v, 0.60)), f"{m.slab_ft3(l, w, 6, 10) / 27:.2f} cu yd", f"{m.rebar_grid(l, w, 16)['pieces']} sticks"])
    t1 = table("Concrete by slab size", ["Slab", "Area", "4 in thick, with 10 % extra", "Ready-mix order", "80 lb bags", "6 in thick, with 10 % extra",
                                         "#4 rebar at 16 in, 20 ft sticks"], size_rows,
               src(f"volume is length × width × thickness plus 10 %; bag counts use {QUIKRETE}") + " Tap a size to load it into the calculator, "
               "then change the thickness, the extra or the bar spacing there. The rebar column is a grid 3 in clear of the edges; the spacing is an example, your plans set it.")
    t2 = table("Concrete per 100 sq ft of slab, by thickness", ["Thickness", "Exact volume", "With 10 % extra", "80 lb bags, with the extra", "One cubic yard covers"],
               [[f"{t} in", f"{m.slab_ft3(10, 10, t) / 27:.2f} cu yd", f"{m.slab_ft3(10, 10, t, 10) / 27:.2f} cu yd", n(m.bags_for(m.slab_ft3(10, 10, t, 10), 0.60)),
                 f"{27 / (t / 12):.0f} sq ft"] for t in THICK],
               src(f"volume is area × thickness; bag counts use {QUIKRETE}") + " For a size that is not in the table above, multiply the row by the slab's area ÷ 100.")
    t3 = table("Bags per cubic yard", ["Bag", "Yield", "Bags per cubic yard"], [[label, f"{y:.2f} cu ft", str(m.bags_for(27, y))] for label, y in m.BAGS],
               src(QUIKRETE))
    grid_rows = []
    for sp in (12, 16, 18, 24):
        g = m.rebar_grid(24, 24, sp)
        grid_rows.append([f"{sp} in on centre", f"{g['bars_long']} × {g['long_bar']:.1f} ft", f"{g['bars_short']} × {g['short_bar']:.1f} ft", str(g["pieces"]),
                          f"{n(g['total_ft'])} ft", f"{n(g['weight_lb'])} lb"])
    t4 = table("#4 rebar grid for a 24 × 24 ft slab, by spacing", ["Spacing", "Bars along the length", "Bars across", "20 ft sticks to buy", "Total bar", "Weight"],
               grid_rows, "Bars each way = spaces rounded up + 1, 3 in clear of every edge, laps of 40 bar diameters (20 in) where a run is longer than a stick. "
               "#4 bar weighs 0.668 lb per foot (ASTM A615). Spacing and laps are examples: the engineer or your plans set them.")
    v = m.slab_ft3(12, 12, 4, 10)
    ex1 = guides.example("a 12 × 12 ft patio slab, 4 in thick, from bags or a truck", [
        "Volume: 12 × 12 × (4 ÷ 12) = 48 cu ft, or 48 ÷ 27 = 1.78 cu yd.",
        f"With 10 % extra: {v:.1f} cu ft = {v / 27:.2f} cu yd. Ready-mix order: {trim(m.order_rounded(v))} cu yd.",
        f"In bags: {v:.1f} ÷ 0.60 = {m.bags_for(v, 0.60)} bags of 80 lb, or {m.bags_for(v, 0.45)} bags of 60 lb.",
    ], f"Result: {trim(m.order_rounded(v))} cu yd of ready-mix, or {m.bags_for(v, 0.60)} bags of 80 lb.")
    v20, v20x6 = m.slab_ft3(20, 20, 4, 10), m.slab_ft3(20, 20, 6, 10)
    answer = ("cubic yards = length × width × thickness in feet ÷ 27. A 10 × 10 ft slab 4 in thick is 1.23 yards, a 20 × 20 is 4.94 and a 30 × 40 is 14.81, before waste. "
              "One cubic yard is 45 bags of 80 lb, 60 bags of 60 lb or 90 bags of 40 lb.")
    c.page(
        SLAB_PAGE, "Concrete Slab Calculator: Yards, Bags and Rebar by Size | Free",
        f"Free concrete slab calculator: cubic yards, 40, 60 and 80 lb bags and a #4 rebar grid for any slab, with a table of {len(SLABS)} common sizes from 10x10 to 60x100.",
        "Concrete", "Free concrete tool", "Concrete slab calculator",
        "Cubic yards, bags and rebar for a slab of any size, with waste and the ready-mix order rounded to the quarter yard.",
        answer, [t1, t2, t3, ex1, t4, slab_example(24, 24)], [
            ("How do I calculate concrete for a slab?",
             "Multiply length × width × thickness, all in feet (4 in is 0.333 ft), to get cubic feet, then divide by 27 for cubic yards. Add 5–10 % for waste."),
            ("How many yards of concrete do I need for a 20x20 slab?",
             f"4.94 cubic yards at 4 in thick before waste, {v20 / 27:.2f} with 10 % extra, so the ready-mix order is {trim(m.order_rounded(v20))} yards. "
             f"At 6 in thick it is {v20x6 / 27:.2f} yards with the extra. The table has {len(SLABS)} sizes, and each one loads into the calculator."),
            ("How many 80 lb bags of concrete make a yard?",
             "45. An 80 lb bag yields about 0.60 cu ft and a cubic yard is 27 cu ft. It takes 60 bags of 60 lb or 90 bags of 40 lb."),
            ("How many square feet does a yard of concrete cover?",
             "81 sq ft at 4 in thick, 65 sq ft at 5 in and 54 sq ft at 6 in: 27 cu ft divided by the thickness in feet."),
            ("When should I order ready-mix instead of bags?",
             "Around one cubic yard. Below that a truck is a short load with an extra fee; above it you would be mixing 45 or more 80 lb bags, and ready-mix is usually less work."),
            ("How much rebar does a slab need?",
             f"Count the bars each way: the spaces rounded up, plus one, kept 3 in clear of the edges. A 20 × 20 ft slab with #4 bar at 16 in on centre takes "
             f"{m.rebar_grid(20, 20, 16)['pieces']} sticks of 20 ft; at 24 in it takes {m.rebar_grid(20, 20, 24)['pieces']}. Bar size and spacing come from your plans or engineer."),
            ("How thick should a slab be?",
             "That depends on what it carries and on the ground under it, so take it from your plans, your engineer or the local building department. "
             "The calculator and the tables price 4, 5, 6 and 8 in so you can compare."),
            ("Does the calculator handle footings, columns and stairs?",
             "This page is for rectangular slabs. The SlabCalc app does footings, pads, columns, sonotubes, post holes, walls and stairs, and adds mesh and forms."),
        ], "t-slab", ("slabcalc", "slab-calc", SLAB_PITCH), "slab", slab_form(20, 20), SLAB_RESULT, "Slab sizes and worked examples",
        extra=c.related("More concrete tools", [(REBAR_PAGE, "Rebar size chart and weight calculator")]),
        embed=("concrete-slab", 860))


# ---------- Rebar size chart (SlabCalc; open dataset rebar-sizes-us-eu-canada) ----------

REBAR_READ = "26 November 2026"
CALTRANS = ('<a href="https://dot.ca.gov/-/media/dot-media/programs/engineering/documents/bridgedesigndetails/chapter-12/202509bdd131reinforcement-a11y.pdf">'
            'Caltrans Bridge Design Details 13.1, Table 13.1.1</a>')
CS2 = '<a href="https://www.cedd.gov.hk/filemanager/eng/content_77/cs2_2012.pdf">Hong Kong Construction Standard CS2:2012, Table 2</a>'
RSIC = '<a href="https://rebar.org/">RSIC Manual of Standard Practice (2020), Table 1A</a>'
BAR_HEAD = ["Bar", "Diameter (mm)", "Diameter (in)", "Area (mm²)", "Area (in²)", "Mass (kg/m)", "Weight (lb/ft)"]
LB_PER_FT_PER_KG_PER_M = 0.3048 / 0.45359237


def bar_cells(label, d):
    a, kg = m.bar_area_mm2(d), m.bar_kg_per_m(d)
    return [label, f"{d:.1f}", f"{d / 25.4:.3f}", f"{a:,.1f}", f"{a / 645.16:.3f}", f"{kg:.3f}", f"{kg * LB_PER_FT_PER_KG_PER_M:.3f}"]


def rebar_form():
    groups = {"US": "US bars (ASTM A615)", "EU": "European bars (EN 10080)", "CA": "Canadian bars (CSA G30.18)"}
    opts = ""
    for key, name in groups.items():
        o = "".join(f'<option value="{label}"{" selected" if label == "#4" else ""}>{label}</option>'
                    for sys_, label, _std, _d in m.rebar_sizes() if sys_ == key)
        opts += f'<optgroup label="{name}">{o}</optgroup>'
    return (f'<div class="full"><label for="rbar">Bar size</label><select id="rbar">{opts}</select></div>'
            + inp("rcount", "Number of bars", "", "20") + inp("rlength", "Length of each bar", "", "20")
            + seg("runit", "Length unit", [("ft", "feet"), ("m", "metres")]))


REBAR_RESULT = rows("rb-total", "Total weight", [("rb-kg", "In kilograms"), ("rb-len", "Total length"), ("rb-unit", "Per foot · per metre"),
                                                 ("rb-size", "Nominal diameter")]) \
    + '<p class="note">Nominal weight from the nominal diameter at 7,850 kg/m³. Real bars may weigh a few percent more or less (mill tolerance).</p>'


def build_rebar():
    sizes = m.rebar_sizes()
    us = [bar_cells(label, d) for s_, label, _std, d in sizes if s_ == "US"]
    eu = [bar_cells(label, d) for s_, label, _std, d in sizes if s_ == "EU"]
    ca = [bar_cells(label, d) for s_, label, _std, d in sizes if s_ == "CA"]
    calc_note = "Area = π/4 × d²; mass = area × 7,850 kg/m³, computed here, not copied from the standard."
    t1 = table("US rebar sizes, #3 to #18 (ASTM A615/A615M)", BAR_HEAD, us,
               src(f"nominal diameters in inches as printed in {CALTRANS}", REBAR_READ) + " " + calc_note
               + " ASTM prints rounded weights (0.376, 0.668, 1.043 lb/ft …); they differ from these by 0.2 % at most (#10: 4.303 printed, 4.311 computed).")
    t2 = table("European rebar sizes, Ø6 to Ø40 mm (EN 10080)", BAR_HEAD, eu,
               src(f"the EN 10080 metric series; diameters 6–40 mm checked in {CS2}, except Ø14 and Ø28, which it does not list", REBAR_READ)
               + " " + calc_note + " A European bar is named by its nominal diameter in mm.")
    t3 = table("Canadian rebar sizes, 10M to 55M (CSA G30.18)", BAR_HEAD, ca,
               src(f"nominal diameters as printed in the {RSIC}", REBAR_READ) + " " + calc_note
               + " CSA prints rounded nominal areas (100, 200, 300 mm² …) and masses from them (0.785, 1.570, 2.355 kg/m …), up to 0.6 % from these.")

    def closest(d_mm, system):
        return min(((label, dd) for s_, label, _std, dd in sizes if s_ == system), key=lambda x: abs(m.bar_area_mm2(x[1]) - m.bar_area_mm2(d_mm)))[0]
    t4 = table("Closest sizes by area", ["US bar", "Area", "Closest European bar", "Closest Canadian bar"],
               [[label, f"{m.bar_area_mm2(d):,.0f} mm²", closest(d, "EU"), closest(d, "CA")] for s_, label, _std, d in sizes if s_ == "US"],
               "The bar of the other system whose cross-section is nearest. This is a comparison, not a substitution rule: "
               "a different bar size changes spacing, cover and laps, and the engineer of record approves substitutions.")
    lb4 = m.bar_kg_per_m(12.7) * LB_PER_FT_PER_KG_PER_M
    ex = guides.example("the weight of 20 bars of #4, 20 ft long", [
        "Total length: 20 bars × 20 ft = 400 ft.",
        f"Weight per foot of #4: area π/4 × 0.5² = 0.196 in², × 0.2836 lb/in³ steel × 12 in = {lb4:.3f} lb/ft.",
        f"Total: 400 ft × {lb4:.3f} = {400 * lb4:,.0f} lb, or {400 * 0.3048 * m.bar_kg_per_m(12.7):,.0f} kg.",
        f"In metric: 50 bars of Ø12, 6 m long = 300 m × {m.bar_kg_per_m(12):.3f} kg/m = {300 * m.bar_kg_per_m(12):,.0f} kg.",
    ], f"Result: 20 × 20 ft of #4 weighs about {400 * lb4:,.0f} lb; 50 × 6 m of Ø12 weighs about {300 * m.bar_kg_per_m(12):,.0f} kg.")
    kg = {label: m.bar_kg_per_m(d) for _s, label, _std, d in sizes}
    answer = (f"#3 rebar is 3/8 in (9.5 mm) and weighs {kg['#3'] * LB_PER_FT_PER_KG_PER_M:.3f} lb per foot, #4 is 1/2 in (12.7 mm) and {kg['#4'] * LB_PER_FT_PER_KG_PER_M:.3f} lb/ft, "
              f"#5 is 5/8 in (15.9 mm) and {kg['#5'] * LB_PER_FT_PER_KG_PER_M:.3f} lb/ft: the bar number is the diameter in eighths of an inch up to #8. "
              f"Metric bars are named in mm (Ø12 = 12 mm, {kg['Ø12']:.3f} kg/m); Canadian 15M is 16.0 mm, {kg['15M']:.3f} kg/m.")
    data = {"bars": [[label, round(d, 4), round(m.bar_kg_per_m(d), 6)] for _s, label, _std, d in sizes]}
    c.page(
        REBAR_PAGE, "Rebar Size Chart: #3 to #18, Metric and 10M to 55M, Weight per Foot | Free",
        "Rebar size chart for US #3 to #18, European Ø6 to Ø40 mm and Canadian 10M to 55M bars: diameter, area, weight per foot and per metre, with a rebar weight calculator.",
        "Concrete", "Free concrete tool", "Rebar size chart and weight calculator",
        "Diameter, area and weight of every common US, European and Canadian reinforcing bar, and the weight of the bars on your list.",
        answer, [t1, t2, t3, t4, ex], [
            ("How much does #4 rebar weigh?",
             f"{kg['#4'] * LB_PER_FT_PER_KG_PER_M:.3f} lb per foot, the figure ASTM A615 prints as 0.668. A 20 ft stick weighs about {20 * kg['#4'] * LB_PER_FT_PER_KG_PER_M:.1f} lb "
             f"and a 10 ft stick about {10 * kg['#4'] * LB_PER_FT_PER_KG_PER_M:.1f} lb."),
            ("What size is #5 rebar in mm?",
             "15.9 mm (5/8 in). In ASTM's soft-metric marking the same bar is #16; the nearest European bar by area is Ø16 and the nearest Canadian bar 15M."),
            ("What do 10M, 15M and 20M mean?",
             "They are Canadian bar sizes under CSA G30.18, named after the rounded diameter: 10M is 11.3 mm, 15M 16.0 mm and 20M 19.5 mm across, "
             "with nominal areas of 100, 200 and 300 mm²."),
            ("How do I calculate the weight of rebar?",
             "Area × density × length. For a bar of d mm, mass in kg/m = d² ÷ 162 (π/4 × d² mm² × 7,850 kg/m³). "
             "For a US bar of d inches, lb/ft = 2.67 × d². Multiply by the total length of bar."),
            ("Is #4 rebar the same as 12 mm?",
             "No. #4 is 12.7 mm and 127 mm²; Ø12 is 113 mm², about 11 % less steel. Ø14 has 154 mm². Changing bar size needs the engineer's approval."),
            ("Why does my supplier's chart show slightly different weights?",
             "Standards print rounded nominal areas and weights, and some charts compute from them. The table here computes from the nominal diameter, "
             "so its values can differ in the last digit, by up to 0.6 % for Canadian bars. Real bars also vary within the mill tolerance."),
        ], "t-slab", ("slabcalc", "rebar-chart", SLAB_PITCH), "rebar", rebar_form(), REBAR_RESULT, "Rebar size charts and worked example",
        '<p class="note">This chart is an open dataset (CC BY 4.0): 30 bar sizes with nominal diameter, area and mass, computed by Dre Dev. '
        'Only the nominal diameters come from the standards.</p>',
        data=data, extra=c.related("More concrete tools", [(SLAB_PAGE, "Concrete slab calculator")]),
        extra_ld=[opendata.dataset_ld("rebar-sizes-us-eu-canada", opendata.REBAR_LD)])


# ---------- PoolPro ----------

POOL_PITCH = "Turn a pool test into exact doses for the chemicals already on your shelf, in the order to add them. Offline, no account, no ads."
TFP = ('<a href="https://www.troublefreepool.com/blog/2019/01/18/free-chlorine-and-cyanuric-acid-relationship-explained/">Trouble Free Pool, '
       '"The Free Chlorine and Cyanuric Acid Relationship"</a>')
CDC = '<a href="https://www.cdc.gov/healthy-swimming/toolkit/pool-chemical-safety.html">CDC, pool chemical safety</a>'
SAFETY = f"""<section class="safety"><h2>Before you add chlorine</h2><ul>
<li><b>The product label comes first.</b> Read it and follow its directions and dose limits, even where this page says something different.</li>
<li><b>Never mix pool chemicals</b> with each other, and never mix different kinds of chlorine. Mixing can release toxic gas or start a fire. Use a clean, dry scoop for each product.</li>
<li>Wear goggles and gloves, work outdoors or with good ventilation, and keep children and pets away.</li>
<li>Add one chemical at a time to the pool water with the pump running. Never add water to a chemical.</li>
<li>Store chemicals in their original labelled containers, dry, closed and apart from each other.</li>
<li>Add in portions, let the water circulate, test again, and wait until the chlorine is back in its normal range before anyone swims.</li>
</ul><p class="note">More on storing and handling pool chemicals: {CDC} (read {c.CHECKED}). If someone breathes fumes or gets chemical in the eyes, call emergency services or poison control.</p></section>"""
POOL_NOTE = SAFETY


def dose_text(product, ppm, gallons):
    amt, unit = m.chlorine_dose(product, ppm, gallons)
    if unit == "fl oz":
        return f"{amt:.0f} fl oz ({amt / 128:.2f} gal)" if amt >= 64 else f"{amt:.1f} fl oz"
    return f"{amt / 16:.2f} lb" if amt >= 16 else f"{amt:.1f} oz"


def pool_form(gallons):
    return (seg("cunit", "Volume unit", [("gal", "US gallons"), ("l", "Litres")]) + inp("cvol", "Pool volume", "", str(gallons), True)
            + '<div class="full"><label for="cprod">Chlorine product <small>(use the strength on your label)</small></label><select id="cprod"></select></div>'
            + inp("cfrom", "Free chlorine now", "(ppm)", "2") + inp("cto", "Target", "(ppm)", "5"))


POOL_RESULT = rows("cl-amt", "Add", [("cl-alt", "Also"), ("cl-rise", "Raises"), ("cl-side", "Also adds")]) \
    + '<p class="note">An estimate from the label strength. Add in portions and retest. Never mix chlorine products with each other or with acid.</p>'
POOL_KEYS = ["liquid10", "liquid125", "bleach6", "bleach825", "calhypo65", "calhypo73", "dichlor", "trichlor"]


def side_text(key, ppm=1.0):
    cya, ch = m.chlorine_side(key, ppm)
    return f"+{cya:.1f} ppm stabilizer (CYA)" if cya else f"+{ch:.1f} ppm calcium hardness" if ch else "salt only"


def tfp_table():
    return table("Free chlorine to keep, by stabilizer level (pools without a salt cell)", ["CYA (stabilizer)", "Minimum FC", "Target FC"],
                 [["30 ppm", "2 ppm", "4–6 ppm"], ["40 ppm", "3 ppm", "5–7 ppm"], ["50 ppm", "4 ppm", "6–8 ppm"]],
                 src(f"{TFP}, liquid chlorine table") + " More stabilizer means more free chlorine is needed. Your local health rules and the product label still apply.")


def adds(key, amount, gallons):
    """What [amount] of a product (mL of a liquid, grams of a solid) adds to a pool, in ppm: (free chlorine, stabilizer, calcium hardness)."""
    _, kind, v = m.CHLORINE[key]
    mg = amount / 1000 * v * 1000 if kind == "liquid" else amount * v * 1000
    fc = mg / (gallons * 3.78541)
    return (fc,) + m.chlorine_side(key, fc)


def build_pool():
    t1 = table("Chlorine to raise free chlorine by 1 ppm in 10,000 US gallons", ["Product (label strength)", "Amount", "Each 1 ppm also adds"],
               [[m.CHLORINE[k][0], dose_text(k, 1, 10000), side_text(k)] for k in POOL_KEYS],
               src("stoichiometry: ppm × litres = milligrams of chlorine, divided by the product's label strength. Bleach is labelled in weight % NaOCl, "
                   'so its strength per litre uses the density from the <a href="https://www.forceflowscales.com/downloads/chemical-safety/hypochlorite/Hypo_Handbook_Oxy_Chem.pdf">'
                   "OxyChem Sodium Hypochlorite Handbook</a>, Table 2 (read 26 November 2026). Agrees with Trouble Free Pool's Pool Math within about 1 % "
                   "(10 % liquid chlorine: 12.8 fl oz)", "25 October 2026")
               + " Strengths are common label values: use the one printed on your product.")
    t2 = table("Chlorine for a 1 ppm rise by pool size", ["Pool volume", "Liquid chlorine 10 %", "Liquid chlorine 12.5 %", "Cal-hypo 65 %", "Trichlor 90 %"],
               [[f'<a id="{g}-gallons" href="#{g}-gallons">{n(g)} gal</a>'] + [dose_text(k, 1, g) for k in ("liquid10", "liquid125", "calhypo65", "trichlor")]
                for g in POOL_VOLUMES],
               "Tap a volume to load it into the calculator, then pick your product and the rise you need there: 3 ppm takes three times as much. "
               "Trichlor dissolves slowly (tablets in a feeder or floater), so it is not a way to raise chlorine quickly.")

    def one(key, amount, g):
        fc, cya, ch = adds(key, amount, g)
        return f"+{fc:.1f} ppm" + (f", +{cya:.1f} ppm stabilizer" if cya else f", +{ch:.1f} ppm calcium" if ch else "")

    t3 = table("Free chlorine one container adds, by pool size", ["Pool volume", "1 gal of liquid chlorine 10 %", "1 gal of liquid chlorine 12.5 %",
                                                                    "1 lb of cal-hypo 65 %", "1 lb of trichlor 90 %"],
               [[f"{n(g)} gal", one("liquid10", 3785.41, g), one("liquid125", 3785.41, g), one("calhypo65", 453.592, g), one("trichlor", 453.592, g)] for g in POOL_VOLUMES],
               "The same maths run backwards. Stabilizer (CYA) and calcium stay in the water after the chlorine is used up; only replacing water lowers them.")
    amt, _ = m.chlorine_dose("liquid10", 3, 15000)
    ex = guides.example("15,000 gallons, free chlorine from 2 to 5 ppm", [
        "Rise needed: 5 − 2 = 3 ppm.",
        f"10 % liquid chlorine: {m.chlorine_dose('liquid10', 1, 10000)[0]:.1f} fl oz raises 10,000 gallons by 1 ppm.",
        f"For 15,000 gallons and 3 ppm: {m.chlorine_dose('liquid10', 1, 10000)[0]:.1f} × 1.5 × 3 = {amt:.0f} fl oz, about {amt / 128:.2f} gallon.",
        f"The same rise with 65 % cal-hypo: {dose_text('calhypo65', 3, 15000)}, which also adds {m.chlorine_side('calhypo65', 3)[1]:.1f} ppm of calcium hardness.",
    ], f"Result: about {amt:.0f} fl oz of 10 % liquid chlorine, added in portions with the pump running.")
    answer = (f"to raise free chlorine by 1 ppm in 10,000 US gallons, add about {m.chlorine_dose('liquid10', 1, 10000)[0]:.1f} fl oz of 10 % liquid chlorine, "
              f"{m.chlorine_dose('calhypo65', 1, 10000)[0]:.1f} oz of 65 % cal-hypo or {m.chlorine_dose('trichlor', 1, 10000)[0]:.1f} oz of 90 % trichlor. "
              "Scale by your pool's gallons and the ppm you need, and follow the product label.")
    c.page(
        "pool/how-much-chlorine-to-add.html", "How Much Chlorine to Add to a Pool: Calculator by Gallons and Product | Free",
        "Free pool chlorine calculator: how much liquid chlorine, bleach, cal-hypo, dichlor or trichlor to add for your pool's gallons and the ppm you need, with safety notes.",
        "Pool", "Free pool tool", "How much chlorine to add to a pool",
        "The amount of liquid chlorine, bleach, cal-hypo, dichlor or trichlor that raises free chlorine by the ppm you need, for your pool's volume.",
        answer, [t1, t2, t3, tfp_table(), ex], [
            ("How much liquid chlorine do I add per 10,000 gallons?",
             f"About {m.chlorine_dose('liquid10', 1, 10000)[0]:.1f} fl oz of 10 % liquid chlorine, or {m.chlorine_dose('liquid125', 1, 10000)[0]:.1f} fl oz of 12.5 %, for each 1 ppm of free chlorine. "
             f"A 3 ppm rise takes {m.chlorine_dose('liquid10', 3, 10000)[0]:.0f} fl oz of 10 %."),
            ("How much liquid chlorine for a 20,000 gallon pool?",
             f"{dose_text('liquid10', 1, 20000)} of 10 % liquid chlorine for each 1 ppm, so {dose_text('liquid10', 3, 20000)} for a 3 ppm rise. "
             f"One gallon of 10 % adds about {adds('liquid10', 3785.41, 20000)[0]:.1f} ppm there. Other volumes are in the tables, and each one loads into the calculator."),
            ("How much chlorine per gallon of pool water?",
             f"Per 1,000 gallons, 1 ppm takes about {m.chlorine_dose('liquid10', 1, 1000)[0]:.2f} fl oz of 10 % liquid chlorine or {m.chlorine_dose('calhypo65', 1, 1000)[0]:.2f} oz of 65 % cal-hypo. "
             "Work from the ppm you need, not from a fixed amount per gallon."),
            ("What is the difference between liquid chlorine, cal-hypo and trichlor?",
             f"All add free chlorine. Liquid chlorine and bleach add only salt. Cal-hypo also adds calcium: about {m.chlorine_side('calhypo65', 10)[1]:.0f} ppm of hardness for every 10 ppm of chlorine. "
             f"Trichlor and dichlor also add stabilizer: about {m.chlorine_side('trichlor', 10)[0]:.0f} and {m.chlorine_side('dichlor', 10)[0]:.0f} ppm of CYA per 10 ppm of chlorine, which builds up over a season."),
            ("How much free chlorine should my pool have?",
             "It depends on the stabilizer (CYA) level: Trouble Free Pool's chart gives a target of 4–6 ppm at 30 ppm CYA and 5–7 ppm at 40 ppm for pools without a salt cell. "
             "Test first, then dose the difference."),
            ("Can I mix two kinds of chlorine to save time?",
             "No. Never mix pool chemicals, and never put one kind of chlorine into a feeder, bucket or scoop that held another: some combinations react violently. "
             "Add each product to the pool water separately."),
            ("How long after adding chlorine can you swim?",
             "Follow the product label. As a rule, let the pump circulate the water, test again, and swim only when the free chlorine is back within the range for your pool."),
        ], "t-pool", ("poolpro", "chlorine", POOL_PITCH), "chlor", pool_form(15000), POOL_RESULT, "Chlorine charts and worked example", POOL_NOTE,
        extra=c.related("More pool tools", [(ACID_PAGE_PATH, "Muriatic acid calculator"), ("pool/csi-calculator.html", "CSI and LSI calculator"), ("pool/pool-chemical-calculator.html", "Pool chemical calculator")]),
        embed=("pool-chlorine", 800), extra_ld=[opendata.POOL_CHLORINE_LD])


CSI_PAGE = "pool/csi-calculator.html"
ACID_PAGE_PATH = "pool/muriatic-acid-calculator.html"
BALANCE_SRC = '<a href="https://www.troublefreepool.com/threads/csi-formula.19688/">Trouble Free Pool forum, the CSI formula used by Pool Math</a>'
FORMULAS_REPO = "https://github.com/andronaft/pool-chemistry-formulas"


def csi_form():
    return (seg("bunit", "Temperature unit", [("f", "°F"), ("c", "°C")])
            + inp("bph", "pH", "", "7.6") + inp("btemp", "Water temperature", "(°F)", "80")
            + inp("bta", "Total alkalinity", "(ppm)", "80") + inp("bch", "Calcium hardness", "(ppm)", "300")
            + inp("bcya", "Stabilizer, CYA", "(ppm)", "40") + inp("bsalt", "Salt", "(ppm)", "0")
            + inp("bbor", "Borates", "(ppm)", "0", True))


CSI_RESULT = rows("b-csi", "Calcite saturation index", [("b-state", "Water is"), ("b-lsi", "LSI (Langelier)"), ("b-carb", "Carbonate alkalinity")]) \
    + '<p class="note">An index of one water sample, not a dose. Balanced water still needs sanitizer.</p>'


def sx(v):
    return ("+" if v >= 0 else "−") + f"{abs(v):.2f}"


def build_csi():
    base = dict(ta=80, temp_c=26.7, cya=40)
    t1 = table("CSI by pH and calcium hardness (TA 80, CYA 40, 80 °F, no salt)", ["Calcium hardness", "pH 7.2", "pH 7.5", "pH 7.8", "pH 8.2"],
               [[f"{ch} ppm"] + [sx(m.csi(ph, ch=ch, **base)) for ph in (7.2, 7.5, 7.8, 8.2)] for ch in (100, 200, 300, 400, 600)],
               src(BALANCE_SRC, "29 November 2026") + " Between −0.3 and +0.3 is balanced.")
    t2 = table("Same pH and TA, different stabilizer (pH 7.5, TA 80)", ["CYA", "Carbonate alkalinity", "CSI at CH 300, 80 °F"],
               [[f"{cya} ppm", f"{m.carbonate_alkalinity(7.5, 80, cya):.0f} ppm", sx(m.csi(7.5, 80, 300, 26.7, cya=cya))] for cya in (0, 30, 50, 80, 100)],
               "Part of what a total alkalinity test measures is cyanurate, which does not take part in calcium carbonate balance. "
               "The formula subtracts it before it works out the index.")
    t3 = table("Same water, different temperature (pH 7.6, TA 80, CH 300, CYA 40)", ["Water", "CSI"],
               [[f"{deg} °F ({(deg - 32) * 5 / 9:.0f} °C)", sx(m.csi(7.6, 80, 300, (deg - 32) * 5 / 9, cya=40))] for deg in (40, 60, 80, 90, 104)],
               "Cold water is more aggressive to plaster and grout; a heated spa leans towards scale.")
    ex = guides.example("pH 7.6, TA 80, CH 300, CYA 40, 80 °F", [
        f"Carbonate alkalinity: 80 minus the cyanurate share = {m.carbonate_alkalinity(7.6, 80, 40):.0f} ppm.",
        "CSI = pH − 6.9395 + log10(CH) + log10(carbonate alkalinity) − 2.56·√I ÷ (1 + 1.65·√I) − 1412.5 ÷ (°C + 273.15).",
        "I, the ionic strength, comes from calcium hardness, total alkalinity and salt.",
    ], f"Result: CSI {sx(m.csi(7.6, 80, 300, 26.7, cya=40))}.")
    answer = ("the calcite saturation index (CSI) says whether pool water tends to dissolve calcium from plaster and grout (below −0.3) "
              "or to leave scale (above +0.3). It needs pH, total alkalinity, calcium hardness and water temperature, and is more accurate with CYA, salt and borates.")
    c.page(
        CSI_PAGE, "Pool CSI Calculator (Calcite Saturation Index) and LSI | Free",
        "Free pool CSI and LSI calculator: enter pH, alkalinity, calcium hardness, CYA, salt and temperature to see if the water is corrosive, balanced or scaling.",
        "Pool", "Free pool tool", "Pool CSI and LSI calculator",
        "Is your water eating the plaster or leaving scale? Enter one test and see both saturation indexes, with the stabilizer taken out of the alkalinity.",
        answer, [t1, t2, t3, ex], [
            ("What is a good CSI for a pool?",
             "Between −0.3 and +0.3. Below that the water tends to dissolve calcium from plaster and grout; above it, calcium carbonate tends to come out as scale."),
            ("What is the difference between CSI and LSI?",
             "Both compare the water with calcium carbonate saturation. LSI is Langelier's index in Carrier's form; CSI is the version used by Trouble Free Pool's Pool Math, "
             "with its own term for ionic strength. The two can differ by a few tenths, so compare a reading with earlier readings of the same index."),
            ("Why does CYA change the result?",
             "A total alkalinity test counts cyanurate as alkalinity. Only the carbonate part matters for calcium carbonate, so the CYA share is subtracted first, "
             "and more stabilizer at the same TA gives a lower index."),
            ("How do I raise a low CSI?",
             "Raise pH, total alkalinity or calcium hardness. pH usually moves the index most. Change one thing, let the water circulate, test again, and follow the product label."),
            ("Does a vinyl or fiberglass pool need a balanced CSI?",
             "The surface does not need calcium the way plaster does, but metal parts and heaters still see the water. Follow the maker's ranges for your surface and equipment."),
            ("Can I check the formula?",
             f'Yes. The same formulas are open, with tests: <a href="{FORMULAS_REPO}">pool-chemistry-formulas on GitHub</a>.'),
        ], "t-pool", ("poolpro", "csi", POOL_PITCH), "csi", csi_form(), CSI_RESULT, "CSI charts and worked example",
        extra=c.related("More pool tools", [(ACID_PAGE_PATH, "Muriatic acid calculator"), ("pool/how-much-chlorine-to-add.html", "How much chlorine to add"),
                                            ("pool/pool-chemical-calculator.html", "Pool chemical calculator")]),
        embed=("pool-csi", 900), checked="29 November 2026")


ACID_PAGE = ACID_PAGE_PATH


def acid_form():
    return (seg("aunit", "Volume unit", [("gal", "US gallons"), ("l", "Litres")])
            + inp("avol", "Pool volume", "(US gallons)", "10000", True)
            + inp("aph", "pH now", "", "8.0") + inp("ato", "pH you want", "", "7.5")
            + inp("ata", "Total alkalinity", "(ppm)", "80") + inp("acya", "Stabilizer, CYA", "(ppm)", "40")
            + inp("abor", "Borates", "(ppm)", "0")
            + sel("astr", "Muriatic acid", [("31.45", "31.45 % (20° Baumé)", True), ("14.5", "14.5 %", False)], "(see the label)"))


ACID_RESULT = rows("a-amt", "Muriatic acid, in total", [("a-first", "Add first"), ("a-ta", "Alkalinity afterwards"), ("a-note", "Next")]) \
    + '<p class="note">An estimate from a model. Never add water to acid, never mix it with chlorine, wear goggles and gloves.</p>'

ACID_SAFETY = f"""<section class="safety"><h2>Before you add acid</h2><ul>
<li><b>The product label comes first.</b> Follow its directions and dose limits, even where this page says something different.</li>
<li><b>Never mix acid with chlorine</b> or any other chemical, and never share a scoop or bucket between them: mixing releases toxic gas.</li>
<li>Wear goggles and gloves, stand upwind, and keep children and pets away. Never add water to acid.</li>
<li>Pour slowly into the pool water with the pump running. Add about half, let it circulate, test again.</li>
<li>Store acid closed, upright and apart from chlorine.</li>
</ul><p class="note">More on storing and handling pool chemicals: {CDC} (read {c.CHECKED}). If someone breathes fumes or gets acid on skin or in the eyes, call emergency services or poison control.</p></section>"""


def floz(ml):
    v = ml / 29.5735
    return f"{v:.1f} fl oz" if v < 10 else f"{v:.0f} fl oz"


def build_acid():
    def dose(**kw):
        args = dict(ph=8.0, target=7.5, ta=80, cya=40)
        args.update(kw)
        return m.acid_dose(**args)[0]

    gal = 3.785411784
    t1 = table("31.45 % muriatic acid for pH 8.0 to 7.5 in 10,000 US gallons, no borates", ["Total alkalinity", "CYA 0", "CYA 40", "CYA 80"],
               [[f"{ta} ppm"] + [floz(dose(ta=ta, cya=cya)) for cya in (0, 40, 80)] for ta in (60, 80, 100, 120)],
               src("PoolPro's carbonate, cyanurate and borate buffer model, open in "
                   f'<a href="{FORMULAS_REPO}">pool-chemistry-formulas</a>', "29 November 2026")
               + " A model, not a laboratory measurement.")
    t2 = table("Borates change the dose most (TA 80, CYA 40, pH 8.0 to 7.5)", ["Borates", "Acid"],
               [[f"{b} ppm", floz(dose(borates=b))] for b in (0, 30, 50)],
               "Borate is a buffer of its own: it takes several times more acid to move the same pH.")
    t3 = table("Same water by pool size (TA 80, CYA 40, pH 8.0 to 7.5)", ["Pool volume", "31.45 % acid", "14.5 % acid"],
               [[f"{n(g)} gal", floz(dose(litres=g * gal)), floz(dose(litres=g * gal, strength=14.5))] for g in POOL_VOLUMES],
               "The dose scales with the volume.")
    after = m.acid_dose(8.0, 7.5, 80, 40)[1]
    ex = guides.example("10,000 gallons, pH 8.0 to 7.5, TA 80, CYA 40", [
        "Take the stabilizer's share out of the alkalinity reading: the rest is carbonate.",
        "Work out the alkalinity the same water would have at pH 7.5.",
        "The difference is what the acid has to remove.",
    ], f"Result: about {floz(dose())} of 31.45 % acid in total, with alkalinity near {after:.0f} ppm afterwards. Add about half first and test again.")
    answer = (f"to lower pH from 8.0 to 7.5 in 10,000 US gallons with total alkalinity 80 and CYA 40, it takes about {floz(dose())} of 31.45 % "
              "muriatic acid, added in portions. Higher alkalinity, stabilizer or borates need more.")
    c.page(
        ACID_PAGE, "Muriatic Acid Calculator: How Much to Lower Pool pH | Free",
        "Free pool acid calculator: how much muriatic acid lowers pH, from your pool's volume, pH, total alkalinity, stabilizer (CYA) and borates.",
        "Pool", "Free pool tool", "Muriatic acid calculator: lower pool pH",
        "The same pH reading can need very different amounts of acid. This calculator uses your alkalinity, stabilizer and borates too.",
        answer, [t1, t2, t3, ex], [
            ("How much muriatic acid do I need to lower pH from 8.0 to 7.5?",
             f"In 10,000 US gallons with TA 80 and 31.45 % acid, the model gives about {floz(dose(cya=0))} with no stabilizer and {floz(dose())} at CYA 40. "
             "Add about half, let the pump run, and test again."),
            ("Why do other calculators give a different number?",
             "Many use a formula fitted to pH, alkalinity and volume, without stabilizer as a separate buffer. Test kits, real acid strength and fill water differ too, "
             "which is why the dose goes in portions."),
            ("Does muriatic acid lower total alkalinity?",
             "Yes. Every dose that lowers pH also lowers TA; the result shows the alkalinity to expect on the next test."),
            ("Can I use this for dry acid?",
             "No. These amounts are for liquid muriatic (hydrochloric) acid. Dry acid is sodium bisulfate and is dosed by weight."),
            ("How long after adding acid can you swim?",
             "Follow the product label. Let the pump circulate the water, test again, and swim only when pH is back in your normal range."),
        ], "t-pool", ("poolpro", "acid", POOL_PITCH), "acid", acid_form(), ACID_RESULT, "Acid dose charts and worked example",
        ACID_SAFETY, extra=c.related("More pool tools", [(CSI_PAGE, "CSI and LSI calculator"), ("pool/how-much-chlorine-to-add.html", "How much chlorine to add")]),
        embed=("pool-acid", 900), checked="29 November 2026")


def build():
    build_pitch()
    build_bundles()
    build_shift_hub()
    build_rest_page()
    for key in SHIFTS:
        build_shift(key)
    build_garage()
    build_slab()
    build_rebar()
    build_pool()
    build_csi()
    build_acid()


# Rows for the methodology page (trust.METHODS): (calculator, page, tables and formulas, assumptions, limits).
METHODS = [
    ("Roof pitch chart and shingle bundles calculator", "roofing/roof-pitch-multiplier-chart.html",
     ["Slope factor = &radic;(12&sup2; + rise&sup2;) &divide; 12; hip and valley factor = &radic;(2 &times; 12&sup2; + rise&sup2;) &divide; 12. Exact geometry, the same as in the RoofCalc app.",
      "One square is 100 sq ft; three bundles to the square (Owens Corning, read 12 November 2026), 33.3 sq ft per bundle."],
     ["Every plane of the roof has the same pitch.", "The footprint includes the overhangs."],
     ["Field shingles only: starter, ridge cap, underlayment, drip edge and nails are not counted.",
      "Coverage per bundle differs between products: read the wrapper.", "Code limits for low slopes follow the IRC; your local code may differ."]),
    ("Concrete slab calculator and slab sizes", SLAB_PAGE,
     ["Volume = length &times; width &times; thickness; 27 cu ft to the cubic yard; ready-mix rounded up to the next quarter yard.",
      "Bag yields from the QUIKRETE Concrete Mix No. 1101 data sheet: 0.60, 0.45 and 0.30 cu ft for 80, 60 and 40 lb bags (read 12 November 2026).",
      "Rebar: bars each way = spaces rounded up + 1, #4 bar at 0.668 lb per foot (ASTM A615), 20 ft sticks, laps of 40 bar diameters."],
     ["A flat rectangular slab of even thickness.", "10 % extra unless you change it; bars 3 in clear of the edges."],
     ["It sizes an order. Thickness, reinforcement, joints and base come from your plans, engineer or building department.",
      "Lap length depends on the concrete, the bar and the spacing: the engineer gives it."]),
    ("Rebar size chart and weight calculator", REBAR_PAGE,
     ["Nominal diameters: US #3 to #18 in inches (ASTM A615/A615M, as printed by Caltrans Bridge Design Details 13.1), European &Oslash;6 to &Oslash;40 mm (EN 10080 series), Canadian 10M to 55M (CSA G30.18, as printed in the RSIC Manual of Standard Practice); read 26 November 2026.",
      "Area = &pi;/4 &times; d&sup2;; mass = area &times; 7,850 kg/m&sup3;; weight of a list = mass per length &times; number of bars &times; bar length."],
     ["Nominal size: the diameter of a plain round bar with the same mass per length."],
     ["Standards print rounded nominal areas and masses, up to 0.6 % from these.", "Real bars vary within the mill tolerance.",
      "Grades, bends, laps and substitutions come from the standards, the design code and the engineer."]),
    ("Garage floor epoxy calculator", "coating/garage-floor-epoxy-calculator.html",
     ["Gallons = area &times; mils &divide; (1,604 &times; solids by volume) &times; (1 + waste), as on the epoxy coverage calculator.",
      "System presets (solids and thickness) are the CoatCalc app's mid-range values from makers' data sheets (read October 2026)."],
     ["One coat of one product at the dry film thickness you enter."],
     ["The garage sizes are examples, not a standard: measure the floor.", "Use the solids and coverage on your own product's data sheet."]),
    ("Pool chlorine calculator", "pool/how-much-chlorine-to-add.html",
     ["ppm &times; litres = milligrams of chlorine, divided by the product's label strength: the same maths as the pool chemical calculator and the PoolPro app.",
      "Stabilizer from dichlor and trichlor and calcium from cal-hypo follow from the molar masses.",
      "Free chlorine by stabilizer level: Trouble Free Pool's FC/CYA chart (read 12 November 2026)."],
     ["The pool volume and the strength on the label are right."],
     ["The product label comes first, including its largest single dose.", "Never mix pool chemicals. Add in portions and test again.",
      "It does not handle pH, alkalinity or water balance."]),
    ("Pool CSI and LSI calculator", "pool/csi-calculator.html",
     ["CSI = pH &minus; 6.9395 + log CH + log carbonate alkalinity &minus; 2.56&radic;I &divide; (1 + 1.65&radic;I) &minus; 1412.5 &divide; (&deg;C + 273.15), the formula used by Trouble Free Pool (read 29 November 2026).",
      "LSI in Carrier's form, on the same carbonate alkalinity, with TDS the larger of 1,000 ppm and the salt reading. The same formulas as in the PoolPro app."],
     ["One sample, with the readings in ppm and the temperature of the water."],
     ["An index, not a dose and not a sanitation check.", "It is only as good as the test kit.", "The &plusmn;0.3 band is a convention."]),
    ("Muriatic acid calculator", "pool/muriatic-acid-calculator.html",
     ["Total alkalinity is split into carbonate, cyanurate (pKa 6.83) and borate (pKa 9.11); carbonate uses apparent pKa 6.3 and 10.2. The acid is the alkalinity difference between the two pH values.",
      "Hydrochloric acid density taken as 1 + 0.005 &times; % strength. The same model as in the PoolPro app."],
     ["Typical pool water near 25 &deg;C, and readings from one test."],
     ["Not compared with a laboratory: add in portions and test again.", "Only for lowering pH with liquid muriatic acid; not for dry acid.",
      "The product label and its largest single dose come first."]),
    ("Shift pattern calendars", "shifts/",
     ["Each rota is written out day by day and counted: hours per week = hours per cycle &divide; cycle days &times; 7; days off a year = days off per cycle &divide; cycle days &times; 365.25.",
      "The sequences are those of the ShiftWise app where it has the pattern, and of the sources named on each page (read 12 November 2026)."],
     ["Every shift has the same length; the calendar year is counted day by day."],
     ["Scheduled hours only: unpaid breaks, leave, overtime and public holidays are not counted.", "Employers run variants of every pattern: go by your own rota."]),
    ("Minimum rest between shifts and public holidays", REST_PAGE,
     ["Daily rest: the rule as each country's statute states it, read on the official text on 26 November 2026 (the law and article are linked in the table).",
      "UK bank holidays: the gov.uk list; other countries: fixed dates, Easter by the anonymous Gregorian algorithm (the Orthodox one for Ukraine) and the "
      "weekday rules of each national law, the same dates as the ShiftWise app."],
     ["Adult workers on an ordinary contract.", "National holidays only."],
     ["Collective agreements, sector rules and the exceptions written into each law can change the rest for a particular job.",
      "Regional and local holidays are not listed; whether a holiday is a paid day off depends on the contract.", "Not legal advice."]),
]
