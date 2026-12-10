# RoadSense AI: Industrial Training Report

**Full title:** Intelligent Indian Road Accident Analytics and Severity Prediction System Using Data Science, Machine Learning and MLOps.

**Implemented scope:** verified Indian aggregate analytics and historical annual accident count forecasting. Individual accident-severity prediction is a future task contingent on suitable data. This report documents completed engineering and measured experiments; it does not invent training dates, institutional details, deployment outcomes or model accuracy.

## Abstract

RoadSense AI is an end-to-end public-data analytics application for understanding reported Indian road accident burden. The project integrates 179 reporting-region/year observations for 2018–2022 from Ministry of Road Transport & Highways statistics published by the Press Information Bureau. It validates annual totals, preserves reporting-boundary changes, provides visual exploration and compares seven forecasting configurations using temporal validation. A previous-year-count baseline outperformed the tested statistical and tree-based alternatives on validation. Its held-out 2022 MAE was 1,517.09 accidents per region, with RMSE 2,950.65 and WAPE 11.01%. The system includes a Streamlit dashboard, FastAPI service, SQL analytical warehouse, MLflow experiment records, versioned artifacts and explicit model promotion. The principal contribution is a reproducible and honest workflow that aligns claims with available evidence. Accident-level severity classification and precise hotspots are not supported by the aggregate dataset.

## Introduction and problem statement

Road safety analysis requires more than a model trained on an available CSV. Data must have a known publisher, appropriate unit of observation, consistent reporting definitions and a feasible target. A state-wide total cannot be treated as an individual accident, and a fatality count is not equivalent to the number of fatal crashes. Geographic presentation also requires care: assigning random or centroid coordinates to aggregate counts creates a false appearance of precise evidence.

The engineering problem is to turn official public statistics into a reproducible analytical product while keeping limitations visible. The machine-learning problem is whether previous annual accident counts can support a modest one-year regional forecast. The deployment problem is to make the core usable on a student's laptop without requiring every infrastructure service.

## Existing system and reference review

The requested reference repository, maintained by TannushreeVaishnav and contributors, contains a UK DfT collision severity workflow with weather enrichment, a dimensional warehouse, supervised classifiers, FastAPI, Streamlit, monitoring and Airflow. It was cloned at default branch `main`, commit `4d78b402af7bd4584803c1ee759a28bde03f3d0a`. The audit identified useful existing patterns, including chronological splits and quarantine, alongside limitations relevant to this task: synthetic dashboard fallback records, a post-collision casualty input, broad dependency ranges, permissive CORS and automatic champion alias updates.

No license granting code reuse was found. Consequently, RoadSense AI was written independently and does not redistribute upstream code, models or reports. The reference audit, including evidence paths and distinctions between verified findings and upstream claims, is in `REFERENCE_AUDIT.md`.

## Proposed system and objectives

The proposed system separates source retrieval, validation, analytical storage, model development and serving. A source registry records publisher, URL, reuse terms, observation years, publication information, access status and geographic coverage. The ETL retains the raw source and hashes, writes a versioned numerical snapshot and loads a constrained warehouse. Analytics and forecasting consume validated outputs.

Objectives are to reproduce official annual totals; compare regional burden without inventing event-level detail; evaluate a forecast with chronological separation; expose clear API contracts; provide interactive analysis and export; preserve provenance through the model lifecycle; and document actual results and unimplemented scope.

## Feasibility study

**Technical feasibility.** The accessible data supports annual aggregate analytics and a small panel forecasting study. It does not support individual severity, weather joins, hourly patterns or district hotspots. A 2024 MoRTH report was located, but its official hosts timed out and the mirror returned HTTP 403. The working release therefore remains 2018–2022, with a visible historical-data notice.

**Operational feasibility.** The core runs with SQLite, a Python environment and two application processes. MLflow logs to a local SQLite store without a server. PostgreSQL and optional Airflow are provided as container configuration for later validation. The dataset and model are small; browser and development packages account for much more installation space than the analytical workload.

**Economic feasibility.** The implemented workflow uses open-source software and publicly accessible attributed statistics without a paid API. No cloud account, billing resource or external deployment was created. The cost of operating a future hosted system depends on its authentication, traffic, storage and service-level requirements and is not estimated as zero.

**Legal and data feasibility.** PIB's reproduction policy allows accurate attributed reproduction, with exclusions for third-party material. DataMeet's India polygons retain CC BY 2.5 IN according to the actual geoBoundaries metadata. The project's MIT license applies to original code and documentation, not to third-party source publications or boundaries.

