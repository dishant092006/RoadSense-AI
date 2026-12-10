# Reference repository audit

Inspected 7 December 2026. URL: https://github.com/TannushreeVaishnav/Traffic-Accident-Severity-Analytics-and-Prediction

Default branch resolved from cloned `refs/remotes/origin/HEAD`: `main`. Commit: `4d78b402af7bd4584803c1ee759a28bde03f3d0a`, author timestamp 14 October 2026, subject “Restore dill-free model and keep Airflow outputs out of the repo”. This is the current cloned default-branch head at inspection, not a promise that upstream will remain unchanged.

## Architecture and assets

The reference uses UK DfT STATS19 collisions and Open-Meteo weather enrichment; its source guide describes a 513,801-row 2021–2025 snapshot. That row count is an upstream documentation claim, not reproduced here. It has raw ingestion, staged validation/quarantine, a dimensional SQL warehouse, analytical marts, scikit-learn preprocessing, Random Forest / XGBoost / LightGBM severity training, MLflow registration, FastAPI inference, multipage Streamlit, drift monitoring and an Airflow DAG. Docker separates API, dashboard and Airflow images. Committed joblib models and evaluation JSON files are present. They were not deserialized or executed.

## License decision

No license file or explicit reuse grant was found in the tracked tree or README. Public visibility alone is not permission to modify and redistribute the source. RoadSense AI is an independent implementation. The reference clone remains outside RoadSense-AI and retains its original files and history.

## Findings tied to source

| Evidence | Finding | RoadSense response |
|---|---|---|
| `src/ml/features.py`, `NUMERIC_FEATURES` | Includes `number_of_casualties`, known after the collision. This is a deployment-time leakage risk for pre-accident prediction; it is not proof that all upstream metrics are invalid. | Uses only prior-year counts for an explicitly aggregate prediction task. |
| `src/ml/train.py`, SMOTE block | `k_neighbors` is derived from fatal-class count, not the minimum of every class to be oversampled. One-hot features undergo ordinary SMOTE, producing fractional dummy categories. | No artificial minority examples or severity labels are generated. |
| `src/ml/train.py`, ROC-AUC exception | Validation exceptions are replaced with 0.5, which can disguise a computation failure as a measured score. | Unsupported metrics are omitted; failures are surfaced. |
| `src/ml/train.py`, `log_and_register_model` | Moves the champion alias to the newly registered model without a separate acceptance/promotion gate. | Candidates are immutable; explicit promotion requires a passing gate and matching hashes. |
| `src/api/main.py` | Wildcard CORS is configured. | Environment-controlled exact origins; no credentialed wildcard. |
| `docker-compose.yml` | Creates an Airflow admin account with a fixed `admin` password. | Optional Airflow standalone generates its own credentials; published services bind to loopback. |
| `streamlit_app/app.py` and `demo_data.py` | Database failure activates generated UK records. It is a demo mechanism, but unsuitable for this user's requirement of authentic-only analytics. | Missing data produces an actionable error; no fallback records. |
| `requirements.txt` | Broad version ranges, no complete lock. A minor-version scikit-learn pin protects the stored model but does not lock transitive dependencies. | Fresh isolated installation, tested full freeze, pip consistency check and vulnerability audit. |
| `dags/accident_pipeline_dag.py` | Airflow 2-style imports and `schedule_interval` require compatibility review for current Airflow 3. | Airflow 3 task SDK configuration, isolated ML environment. Container runtime not tested locally. |

The reference already includes chronological splitting, raw-source provenance, quarantine and several monitoring tests; these are strengths, not changes claimed as novel. Its test suite was inspected but not executed because the code and model were not reused. No claim is made that upstream dependencies contain a specific known CVE; RoadSense's own resolved environment was audited separately.
