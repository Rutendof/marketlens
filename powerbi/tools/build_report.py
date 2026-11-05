"""MarketLens Power BI report, designed: field-green sidebar with page navigation and synced filters, page
headers, KPI cards with accent bars, white panels on warm paper (drawn into per-page background images), styled
tables, a coverage heatmap, Top N rankings and licence citations on every page.

Brand follows the web app (frontend/app/globals.css). From the repository root, with the backend virtualenv
(it has numpy and Pillow; the background art uses Windows' Segoe UI fonts):

    backend/.venv/Scripts/python powerbi/tools/build_report.py .

Regenerates the model and report definitions and the background images; keeps Desktop's .pbi/ cache and
.platform files. Close Power BI Desktop first. Edits made in Desktop are overwritten, so copy them back here.
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import build_model as model  # noqa: E402  (semantic model generator, same argv)

ROOT = Path(sys.argv[1]) / "powerbi"
REPORT = ROOT / "MarketLens.Report"
RES = REPORT / "StaticResources" / "RegisteredResources"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"

# ---------------------------------------------------------------- brand tokens (web app, light theme)
INK, INK2, MUTED = "#1B1A16", "#4A473E", "#6B6759"
PAPER, CARD, LINE, GRID = "#F4F2EC", "#FFFEFB", "#DEDAD0", "#E7E3D9"
GREEN, GREEN_SOFT = "#1D6040", "#E2EEE5"
SIDEBAR, SIDEBAR_END, SIDEBAR_ACTIVE = "#14271C", "#10201A", "#1D6040"
SIDE_TEXT, SIDE_MUTED, SIDE_LINE = "#E9EFE9", "#9DB3A5", "#2A4535"
OCHRE, OCHRE_INK = "#D9A441", "#8A5F12"
# validated categorical palette (series-1..5): blue, orange, green, amber, pink
BLUE, ORANGE, TEAL, AMBER, PINK = "#2A78D6", "#EB6834", "#1BAF7A", "#EDA100", "#E87BA4"
PALETTE = [BLUE, ORANGE, TEAL, AMBER, PINK]

PAGE_W, PAGE_H = 1280, 720
SIDEBAR_W = 220
X0, XR = 244, 1256
W = XR - X0
GAP = 12
TOP, BOTTOM = 92, 684


def solid(c):
    return {"solid": {"color": c}}


def lit(value) -> dict:
    if isinstance(value, bool):
        v = "true" if value else "false"
    elif isinstance(value, int):
        v = f"{value}L"
    elif isinstance(value, float):
        v = f"{value}D"
    else:
        v = "'" + str(value).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": v}}}


def fill(c):
    return {"solid": {"color": lit(c)}}


def tint(c, k):
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return "#{:02X}{:02X}{:02X}".format(*(round(v + (255 - v) * k) for v in (r, g, b)))


def shade(c, k):
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return "#{:02X}{:02X}{:02X}".format(*(round(v * (1 - k)) for v in (r, g, b)))


# Accent colours (all pairs used below checked for WCAG AA: white on shade(c, .35) >= 5.9:1, card inks on
# tint(c, .9) >= 4.8:1). Each page has one accent, repeated on its nav dot, header band, panel stripes and charts.
LEAF, SKY, CLAY, GOLD, ROSE, MINT = "#1F7A4D", "#2A78D6", "#EB6834", "#C98500", "#D55181", "#1BAF7A"
PAGE_ACCENT = {"overview": LEAF, "trends": SKY, "cities": CLAY, "quality": GOLD}


# ---------------------------------------------------------------- model additions
model.MEASURES += [
    ("Prices", "City markets", "Coverage", "#,0", "Distinct WFP town and city markets with a price in the filter.",
     'CALCULATE ( DISTINCTCOUNT ( Prices[Market ID] ), Markets[Market type] = "City market" )'),
    ("Prices", "Years covered", "Coverage", None, "First and last year with a price in the filter.",
     'VAR f = MIN ( Prices[Year] ) VAR l = MAX ( Prices[Year] ) RETURN IF ( NOT ISBLANK ( f ), '
     'IF ( f = l, FORMAT ( f, "0" ), FORMAT ( f, "0" ) & "–" & FORMAT ( l, "0" ) ) )'),
    ("Prices", "Latest", "Coverage", None, "Latest period as a year (annual series) or month (monthly series).",
     'VAR d = MAX ( Prices[Period] ) RETURN IF ( NOT ISBLANK ( d ), IF ( SELECTEDVALUE ( Prices[Frequency] ) = "monthly", '
     'FORMAT ( d, "mmm yyyy" ), FORMAT ( d, "yyyy" ) ) )'),
    ("Prices", "Median price, latest year", "Prices", "#,0.00",
     "Median price across the selected markets in the latest year with data. Blank when series are mixed.",
     "VAR y = YEAR ( MAX ( Prices[Period] ) ) RETURN CALCULATE ( [Median price], Prices[Year] = y, REMOVEFILTERS ( 'Calendar' ) )"),
    ("Prices", "Change in latest year", "Prices", "+0.0%;-0.0%;0.0%",
     "Change in the median price from the year before the latest year to the latest year. For monthly series the "
     "latest year may be partial.",
     "VAR y = YEAR ( MAX ( Prices[Period] ) ) VAR cur = CALCULATE ( [Median price], Prices[Year] = y, REMOVEFILTERS ( 'Calendar' ) ) "
     "VAR prev = CALCULATE ( [Median price], Prices[Year] = y - 1, REMOVEFILTERS ( 'Calendar' ) ) RETURN DIVIDE ( cur - prev, prev )"),
    ("Prices", "Price in latest year", "Prices", "#,0.00",
     "Per market or country: its median price in its own latest year, if that year is within five years of the newest "
     "data in the selection. Keeps old or one-off values from dominating rankings.",
     "VAR y = MAX ( Prices[Year] ) VAR newest = CALCULATE ( MAX ( Prices[Year] ), ALLSELECTED ( Markets ) ) "
     "RETURN IF ( y >= newest - 4, CALCULATE ( [Median price], Prices[Year] = y, REMOVEFILTERS ( 'Calendar' ) ) )"),
]

# ---------------------------------------------------------------- theme
THEME = {
    "name": "MarketLens",
    "dataColors": PALETTE + ["#7B61D9", "#3A9BEA", "#1D6040", "#C98500", "#6B6759"],
    "background": CARD, "foreground": INK, "tableAccent": GREEN,
    "good": GREEN, "neutral": OCHRE_INK, "bad": "#B3261E",
    "minimum": tint(GREEN, 0.92), "center": tint(GREEN, 0.5), "maximum": GREEN,
    "textClasses": {
        "title": {"fontFace": "Segoe UI Semibold", "fontSize": 12, "color": INK},
        "header": {"fontFace": "Segoe UI Semibold", "fontSize": 10, "color": INK},
        "label": {"fontFace": "Segoe UI", "fontSize": 9, "color": MUTED},
        "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 24, "color": INK},
    },
    "visualStyles": {
        "*": {"*": {
            # Panels are drawn into the page background image, so visuals are transparent on top of them.
            "background": [{"show": False}],
            "border": [{"show": False}],
            "dropShadow": [{"show": False}],
            "visualHeader": [{"show": False}],
            "padding": [{"top": 10, "bottom": 8, "left": 14, "right": 14}],
            "title": [{"show": True, "fontFamily": "Segoe UI Semibold", "fontSize": 12, "fontColor": solid(INK),
                       "alignment": "left"}],
            "subTitle": [{"fontColor": solid(MUTED), "fontSize": 9}],
            "categoryAxis": [{"showAxisTitle": False, "gridlineShow": False, "labelColor": solid(MUTED),
                              "fontSize": 9, "concatenateLabels": False}],
            "valueAxis": [{"showAxisTitle": False, "gridlineShow": True, "gridlineColor": solid(GRID),
                           "gridlineStyle": "dashed", "labelColor": solid(MUTED), "fontSize": 9,
                           "labelDisplayUnits": 0}],
            "legend": [{"show": True, "position": "TopRight", "fontSize": 9, "labelColor": solid(INK2)}],
        }},
        "page": {"*": {"outspace": [{"color": solid(PAPER)}]}},
        "barChart": {"*": {"valueAxis": [{"show": False}],
                           "labels": [{"show": True, "color": solid(INK2), "fontSize": 9, "labelPosition": "OutsideEnd"}]}},
        "clusteredBarChart": {"*": {"valueAxis": [{"show": False}],
                                    "labels": [{"show": True, "color": solid(INK2), "fontSize": 9}]}},
        "columnChart": {"*": {"labels": [{"show": False}]}},
        "lineChart": {"*": {"lineStyles": [{"strokeWidth": 2, "showMarker": True, "markerSize": 4}],
                            "legend": [{"show": False}]}},
        "donutChart": {"*": {"legend": [{"show": True, "position": "Bottom", "fontSize": 9}],
                             "labels": [{"show": True, "labelStyle": "Percent of total", "fontSize": 10,
                                         "color": solid(INK)}],
                             "slices": [{"innerRadiusRatio": 66}]}},
        "card": {"*": {
            "labels": [{"color": solid(INK), "fontSize": 24, "fontFamily": "Segoe UI Semibold", "labelDisplayUnits": 0}],
            "categoryLabels": [{"show": True, "color": solid(MUTED), "fontSize": 10, "fontFamily": "Segoe UI"}],
            "title": [{"show": False}]}},
        "slicer": {"*": {
            "header": [{"show": True, "fontColor": solid(INK2), "textSize": 9, "fontFamily": "Segoe UI Semibold"}],
            "items": [{"fontColor": solid(INK), "textSize": 10, "background": solid(CARD)}],
            "title": [{"show": False}],
            "padding": [{"top": 4, "bottom": 4, "left": 10, "right": 10}]}},
        "tableEx": {"*": {
            "columnHeaders": [{"backColor": solid(SIDEBAR), "fontColor": solid("#FFFFFF"),
                               "fontFamily": "Segoe UI Semibold", "fontSize": 9}],
            "values": [{"fontColorPrimary": solid(INK), "backColorPrimary": solid(CARD),
                        "fontColorSecondary": solid(INK), "backColorSecondary": solid("#F7F5EF"), "fontSize": 9}],
            "grid": [{"gridHorizontal": True, "gridHorizontalColor": solid(GRID), "gridVertical": False,
                      "rowPadding": 4, "outlineColor": solid(LINE)}],
            "total": [{"totals": False}]}},
        "pivotTable": {"*": {
            "columnHeaders": [{"backColor": solid(SIDEBAR), "fontColor": solid("#FFFFFF"),
                               "fontFamily": "Segoe UI Semibold", "fontSize": 9, "wordWrap": True}],
            "rowHeaders": [{"fontColor": solid(INK), "fontFamily": "Segoe UI Semibold", "fontSize": 9}],
            "values": [{"fontColorPrimary": solid(INK), "fontSize": 9}],
            "grid": [{"gridHorizontal": True, "gridHorizontalColor": solid(CARD), "gridVertical": True,
                      "gridVerticalColor": solid(CARD), "rowPadding": 5}],
            "subTotals": [{"rowSubtotals": False, "columnSubtotals": False}]}},
    },
}

# ---------------------------------------------------------------- visual builders
NO_FRAME = {"background": [{"properties": {"show": lit(False)}}],
            "border": [{"properties": {"show": lit(False)}}],
            "dropShadow": [{"properties": {"show": lit(False)}}],
            "title": [{"properties": {"show": lit(False)}}]}

MEASURE_TABLE = {name: table for table, name, *_ in model.MEASURES}

# Power BI's card centres its content about 20px below the middle of its box, so card visuals are nudged up
# inside their drawn panels and lose their padding; the text then sits in the optical centre of the panel.
NO_PAD = {"padding": [{"properties": {"top": lit(0.0), "bottom": lit(0.0), "left": lit(0.0), "right": lit(0.0)}}]}
CARD_NUDGE = (22, -16, -28, 0)       # clear the accent bar on the left, lift the figure and label
BANNER_NUDGE = (22, -13, -32, 0)


def col(table, column):
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": column}}


def measure(name):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": MEASURE_TABLE[name]}}, "Property": name}}


def src_field(field, alias):
    """Same field, referenced through a query alias (filters use From/Source aliases)."""
    kind = "Column" if "Column" in field else "Measure"
    return {kind: {"Expression": {"SourceRef": {"Source": alias}}, "Property": field[kind]["Property"]}}


def entity_of(field):
    kind = "Column" if "Column" in field else "Measure"
    return field[kind]["Expression"]["SourceRef"]["Entity"]


def proj(field, role, vtype, display=None):
    kind = "Column" if "Column" in field else "Measure"
    entity, prop = entity_of(field), field[kind]["Property"]
    p = {"field": field, "queryRef": f"{entity}.{prop}", "nativeQueryRef": prop}
    if kind == "Column" and (role != "Values" or vtype == "slicer"):
        p["active"] = True
    if display:
        p["displayName"] = display
    return p


class Page:
    def __init__(self, name, title, subtitle):
        self.name, self.title, self.subtitle = name, title, subtitle
        self.accent = PAGE_ACCENT[name]
        self.visuals, self.panels = [], []
        self.n = 0
        self.filters = []

    def add(self, key, vtype, pos, roles=None, title=None, objects=None, vco=None, sort=None, filters=None,
            sync=None, panel="chart", accent=None, displays=None, nudge=(0, 0, 0, 0)):
        x, y, w, h = pos
        if panel:
            self.panels.append((x, y, w, h, panel, accent or self.accent))
        x, y, w, h = x + nudge[0], y + nudge[1], w + nudge[2], h + nudge[3]
        self.n += 1
        name = model.short(self.name, key)
        v = {"visualType": vtype, "drillFilterOtherVisuals": True}
        if roles:
            displays = displays or {}
            v["query"] = {"queryState": {
                role: {"projections": [proj(f, role, vtype, displays.get(i if role == "Values" else None))
                                       for i, f in enumerate(fields)]}
                for role, fields in roles.items()}}
            if sort:
                field, direction = sort
                v["query"]["sortDefinition"] = {"sort": [{"field": field, "direction": direction}],
                                                "isDefaultSort": False}
        if objects:
            v["objects"] = objects
        container = dict(vco or {})
        if title:
            container["title"] = [{"properties": {"show": lit(True), "text": lit(title)}}]
        if container:
            v["visualContainerObjects"] = container
        if sync:
            v["syncGroup"] = {"groupName": sync, "fieldChanges": True, "filterChanges": True}
        body = {"$schema": f"{SCHEMA}/visualContainer/2.13.0/schema.json", "name": name,
                "position": {"x": x, "y": y, "z": self.n * 1000, "width": w, "height": h, "tabOrder": self.n * 1000},
                "visual": v}
        if filters:
            body["filterConfig"] = {"filters": filters}
        self.visuals.append((name, body))
        return name


def run(text, size, color, bold=False):
    return {"textRuns": [{"value": text, "textStyle": {
        "fontSize": f"{size}pt", "color": color, "fontFamily": "Segoe UI Semibold" if bold else "Segoe UI"}}]}


def textbox(page, key, pos, paragraphs):
    page.add(key, "textbox", pos, objects={"general": [{"properties": {"paragraphs": paragraphs}}]},
             vco=dict(NO_FRAME), panel=None)


def topn(field, by, n):
    """Keep the n values of `field` with the highest `by` measure."""
    t, m = entity_of(field), entity_of(by)
    froms = [{"Name": "f", "Entity": t, "Type": 0}] + ([{"Name": "m", "Entity": m, "Type": 0}] if m != t else [])
    by_src = "m" if m != t else "f"
    return {"name": model.short("topn", t, json.dumps(field), str(n)), "field": field, "type": "TopN",
            "howCreated": "User",
            "filter": {"Version": 2,
                       "From": [{"Name": "subquery", "Type": 2, "Expression": {"Subquery": {"Query": {
                           "Version": 2, "From": froms,
                           "Select": [{**src_field(field, "f"), "Name": "field"}],
                           "OrderBy": [{"Direction": 2, "Expression": src_field(by, by_src)}],
                           "Top": n}}}},
                                {"Name": "f", "Entity": t, "Type": 0}],
                       "Where": [{"Condition": {"In": {"Expressions": [src_field(field, "f")],
                                                       "Table": {"SourceRef": {"Source": "subquery"}}}}}]}}


def equals_filter(field, value):
    t = entity_of(field)
    return {"Version": 2, "From": [{"Name": "f", "Entity": t, "Type": 0}],
            "Where": [{"Condition": {"In": {"Expressions": [src_field(field, "f")],
                                            "Values": [[{"Literal": {"Value": "'" + value.replace("'", "''") + "'"}}]]}}}]}


def slicer(page, key, pos, field, label, sync=None, default=None, single=False, dark=False):
    objects = {"data": [{"properties": {"mode": lit("Dropdown")}}],
               "header": [{"properties": {"show": lit(True), "text": lit(label)}}]}
    if single:
        objects["selection"] = [{"properties": {"singleSelect": lit(True), "strictSingleSelect": lit(True)}}]
    if default:
        objects["general"] = [{"properties": {"filter": {"filter": equals_filter(field, default)}}}]
    page.add(key, "slicer", pos, {"Values": [field]}, objects=objects, vco=dict(NO_FRAME), sync=sync,
             panel="slicer_dark" if dark else "slicer")


def card(page, key, pos, m, label, accent):
    page.add(key, "card", pos, {"Values": [measure(m)]}, displays={0: label}, vco={**NO_FRAME, **NO_PAD},
             nudge=CARD_NUDGE,
             objects={"labels": [{"properties": {"color": fill(INK), "fontSize": lit(22.0),
                                                 "labelDisplayUnits": lit(1.0)}}],
                      "categoryLabels": [{"properties": {"show": lit(True), "color": fill(shade(accent, 0.3)),
                                                         "fontFamily": lit("Segoe UI Semibold")}}]},
             panel="kpi", accent=accent)


def solid_bars(c):
    """One solid colour per chart; data labels carry the values."""
    return {"dataPoint": [{"properties": {"fill": fill(c)}}],
            "categoryAxis": [{"properties": {"maxMarginFactor": lit(50)}}],
            "legend": [{"properties": {"show": lit(False)}}]}


def rainbow(field):
    return {"Series": [field]}


RAINBOW_OBJECTS = {"legend": [{"properties": {"show": lit(False)}}],
                   "categoryAxis": [{"properties": {"maxMarginFactor": lit(50)}}],
                   # segment labels would sit on the coloured bar; show the total at the bar's end in ink instead
                   "labels": [{"properties": {"show": lit(False)}}],
                   "totals": [{"properties": {"show": lit(True), "color": fill(INK2), "fontSize": lit(9.0)}}]}


def gradient(m, c):
    """Bars shaded by value: light tint of c for the smallest, full c for the largest."""
    rule = {"FillRule": {"Input": measure(m), "FillRule": {"linearGradient2": {
        "min": {"color": {"Literal": {"Value": f"'{tint(c, 0.55)}'"}}},
        "max": {"color": {"Literal": {"Value": f"'{c}'"}}},
        "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}
    return {"dataPoint": [{"properties": {"fill": {"solid": {"color": {"expr": rule}}}},
                           "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}],
            "categoryAxis": [{"properties": {"maxMarginFactor": lit(50)}}],
            "legend": [{"properties": {"show": lit(False)}}]}


def table_style(c):
    """Tables use the theme's dark green header on every page."""
    return {}


