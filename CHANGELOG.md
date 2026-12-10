# Changelog

## 1.0.0 — 7 December 2026

Independent RoadSense AI implementation following an audit of the reference repository at `4d78b402af7bd4584803c1ee759a28bde03f3d0a`. No upstream code modifications are claimed because no reuse license was found.

- Replaced the conceptual UK collision/weather workflow with verified Indian annual aggregates and explicit source/access limitations.
- Implemented aggregate forecasting rather than manufacturing individual severity labels.
- Added published-total reconciliation, reporting-boundary handling, raw/processed provenance, snapshot hashes and offline restoration.
- Compared seven model configurations using temporal folds and retained the measured persistence winner.
- Added independent API, ten-page dashboard, legally attributed India choropleth, CSV export and explanation pages.
- Added immutable candidates, explicit gated promotion, checksum validation and rollback pointers; no automatic champion replacement.
- Removed synthetic fallback behavior from the new application by design: unavailable data fails visibly.
- Added local MLflow experiments, annual drift diagnostics, optional Airflow 3 configuration, PostgreSQL schema, Docker and CI definitions.
- Produced report documentation, maintainable diagrams, analytical notebook, actual evaluation artifacts and test evidence.

Known scope limits: latest 2024 source inaccessible, individual severity and district/hotspot analyses unsupported, five-year panel, no exposure rates, and Docker/Airflow/remote CI not run locally.
