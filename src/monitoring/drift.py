"""Describe distribution change; do not infer that drift proves model failure."""
import json
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from src.config import DATA, REPORTS
from src.utils import write_json, utcnow


def psi(reference, current, bins=5):
    reference, current = np.asarray(reference), np.asarray(current)
    if not len(reference) or not len(current) or not np.isfinite(reference).all() or not np.isfinite(current).all():
        raise ValueError('Drift inputs must be finite and nonempty')
    edges = np.unique(np.quantile(reference, np.linspace(0, 1, bins+1)))
    if len(edges) < 2:
        return 0.0 if np.all(current == reference[0]) else 1.0
    edges[0], edges[-1] = -np.inf, np.inf
    a = np.histogram(reference, bins=edges)[0].astype(float)
    b = np.histogram(current, bins=edges)[0].astype(float)
    a, b = (a+.5)/(a.sum()+.5*len(a)), (b+.5)/(b.sum()+.5*len(b))
    return float(np.sum((b-a)*np.log(b/a)))


def run():
    df = pd.read_csv(DATA / 'processed/state_year.csv')
    years = sorted(df.year.unique())
    ref = df[(df.year == years[-2]) & df.forecast_eligible].set_index('state')
    cur = df[(df.year == years[-1]) & df.forecast_eligible].set_index('state')
    common = ref.index.intersection(cur.index)
    a, b = ref.loc[common].accidents, cur.loc[common].accidents
    value = psi(a, b)
    report = {'created_at': utcnow(), 'reference_year': int(years[-2]), 'current_year': int(years[-1]),
        'matched_regions': len(common), 'psi': value,
        'ks_statistic': float(ks_2samp(a, b).statistic),
        'median_absolute_change_fraction': float(np.median(np.abs(b-a)/np.maximum(a, 1))),
        'retraining_suggested': value > .2,
        'notes': 'Descriptive annual cross-state comparison. Small, dependent samples; no causal interpretation or automatic promotion.'}
    predictions = REPORTS / 'test_predictions.csv'
    if predictions.exists():
        result = pd.read_csv(predictions)
        report['historical_backtest_mae'] = float(np.abs(result.accidents-result.prediction).mean())
    write_json(REPORTS / 'monitoring.json', report)
    return report


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
