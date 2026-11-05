"""Semantic model (TMDL) for the MarketLens Power BI project: tables over the `reporting` views, relationships,
the date table and the measures, including the comparability guardrail ([Series in view] = 1).

Used by build_report.py, which runs both; see that file for usage. Regenerating overwrites the model definition,
so model changes made in Power BI Desktop should be copied back here first.
"""
import json
import shutil
import sys
import uuid
from pathlib import Path

ROOT = Path(sys.argv[1]) / "powerbi"
MODEL = ROOT / "MarketLens.SemanticModel"
NS = uuid.UUID("6f1c2a5e-6a0e-4b8e-9d55-6b1f3f0c2a11")  # stable ids across runs


def uid(*parts: str) -> str:
    return str(uuid.uuid5(NS, "/".join(parts)))


def short(*parts: str) -> str:
    """20-character object name, like the ones Power BI Desktop creates."""
    return uuid.uuid5(NS, "/".join(parts)).hex[:20]


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, data) -> None:
    write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def q(name: str) -> str:
    """Quote a TMDL/DAX object name when it isn't a plain identifier."""
    return name if name.replace("_", "").isalnum() else f"'{name}'"


# ---------------------------------------------------------------------------------------------------------------
# Semantic model
# ---------------------------------------------------------------------------------------------------------------

# (name, sourceColumn, dataType, options)
TABLES = {
    "Prices": {
        "view": "fact_price",
        "description": "One row per price record. Prices are only comparable within one series "
                       "(price type, currency, unit and frequency); see the Series column.",
        "columns": [
            ("Price ID", "price_id", "string", {"hidden": True}),
            ("Dataset ID", "dataset_id", "string", {"hidden": True}),
            ("Product ID", "product_id", "string", {"hidden": True}),
            ("Market ID", "market_id", "string", {"hidden": True}),
            ("Period", "period", "dateTime", {"format": "yyyy-mm-dd", "description": "First day of the month, or 1 January for annual values."}),
            ("Year", "year", "int64", {"format": "0"}),
            ("Frequency", "frequency", "string", {}),
            ("Price", "price", "double", {"format": "#,0.00", "description": "In the record's own currency and unit. Never add prices from different series."}),
            ("Currency", "currency", "string", {"description": "ISO code (KES, USD) or FAOSTAT's LCU/SLC, meaning each country's own currency."}),
            ("Currency kind", "currency_kind", "string", {}),
            ("Unit", "unit", "string", {}),
            ("Price type", "price_type", "string", {}),
            ("Record type", "record_type", "string", {"description": "observed, estimated (by the source) or converted (WFP's conversion of a local price to USD)."}),
            ("Series", "series", "string", {"description": "Price type, currency, unit and frequency. Only prices in the same series can be compared."}),
        ],
    },
    "Products": {
        "view": "dim_product",
        "description": "Products as each source names them. FAOSTAT and WFP products are separate, even for the same crop.",
        "columns": [
            ("Product ID", "product_id", "string", {"hidden": True}),
            ("Product", "product_name", "string", {}),
            ("Category", "category", "string", {}),
            ("Source", "source", "string", {}),
            ("Code system", "code_system", "string", {}),
            ("Product code", "product_code", "string", {}),
        ],
    },
    "Markets": {
        "view": "dim_market",
        "description": "Places prices are reported for: whole countries (FAOSTAT national prices) and town or city markets (WFP).",
        "columns": [
            ("Market ID", "market_id", "string", {"hidden": True}),
            ("Market", "market_name", "string", {}),
            ("Market type", "market_type", "string", {}),
            ("Source", "source", "string", {}),
            ("Country code", "country_iso3", "string", {}),
            ("Country", "country_name", "string", {"category": "Country"}),
            ("Region", "region", "string", {"category": "StateOrProvince"}),
        ],
    },
    "Datasets": {
        "view": "dim_dataset",
        "description": "The public datasets behind the prices, with the attribution their licences require.",
        "columns": [
            ("Dataset ID", "dataset_id", "string", {"hidden": True}),
            ("Dataset", "dataset_name", "string", {}),
            ("Source", "source", "string", {}),
            ("Publisher", "publisher", "string", {}),
            ("Source URL", "source_url", "string", {"category": "WebUrl"}),
            ("Licence", "licence", "string", {}),
            ("Attribution", "attribution", "string", {}),
            ("Source last modified", "source_last_modified", "dateTime", {"format": "yyyy-mm-dd"}),
            ("Imported at", "imported_at", "dateTime", {"format": "yyyy-mm-dd hh:nn"}),
        ],
    },
    "Calendar": {
        "view": "dim_date",
        "description": "Daily calendar covering every price period. Marked as the model's date table.",
        "date_table": True,
        "columns": [
            ("Date", "date", "dateTime", {"format": "yyyy-mm-dd", "key": True}),
            ("Year", "year", "int64", {"format": "0"}),
            ("Quarter", "quarter", "int64", {"format": "0"}),
            ("Month number", "month", "int64", {"format": "0", "hidden": True}),
            ("Month", "month_name", "string", {"sort_by": "Month number"}),
            ("Year-month", "year_month", "string", {}),
            ("Month start", "month_start", "dateTime", {"format": "mmm yyyy"}),
        ],
    },
    "Imports": {
        "view": "fact_import",
        "description": "Every import attempt, with its data-quality result.",
        "columns": [
            ("Import ID", "import_id", "string", {"hidden": True}),
            ("Dataset ID", "dataset_id", "string", {"hidden": True}),
            ("File", "file_name", "string", {}),
            ("Status", "status", "string", {}),
            ("Started at", "started_at", "dateTime", {"format": "yyyy-mm-dd hh:nn"}),
            ("Completed at", "completed_at", "dateTime", {"format": "yyyy-mm-dd hh:nn"}),
            ("Import date", "import_date", "dateTime", {"format": "yyyy-mm-dd"}),
            ("Rows read", "rows_read", "int64", {"format": "#,0"}),
            ("Records inserted", "records_inserted", "int64", {"format": "#,0"}),
            ("Records updated", "records_updated", "int64", {"format": "#,0"}),
            ("Rows rejected", "rows_rejected", "int64", {"format": "#,0"}),
            ("Rows excluded", "rows_excluded", "int64", {"format": "#,0"}),
            ("Quality check", "validation_status", "string", {}),
            ("Missing values", "missing_values", "int64", {"format": "#,0"}),
            ("Duplicate records", "duplicate_records", "int64", {"format": "#,0"}),
            ("Invalid prices", "invalid_prices", "int64", {"format": "#,0"}),
        ],
    },
}

