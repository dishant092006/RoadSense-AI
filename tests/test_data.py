import pandas as pd
import pytest
from src.preprocessing.validation import validate, standardize_state
from src.features.annual import supervised, next_year_features, FEATURES
from src.database import load_warehouse, read_warehouse
from src.monitoring.drift import psi


def test_official_totals(observations):
    expected = {2018:(470403,157593,464715),2019:(456959,158984,449360),
                2020:(372181,138383,346747),2021:(412432,153972,384448),2022:(461312,168491,443366)}
    for year, counts in expected.items():
        assert tuple(observations[observations.year == year][['accidents','fatalities','injuries']].sum()) == counts
    assert len(observations) == 179


@pytest.mark.parametrize('bad', [-1, 1.5, float('inf'), float('nan')])
def test_invalid_counts_rejected(observations, bad):
    frame = observations.copy()
    frame['accidents'] = frame.accidents.astype(float)
    frame.loc[0,'accidents'] = bad
    with pytest.raises(ValueError):
        validate(frame)


def test_conflicting_duplicates_fail(observations):
    extra = observations.iloc[[0]].copy()
    extra['accidents'] += 1
    with pytest.raises(ValueError, match='Conflicting'):
        validate(pd.concat([observations,extra]))
    assert len(validate(pd.concat([observations,observations.iloc[[0]]]))) == 179


def test_names_and_boundary_changes(observations):
    assert standardize_state('Orissa') == 'Odisha'
    assert standardize_state('Andaman & Nicobar') == 'Andaman and Nicobar Islands'
    frame = validate(observations)
    assert frame.loc[frame.state.str.contains('Ladakh|Jammu|Dadra|Daman'),'forecast_eligible'].eq(False).all()
    assert frame[frame.state == 'Ladakh'].year.min() == 2021


def test_lag_has_no_future_information(observations):
    base = supervised(observations)
    changed = observations.copy()
    changed.loc[changed.year == 2022, 'accidents'] *= 2
    revised = supervised(changed)
    pd.testing.assert_frame_equal(base[FEATURES],revised[FEATURES])
    assert (base.year - base.lag_year == 1).all()
    assert len(base.state.unique()) == 33
    assert next_year_features(observations).year.eq(2023).all()


def test_missing_year_not_bridged(observations):
    data = observations[~((observations.state == 'Kerala') & (observations.year == 2020))]
    result = supervised(data)
    assert result[(result.state == 'Kerala') & (result.year == 2021)].empty


def test_warehouse_idempotence(tmp_path,observations):
    url = f'sqlite:///{(tmp_path/"warehouse.db").as_posix()}'
    source = {'source_id':'pib-morth-2042509','url':'https://www.pib.gov.in', 'sha256':'0'*64,'downloaded_at':'2026-12-07'}
    load_warehouse(observations,source,url)
    load_warehouse(observations,source,url)
    assert len(read_warehouse(url)) == 179


def test_drift_statistics():
    assert psi([1,2,3,4],[1,2,3,4]) == 0
    assert psi([1,2,3,4],[20,30,40,50]) > 0
    with pytest.raises(ValueError):
        psi([], [1])
