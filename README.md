# RoadSense AI

**Intelligent Indian Road Accident Analytics and Severity Prediction System Using Data Science, Machine Learning and MLOps**

A working Indian road-safety analytics project with verified public statistics, temporal forecasting, a ten-page Streamlit dashboard, FastAPI, and a guarded model lifecycle.

**The implemented prediction task is historical state-level accident count forecasting.** Verified accident-level severity labels were unavailable. The application does not invent them, generate crash coordinates, or replace unavailable data with synthetic records.

![RoadSense overview](docs/screenshots/overview.png)

## Evidence and scope

The bundled dataset contains **179 reporting-region/year observations for 2018–2022**, extracted from [MoRTH statistics published by PIB](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2042509). All 15 annual national totals were reconciled against the publication. The forecast study uses 33 regions with comparable reporting boundaries.

Research on 7 December 2026 located an official 2024 report, but direct downloads timed out and its public mirror returned HTTP 403. The application therefore uses the latest table successfully retrieved and validated in this environment, **not the latest published reporting year**. Its 2023 estimates are retrospective, not current forecasts. See [dataset sources](DATASET_SOURCES.md).

## Implemented features

- Reproducible download, annexure extraction, strict validation, state-name normalization, source hashes, versioned processed snapshots and transactional warehouse loading.
- PostgreSQL analytical schema with a tested local SQLite mode and an offline restore command.
- Seven temporal forecasting candidates, measured model selection, permutation importance, serialized serving artifact and illustrative error bands.
- Ten dashboard pages covering overview, analytics, choropleth, forecasts, trends, evaluation, explanation, data export, recommendations and project context.
- Validated FastAPI endpoints and OpenAPI contracts suitable for a future Flutter client.
- MLflow experiment tracking, local candidate registry, explicit gated promotion, rollback pointer, descriptive drift monitoring and optional Airflow orchestration.
- Automated tests, genuine browser screenshots, an executed EDA notebook, Docker configuration and GitHub Actions workflow.

## Actual model results

Selection uses expanding-window validation in 2020 and 2021. The final test year is 2022, with 33 regions. The serving artifact is refitted through 2022 after evaluation.

| Candidate | Mean validation MAE |
|---|---:|
| Persistence: previous-year count | **1,873.58** |
| Ridge, alpha 1 | 2,255.36 |
| Random forest, minimum leaf 2 | 2,381.17 |
| Gradient boosting | 2,755.38 |
| Random forest, minimum leaf 5 | 2,806.72 |
| Linear regression | 3,705.80 |
| Ridge, alpha 100 | 8,086.30 |

The persistence baseline won. **Held-out MAE: 1,517.09; RMSE: 2,950.65; WAPE: 11.01%.** These are regression errors, not classification accuracy. More complex models did not improve this short, pandemic-disrupted series. See [machine-readable results](reports/model_evaluation.json), [per-region predictions](reports/test_predictions.csv) and [model card](docs/MODEL_CARD.md).

## Run locally

On Windows, run these commands in PowerShell from this project's directory:

```powershell
.\setup.bat   # First run, or after moving the project to another computer
.\start.bat   # Start both the dashboard and API
```

Setup uses Python 3.13 from `PATH`, repairs or creates `.venv`, installs the locked dependencies, creates `.env` if absent, restores the bundled SQLite data and verifies the approved model. An existing `.env` is preserved. Local SQLite needs no database credentials, Docker or source downloads.

Open **http://localhost:8501** for the dashboard and **http://localhost:8000/docs** for API documentation. Keep the terminal open; **Ctrl+C** stops both services. Startup logs are saved in `reports/api.log` and `reports/dashboard.log`. Ports 8000 and 8501 must be free.

### Manual setup

