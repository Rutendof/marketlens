# Data sources

Every dataset MarketLens imports is listed here with its licence, attribution and the structural facts
the pipeline depends on. Raw files live in `data/raw/` and are not committed.

## 1. FAOSTAT — Producer Prices

| | |
| --- | --- |
| Publisher | Food and Agriculture Organization of the United Nations (FAO) |
| Dataset | FAOSTAT: Producer Prices (domain `PP`) |
| Download | https://bulks-faostat.fao.org/production/Prices_E_All_Data_(Normalized).zip |
| File used | `Prices_E_All_Data_(Normalized).csv` (214 MB, latin-1 encoded) |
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
   MarketLens it is a market with `market_type = producer` and a neutral display label.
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