## Software requirements specification

| ID | Functional requirement | Implemented behavior |
|---|---|---|
| FR1 | Retrieve and document public data | Official PIB downloader, raw snapshot, source registry, hashes and download manifest |
| FR2 | Validate and standardize | Integer counts, allowed regions, duplicate rules, exact year headers, boundary labels and total reconciliation |
| FR3 | Persist analytics | Shared SQLAlchemy schema; local SQLite tested; PostgreSQL configured |
| FR4 | Explore regional and annual statistics | Dashboard filters, counts, ratios, correlations and time-series charts |
| FR5 | Show geographic burden | Attributed administrative choropleth with unmatched-region notices |
| FR6 | Estimate a supported target | Historical one-year accident count forecast for eligible regions |
| FR7 | Compare models and explain | Temporal CV table, held-out errors, permutation importance and model card |
| FR8 | Export and inspect evidence | CSV export, dataset explorer, provenance and model JSON |
| FR9 | Expose API | Read endpoints, forecast schema, invalid-input errors and explicit unsupported severity response |
| FR10 | Govern model updates | Immutable candidates, acceptance criteria, explicit promotion and previous pointer |

Nonfunctional requirements include reproducibility, traceability, understandable failure states, bounded laptop resource use, consistent API schemas, input validation and readable UI contrast. The implementation does not promise production availability, calibrated forecast confidence or security certification. CORS is configurable, public write endpoints are absent, and model loading is limited to project-created checksummed artifacts.

Python 3.13 was used for local execution. Direct dependencies are specified in `requirements.txt`; the tested complete resolution is frozen in `requirements.lock.txt`. Docker and Airflow are optional. Internet access is needed for refreshing sources, dependency installation and advisory checks; offline restore and ordinary analytics use the bundled numerical snapshot.

## Architecture, DFDs, use cases and database design

Maintainable Mermaid diagrams for the system architecture, DFD levels 0, 1 and 2, use cases, database ER structure and ML/MLOps lifecycle are in `ARCHITECTURE.md`. The analytical fact table uses `(state, year)` as a natural primary key and links to `dataset_sources` through a foreign key. Count columns are non-null and nonnegative. Source replacement happens inside a database transaction rather than through destructive table recreation.

The API and dashboard share Python domain services. The dashboard reads the warehouse directly, while a future mobile client can use the documented JSON API. This avoids requiring an HTTP round trip for every local chart without duplicating business logic. Batch ingestion and training are separate from request handling.

## Technology descriptions

Pandas provides table parsing, validation preparation and group-wise feature construction. NumPy provides numerical operations and uncertainty calculations. SQLAlchemy defines a common relational schema for SQLite and PostgreSQL. Scikit-learn composes preprocessing with linear, regularized and tree estimators. Plotly provides interactive browser charts and choropleths; Matplotlib and Seaborn generate notebook figures. Streamlit provides navigation, filters, data tables and forms. FastAPI and Pydantic define typed contracts and Swagger documentation. Joblib stores the locally trained pipeline. MLflow records experiment parameters, measured metrics and artifacts. Pytest verifies data, API, model and UI behavior. Airflow and GitHub Actions describe optional orchestration and CI workflows.

## Dataset description and data engineering

The primary source is PIB release 2042509, published on 7 August 2024. Annexures I, II and III contain annual accidents, fatalities and injuries by state/UT for 2018–2022. The parser checks the exact year headers and expected table layout. It removes exact duplicate records, rejects conflicting keys and validates finite nonnegative integer counts. It reconciles each measure's national sum in every year against the published total.

There are 179 observed region-year records. Ladakh is included in Jammu and Kashmir through 2020, and Daman and Diu is included in the merged territory from 2020. Missing rows are preserved as absent; no zero counts or artificial region splits are introduced. All affected regions are excluded from the first forecasting panel, leaving 33 comparable regions.

The raw HTML is stored separately from processed CSV. SHA-256 identifies both source and processed artifacts. A content-addressed CSV version is retained. The ETL report records row counts, source, years, missingness, total checks and outlier flags. An IQR rule highlights unusually large annual counts for review; it does not discard legitimate high-burden states. Annual integer years are used directly; accident dates and times do not exist in this source and are not fabricated.

CSV, Excel, JSON and JSON API reader adapters are supplied for future reviewed inputs. The PDF adapter extracts tables from explicit page selections, but no PDF accident dataset was extracted successfully in this run. Adding an adapter does not establish a new dataset as validated: source terms, header mapping, units, totals and reporting definitions must still be reviewed.