# (table, name, folder, format, description, DAX)
MEASURES = [
    ("Prices", "Price records", "Coverage", "#,0", "Number of price records in the current filter.",
     "COUNTROWS ( Prices )"),
    ("Prices", "Series in view", "Comparability", "0",
     "How many distinct series (price type, currency, unit, frequency) the current filter contains. Price "
     "measures only return a value when this is 1.",
     "DISTINCTCOUNT ( Prices[Series] )"),
    ("Prices", "Comparability", "Comparability", None,
     "Explains whether the price measures can be read in the current filter.",
     'SWITCH (\n    TRUE (),\n    [Price records] = 0, "No prices in this selection",\n    [Series in view] = 1, '
     '"One series: " & SELECTEDVALUE ( Prices[Series] ),\n    "Mixed series (" & [Series in view] & "): choose one '
     'series to see prices"\n)'),
    ("Prices", "Median price", "Prices", "#,0.00",
     "Median price, only when one series is in view; blank when currencies, units, price types or frequencies "
     "are mixed.",
     "IF ( [Series in view] = 1, MEDIAN ( Prices[Price] ) )"),
    ("Prices", "Average price", "Prices", "#,0.00",
     "Mean price, only when one series is in view.",
     "IF ( [Series in view] = 1, AVERAGE ( Prices[Price] ) )"),
    ("Prices", "Median price, previous year", "Prices", "#,0.00",
     "Median price in the same period a year earlier.",
     "CALCULATE ( [Median price], DATEADD ( 'Calendar'[Date], -1, YEAR ) )"),
    ("Prices", "Change in median vs previous year", "Prices", "+0.0%;-0.0%;0.0%",
     "Change of the median price across the selected markets. Note: the web app instead reports the median of "
     "each market's own change, which is less affected by markets entering or leaving the data.",
     "DIVIDE ( [Median price] - [Median price, previous year], [Median price, previous year] )"),
    ("Prices", "Latest period", "Coverage", "yyyy-mm-dd", "Most recent period in the current filter.",
     "MAX ( Prices[Period] )"),
    ("Prices", "Markets reporting", "Coverage", "#,0", "Distinct markets with at least one price in the filter.",
     "DISTINCTCOUNT ( Prices[Market ID] )"),
    ("Prices", "Countries reporting", "Coverage", "#,0", "Distinct countries with at least one price in the filter.",
     "CALCULATE ( DISTINCTCOUNT ( Markets[Country] ), Prices )"),
    ("Prices", "Products reported", "Coverage", "#,0", "Distinct products with at least one price in the filter.",
     "DISTINCTCOUNT ( Prices[Product ID] )"),
    ("Prices", "Estimated share", "Quality", "0.0%", "Share of records the source marks as estimated.",
     'DIVIDE ( CALCULATE ( [Price records], Prices[Record type] = "estimated" ), [Price records] )'),
    ("Prices", "Converted share", "Quality", "0.0%",
     "Share of records that are WFP's conversion of a local price to US dollars.",
     'DIVIDE ( CALCULATE ( [Price records], Prices[Record type] = "converted" ), [Price records] )'),
    ("Prices", "Sources", "Attribution", None,
     "Citation of every dataset in the current filter, as the licences require.",
     'CONCATENATEX ( VALUES ( Datasets[Attribution] ), Datasets[Attribution], UNICHAR ( 10 ) )'),
    ("Imports", "Import attempts", "Quality", "#,0", None, "COUNTROWS ( Imports )"),
    ("Imports", "Total rows read", "Quality", "#,0", None, "SUM ( Imports[Rows read] )"),
    ("Imports", "Total rows rejected", "Quality", "#,0", None, "SUM ( Imports[Rows rejected] )"),
    ("Imports", "Rejected share", "Quality", "0.00%",
     "Rejected rows as a share of in-scope rows (rows read minus rows excluded by design).",
     "DIVIDE ( [Total rows rejected], [Total rows read] - SUM ( Imports[Rows excluded] ) )"),
]

