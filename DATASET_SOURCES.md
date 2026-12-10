# Verified dataset sources

Research date: **7 December 2026**. Observation year, publication date, download time and website update time are distinct fields. File hashes and actual retrieval timestamps are in `data/sources/ingestion_manifest.json` and `boundaries_manifest.json`.

| Source | Coverage and actual fields | Publication / access | Terms and use |
|---|---|---|---|
| [MoRTH via PIB, release 2042509](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2042509) | India, 2018–2022. State/UT reporting name, year, accidents, persons killed, persons injured. 179 region-year rows. | Published 7 August 2024; downloaded successfully on 7 December 2026. HTML annexures I–III parsed automatically. | [PIB reproduction policy](https://www.pib.gov.in/ContentPage.aspx?lang=2&menuid=630&reg=48): accurate reproduction with attribution; third-party exclusions. Used for analytics and historical forecasting. |
| [geoBoundaries India ADM1](https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/) | 36 administrative polygons; shapeName, shapeISO, shapeID, shapeGroup, shapeType and geometry. Reference year in metadata: 2011; build 6 November 2026. | Metadata and simplified GeoJSON downloaded successfully. Snapshot URL stored in metadata. | Source: DataMeet India community. **CC BY 2.5 IN** per the actual India metadata. Used for area choropleth only. |
| [MoRTH Road Accidents in India 2024](https://morth.gov.in/backend/documents/uploaded/Road%20Accidents%20in%20India%20-%202024.pdf) | Latest report located in this research: annual 2024 aggregates. Search-indexed official foreword dated 13 March 2026. | Official hosts timed out; not downloaded, parsed or used. Publication date not independently established beyond dated foreword. | Direct publication reuse policy could not be retrieved. No PDF redistribution. |
| [OpenCity mirror of 2024 report](https://data.opencity.in/dataset/road-accidents-in-india-2024) | Catalog lists state accidents/fatalities 2020–2024, collision, violation, road user and city tables. | Catalog metadata indexed as updated 18 June 2026; direct requests returned HTTP 403. No CSV downloaded. | Mirror labels “Other (Public Domain)”; this is a mirror assertion, not independently established permission from MoRTH. Not used. |
| [OGD MoRTH catalog](https://data.gov.in/catalog/stateut-wise-number-accidents-persons-killed-and-injured-road-accidents) | Historical aggregate tables, with resource-specific years. | Catalog verified; resource CSV/API not ingested. API may require an OGD key. | NDSAP indicated in catalog; verify individual resource GODL terms before importing. |
| [NCRB ADSI 2023](https://data.gov.in/catalog/accidental-deaths-suicides-india-adsi-2023) | Traffic-accident and other accidental-death aggregates. Not the same definition as every MoRTH table. | Published 28 November 2025, catalog updated 19 December 2025. NCRB index also listed ADSI 2024; no resource downloaded. | Not mixed with MoRTH counts or used to create labels. |

No authentic, accessible and suitably licensed Indian accident-level labeled dataset was established in this research. A Kaggle label or an attractive CSV title alone is not evidence of authenticity. Severity classification is therefore deliberately unavailable. OpenStreetMap and Open-Meteo are not used: the ingested observations lack crash coordinates and timestamps, so a crash-level spatial/weather join would be unjustified.

## Schema and reporting caveats

`state` is a **reporting region**, not always a present-day state boundary. `year` is a calendar year. `accidents`, `fatalities`, and `injuries` are published nonnegative integer counts. `source_id` is an added provenance identifier. `forecast_eligible` and `fatalities_per_100_accidents` are derived fields.

Ladakh is included in Jammu and Kashmir in 2018–2020. Daman and Diu is included in Dadra and Nagar Haveli in 2020–2022. Names are expanded to reflect those composite regions. Separate absent entries stay absent. The 33 unchanged regions form the forecasting panel; all boundary-changing regions are excluded rather than stitched into an invented series.

The table contains **no** accident timestamp, monthly series, district, city, crash coordinates, accident-level severity label, vehicle, road surface, weather, cause or road category. Fatalities divided by accidents is a burden ratio and can exceed 100 per 100 accidents; it is not a fatal-crash probability. No exposure-adjusted risk can be computed without valid denominators.

## Reproduction and refresh

```powershell
python -m pipelines.etl
python -m pipelines.etl --refresh
python -m pipelines.boundaries
```

`etl` downloads the exact PIB page if absent; `--refresh` checks that same publication again. It does **not** discover new reports. Network failures raise errors and preserve the previous usable processed snapshot. To use the bundled verified numerical snapshot offline, run `python -m pipelines.restore`; this checks its SHA-256 before loading the warehouse.

For 2024, open the official report URL in a browser and, if accessible, save it to `data/raw/morth_2024.pdf`. The generic `extract_pdf_tables(path, page_numbers)` adapter accepts explicitly reviewed pages, but a dedicated parser, table-total reconciliation and reporting-definition review are still needed before activating this source. Do not append unreviewed values to the training CSV. OGD resources requiring authentication must be downloaded through the official portal; do not put API keys in source control.
