import argparse
import json
import logging
import os
import uuid
import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.inspection import permutation_importance
from src.config import ROOT, DATA, MODELS, REPORTS, ensure_dirs
from src.features.annual import FEATURES, supervised
from src.training.models import candidates
from src.evaluation.metrics import regression_metrics
from src.utils import digest, write_json, utcnow, setup_logging


def tracking():
    import mlflow
    uri = os.getenv('MLFLOW_TRACKING_URI', f"sqlite:///{(ROOT / 'mlflow.db').as_posix()}")
    mlflow.set_tracking_uri(uri)
    if mlflow.get_experiment_by_name('RoadSense-annual-counts') is None:
        mlflow.create_experiment('RoadSense-annual-counts', artifact_location=(ROOT / 'mlruns').as_uri())
    mlflow.set_experiment('RoadSense-annual-counts')
    return mlflow


def train(track=True):
    ensure_dirs()
    raw = pd.read_csv(DATA / 'processed/state_year.csv')
    data = supervised(raw)
    years = sorted(data.year.unique())
    if len(years) < 4:
        raise ValueError('Need at least five consecutive observation years')
    test_year = int(years[-1])
    validation_years = [int(y) for y in years[1:-1]]
    development = data[data.year < test_year]
    test = data[data.year == test_year]
    tracker = tracking() if track else None
    scores, residuals, cv_predictions = {}, {}, []
    options = candidates()
    for name, model in options.items():
        fold_scores, errors = [], []
        for year in validation_years:
            fit = data[data.year < year]
            val = data[data.year == year]
            fitted = clone(model).fit(fit[FEATURES], fit.accidents)
            predictions = np.maximum(0, fitted.predict(val[FEATURES]))
            fold_scores.append({'year': year, 'train_rows': len(fit), 'validation_rows': len(val),
                                **regression_metrics(val.accidents, predictions)})
            errors.extend((np.abs(val.accidents.to_numpy()-predictions)/np.maximum(val.lag_accidents, 1)).tolist())
            for (_, row), prediction in zip(val.iterrows(), predictions):
                cv_predictions.append({'model': name, 'year': year, 'state': row.state,
                                       'actual': row.accidents, 'predicted': float(prediction)})
        scores[name] = {'cv_mae': float(np.mean([x['mae'] for x in fold_scores])), 'folds': fold_scores}
        residuals[name] = errors
        if tracker:
            with tracker.start_run(run_name=name):
                tracker.log_params({'algorithm': name, 'target': 'annual_accident_count',
                    'validation_years': str(validation_years), 'test_year': test_year,
                    'dataset_sha256': digest(DATA / 'processed/state_year.csv')})
                tracker.log_metric('cv_mae', scores[name]['cv_mae'])
        logging.getLogger(__name__).info('%s CV MAE %.2f', name, scores[name]['cv_mae'])
    winner = min(scores, key=lambda name: scores[name]['cv_mae'])
    evaluation_model = clone(options[winner]).fit(development[FEATURES], development.accidents)
    predicted = np.maximum(0, evaluation_model.predict(test[FEATURES]))
    test_metrics = regression_metrics(test.accidents, predicted)
    baseline = regression_metrics(test.accidents, test.lag_accidents)
    error_fraction = float(np.quantile(residuals[winner], .8, method='higher'))
    lower = np.maximum(0, predicted-error_fraction*test.lag_accidents.to_numpy())
    upper = predicted+error_fraction*test.lag_accidents.to_numpy()
    coverage = float(np.mean((test.accidents >= lower) & (test.accidents <= upper)))
    explanation = permutation_importance(evaluation_model, test[FEATURES], test.accidents,
        scoring='neg_mean_absolute_error', n_repeats=10, random_state=42)
    importance = [{'feature': f, 'mae_increase': float(v), 'std': float(s)} for f,v,s in
                  zip(FEATURES, explanation.importances_mean, explanation.importances_std)]
    # Fit deployable model only after honest held-out evaluation is finished.
    serving_model = clone(options[winner]).fit(data[FEATURES], data.accidents)
    run_id = uuid.uuid4().hex[:12]
    directory = MODELS / 'candidates' / run_id
    directory.mkdir(parents=True)
    artifact = directory / 'model.joblib'
    joblib.dump(serving_model, artifact, compress=3)
    gate_passed = bool(scores[winner]['cv_mae'] <= scores['Persistence']['cv_mae']
                       and test_metrics['mae'] <= baseline['mae'] * 1.10
                       and np.isfinite(predicted).all())
    report = {'run_id': run_id, 'created_at': utcnow(), 'task': 'one-year state accident count forecasting',
        'selected_model': winner, 'selection_rule': 'minimum expanding-window CV MAE; test excluded from selection',
        'dataset_sha256': digest(DATA / 'processed/state_year.csv'),
        'trained_through': int(raw.year.max()), 'forecast_year': int(raw.year.max())+1,
        'features': FEATURES, 'eligible_states': sorted(data.state.unique().tolist()),
        'training_rows_for_evaluation': len(development), 'serving_training_rows': len(data),
        'test_rows': len(test), 'test_year': test_year, 'validation_years': validation_years,
        'models': scores, 'test_metrics': test_metrics, 'persistence_test_metrics': baseline,
        'error_band_fraction': error_fraction, 'error_band_nominal_quantile': .8,
        'test_error_band_coverage': coverage,
        'uncertainty_note': 'Exploratory pooled CV residual band, scaled by prior count; not calibrated confidence or guaranteed coverage.',
        'permutation_importance': importance,
        'promotion_gate': {'passed': gate_passed, 'rule': 'CV MAE <= persistence; held-out MAE <= 110% of persistence; finite predictions',
                           'requires_explicit_promotion': True},
        'artifact_sha256': digest(artifact),
        'limitations': ['Five annual observations per stable region; small panel.',
            'COVID-era validation years create substantial regime shifts.',
            'Historical forecast, not a current-year or individual safety prediction.',
            'Counts measure reported burden, not exposure-adjusted risk.']}
    write_json(directory / 'metadata.json', report)
    write_json(REPORTS / 'model_evaluation.json', report)
    write_json(MODELS / 'latest_candidate.json', {'run_id': run_id})
    output = test[['state', 'year', 'accidents', 'lag_accidents']].copy()
    output['prediction'] = predicted
    output['lower_exploratory'] = lower
    output['upper_exploratory'] = upper
    output.to_csv(REPORTS / 'test_predictions.csv', index=False)
    pd.DataFrame(cv_predictions).to_csv(REPORTS / 'cv_predictions.csv', index=False)
    if tracker:
        with tracker.start_run(run_name=f'Candidate-{run_id}') as run:
            tracker.log_params({'selected_model': winner, 'candidate_id': run_id})
            tracker.log_metrics({f'test_{k}': v for k,v in test_metrics.items() if v is not None})
            tracker.log_artifact(str(artifact))
            tracker.log_artifact(str(directory / 'metadata.json'))
            report['mlflow_run_id'] = run.info.run_id
        write_json(directory / 'metadata.json', report)
        write_json(REPORTS / 'model_evaluation.json', report)
    return report