RELATIONSHIPS = [
    ("Prices", "Product ID", "Products", "Product ID"),
    ("Prices", "Market ID", "Markets", "Market ID"),
    ("Prices", "Dataset ID", "Datasets", "Dataset ID"),
    ("Prices", "Period", "Calendar", "Date"),
    ("Imports", "Dataset ID", "Datasets", "Dataset ID"),
]

SUMMARIZE_NUMERIC = {"Price", "Rows read", "Records inserted", "Records updated", "Rows rejected", "Rows excluded",
                     "Missing values", "Duplicate records", "Invalid prices"}


def description_lines(text: str | None, indent: str) -> str:
    if not text:
        return ""
    return "".join(f"{indent}/// {line}\n" for line in text.split("\n"))


def table_tmdl(name: str, spec: dict) -> str:
    out = [description_lines(spec["description"], ""), f"table {q(name)}\n"]
    out.append(f"\tlineageTag: {uid('table', name)}\n")
    if spec.get("date_table"):
        out.append("\tdataCategory: Time\n")
    out.append("\n")
    for t, m_name, folder, fmt, desc, dax in MEASURES:
        if t != name:
            continue
        out.append(description_lines(desc, "\t"))
        if "\n" in dax:
            body = "".join(f"\t\t\t{line}\n" for line in dax.split("\n"))
            out.append(f"\tmeasure {q(m_name)} =\n{body}")
        else:
            out.append(f"\tmeasure {q(m_name)} = {dax}\n")
        if fmt:
            out.append(f"\t\tformatString: {fmt}\n")
        out.append(f"\t\tdisplayFolder: {folder}\n")
        out.append(f"\t\tlineageTag: {uid('measure', name, m_name)}\n\n")
    for col, source, dtype, opt in spec["columns"]:
        out.append(description_lines(opt.get("description"), "\t"))
        out.append(f"\tcolumn {q(col)}\n")
        out.append(f"\t\tdataType: {dtype}\n")
        if "format" in opt:
            out.append(f"\t\tformatString: {opt['format']}\n")
        if opt.get("key"):
            out.append("\t\tisKey\n")
        if opt.get("hidden"):
            out.append("\t\tisHidden\n")
        if "category" in opt:
            out.append(f"\t\tdataCategory: {opt['category']}\n")
        summarize = "sum" if col in SUMMARIZE_NUMERIC else "none"
        out.append(f"\t\tsummarizeBy: {summarize}\n")
        out.append(f"\t\tsourceColumn: {source}\n")
        if "sort_by" in opt:
            out.append(f"\t\tsortByColumn: {q(opt['sort_by'])}\n")
        out.append(f"\t\tlineageTag: {uid('column', name, col)}\n")
        if dtype == "dateTime":
            out.append("\n\t\tannotation UnderlyingDateTimeDataType = Date\n")
        out.append("\n")
    m = (
        "\t\t\t\tlet\n"
        "\t\t\t\t    Source = PostgreSQL.Database(Server, Database),\n"
        f"\t\t\t\t    Data = Source{{[Schema = \"reporting\", Item = \"{spec['view']}\"]}}[Data]\n"
        "\t\t\t\tin\n"
        "\t\t\t\t    Data\n"
    )
    out.append(f"\tpartition {q(name)} = m\n\t\tmode: import\n\t\tsource =\n{m}\n")
    out.append("\tannotation PBI_ResultType = Table\n")
    return "".join(out)


