"""Builders for small FAOSTAT-shaped files. Areas are fictional; one name has a non-ASCII
character to exercise the latin-1 decoding the real file needs."""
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
AREAS = {"901": ("'901", "Testland"), "902": ("'902", "Ïsle Testa")}
ITEMS = {"56": ("'0112", "Maize (corn)"), "388": ("'01234", "Tomatoes"), "1717": ("F1717", "Cereals, primary")}
MONTHS = {7021: "Annual value", **{7000 + m: n for m, n in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
     "November", "December"], start=1)}}


def row(area="901", item="56", element="5532", year=2020, months=7021, value="250.5", flag="A"):
    m49, area_name = AREAS[area]
    cpc, item_name = ITEMS[item]
    element_name, unit = ELEMENTS[element]
    return [area, m49, area_name, item, cpc, item_name, element, element_name, str(year), str(year),
            str(months), MONTHS.get(months, "Bad month"), unit, value, flag]


def write_file(path: Path, rows: list[list[str]], header: list[str] = HEADER) -> Path:
    with path.open("w", encoding="latin-1", newline="") as handle:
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