Tested on Windows with Python 3.13. Use a virtual environment. From this project's directory:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
.venv\Scripts\python.exe -m pipelines.restore
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
.venv\Scripts\python.exe -m streamlit run app/dashboard.py --server.address 127.0.0.1 --server.port 8501
```

Dashboard: **http://localhost:8501**. API docs: **http://localhost:8000/docs**. The bundled approved model and verified processed snapshot make this path work without downloading the source again. On Linux/macOS use `.venv/bin/python` instead.

To reproduce extraction, training, tracking and promotion:

```powershell
.venv\Scripts\python.exe -m pipelines.etl
.venv\Scripts\python.exe -m pipelines.boundaries
.venv\Scripts\python.exe -m src.training.train
.venv\Scripts\python.exe -m src.training.train --promote latest
.venv\Scripts\python.exe -m src.monitoring.drift
.venv\Scripts\python.exe -m pytest -q
```

The training command creates a candidate; promotion is a separate operation and rejects failed gates. `--no-tracking` provides an even lighter training run without MLflow. The default MLflow SQLite store and artifact directory are generated locally and excluded from Git. No service is required for experiment tracking.

## Architecture and stack

```mermaid
flowchart LR
  A[MoRTH / PIB] --> B[Download + parse + validate]
  B --> C[(PostgreSQL / SQLite)]
  B --> D[Versioned CSV]
  D --> E[Temporal CV + MLflow]
  E --> F[Candidate / gate / explicit promotion]
  F --> G[Shared forecast service]
  C --> H[FastAPI]
  C --> I[Streamlit + Plotly]
  G --> H
  G --> I
  J[Licensed state polygons] --> I
```

Python, Pandas, NumPy, scikit-learn, SciPy, SQLAlchemy, PostgreSQL/SQLite, FastAPI, Pydantic, Streamlit, Plotly, Matplotlib, Seaborn, MLflow, optional Apache Airflow, Docker and Pytest. Full tested dependency resolution: `requirements.lock.txt`.

## API

| Method | Route | Purpose |
|---|---|---|
| GET | `/health` | Warehouse readiness and model-ready flag |
| GET | `/api/v1/states` | Reporting regions |
| GET | `/api/v1/statistics?year=2022&state=Kerala` | Validated filtered records and totals |
| GET | `/api/v1/trends?state=Kerala` | Annual counts |
| GET | `/api/v1/model-info` | Serving model metadata |
| POST | `/api/v1/forecast` | `{"state":"Kerala","year":2023}` |
| POST | `/api/v1/predict` | Explicit 422: no supported individual severity task |

Wrong years, unknown states, excluded changing-boundary regions and extra forecast fields are rejected. Missing datasets and incompatible serving artifacts return unavailable responses. CORS uses configured exact origins. Public hosting needs authentication/TLS at a gateway; this is a local educational deployment by default.

## Docker and orchestration

Copy `.env.example` to `.env` and add a strong URL-safe `POSTGRES_PASSWORD`. Then:

```powershell
docker compose up --build -d
docker compose --profile orchestration up --build -d airflow
```

The first command starts PostgreSQL, an offline bootstrap, API and dashboard. Airflow is optional and uses an isolated ML interpreter. It creates candidates only. Docker was unavailable on the implementation host; container execution and remote GitHub Actions are **not locally verified**. See [deployment instructions](DEPLOYMENT.md).

## Documentation and evidence

- [Industrial training report](docs/INDUSTRIAL_TRAINING_REPORT.md)
- [Architecture, DFDs, use cases and ER diagram](docs/ARCHITECTURE.md)
- [Executed EDA notebook](notebooks/01_verified_indian_traffic_eda.ipynb)
- [Dataset source registry](data/sources/registry.json) and [data guide](DATASET_SOURCES.md)
- [Reference audit](docs/REFERENCE_AUDIT.md), [model card](docs/MODEL_CARD.md), [validation evidence](docs/VALIDATION.md)
- [Resume description](RESUME.md), [interview preparation](INTERVIEW_QUESTIONS.md), [changelog](CHANGELOG.md)

## Limitations and next steps

The current dataset has no individual severity labels, districts, monthly observations, crash coordinates, vehicle/weather/road/cause dimensions or exposure denominators. Those analyses are explicitly unavailable. State polygons are not crash hotspots. Statistical uncertainty is exploratory, not calibrated. This is a tested local core with production-oriented interfaces and validation, not a certified production road-safety service.

Next steps: activate a verified newer annual source, reconcile revisions and boundary definitions, add exposure-adjusted metrics, obtain licensed event-level labels for a distinct severity task, validate PostgreSQL/Airflow containers, and add authenticated hosted deployment with operational monitoring.

## Attribution and license

The reference repository by [TannushreeVaishnav and contributors](https://github.com/TannushreeVaishnav/Traffic-Accident-Severity-Analytics-and-Prediction) was inspected at `main@4d78b402af7bd4584803c1ee759a28bde03f3d0a`. No reuse license was found, so this is an **independent implementation**, not a renamed fork. No upstream code or models are redistributed. Original RoadSense code: [MIT](LICENSE). Government data and DataMeet/geoBoundaries polygons retain their own terms; see [attribution](ATTRIBUTION.md).
