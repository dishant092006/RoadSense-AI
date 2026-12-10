"""Only prior-year counts enter the model; the target year never enters features."""
import pandas as pd
from src.preprocessing.validation import validate

FEATURES = ['state', 'lag_accidents']


def supervised(df):
    df = validate(df)
    df = df[df.forecast_eligible].copy()
    df['lag_accidents'] = df.groupby('state').accidents.shift(1)
    df['lag_year'] = df.groupby('state').year.shift(1)
    return df[(df.year - df.lag_year == 1) & df.lag_accidents.notna()].copy()


def next_year_features(df):
    df = validate(df)
    latest = int(df.year.max())
    result = df[(df.year == latest) & df.forecast_eligible][['state', 'accidents']].copy()
    result = result.rename(columns={'accidents': 'lag_accidents'})
    result['year'] = latest + 1
    return result
