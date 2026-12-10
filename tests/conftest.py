from pathlib import Path
import sys
import pytest
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture
def observations():
    return pd.read_csv(ROOT/'data/processed/state_year.csv')


@pytest.fixture
def client(tmp_path, monkeypatch, observations):
    from src.database import load_warehouse
    from src.utils import digest
    monkeypatch.setenv('DATABASE_URL', f'sqlite:///{(tmp_path / "test.db").as_posix()}')
    load_warehouse(observations, {'source_id':'pib-morth-2042509',
        'url':'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2042509',
        'sha256':digest(ROOT/'data/processed/state_year.csv'),'downloaded_at':'2026-12-07'})
    from fastapi.testclient import TestClient
    from backend.main import app
    with TestClient(app) as test_client:
        yield test_client