def colour(c):
    """Single-series fill, plus room for long category names on bar charts."""
    return {"dataPoint": [{"properties": {"fill": fill(c)}}],
            "categoryAxis": [{"properties": {"maxMarginFactor": lit(50)}}]}


def cols(n, y, h, widths=None):
    widths = widths or [1] * n
    unit = (W - GAP * (n - 1)) / sum(widths)
    out, x = [], X0
    for wt in widths:
        out.append((round(x), y, round(unit * wt), h))
        x += unit * wt + GAP
    return out


PAGES = [("overview", "Overview"), ("trends", "Price trends"), ("cities", "City markets"), ("quality", "Data quality")]
NAV_Y = 112
NAV_H = 34
FILTER_Y = 318
FILTER_H, FILTER_STEP = 64, 72


def chrome(page):
    """Sidebar navigation, synced filters and note, page header and footer (panels drawn in the image)."""
    for i, (target, label) in enumerate(PAGES):
        page.add(f"nav_{target}", "actionButton", (12, NAV_Y + i * (NAV_H + 6), SIDEBAR_W - 24, NAV_H),
                 objects={
                     "icon": [{"properties": {"show": lit(False)}}],
                     "text": [{"properties": {"show": lit(False)}}],
                     "fill": [{"properties": {"show": lit(False)}}],
                     "outline": [{"properties": {"show": lit(False)}}],
                 },
                 vco={**NO_FRAME,
                      "padding": [{"properties": {"top": lit(0.0), "bottom": lit(0.0), "left": lit(0.0), "right": lit(0.0)}}],
                      "visualLink": [{"properties": {"show": lit(True), "type": lit("PageNavigation"),
                                                     "navigationSection": lit(target)}}]},
                 panel=None)
    for i, (field, label) in enumerate([(col("Datasets", "Source"), "Source"),
                                        (col("Markets", "Country"), "Country"),
                                        (col("Products", "Category"), "Category")]):
        slicer(page, f"filter_{label}", (12, FILTER_Y + i * FILTER_STEP, SIDEBAR_W - 24, FILTER_H), field, label,
               sync=f"sync_{label.lower()}", dark=True)
    textbox(page, "side_note", (12, 548, SIDEBAR_W - 24, 96), [
        run("Comparable series only", 9, SIDE_TEXT, bold=True),
        run("Prices are summarised only within one series. Mixed selections stay blank on purpose.", 8.5,
            SIDE_MUTED),
    ])
    tight = {**NO_FRAME, "padding": [{"properties": {"top": lit(0.0), "bottom": lit(0.0), "left": lit(0.0),
                                                     "right": lit(0.0)}}]}
    page.add("header_title", "textbox", (X0, 14, W, 32), panel=None, vco=tight,
             objects={"general": [{"properties": {"paragraphs": [run(page.title, 18, INK, bold=True)]}}]})
    page.add("header_sub", "textbox", (X0, 48, W, 22), panel=None, vco=tight,
             objects={"general": [{"properties": {"paragraphs": [run(page.subtitle, 10, MUTED)]}}]})
    textbox(page, "footer", (X0 - 6, 690, W + 12, 26), [run(
        "Sources: FAO. 2026. FAOSTAT: Producer Prices. Licence: CC BY 4.0 · World Food Programme. 2026. Global - Food "
        "Prices, Humanitarian Data Exchange. Licence: CC BY-IGO. Historical records, not current prices.", 7.5, MUTED)])


