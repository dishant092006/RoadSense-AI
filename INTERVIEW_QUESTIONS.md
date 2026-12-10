# Project-specific interview preparation

**1. Why did the project switch from severity classification to forecasting?**  
The verified Indian source contains region-year totals, not individual labeled crashes. Treating aggregate fatalities as crash labels would invent a target and change the unit of analysis. Forecasting annual counts is a supported alternative.

**2. How did you establish authenticity?**  
Downloaded a Ministry of Road Transport & Highways release from the official PIB domain, retained provenance and raw hash, parsed named annexures, and reconciled all 15 published national totals. Source identity, coverage year, publication date and retrieval date are tracked separately.

**3. Why are you using older data when a 2024 report exists?**  
The newer official report was discovered but its hosts timed out; the mirror returned 403. I documented that access limit and used the verified 2018–2022 table instead of claiming a successful update. The forecast UI explicitly labels 2023 as historical.

**4. What is temporal leakage in this project?**  
Using the current year's accidents, deaths or injuries to predict the same year's accidents, fitting transforms on validation years, or randomly splitting adjacent state-year observations. Features use only an exact prior-year count; each fold trains strictly before its evaluation year.

**5. What were the splits?**  
Forecast examples span 2019–2022. Expanding folds validate 2020 and 2021. Selection uses mean validation MAE. The selected candidate is trained through 2021 for a final 2022 holdout. Serving refit through 2022 happens after evaluation.

**6. Which algorithm won?**  
Persistence: the next annual count equals the previous count. Validation MAE was 1,873.58; held-out MAE 1,517.09, RMSE 2,950.65 and WAPE 11.01%. Retaining a strong baseline is more defensible than reporting a complex model as best without evidence.

**7. Why not XGBoost, Prophet or SARIMA?**  
Five annual observations per region do not justify a seasonal model or a large hyperparameter search. Linear, ridge, forest and gradient-boosting comparisons already test several useful inductive biases. Add complexity only with more appropriate data and a measurable gain.

**8. How did you handle changing state boundaries?**  
Kept explicit composite reporting names, preserved absent rows, and excluded affected UTs from the comparable forecasting panel. I did not split aggregate Jammu and Kashmir values into invented Ladakh observations.

**9. Is deaths per 100 accidents a probability?**  
No. Several people can die in one crash. It is an aggregate burden ratio, not the probability of a fatal crash or an individual travel risk.

**10. Why are there no crash hotspot markers?**  
The source lacks genuine crash coordinates. A state centroid is not a crash location. The map therefore shades administrative polygons using area totals.

**11. How do you explain the model?**  
Held-out permutation importance measures increased MAE after shuffling one feature, over ten repeats. The persistence formula is also directly interpretable. Neither method establishes causal risk factors.

**12. What does the error band mean?**  
It scales the 80th percentile of pooled validation relative residuals by the previous count. It is exploratory and has no guaranteed future coverage; the held-out coverage is recorded separately.

**13. How is model promotion controlled?**  
Training writes an immutable candidate directory. An explicit promotion command checks baseline-related acceptance criteria and artifact/dataset hashes before atomically changing the serving pointer. Failed candidates cannot replace it; the previous pointer is retained.

**14. Does the drift detector prove a model needs retraining?**  
No. PSI and KS describe changes across the matched regional count distributions. Small samples and dependence limit interpretation. The optional DAG combines a configured flag with a drift trigger, and still never promotes automatically.

**15. Why SQLite and PostgreSQL?**  
SQLite supports a low-resource local experience; PostgreSQL is the configured analytical database for deployment. SQLAlchemy shares a constrained schema. Only the SQLite path was exercised locally because Docker was unavailable.

**16. What does a source failure do?**  
Ingestion fails with an error; it does not fabricate records. The previous processed snapshot remains usable. API and dashboard surface missing data explicitly. Offline restore verifies the bundled snapshot checksum.

**17. What are the main security controls?**  
Validated inputs, fixed query construction, constrained CORS, no upload/deserialization endpoint, checksummed local artifacts, unprivileged application container and loopback ports. Public authentication and TLS belong to a future deployment gateway and are not claimed as implemented.

**18. What did you reuse from the reference repository?**  
No code or artifacts. It was cloned and audited, but no reuse license was found. The project was independently written with attribution to the reference and separately verified Indian sources.

**19. What was actually tested?**  
Read `docs/VALIDATION.md`: executed data ingestion, totals, model runs, serving, API checks, dashboard pages and automated tests. Docker, Airflow runtime and remote GitHub Actions are distinct unverified items, not assumed passes.

**20. What would you improve first?**  
Acquire the latest accessible official annual series and reconcile revisions; add population or travel denominators; then obtain trustworthy accident-level labels for a separate severity model. Validate infrastructure and governance before claiming production readiness.
