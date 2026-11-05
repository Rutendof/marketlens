# Database design

Status: **implemented** (migration `f93d6e8889f4`). Based on the brief's section 12, adjusted for what profiling the
FAOSTAT data showed (see [data_sources.md](data_sources.md)) and for GIEWS, the second source.

## Changes from the brief and why

| Change | Reason |
| --- | --- |
| `price_records.frequency` (`annual` / `monthly`) and `period_start` instead of a bare `observation_date` | FAOSTAT mixes annual and monthly rows. A date alone can't tell "the 2020 annual value" from "January 2020". |
| `price_records.currency_scope` (`iso` / `local`) next to `currency` | FAOSTAT's `LCU` means "this market's own currency". The comparability check needs to know that two `LCU` values from different markets are different currencies. |
| `price_records.source_flag` | Keeps FAOSTAT's `A`/`E`/`X`/`B`/`I` flag. `record_type` is derived from it, but the original must stay traceable. |
| Unique key on `(dataset_id, commodity_id, market_id, price_type, currency, unit, frequency, period_start)` | Makes import idempotent: re-running an import updates rows instead of duplicating them. |
| A dataset is the logical source (e.g. *FAOSTAT: Producer Prices*); each imported file is a `data_import_logs` row with its `file_sha256` | A new release of the same dataset updates its records instead of creating a second copy. The file hash stops the same file being imported twice by accident. |
| `datasets.source_last_modified`, `downloaded_at`, `attribution` | Records the provenance the brief requires (§4.3), including the exact citation FAO asks for. |
| `markets.display_label` separate from `source_name`, plus `source_country_code` | Originally the neutral label shown instead of the country (brief §5). Country names (`source_name`) are now shown; `display_label` remains as a stable short code but is not exposed. |
| `commodities.source_code`, `source_code_system` (e.g. `CPC`) | Lets a second dataset's commodity be matched to an existing one deliberately, not by fuzzy name. |
| `data_import_logs.records_inserted` / `records_updated` | "Processed" alone doesn't show whether a re-import changed anything. |

## Tables

```
datasets            id, dataset_name, source_name, source_url, licence, attribution,
                    description, file_name, source_last_modified, downloaded_at,
                    imported_at, created_at          unique(source_name, dataset_name)

commodities         id, name, category, description, source_code, source_code_system,
                    created_at                                  unique(source_code_system, source_code)

markets             id, display_label (unique), source_name, source_market_id,
                    source_country_code, market_type, region_label, created_at
                                                                unique(source_market_id)

price_records       id, dataset_id → datasets, commodity_id → commodities, market_id → markets,
                    period_start DATE, frequency, price NUMERIC(18,4), currency, currency_scope,
                    unit, price_type, record_type, source_flag, created_at
                    unique(dataset_id, commodity_id, market_id, price_type, currency, unit,
                           frequency, period_start)
                    index(commodity_id, market_id, period_start)

data_import_logs    id, dataset_id → datasets, file_name, file_sha256, status,
                    records_processed, records_inserted,
                    records_updated, records_rejected, error_message, started_at, completed_at

data_quality_reports id, dataset_id → datasets, import_log_id → data_import_logs,
                    missing_values, duplicate_records, invalid_prices, validation_status,
                    report_data JSONB, created_at
```

IDs are UUIDs, as in the brief. Times are stored as `timestamptz`.

## FAOSTAT mapping

| FAOSTAT | MarketLens |
| --- | --- |
| Area (+ Area Code, M49) | `markets` row: `source_market_id = "faostat:<area code>"`, `market_type = producer` |
| Item (+ Item Code, CPC) | `commodities` row: `source_code_system = CPC` |
| Element 5530 LCU/tonne | `currency = LCU`, `currency_scope = local`, `unit = tonne`, annual **and** monthly |
| Element 5531 SLC/tonne | `currency = SLC`, `currency_scope = local`, `unit = tonne`, annual |
| Element 5532 USD/tonne | `currency = USD`, `currency_scope = iso`, `unit = tonne`, annual |
| Element 5539 index | not imported in v1 (excluded, counted in the quality report) |
| Items with CPC codes starting `F` | not imported: FAOSTAT aggregates such as "Cereals, primary" |
| Year + Months | `period_start` = first day of the month, or 1 January for annual values |
| Flag A / X / B | `record_type = observed` |
| Flag E / I | `record_type = estimated` |

Result of the first full import: 886,061 price records, 182 markets, 214 commodities, 56 rows rejected (zero prices).

## WFP mapping

Added by migration `a7c2d4e9b1f0`: `market_type = city` and `record_type = converted`. Details and the import
result are in [data_sources.md](data_sources.md#mapping-implemented-in-backendapppipelinewfppy-migration-a7c2d4e9b1f0).

| WFP | MarketLens |
| --- | --- |
| Market (`market_id`, `admin1`, `countryiso3`) | `markets` row: `source_market_id = "wfp:<id>"`, `market_type = city`, `region_label = admin1`, `source_country_code = ISO3` |
| Commodity (`commodity_id`) | `commodities` row: `source_code_system = WFP` (not merged with CPC products) |
| `price` in `currency` | `currency = ISO code`, `currency_scope = iso`, `record_type = observed` |
| `usdprice` | Second record, `currency = USD`, `record_type = converted` |
| `pricetype`, `unit`, `date` | `price_type = retail / wholesale`, unit as reported, monthly `period_start` |

`currency_scope = iso` for a national currency such as KES means it is comparable between markets of the same
country, but not with other countries; only `USD` compares across countries.

## Countries and reporting (migration `c3e8f1a2d5b7`)

```
countries           iso3 (PK), m49 (unique), name        seeded from backend/app/reference/countries.csv (ISO 3166-1)
```

FAOSTAT markets carry M49 codes and WFP markets ISO3 codes in `source_country_code`; `countries` resolves both to
one country. Former states FAOSTAT still reports (USSR, Czechoslovakia, …) have no ISO entry and keep their own
name.

The `reporting` schema holds read-only views for BI tools: `fact_price`, `fact_import`, `dim_product`,
`dim_market`, `dim_country`, `dim_dataset`, `dim_date`. A login created by
`powerbi/setup/create_reporting_role.sql` can read these views and nothing else. See [reporting.md](reporting.md).

## Comparability rule

Two series can be compared directly only when all of these match: `currency`, `unit`, `price_type`
and `frequency`. When `currency_scope = local`, they must also come from the **same market**. A national ISO
currency other than USD (WFP's KES, ETB, …) compares only between markets of the **same country**. WFP's
`converted` USD records compare across countries, but only as WFP's conversion.
Anything else returns an explanation rather than a comparison (brief §7.6).