def build_model() -> None:
    # Only the definition is regenerated; .pbi/ (Desktop's data cache and settings) and .platform are kept.
    if (MODEL / "definition").exists():
        shutil.rmtree(MODEL / "definition")
    write_json(MODEL / "definition.pbism", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.0",
        "settings": {},
    })
    d = MODEL / "definition"
    write(d / "database.tmdl", "database\n\tcompatibilityLevel: 1550\n")
    order = json.dumps(["Server", "Database", *TABLES])
    write(d / "model.tmdl", (
        "model Model\n"
        "\tculture: en-US\n"
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
        "\tsourceQueryCulture: en-US\n"
        "\tdataAccessOptions\n"
        "\t\tlegacyRedirects\n"
        "\t\treturnErrorValuesAsNull\n\n"
        f"annotation PBI_QueryOrder = {order}\n\n"
        "annotation __PBI_TimeIntelligenceEnabled = 0\n\n"
        + "".join(f"ref table {q(t)}\n" for t in TABLES)
    ))
    write(d / "expressions.tmdl", (
        "/// PostgreSQL host and port. The Docker Compose database listens on localhost:5440.\n"
        'expression Server = "localhost:5440" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n'
        f"\tlineageTag: {uid('expr', 'Server')}\n\n"
        "\tannotation PBI_ResultType = Text\n\n"
        "/// Database name (POSTGRES_DB in .env).\n"
        'expression Database = "marketlens" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n'
        f"\tlineageTag: {uid('expr', 'Database')}\n\n"
        "\tannotation PBI_ResultType = Text\n"
    ))
    rels = "".join(
        f"relationship {uid('rel', ft, fc, tt, tc)}\n\tfromColumn: {q(ft)}.{q(fc)}\n\ttoColumn: {q(tt)}.{q(tc)}\n\n"
        for ft, fc, tt, tc in RELATIONSHIPS
    )
    write(d / "relationships.tmdl", rels)
    for name, spec in TABLES.items():
        write(d / "tables" / f"{name}.tmdl", table_tmdl(name, spec))
