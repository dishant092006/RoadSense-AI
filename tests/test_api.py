import pytest


def test_health_and_metadata(client):
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json()['rows'] == 179
    assert response.json()['model_ready']
    assert 'Kerala' in client.get('/api/v1/states').json()
    assert client.get('/api/v1/model-info').json()['test_year'] == 2022


def test_statistics_and_trends(client):
    result = client.get('/api/v1/statistics?year=2022').json()
    assert result['totals']['accidents'] == 461312
    assert client.get('/api/v1/trends?state=Kerala').json()[-1]['accidents'] == 43910
    assert client.get('/api/v1/statistics?year=2026').status_code == 404
    assert client.get('/api/v1/statistics?state=Unknown').status_code == 404
    assert client.get('/api/v1/statistics?year=abc').status_code == 422


def test_forecast(client):
    response = client.post('/api/v1/forecast',json={'state':'Kerala','year':2023})
    assert response.status_code == 200
    result = response.json()
    assert result['previous_accidents'] == 43910
    assert 0 <= result['lower_exploratory'] <= result['predicted_accidents'] <= result['upper_exploratory']


@pytest.mark.parametrize('payload',[{'state':'Unknown'}, {'state':'Ladakh'}, {'state':'Kerala','year':2026},
                                   {'state':'Kerala','fatalities':4000}, {'state':''}])
def test_unsupported_forecasts_rejected(client,payload):
    assert client.post('/api/v1/forecast',json=payload).status_code == 422


def test_severity_unavailable_and_cors(client):
    assert client.post('/api/v1/predict',json={}).status_code == 422
    response = client.get('/health',headers={'Origin':'https://untrusted.example'})
    assert 'access-control-allow-origin' not in response.headers
    response = client.get('/health',headers={'Origin':'http://localhost:8501'})
    assert response.headers['access-control-allow-origin'] == 'http://localhost:8501'


def test_missing_database_is_503(client,monkeypatch,tmp_path):
    monkeypatch.setenv('DATABASE_URL',f'sqlite:///{(tmp_path/"absent.db").as_posix()}')
    assert client.get('/health').status_code == 503
