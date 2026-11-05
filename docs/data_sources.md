# Data sources

Every dataset MarketLens imports is listed here with its licence, attribution and the structural facts
the pipeline depends on. Raw files live in `data/raw/` and are not committed.

## 1. FAOSTAT — Producer Prices

| | |
| --- | --- |
| Publisher | Food and Agriculture Organization of the United Nations (FAO) |
| Dataset | FAOSTAT: Producer Prices (domain `PP`) |
| Download | https://bulks-faostat.fao.org/production/Prices_E_All_Data_(Normalized).zip |
| File used | `Prices_E_All_Data_(Normalized).csv` (214 MB, UTF-8; older releases were latin-1, and both are read) |
| Source last modified | 9 October 2026 (HTTP `Last-Modified`) |
| Downloaded | 3 November 2026 |
| Zip SHA-256 | `327f70a2230032d3966d6e9583ec5caf0e9416aa9fd91b444e02f6b8665c984d` |
| Licence | CC BY 4.0, supplemented by the [FAO Database terms of use](https://www.fao.org/contact-us/terms/db-terms-of-use/en/) |

**Attribution** (format required by FAO's database terms):

> FAO. 2026. FAOSTAT: Producer Prices. Accessed on 3 November 2026.
> https://www.fao.org/faostat/en/#data/PP. Licence: CC-BY-4.0.

**Terms that affect MarketLens**

- Adaptation and re-dissemination are allowed with attribution; exports must carry the citation above.
- Do not misrepresent the data, imply FAO endorsement, or use it to promote a commercial product.
- Third-party data may have separate conditions. Rows flagged `X` ("value from external organization")
  are kept, but flagged as third-party in exports.

### Structure (profiled 3 November 2026)

1,319,583 rows · 15 columns · 182 areas (all countries, no regional aggregates) · 235 items · 1991–2025 ·
no duplicate `(area, item, element, year, month)` keys.

| Element (code) | Unit column | Frequency | Rows | Notes |
| --- | --- | --- | ---: | --- |
| Producer Price (LCU/tonne) — 5530 | `LCU` | annual + **monthly** | 547,350 | Monthly rows cover 2010–2025, 134 areas, 189 items |
| Producer Price (SLC/tonne) — 5531 | `SLC` | annual | 171,178 | Standard local currency: adjusted for redenominations |
| Producer Price (USD/tonne) — 5532 | `USD` | annual | 167,589 | Only element comparable across areas without conversion |
| Producer Price Index (2014–2016 = 100) — 5539 | *(blank)* | annual | 433,466 | 99.99 % flagged `E` (estimated); an index, not a price |

**Flags:** `A` official (881,156) · `E` estimated (433,451, all but 3 on the index) · `X` external
organisation (4,649) · `B` time-series break (180) · `I` imputed by a receiving agency (147).

### Facts that shape the design

1. **"Area" is a country, not a market.** Each FAOSTAT price is a national producer price. In
   MarketLens it is a market with `market_type = producer`, shown by its country name.
2. **`LCU` is not a currency code.** It means "that country's own currency at the time". Two `LCU`
   prices from different areas are in different currencies and must never be compared. The
   comparability check treats local currency as comparable only within the same market.
3. **Monthly data exists, but only in local currency.** Seasonal analysis works within one market; a
   cross-market comparison of monthly prices is not possible from this dataset alone.
4. **LCU series can break when a currency is redenominated.** Example: one market has `SLC` values of
   exactly 0 for 1994. `SLC` exists to bridge such breaks, and `B` flags mark them.
5. **The price index is not a price.** It is left out of `price_records` in v1 and can be added
   later as a separate series type.
6. **154 values are ≤ 0** (56 SLC, 98 index). A producer price of zero is not a valid observation;
   these are rejected with a reason and counted in the data-quality report.
7. **2025 is partial:** 1,609 monthly LCU rows and the index only.

## 2. WFP — Global Food Prices (via HDX)

Replaces FAO GIEWS FPMA, the source first planned. GIEWS publishes no bulk download and no data licence
(its FAO catalog entry has no data file), so it cannot be imported repeatably or redistributed with confidence.

| | |
| --- | --- |
| Publisher | World Food Programme (WFP), WFP Price Database |
| Dataset | Global - Food Prices, on the Humanitarian Data Exchange (HDX) |
| Page | https://data.humdata.org/dataset/global-wfp-food-prices |
| Files | One CSV per year (`wfp_food_prices_global_<year>.csv`, 1990–2026), plus `wfp_markets_global.csv`, `wfp_commodities_global.csv`, `wfp_currencies_global.csv` |
| Download | By browser. HDX's firewall answers scripted requests with a bot challenge, so files are saved manually into `data/raw/wfp_prices/` |
| Source last modified | 4 November 2026 (HDX metadata); updated roughly monthly |
| Downloaded | 4 November 2026 (2026 file and the three reference lists) |
| SHA-256 (2026 file) | `f7e9ff5903c5346a57b985373e9ca2a865f78943964a35dbad5298cea8d92e3f` |
| Licence | [CC BY-IGO](https://creativecommons.org/licenses/by/3.0/igo/legalcode) (Creative Commons Attribution for Intergovernmental Organisations) |

**Attribution:**

> World Food Programme. 2026. Global - Food Prices. Humanitarian Data Exchange. Accessed on 4 November 2026.
> https://data.humdata.org/dataset/global-wfp-food-prices. Licence: CC BY-IGO.

**Terms that affect MarketLens:** attribution is required and exports must carry it. Do not imply WFP endorsement.

### Structure (profiled 4 November 2026, 2026 file)

309,506 rows · 17 columns · 71 countries · 2,708 markets · 636 commodities · January–November 2026 ·
no duplicate `(market, commodity, unit, price type, currency, date)` keys. No HXL tag row in this release.

Columns: `countryiso3, date, admin1, admin2, market, market_id, latitude, longitude, category, commodity,
commodity_id, unit, priceflag, pricetype, currency, price, usdprice`.

| Field | What profiling showed |
| --- | --- |
| `date` | Always the 15th of the month: monthly data. October and November are still filling in (3,024 and 1,095 rows against ~33,000 a month) |
| `pricetype` | `Retail` 298,046 · `Wholesale` 11,460 |
| `priceflag` | `actual` 198,968 · `aggregate` 105,975 · `actual,aggregate` 4,563. Some countries (e.g. MDG, KHM, COL) report only aggregates |
| `currency` | 59 ISO codes. Two countries use two currencies (MDA, SOM). Five price some items in USD directly (ECU, NIC, SLV, TLS, ZWE) |
| `price` | No blanks, nothing ≤ 0. Range 0.14 to 24 million (local currency, varied units) |
| `usdprice` | WFP's own conversion. 776 blanks (SOM 680, MDA 96). The implied exchange rate varies within a country and month (median spread 3.9 %, top 1 % over 10×), so it is a WFP estimate, not an observed price |
| `unit` | 110 units. `KG` and `L` cover 87 % of food rows. Others are packs (`100 KG`, `500 G`, `10 pcs`, `Head`, …) |
| `category` | 8 WFP categories. `non-food` (30,954 rows) holds fuel, soap, wages (unit `Day`) and **exchange rates** (unit `USD/LCU`) |
| `market` | Mostly towns and city markets with admin areas and coordinates. Three are national averages (`National Average` in MWI and NIC, plus `Cairo (national average)`, `Ankara (national average)`) |
| Reference lists | All market and commodity ids in the price file exist in the reference lists (11,547 markets, 1,214 commodities) |

Food only (excluding `non-food`): 278,552 rows · 71 countries · 2,703 markets · 546 commodities.

### Facts that shape the design

1. **Markets are real places.** Unlike FAOSTAT, a WFP market is a town or city market with a region and
   coordinates. One market can report both retail and wholesale prices, so price type belongs on the record,
   not the market.
2. **Commodity names are specific.** There are 12 maize products ("Maize (white)", "Maize flour",
   "Maize (seed)", …). They are not the same item as FAOSTAT's CPC maize, and they are not merged.
3. **Prices are per pack, not per tonne.** Two prices are comparable only with the same unit; `KG` covers
   most of the data. Unit conversion (e.g. `100 KG` to `KG`) is possible but is a later, explicit step.
4. **The local price is the observation; `usdprice` is derived.** It is kept for cross-country context but
   labelled as a WFP conversion, never presented as the observed price.
5. **Exchange rates and wages are not food prices.** They are excluded with a reason.

### Mapping (implemented in `backend/app/pipeline/wfp.py`, migration `a7c2d4e9b1f0`)

| WFP | MarketLens |
| --- | --- |
| `market_id`, `market`, `countryiso3`, `admin1` | `markets` row: `source_market_id = "wfp:<market_id>"`, `source_name = market`, `source_country_code = ISO3`, `region_label = admin1`, `market_type = city` *(new value)* |
| `commodity_id`, `commodity`, `category` | `commodities` row: `source_code_system = WFP`, `source_code = commodity_id`, WFP category kept |
| `pricetype` | `price_type = retail / wholesale` |
| `currency`, `price` | `currency = ISO code`, `currency_scope = iso`, `record_type = observed` |
| `usdprice` | A second record with `currency = USD`, marked as a WFP conversion (new `record_type = converted`) |
| `unit` | Kept as reported (`KG`, `100 KG`, …) |
| `date` | `period_start` = first of the month, `frequency = monthly` |
| `priceflag` | `source_flag`: `actual` → `A`, `aggregate` → `G`, `actual,aggregate` → `AG` |
| `category = non-food` | Not imported (excluded, counted in the quality report) |
| Each yearly file | One import into the same dataset; the file hash prevents importing a file twice |

Result of the first import (2026 file): 309,506 rows read → 278,552 observed records and 276,498 WFP USD
conversions (555,050 in total), 30,954 non-food rows excluded, 0 rejected. 2,703 city markets and 546 products.
No USD conversion is stored where WFP gives none (776 rows) or where the price is already in USD.
