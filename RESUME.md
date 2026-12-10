# Resume-ready project descriptions

**RoadSense AI — Indian Road Accident Analytics and MLOps**  
Python · Pandas · scikit-learn · FastAPI · Streamlit · SQLAlchemy · MLflow · Pytest

- Built a reproducible ETL pipeline for 179 official Indian region-year accident observations, validating 15 national totals and preserving reporting-boundary changes.
- Evaluated seven forecasting configurations with expanding-window validation across 33 comparable regions; retained the persistence baseline after it outperformed more complex models (held-out MAE 1,517 accidents; WAPE 11.01%).
- Implemented a ten-page analytics dashboard, licensed state choropleths, validated forecasting API, dataset versioning and explicit model-promotion gates.
- Added automated API/data/model/UI tests, an executed analytical notebook, MLflow experiment tracking, and Docker/Airflow/CI configurations for further deployment validation.

Short version: “Developed RoadSense AI, an Indian road-accident analytics platform with verified government data, temporal forecasting, FastAPI, Streamlit and guarded MLOps workflows.”

Do not claim a severity classifier, real-time accident prediction, live deployment, Docker/Airflow runtime validation, 2024 data ingestion, district hotspots, causal findings or classification accuracy. Test status and browser evidence are documented in `docs/VALIDATION.md`; performance is from a small historical study rather than production traffic.