# ---------------------------------------------------------------- pages
P, M, PR, D, C, I = "Prices", "Markets", "Products", "Datasets", "Calendar", "Imports"


def overview():
    pg = Page("overview", "Food prices at a glance",
              "What farmers are paid in 182 countries (FAOSTAT) and what food costs in 2,703 town and city markets (WFP).")
    chrome(pg)
    k = cols(4, TOP, 92)
    card(pg, "k_records", k[0], "Price records", "Price records", LEAF)
    card(pg, "k_products", k[1], "Products reported", "Products", SKY)
    card(pg, "k_countries", k[2], "Countries reporting", "Countries", OCHRE)
    card(pg, "k_cities", k[3], "City markets", "City markets", CLAY)
    a, b = cols(2, TOP + 104, 262, [1.4, 1])
    pg.add("by_year", "columnChart", a,
           {"Category": [col(C, "Year")], "Series": [col(D, "Source")], "Y": [measure("Price records")]},
           "Price records per year", sort=(col(C, "Year"), "Ascending"),
           objects={"categoryAxis": [{"properties": {"start": lit(1990.0), "end": lit(2026.0)}}]})
    pg.add("top_products", "barChart", b,
           {"Category": [col(PR, "Product")], **rainbow(col(PR, "Product")), "Y": [measure("Countries reporting")]},
           "Most widely reported products", sort=(measure("Countries reporting"), "Descending"),
           objects=RAINBOW_OBJECTS,
           filters=[topn(col(PR, "Product"), measure("Countries reporting"), 8)])
    a, b = cols(2, TOP + 104 + 262 + GAP, BOTTOM - (TOP + 104 + 262 + GAP), [1.4, 1])
    pg.add("series_table", "tableEx", a,
           {"Values": [col(D, "Source"), col(P, "Price type"), col(P, "Frequency"), col(P, "Currency kind"),
                       measure("Price records"), measure("Markets reporting"), measure("Years covered")]},
           "What can be compared", sort=(measure("Price records"), "Descending"), objects=table_style(LEAF),
           displays={3: "Currency", 4: "Records", 5: "Markets", 6: "Years"})
    pg.add("by_source", "donutChart", b, {"Category": [col(D, "Source")], "Y": [measure("Price records")]},
           "Records by source")
    return pg


