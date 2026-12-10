import json
import joblib
import numpy as np
import pandas as pd
from src.config import MODELS, DATA
from src.features.annual import FEATURES, next_year_features
from src.utils import digest


def champion():
    pointer = MODELS / 'champion.json'
    if not pointer.exists():
        raise FileNotFoundError('No approved model. Train and explicitly promote a candidate.')
    run_id = json.loads(pointer.read_text())['run_id']
    if not run_id.isalnum():
        raise ValueError('Invalid model identifier')
    folder = MODELS / 'candidates' / run_id
    meta = json.loads((folder / 'metadata.json').read_text())
    if digest(folder / 'model.joblib') != meta['artifact_sha256']:
        raise ValueError('Model integrity check failed')
    if digest(DATA / 'processed/state_year.csv') != meta['dataset_sha256']:
        raise ValueError('Model is stale for the current dataset')
    # Only load our locally trained, checksum-verified artifacts. Never accept uploads.
    return joblib.load(folder / 'model.joblib'), meta


def forecast(state, year=None):
    model, meta = champion()
    if state not in meta['eligible_states']:
        raise ValueError('State is unknown or lacks a comparable historical series')
    if year is not None and year != meta['forecast_year']:
        raise ValueError(f"Only the historical one-year horizon {meta['forecast_year']} is supported")
    df = pd.read_csv(DATA / 'processed/state_year.csv')
    features = next_year_features(df)
    row = features[features.state == state]
    value = float(np.maximum(0, model.predict(row[FEATURES]))[0])
    previous = float(row.lag_accidents.iloc[0])
    band = previous * meta['error_band_fraction']
    return {'state': state, 'year': meta['forecast_year'], 'predicted_accidents': round(value, 1),
        'previous_accidents': int(previous), 'lower_exploratory': round(max(0, value-band), 1),
        'upper_exploratory': round(value+band, 1), 'model': meta['selected_model'],
        'model_version': meta['run_id'], 'trained_through': meta['trained_through'],
        'uncertainty_note': meta['uncertainty_note'],
        'notice': 'Historical estimate. Not a live forecast, accident probability, or severity classification.'}
