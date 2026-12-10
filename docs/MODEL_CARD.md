# Model card

**Task:** one-year-ahead annual accident count estimation for 33 comparable Indian reporting regions. Not individual accident-severity classification, real-time warning, accident probability or causal risk estimation.

**Data:** 179 observed region-year records (2018–2022), of which 165 belong to stable regions. Exact annual lag construction gives 132 supervised examples (2019–2022). Missing years are not bridged. Boundary-changing UTs are excluded.

**Inputs:** reporting-region name and previous-year accident count. Deaths and injuries for the target year are never predictors. The same saved pipeline transforms training and serving inputs.

**Evaluation:** expanding-window validation on 2020 and 2021; train strictly before each validation year. Seven candidate configurations cover persistence, linear regression, ridge, random forests and gradient boosting. Select minimum mean validation MAE. Fit through 2021 for the 33-region held-out 2022 evaluation. Refit the chosen estimator through 2022 only after evaluation. The artifact estimates 2023, which is a historical forecast relative to this project's creation date.

**Observed result:** persistence won; test MAE 1517.09, RMSE 2950.65, WAPE 0.1101 (11.01%). This is not 88.99% classification accuracy. Exact fold scores, parameters encoded in candidate names, row counts, run ID, dataset hash and permutation importance are in `reports/model_evaluation.json`. State-level errors are in `reports/test_predictions.csv`.

**Uncertainty:** a pooled 80th-percentile validation residual fraction scaled by the prior count. This is an exploratory error band. Time dependence, small samples and COVID-period shift prevent a calibrated coverage claim. Held-out observed coverage is reported as an empirical diagnostic only.

**Explanation:** permutation importance on the held-out panel, ten repeats, expressed as increase in MAE. For the persistence winner, dependence on the prior count is direct and state identity is irrelevant. No SHAP explanations for an untrained severity classifier are presented.

**Acceptance:** validation MAE must be no worse than persistence; held-out MAE must be at most 110% of persistence; outputs must be finite. A passing candidate still requires an explicit CLI promotion. Dataset and model checksums must match. Training never edits the champion pointer. Previous pointer is retained for rollback. Repeated use of the same test year for future decisions would overfit governance to the holdout; add genuinely new evaluation years when refreshing the dataset.

**Limits:** five annual observations per stable region, pandemic disruption, reporting differences, missing exposure denominators, regional dependence and population heterogeneity. These estimates should support learning and exploratory planning only. Do not make site-specific enforcement or emergency-response decisions from them.
