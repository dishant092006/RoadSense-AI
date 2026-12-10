import logging
import os
import time
from typing import Any
import numpy as np
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import SQLAlchemyError
from src.database import read_warehouse
from src.prediction.service import champion, forecast
from src.preprocessing.validation import standardize_state
from src.utils import setup_logging

setup_logging()
logger = logging.getLogger('roadsense.api')
app = FastAPI(title='RoadSense AI', version='1.0.0', description='Indian annual accident analytics. Historical aggregate forecasts only.')
app.add_middleware(CORSMiddleware,
    allow_origins=[x.strip() for x in os.getenv('CORS_ORIGINS', 'http://localhost:8501,http://127.0.0.1:8501').split(',') if x.strip()],
    allow_credentials=False, allow_methods=['GET', 'POST'], allow_headers=['Content-Type'])


class ForecastRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    state: str = Field(min_length=2, max_length=100)
    year: int | None = Field(default=None, ge=1950, le=2100)


class ForecastResponse(BaseModel):
    state: str
    year: int
    predicted_accidents: float
    previous_accidents: int
    lower_exploratory: float
    upper_exploratory: float
    model: str
    model_version: str
    trained_through: int
    uncertainty_note: str
    notice: str


class StatisticsResponse(BaseModel):
    records: list[dict[str, Any]]
    count: int
    totals: dict[str, int]
    granularity: str = 'reporting-region/year'
    source: str = 'MoRTH via PIB release 2042509'


@app.middleware('http')
async def request_log(request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    logger.info('%s %s status=%s elapsed_ms=%.1f', request.method, request.url.path,
                response.status_code, (time.perf_counter()-start)*1000)
    return response


def data():
    try:
        return read_warehouse()
    except (SQLAlchemyError, ValueError, OSError):
        logger.exception('Warehouse unavailable')
        raise HTTPException(503, 'Validated dataset unavailable; run the ETL pipeline')


def filtered(state=None, year=None):
    df = data()
    if state is not None:
        state = standardize_state(state)
        if state not in set(df.state):
            raise HTTPException(404, 'Unknown reporting region')
        df = df[df.state == state]
    if year is not None:
        df = df[df.year == year]
    if df.empty:
        raise HTTPException(404, 'No observations for this selection')
    return df


@app.get('/health')
def health():
    df = data()
    try:
        _, meta = champion()
        model = meta['run_id']
    except (OSError, ValueError):
        model = None
    return {'status': 'ok', 'rows': len(df), 'latest_observed_year': int(df.year.max()),
            'model_ready': model is not None, 'model_version': model}


@app.get('/api/v1/states', response_model=list[str])
def states():
    return sorted(data().state.unique().tolist())


@app.get('/api/v1/statistics', response_model=StatisticsResponse)
def statistics(state: str | None = Query(None, max_length=100), year: int | None = Query(None, ge=1950, le=2100)):
    df = filtered(state, year)
    clean = df.replace([np.inf, -np.inf, np.nan], None)
    return {'records': clean.to_dict('records'), 'count': len(df),
            'totals': {c: int(df[c].sum()) for c in ['accidents', 'fatalities', 'injuries']}}


@app.get('/api/v1/trends', response_model=list[dict[str, Any]])
def trends(state: str | None = Query(None, max_length=100)):
    df = filtered(state)
    return df.groupby('year')[['accidents', 'fatalities', 'injuries']].sum().reset_index().to_dict('records')


@app.get('/api/v1/model-info', response_model=dict[str, Any])
def model_info():
    try:
        _, meta = champion()
        return meta
    except (OSError, ValueError):
        raise HTTPException(503, 'Approved compatible model unavailable')


@app.post('/api/v1/forecast', response_model=ForecastResponse)
def forecast_endpoint(request: ForecastRequest):
    try:
        return forecast(standardize_state(request.state), request.year)
    except FileNotFoundError:
        raise HTTPException(503, 'Approved model unavailable')
    except ValueError as exc:
        if 'checksum' in str(exc).lower() or 'integrity' in str(exc).lower() or 'stale' in str(exc).lower():
            raise HTTPException(503, 'Model integrity or compatibility check failed')
        raise HTTPException(422, str(exc))


@app.post('/api/v1/predict', status_code=422)
def predict_unavailable():
    raise HTTPException(422, 'Individual severity classification is unavailable: verified labeled accident-level data is absent. Use /api/v1/forecast for annual counts.')