def trends():
    pg = Page("trends", "Price trends",
              "One product, one series, any set of markets. Change the series to compare like with like.")
    chrome(pg)
    s = cols(3, TOP, 54, [1.1, 1.5, 1])
    slicer(pg, "product", s[0], col(PR, "Product"), "Product", default="Maize (corn)", single=True)
    slicer(pg, "series", s[1], col(P, "Series"), "Series", default="producer · USD/tonne · annual", single=True)
    slicer(pg, "market", s[2], col(M, "Market"), "Market")
    pg.add("comparability", "card", (X0, TOP + 66, W, 46), {"Values": [measure("Comparability")]},
           vco={**NO_FRAME, **NO_PAD}, panel="banner", accent=OCHRE, nudge=BANNER_NUDGE,
           objects={"labels": [{"properties": {"color": fill(INK), "fontSize": lit(11.0),
                                               "fontFamily": lit("Segoe UI Semibold")}}],
                    "categoryLabels": [{"properties": {"show": lit(False)}}]})
    k = cols(4, TOP + 124, 86)
    card(pg, "k_median", k[0], "Median price, latest year", "Median price, latest year", LEAF)
    card(pg, "k_change", k[1], "Change in latest year", "Change from the year before", SKY)
    card(pg, "k_markets", k[2], "Markets reporting", "Markets reporting", OCHRE)
    card(pg, "k_latest", k[3], "Latest", "Latest data", CLAY)
    y = TOP + 124 + 86 + GAP
    a, b = cols(2, y, BOTTOM - y, [1.62, 1])
    pg.add("line", "areaChart", a, {"Category": [col(C, "Month start")], "Y": [measure("Median price")]},
           "Median price over time", sort=(col(C, "Month start"), "Ascending"),
           objects={"dataPoint": [{"properties": {"fill": fill(SKY)}}],
                    "lineStyles": [{"properties": {"strokeWidth": lit(2), "showMarker": lit(True),
                                                   "markerSize": lit(4)}}]})
    pg.add("by_country", "barChart", b, {"Category": [col(M, "Country")], "Y": [measure("Price in latest year")]},
           "Highest prices, latest year (top 12)", sort=(measure("Price in latest year"), "Descending"),
           objects=gradient("Price in latest year", SKY),
           filters=[topn(col(M, "Country"), measure("Price in latest year"), 12)])
    return pg


