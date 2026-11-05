"""Builders for small FAOSTAT-shaped files. Areas are fictional; some names have non-ASCII characters
so both encodings FAOSTAT has shipped (UTF-8 now, latin-1 in older releases) are exercised."""
import csv
from pathlib import Path

HEADER = [
    "Area Code", "Area Code (M49)", "Area", "Item Code", "Item Code (CPC)", "Item", "Element Code",
    "Element", "Year Code", "Year", "Months Code", "Months", "Unit", "Value", "Flag",
]
ELEMENTS = {
    "5530": ("Producer Price (LCU/tonne)", "LCU"),
    "5531": ("Producer Price (SLC/tonne)", "SLC"),
    "5532": ("Producer Price (USD/tonne)", "USD"),
    "5539": ("Producer Price Index (2014-2016 = 100)", ""),
}
AREAS = {"901": ("'901", "Testland"), "902": ("'902", "Ïsle Testa"), "903": ("'903", "Testmoor"),
         "904": ("'904", "Testvale")}
ITEMS = {"56": ("'0112", "Maize (corn)"), "388": ("'01234", "Tomatoes"), "15": ("'0111", "Wheat"), "671": ("'01630", "Maté leaves"),
         "1717": ("F1717", "Cereals, primary")}
MONTHS = {7021: "Annual value", **{7000 + m: n for m, n in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
     "November", "December"], start=1)}}


def row(area="901", item="56", element="5532", year=2020, months=7021, value="250.5", flag="A"):
    m49, area_name = AREAS[area]
    cpc, item_name = ITEMS[item]
    element_name, unit = ELEMENTS[element]
    return [area, m49, area_name, item, cpc, item_name, element, element_name, str(year), str(year),
            str(months), MONTHS.get(months, "Bad month"), unit, value, flag]


def write_file(path: Path, rows: list[list[str]], header: list[str] = HEADER, encoding: str = "latin-1") -> Path:
    with path.open("w", encoding=encoding, newline="") as handle:
        writer = csv.writer(handle, quoting=csv.QUOTE_ALL)
        writer.writerow(header)
        writer.writerows(rows)
    return path


def sample_rows() -> list[list[str]]:
    """Valid rows covering every supported shape, plus one of each problem the pipeline handles."""
    return [
        # valid
        row(element="5532", year=2020, value="250.5"),
        row(element="5532", year=2021, value="275.0"),
        row(element="5530", year=2021, value="1200"),
        row(element="5530", year=2021, months=7001, value="1100"),
        row(element="5530", year=2021, months=7012, value="1300", flag="X"),
        row(area="902", item="388", element="5531", year=2021, value="900", flag="B"),
        row(area="902", item="388", element="5532", year=2021, value="410", flag="I"),
        # excluded by design
        row(element="5539", year=2021, value="104.2", flag="E"),
        row(item="1717", element="5532", year=2021, value="300"),
        # rejected
        row(element="5531", year=2019, value="0"),
        row(element="5531", year=2018, value="abc"),
        row(element="5531", year=2017, value=""),
        row(element="5530", year=2021, months=7013, value="1000"),
        row(element="5530", year=2016, value="900", flag="Z"),
        row(element="5532", year=2020, value="999"),  # duplicate key of the first row
    ]


# --- WFP Global Food Prices (HDX) --------------------------------------------------------------------------

WFP_HEADER = [
    "countryiso3", "date", "admin1", "admin2", "market", "market_id", "latitude", "longitude", "category",
    "commodity", "commodity_id", "unit", "priceflag", "pricetype", "currency", "price", "usdprice",
]
WFP_MARKETS = {"5001": ("TST", "Northreach", "Port Testa"), "5002": ("TST", "", "National Average"),
               "5003": ("USX", "Southvale", "Dollartown"),
               # A real country code (fictional market), to test the link to the countries reference table.
               "5004": ("KEN", "Nairobi", "Testmarket")}
WFP_COMMODITIES = {"51": ("cereals and tubers", "Maize (white)"), "62": ("oil and fats", "Oil (palm)"),
                   "900": ("non-food", "Exchange rate")}


def wfp_row(market="5001", commodity="51", date="2026-03-15", unit="KG", flag="actual", pricetype="Retail",
            currency="TSD", price="120", usdprice="0.95"):
    country, admin1, name = WFP_MARKETS[market]
    category, commodity_name = WFP_COMMODITIES[commodity]
    return [country, date, admin1, "", name, market, "1.0", "2.0", category, commodity_name, commodity, unit, flag,
            pricetype, currency, price, usdprice]


def wfp_sample_rows() -> list[list[str]]:
    return [
        # valid
        wfp_row(),
        wfp_row(date="2026-04-15", price="130", usdprice="1.01", flag="aggregate"),
        wfp_row(pricetype="Wholesale", unit="100 KG", price="11000", usdprice="87.3", flag="actual,aggregate"),
        wfp_row(market="5002", commodity="62", unit="L", price="300", usdprice=""),  # no USD conversion given
        wfp_row(market="5003", currency="USD", price="0.9", usdprice="0.9"),  # already in USD
        # excluded by design
        wfp_row(commodity="900", unit="USD/LCU", price="126", usdprice=""),
        # rejected
        wfp_row(date="2026-05-15", price="0"),
        wfp_row(date="2026-06-15", price="n/a"),
        wfp_row(date="2026-13-15"),
        wfp_row(date="2026-07-15", flag="forecast"),
        wfp_row(date="2026-08-15", pricetype="Farm Gate"),
        wfp_row(date="2026-09-15", currency=""),
        wfp_row(price="999"),  # duplicate key of the first row
    ]


def write_wfp_file(path: Path, rows: list[list[str]], header: list[str] = WFP_HEADER,
                   hxl_row: bool = False) -> Path:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        if hxl_row:
            writer.writerow(["#" + column for column in header])
        writer.writerows(rows)
    return path