def promote(run_id):
    if not run_id.isalnum():
        raise ValueError('Invalid candidate identifier')
    folder = MODELS / 'candidates' / run_id
    report = json.loads((folder / 'metadata.json').read_text())
    if not report['promotion_gate']['passed']:
        raise ValueError('Candidate failed acceptance gate')
    if digest(folder / 'model.joblib') != report['artifact_sha256']:
        raise ValueError('Artifact checksum mismatch')
    if digest(DATA / 'processed/state_year.csv') != report['dataset_sha256']:
        raise ValueError('Dataset changed since training; retrain first')
    current = MODELS / 'champion.json'
    if current.exists():
        write_json(MODELS / 'previous_champion.json', json.loads(current.read_text()))
    write_json(current, {'run_id': run_id, 'promoted_at': utcnow()})
    return report


if __name__ == '__main__':
    setup_logging()
    parser = argparse.ArgumentParser()
    parser.add_argument('--no-tracking', action='store_true')
    parser.add_argument('--promote', help='Candidate ID, or latest; does not retrain')
    args = parser.parse_args()
    if args.promote:
        candidate = json.loads((MODELS/'latest_candidate.json').read_text())['run_id'] if args.promote == 'latest' else args.promote
        result = promote(candidate)
    else:
        result = train(not args.no_tracking)
    print(json.dumps({'candidate': result['run_id'], 'model': result['selected_model'],
                      'test': result['test_metrics'], 'gate': result['promotion_gate']}, indent=2))