def cities():
    pg = Page("cities", "City markets",
              "WFP retail and wholesale prices from town and city markets, monthly, in local currency.")
    chrome(pg)
    pg.filters = [{"name": model.short("cities", "wfp_only"), "field": col(M, "Source"), "type": "Categorical",
                   "filter": equals_filter(col(M, "Source"), "WFP"), "howCreated": "User", "isHiddenInViewMode": True}]
    k = cols(4, TOP, 92)
    card(pg, "k_cities", k[0], "City markets", "City markets", LEAF)
    card(pg, "k_countries", k[1], "Countries reporting", "Countries", SKY)
    card(pg, "k_products", k[2], "Products reported", "Products", OCHRE)
    card(pg, "k_converted", k[3], "Converted share", "WFP's USD conversions", CLAY)
    y = TOP + 104
    a, b = cols(2, y, BOTTOM - y, [0.78, 1.7])
    pg.add("per_country", "barChart", a, {"Category": [col(M, "Country")], "Y": [measure("City markets")]},
           "City markets per country (top 15)", sort=(measure("City markets"), "Descending"),
           objects=gradient("City markets", CLAY), filters=[topn(col(M, "Country"), measure("City markets"), 15)])
    heat = {"FillRule": {"Input": measure("City markets"), "FillRule": {"linearGradient2": {
        "min": {"color": {"Literal": {"Value": f"'{tint(GREEN, 0.92)}'"}}},
        "max": {"color": {"Literal": {"Value": f"'{tint(GREEN, 0.45)}'"}}},
        "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}
    pg.add("heatmap", "pivotTable", b,
           {"Rows": [col(M, "Country")], "Columns": [col(PR, "Category")], "Values": [measure("City markets")]},
           "Where each category is priced: city markets per country",
           objects={**table_style(CLAY),
                    # starting widths so the eight category columns fit the panel; headers wrap. Auto-size stays on,
                    # as set in Power BI Desktop when the report was reviewed.
                    "columnHeaders": [{"properties": {"autoSizeColumnWidth": lit(True), "wordWrap": lit(True)}}],
                    "columnWidth": [{"properties": {"value": lit(150.0)}, "selector": {"metadata": "Markets.Country"}},
                                    {"properties": {"value": lit(66.0)}, "selector": {"metadata": "Prices.City markets"}}],
                    "values": [{"properties": {"backColor": {"solid": {"color": {"expr": heat}}}},
                                "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}],
                                             "metadata": "Prices.City markets"}}]})
    return pg


def quality():
    pg = Page("quality", "Data quality",
              "Every import, what was rejected and why, and how much of the data the sources estimate or convert.")
    chrome(pg)
    k = cols(4, TOP, 92)
    card(pg, "k_imports", k[0], "Import attempts", "Import attempts", LEAF)
    card(pg, "k_rejected", k[1], "Rejected share", "Rows rejected", SKY)
    card(pg, "k_estimated", k[2], "Estimated share", "Estimated by the source", OCHRE)
    card(pg, "k_converted", k[3], "Converted share", "Converted to USD by WFP", CLAY)
    pg.add("imports", "tableEx", (X0, TOP + 104, W, 250),
           {"Values": [col(D, "Source"), col(I, "File"), col(I, "Started at"), col(I, "Status"),
                       col(I, "Quality check"), col(I, "Rows read"), col(I, "Records inserted"),
                       col(I, "Rows rejected"), col(I, "Rows excluded")]},
           "Import history", sort=(col(I, "Started at"), "Descending"), objects=table_style(GOLD))
    y = TOP + 104 + 250 + GAP
    a, b = cols(2, y, BOTTOM - y, [1, 1.3])
    pg.add("record_types", "clusteredBarChart", a,
           {"Category": [col(P, "Record type")], "Series": [col(D, "Source")], "Y": [measure("Price records")]},
           "Records by type", sort=(measure("Price records"), "Descending"))
    pg.add("datasets", "tableEx", b,
           {"Values": [col(D, "Dataset"), col(D, "Source"), col(D, "Licence"), col(D, "Source last modified")]},
           "Datasets and licences", objects=table_style(GOLD), displays={3: "Last modified"})
    return pg


# ---------------------------------------------------------------- background art (2x)
S = 2
FONTS = Path("C:/Windows/Fonts")


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), int(size * S))


def rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def draw_logo(img, x, y):
    """The web app's mark: a grain head inside an ochre lens (28px viewBox)."""
    d = ImageDraw.Draw(img)
    k = S
    d.ellipse([(x + 3) * k, (y + 3) * k, (x + 21) * k, (y + 21) * k], outline=rgb(OCHRE), width=round(2.2 * k))
    d.line([(x + 18.5) * k, (y + 18.5) * k, (x + 25) * k, (y + 25) * k], fill=rgb(OCHRE), width=round(2.6 * k))
    d.ellipse([(x + 23.7) * k, (y + 23.7) * k, (x + 26.3) * k, (y + 26.3) * k], fill=rgb(OCHRE))
    d.line([(x + 12) * k, (y + 8) * k, (x + 12) * k, (y + 17) * k], fill=rgb(SIDE_TEXT), width=round(1.5 * k))
    for cy in (9.6, 13.1):
        for sx in (-1, 1):
            cx = x + 12 + sx * 1.5
            d.ellipse([(cx - 1.3) * k, (y + cy - 1.6) * k, (cx + 1.3) * k, (y + cy + 1.6) * k], fill=rgb(SIDE_TEXT))


def draw_background(page: Page, path: Path):
    w, h = PAGE_W * S, PAGE_H * S
    yy, xx = np.mgrid[0:h, 0:w]
    tt = ((xx / w) * 0.6 + (yy / h) * 0.4)[..., None]
    ca, cb = np.array(rgb(PAPER), float), np.array(rgb("#EAF0EA"), float)
    img = Image.fromarray((ca + (cb - ca) * tt).astype("uint8"), "RGB").convert("RGBA")
    # sidebar
    sa, sb = np.array(rgb(SIDEBAR), float), np.array(rgb(SIDEBAR_END), float)
    t = (np.mgrid[0:h, 0:SIDEBAR_W * S][0] / h)[..., None]
    img.paste(Image.fromarray((sa + (sb - sa) * t).astype("uint8"), "RGB").convert("RGBA"), (0, 0))
    d = ImageDraw.Draw(img)
    draw_logo(img, 18, 22)
    d.text((54 * S, 21 * S), "MarketLens", font=font("seguisb.ttf", 14.5), fill=rgb(SIDE_TEXT))
    d.text((54 * S, 41 * S), "Farm & market price desk", font=font("segoeui.ttf", 9.5), fill=rgb(SIDE_MUTED))
    d.line([16 * S, 76 * S, (SIDEBAR_W - 16) * S, 76 * S], fill=rgb(SIDE_LINE), width=S)
    d.text((18 * S, 90 * S), "PAGES", font=font("seguisb.ttf", 8), fill=rgb(SIDE_MUTED))
    # active page: filled row with an ochre bar, under the transparent navigation button
    i = [p for p, _ in PAGES].index(page.name)
    ny = NAV_Y + i * (NAV_H + 6)
    d.rounded_rectangle([12 * S, ny * S, (SIDEBAR_W - 12) * S, (ny + NAV_H) * S], radius=7 * S, fill=rgb(SIDEBAR_ACTIVE))
    d.rounded_rectangle([12 * S, (ny + 8) * S, 15 * S, (ny + NAV_H - 8) * S], radius=2 * S, fill=rgb(OCHRE))
    for j, (target, label) in enumerate(PAGES):
        active = j == i
        cy = NAV_Y + j * (NAV_H + 6) + NAV_H / 2
        d.text((30 * S, cy * S), label, anchor="lm",
               font=font("seguisb.ttf" if active else "segoeui.ttf", 12),
               fill=rgb("#FFFFFF" if active else SIDE_MUTED))
    d.line([16 * S, 284 * S, (SIDEBAR_W - 16) * S, 284 * S], fill=rgb(SIDE_LINE), width=S)
    d.text((18 * S, 298 * S), "FILTERS · ALL PAGES", font=font("seguisb.ttf", 8), fill=rgb(SIDE_MUTED))
    d.line([16 * S, 538 * S, (SIDEBAR_W - 16) * S, 538 * S], fill=rgb(SIDE_LINE), width=S)

    # panels: soft shadow, then cards
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    for x, y, pw, ph, kind, _ in page.panels:
        if kind.startswith("slicer"):
            continue
        sd.rounded_rectangle([x * S, (y + 3) * S, (x + pw) * S, (y + ph + 3) * S], radius=10 * S,
                             fill=(27, 26, 22, 22))
    img = Image.alpha_composite(img, shadow.filter(ImageFilter.GaussianBlur(6 * S)))
    d = ImageDraw.Draw(img)
    for x, y, pw, ph, kind, accent in page.panels:
        box = [x * S, y * S, (x + pw) * S, (y + ph) * S]
        if kind == "slicer_dark":
            d.rounded_rectangle(box, radius=7 * S, fill=rgb("#F4F2EC"), outline=rgb(SIDE_LINE), width=S)
            continue
        if kind == "slicer":
            d.rounded_rectangle(box, radius=8 * S, fill=rgb(CARD), outline=rgb(LINE), width=S)
            continue
        if kind == "banner":
            d.rounded_rectangle(box, radius=8 * S, fill=rgb("#FBF3E1"), outline=rgb("#EAD9B0"), width=S)
            d.rounded_rectangle([(x + 10) * S, (y + 12) * S, (x + 14) * S, (y + ph - 12) * S], radius=2 * S,
                                fill=rgb(accent))
            continue
        if kind == "chart":
            # tinted panel: a diagonal light-to-lighter wash of the page accent, a soft glow in the top-right
            # corner, and a border in the same hue. Text on it keeps AA contrast (ink and muted ink on >= .86 tints).
            pw2, ph2 = pw * S, ph * S
            gy, gx = np.mgrid[0:ph2, 0:pw2]
            gt = ((gx / pw2) * 0.55 + (gy / ph2) * 0.45)[..., None]
            ta, tb = np.array(rgb(tint(accent, 0.955)), float), np.array(rgb(tint(accent, 0.88)), float)
            panel_img = Image.fromarray((ta + (tb - ta) * gt).astype("uint8"), "RGB").convert("RGBA")
            glow = Image.new("RGBA", panel_img.size, (0, 0, 0, 0))
            ImageDraw.Draw(glow).ellipse([pw2 - 180 * S, -120 * S, pw2 + 80 * S, 120 * S], fill=(*rgb(accent), 46))
            panel_img = Image.alpha_composite(panel_img, glow.filter(ImageFilter.GaussianBlur(40 * S)))
            pmask = Image.new("L", panel_img.size, 0)
            ImageDraw.Draw(pmask).rounded_rectangle([0, 0, pw2 - 1, ph2 - 1], radius=10 * S, fill=255)
            img.paste(panel_img, (x * S, y * S), pmask)
            d = ImageDraw.Draw(img)
            d.rounded_rectangle(box, radius=10 * S, outline=rgb(tint(accent, 0.7)), width=S)
            continue
        d.rounded_rectangle(box, radius=10 * S, fill=rgb(CARD), outline=rgb(LINE), width=S)
        if kind == "kpi":
            # soft accent wash in the top-right corner, clipped to the card, then a slim accent bar
            wash = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ImageDraw.Draw(wash).ellipse([(x + pw - 70) * S, (y - 40) * S, (x + pw + 40) * S, (y + 60) * S],
                                         fill=(*rgb(accent), 70))
            wash = wash.filter(ImageFilter.GaussianBlur(18 * S))
            clip = Image.new("L", (w, h), 0)
            ImageDraw.Draw(clip).rounded_rectangle(box, radius=10 * S, fill=255)
            wash.putalpha(Image.fromarray(np.minimum(np.array(wash.getchannel("A")), np.array(clip))))
            img = Image.alpha_composite(img, wash)
            d = ImageDraw.Draw(img)
            d.rounded_rectangle([(x + 12) * S, (y + 20) * S, (x + 16) * S, (y + ph - 20) * S], radius=2 * S,
                                fill=rgb(accent))
    img.convert("RGB").save(path, optimize=True)


# ---------------------------------------------------------------- write
def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def build_report():
    for sub in ("definition", "StaticResources"):
        if (REPORT / sub).exists():
            shutil.rmtree(REPORT / sub)
    write_json(REPORT / "definition.pbir", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/1.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": "../MarketLens.SemanticModel"}},
    })
    pages = [overview(), trends(), cities(), quality()]
    version = {"visual": "1.8.91", "report": "2.0.91", "page": "1.3.91"}
    theme = "MarketLens.json"
    write_json(RES / theme, THEME)
    images = []
    for pg in pages:
        bg = f"background_{pg.name}.png"
        draw_background(pg, RES / bg)
        images.append(bg)
    d = REPORT / "definition"
    write_json(d / "version.json", {"$schema": f"{SCHEMA}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    write_json(d / "report.json", {
        "$schema": f"{SCHEMA}/report/3.3.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "CY24SU06", "reportVersionAtImport": version, "type": "SharedResources"},
            "customTheme": {"name": theme, "reportVersionAtImport": version, "type": "RegisteredResources"},
        },
        "objects": {"outspacePane": [{"properties": {"expanded": lit(False)}}]},
        "resourcePackages": [
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": theme, "path": theme, "type": "CustomTheme"}]
                      + [{"name": i, "path": i, "type": "Image"} for i in images]},
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": "CY24SU06", "path": "BaseThemes/CY24SU06.json", "type": "BaseTheme"}]},
        ],
        "settings": {"useEnhancedTooltips": True, "hideVisualContainerHeader": True},
    })
    write_json(d / "pages" / "pages.json", {"$schema": f"{SCHEMA}/pagesMetadata/1.1.0/schema.json",
                                            "pageOrder": [p.name for p in pages], "activePageName": pages[0].name})
    for pg, bg in zip(pages, images):
        image = {"image": {"name": lit(bg), "scaling": lit("Fit"),
                           "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources",
                                                                    "PackageType": 1, "ItemName": bg}}}}}
        page = {"$schema": f"{SCHEMA}/page/1.0.0/schema.json", "name": pg.name, "displayName": dict(PAGES)[pg.name],
                "displayOption": "FitToPage", "height": PAGE_H, "width": PAGE_W,
                "objects": {"background": [{"properties": {"image": image, "transparency": lit(0.0)}}],
                            "outspace": [{"properties": {"color": fill(PAPER), "transparency": lit(0.0)}}]}}
        if pg.filters:
            page["filterConfig"] = {"filters": pg.filters}
        write_json(d / "pages" / pg.name / "page.json", page)
        for name, body in pg.visuals:
            write_json(d / "pages" / pg.name / "visuals" / name / "visual.json", body)
    return pages


if __name__ == "__main__":
    model.build_model()
    pages = build_report()
    print({p.name: len(p.visuals) for p in pages})
