import numpy as np
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor


class PersistenceRegressor(RegressorMixin, BaseEstimator):
    """Mandatory forecast baseline: next year's count equals last year's count."""
    def fit(self, X, y=None):
        self.is_fitted_ = True
        return self

    def predict(self, X):
        return np.asarray(X['lag_accidents'], dtype=float)


def pipeline(estimator):
    prep = ColumnTransformer([
        ('state', OneHotEncoder(handle_unknown='ignore', sparse_output=False), ['state']),
        ('numeric', StandardScaler(), ['lag_accidents'])])
    return Pipeline([('preprocessing', prep), ('regressor', estimator)])


def candidates():
    return {
        'Persistence': PersistenceRegressor(),
        'LinearRegression': pipeline(LinearRegression()),
        'Ridge_alpha_1': pipeline(Ridge(alpha=1)),
        'Ridge_alpha_100': pipeline(Ridge(alpha=100)),
        'RandomForest_leaf_2': pipeline(RandomForestRegressor(n_estimators=150,
            min_samples_leaf=2, max_depth=5, random_state=42, n_jobs=1)),
        'RandomForest_leaf_5': pipeline(RandomForestRegressor(n_estimators=150,
            min_samples_leaf=5, max_depth=5, random_state=42, n_jobs=1)),
        'GradientBoosting': pipeline(GradientBoostingRegressor(n_estimators=80,
            max_depth=2, learning_rate=.05, random_state=42))}