## Exploratory analysis

The executed notebook `notebooks/01_verified_indian_traffic_eda.ipynb` contains provenance checks, missingness, national totals, annual changes, leading regional counts, fatality/injury comparisons, correlations, reporting-boundary inspection and actual model results. Reproducible PNG figures are saved under `reports/figures`.

The observed national accident total falls from 456,959 in 2019 to 372,181 in 2020, then rises to 412,432 in 2021 and 461,312 in 2022. These are descriptive observations from the official table. COVID-related mobility changes provide context, but no causal effect is estimated. In 2022 Tamil Nadu has the largest reported accident count in this table, while Uttar Pradesh has the largest fatality count. Absolute burdens reflect population, travel and reporting differences; they do not directly rank an individual's travel risk.

Cross-region correlations among accidents, fatalities and injuries can be inflated by regional size and exposure. The dashboard labels them as associations. District, vehicle, road category, cause, severity class, weather, month and season analyses remain unsupported. The interface explains these absences rather than presenting blank invented categories.

## Feature engineering and model methodology

For a region and target year, the numeric predictor is its immediately previous annual accident count. A group-wise shift is accepted only when years are consecutive. The categorical input is region identity. The target is the published annual accident count. Current-year fatalities and injuries are excluded, so the model cannot infer the outcome from consequences of the same period.

The model pipeline one-hot encodes region identity and standardizes the lag count. Preprocessing is fitted separately within each temporal training fold. Seven candidates cover persistence, ordinary least squares, ridge with penalties 1 and 100, random forests with minimum leaves 2 and 5, and gradient boosting. Forests use fixed random seeds and capped depth/size. No class balancing is applied because this is a regression task.

Validation has two expanding folds: training forecast examples from 2019 to validate 2020, followed by examples from 2019–2020 to validate 2021. Mean validation MAE chooses the candidate and hyperparameter setting. The final test is 2022, with 33 examples. The chosen estimator is fitted through 2021 for this test, then refitted through 2022 for the stored serving artifact. That artifact estimates 2023 retrospectively.

Persistence predicts the previous count and is a necessary baseline for annual series. Linear regression minimizes squared residuals. Ridge adds coefficient shrinkage to reduce instability. Random forests average randomized decision trees; leaf-size control reduces variance. Gradient boosting builds sequential shallow trees to correct residual structure. Seasonal time-series models were not used because five annual observations do not support a meaningful seasonal specification.

## Actual evaluation results

| Model configuration | Validation MAE |
|---|---:|
| Persistence | 1873.58 |
| Ridge alpha 1 | 2255.36 |
| Random forest leaf 2 | 2381.17 |
| Gradient boosting | 2755.38 |
| Random forest leaf 5 | 2806.72 |
| Linear regression | 3705.80 |
| Ridge alpha 100 | 8086.30 |

The selected persistence estimator has test MAE **1517.09**, RMSE **2950.65** and WAPE **11.01%** on 2022. MAE is measured in accidents per region-year. RMSE is more sensitive to large errors. WAPE aggregates absolute errors relative to total observed counts and is dominated by high-count regions. None of these is classification accuracy. Classification precision, recall, F1, ROC-AUC, PR-AUC and a confusion matrix are not meaningful for this target and are not reported.

The result illustrates that model complexity is not a substitute for information. The short history and pandemic-period shifts limit generalization. A failure to beat persistence is useful experimental evidence, not a reason to invent a higher score. Per-region test predictions, every candidate's folds, hashes, run identifiers and uncertainty diagnostics are retained in machine-readable reports.

## Explainability and uncertainty

Permutation importance measures the increase in held-out MAE after shuffling each original input, repeated ten times. It quantifies the model's reliance on an input, not its causal effect. The selected persistence rule is directly interpretable: the forecast equals the prior observed count. Region identity contributes no variation to that rule.

An illustrative band uses the 80th percentile of pooled validation absolute error divided by prior count, rescaled for the queried region. The dashboard calls it exploratory. Dependence, small samples and temporal shift prevent a calibrated confidence claim. Actual held-out coverage is stored as a diagnostic rather than promised as future performance.

## Dashboard and API implementation

The ten pages cover overview, Indian accident analytics, geography, forecasting, historical trends, model comparison, explainability, dataset exploration, recommendations and project context. Shared year and reporting-region filters drive descriptive views; the forecast page uses a separate selector restricted to eligible regions. A historical notice remains visible. CSV exports preserve the selected numerical data.

