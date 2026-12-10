import json
from pathlib import Path
import pytest
from src.config import MODELS,REPORTS
from src.prediction.service import champion,forecast
from src.training import train as module


def test_evaluation_temporal_evidence():
    report = json.loads((REPORTS/'model_evaluation.json').read_text())
    assert max(report['validation_years']) < report['test_year']
    assert report['test_rows'] == 33
    assert all(f['train_rows'] < report['serving_training_rows'] for m in report['models'].values() for f in m['folds'])
    assert report['selected_model'] == min(report['models'],key=lambda n:report['models'][n]['cv_mae'])


def test_serialized_model_and_forecast():
    _,metadata = champion()
    assert forecast('Kerala')['model_version'] == metadata['run_id']
    assert metadata['promotion_gate']['passed']


def test_failed_candidate_cannot_replace_champion(tmp_path,monkeypatch):
    monkeypatch.setattr(module,'MODELS',tmp_path)
    folder=tmp_path/'candidates/rejected'
    folder.mkdir(parents=True)
    (folder/'metadata.json').write_text(json.dumps({'promotion_gate':{'passed':False}}))
    (tmp_path/'champion.json').write_text('{"run_id":"existing"}')
    with pytest.raises(ValueError,match='failed'):
        module.promote('rejected')
    assert json.loads((tmp_path/'champion.json').read_text())['run_id']=='existing'


def test_model_tamper_is_rejected(tmp_path,monkeypatch):
    import src.prediction.service as service
    monkeypatch.setattr(service,'MODELS',tmp_path)
    folder=tmp_path/'candidates/tampered'
    folder.mkdir(parents=True)
    (tmp_path/'champion.json').write_text('{"run_id":"tampered"}')
    (folder/'metadata.json').write_text('{"artifact_sha256":"wrong"}')
    (folder/'model.joblib').write_bytes(b'not a model')
    with pytest.raises(ValueError,match='integrity'):
        service.champion()
