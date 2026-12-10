# Executed validation evidence

Execution date: **7 December 2026**, Windows / Python 3.13.12. The project was built and tested in its own `.venv`. This file distinguishes executed checks from configuration-only deliverables.

| Check | Actual result | Evidence |
|---|---|---|
| Reference clone and default branch | Passed; `main`, commit `4d78b402af7bd4584803c1ee759a28bde03f3d0a` | `REFERENCE_AUDIT.md`; untouched sibling reference clone |
| Code reuse/license review | No reuse license found; independent implementation used | `ATTRIBUTION.md` |
| PIB data download and ETL | Passed; 179 records; all 15 national totals reconciled | `reports/data_quality.json`, source manifest |
| State boundary download | Passed; 36 GeoJSON features and India-specific CC BY 2.5 IN metadata | `data/sources/boundaries_manifest.json` |
| Model training/evaluation | Passed; seven configurations; persistence selected | `reports/model_evaluation.json`, CV/test prediction CSVs |
| MLflow experiment logging | Executed locally during training; candidate metrics and artifacts logged | Local ignored `mlflow.db` / `mlruns`; run ID in evaluation report |
| Explicit model promotion | Passed acceptance/hash checks; candidate `c481e84bc9fb` promoted | `models/champion.json` and candidate metadata |
| Automated tests | **31 passed**, 1 dependency deprecation warning | `reports/pytest.xml` |
| Dashboard page tests | All ten pages and forecast submission passed | `tests/test_dashboard.py`, pytest report |
| Live FastAPI | Health, states, statistics, trends, model-info, OpenAPI and Swagger returned HTTP 200; forecast POST passed | `reports/browser_verification.json` |
| Live Streamlit/browser | Overview, choropleth, forecast and comparison rendered; no browser page errors; desktop/mobile captures visually reviewed | `docs/screenshots`, browser verification report |
| Notebook execution | **8 of 8 code cells executed**, zero error outputs | `notebooks/01_verified_indian_traffic_eda.ipynb` |
| Offline restore | Passed; 179 checksum-verified rows restored | `python -m pipelines.restore` executed |
| Dependency consistency | `pip check`: no broken requirements | Executed in project environment |
| Dependency advisory audit | `pip-audit`: no known vulnerabilities found | `reports/dependency_audit.json` |
| Syntax/import compilation | `compileall` passed for application, pipeline, DAG and scripts | Executed command; Airflow imports not runtime-validated |
| Credential pattern review | No matches for tested AWS key, API token, private key and literal password patterns in application/config paths | Narrow pattern scan; not a comprehensive security audit |
| Compose YAML | Parsed successfully as YAML | Syntax check only; not `docker compose config` |
| Docker/PostgreSQL container runtime | **Not run: Docker unavailable** | Installation host had no Docker executable |
| Airflow DAG runtime | **Not run**; Linux container configuration supplied | `dags/roadsense_pipeline.py`, `Dockerfile.airflow` |
| GitHub Actions | Authored, **not run remotely**; no repository publication | `.github/workflows/ci.yml` |
| 2024 official source | **Blocked**: official download timeouts, mirror HTTP 403 | Registry and source documentation |

## Failures encountered and resolved

The first test run produced 13 passed tests and 13 fixture-setup errors caused by Windows sandbox restrictions on temporary directories. The application was not implicated by those setup failures. Rerunning with appropriate local filesystem access resolved them. The expanded final suite passed 31 tests.

System Chrome exited during the first screenshot attempt. A separate project-local Playwright headless browser was installed. A subsequent automation selector matched both a KPI label and a chart-axis label; it was narrowed to the intended element. Screenshot inspection also found the original choropleth blank while an external geographic asset was unavailable. The map now uses the downloaded GeoJSON on a blank MapLibre background, and the rerun produced visible polygons. Early incomplete captures were replaced with the final genuine screenshots.

The final pytest run retains one upstream warning: Starlette's use of `httpx` in its test client is deprecated in favor of `httpx2`. Tests pass; this is not a failed endpoint. Notebook execution emitted Windows event-loop and local kernel-transport warnings but completed all cells. No passing Docker, Airflow or remote deployment result is implied.

## Interpretation of measured results

Held-out test: 2022, 33 stable regions. MAE 1517.09 accidents/region; RMSE 2950.65; WAPE 11.01%. Exploratory residual-band coverage on that test panel was **84.85% (28/33)**. This empirical fraction is not a calibrated guarantee for future years. The deployed forecast year is 2023 because training observations end in 2022.

## Reproduction

```powershell
.venv\Scripts\python.exe -m pipelines.restore
.venv\Scripts\python.exe -m pytest -q --junitxml=reports/pytest.xml
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe scripts/execute_notebook.py
```

For browser verification, start API and dashboard as described in `DEPLOYMENT.md`, then run `scripts/browser_check.py`. Screenshot generation is an integration check and is not part of every unit-test invocation. The local preview servers used for verification are stopped after the implementation handoff; start them with the documented commands.