The India choropleth uses licensed DataMeet polygons obtained through geoBoundaries. It maps regional totals and omits incompatible historical composite labels with a notice. No random crash points or centroid hotspots are shown. The UI uses a consistent navy, teal and amber palette with explicit dataset attribution. Genuine browser captures are stored in `docs/screenshots` when browser verification succeeds; no generated mockups are used as execution evidence.

FastAPI exposes health, states, statistics, trends, model metadata and forecast endpoints. Requests validate state/year and reject unsupported fields. The severity endpoint explicitly explains that labeled accident-level data is absent. The health response separates warehouse readiness from model availability. Swagger documents the API, and stable JSON contracts allow a future Flutter client without requiring Flutter in this implementation.

## MLOps and reproducibility

MLflow records candidate parameters, CV metrics, selected-model test metrics and artifacts. Each candidate directory has a unique ID, model checksum, dataset checksum and metadata. Training does not edit the champion pointer. Promotion is a separate command that requires a passing validation gate and matching hashes, then atomically updates the pointer while keeping the previous one.

The acceptance gate requires validation MAE no worse than persistence, held-out MAE at most 110% of persistence and finite predictions. This is an educational acceptance policy, not proof of safety. Future retraining needs genuinely new holdout years to avoid repeated decisions on the same 2022 test set.

Monitoring compares matched regional distributions across the final two observed years using PSI and KS statistics and reports the historical backtest error. It does not claim online outcome monitoring without new observed outcomes. The optional Airflow DAG has retries, a monthly schedule, one active run and a configurable candidate-retraining condition. It never promotes. Docker Compose supplies a PostgreSQL/API/dashboard core and optional development Airflow. These container services were not run locally because Docker was unavailable.

## Testing and quality assurance

Tests cover official totals, invalid counts, duplicates, aliases, boundary exclusions, lag leakage, missing-year gaps, idempotent database writes, drift functions, API responses, invalid forecast inputs, CORS, missing warehouse behavior, serialized models, promotion rejection and artifact tampering. Streamlit's test harness visits every page and submits a forecast. Live HTTP checks and headless-browser captures supplement the unit/integration tests. The exact final count and runtime evidence are in `VALIDATION.md` and `reports/pytest.xml`.

An initial test run failed at fixture setup because the Windows sandbox could not access temporary directories. Rerunning with appropriate local access resolved those infrastructure errors. Dependency consistency and advisory checks were executed. Compilation checks catch broken imports at syntax level; runtime tests exercise the core imports. No public repository, deployment or external account was modified.

## Limitations, conclusion and future scope

The main data limitation is the inaccessible latest report and the small historical panel. Missing event-level labels prevent severity classification; missing timestamps and coordinates prevent temporal granularity and crash hotspots. Counts lack exposure denominators, and reported events can differ from true incidence. Forecast bands are uncalibrated. Source and filesystem publication are not one distributed transaction. Public authentication, high availability, full online monitoring and container runtime verification remain future work.

RoadSense demonstrates a complete functional local core with explicit evidence boundaries. It converts official aggregates into validated analytics, establishes a realistic forecast benchmark and provides reusable engineering around source provenance and model governance. The immediate next step is a reviewed update to the latest accessible annual series. Subsequent work should add exposure data, reconcile reporting revisions, acquire trustworthy accident-level labels for a separate classifier and verify infrastructure before public deployment.

## References

1. Ministry of Road Transport & Highways / PIB. Road Accidents and Safety Measures, release 2042509, 7 August 2024. https://www.pib.gov.in/PressReleasePage.aspx?PRID=2042509
2. PIB copyright policy. https://www.pib.gov.in/ContentPage.aspx?lang=2&menuid=630&reg=48
3. MoRTH. Road Accidents in India 2024, discovered but not ingested. https://morth.gov.in/backend/documents/uploaded/Road%20Accidents%20in%20India%20-%202024.pdf
4. geoBoundaries India ADM1 metadata. https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/
5. DataMeet state maps and license. https://projects.datameet.org/maps/states/ ; https://creativecommons.org/licenses/by/2.5/in/
6. Reference repository and exact audit: `REFERENCE_AUDIT.md`.
7. Apache Airflow supported development installation. https://airflow.apache.org/docs/apache-airflow/stable/start.html
8. Local reproducibility records: `reports/model_evaluation.json`, `reports/data_quality.json`, `reports/pytest.xml`, `requirements.lock.txt` and the executed notebook.
