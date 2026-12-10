import re
import numpy as np
import pandas as pd

COUNTS = ['accidents', 'fatalities', 'injuries']
STABLE_STATES = ['Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chhattisgarh',
    'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh', 'Jharkhand', 'Karnataka', 'Kerala',
    'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya', 'Mizoram', 'Nagaland',
    'Odisha', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu', 'Telangana', 'Tripura',
    'Uttarakhand', 'Uttar Pradesh', 'West Bengal', 'Andaman and Nicobar Islands',
    'Chandigarh', 'Delhi', 'Lakshadweep', 'Puducherry']
OTHER_REGIONS = ['Dadra and Nagar Haveli', 'Daman and Diu',
                 'Dadra and Nagar Haveli and Daman and Diu',
                 'Jammu and Kashmir', 'Jammu and Kashmir (including Ladakh)', 'Ladakh']


def standardize_state(value):
    value = re.sub(r'\s+', ' ', str(value).replace('&', 'and').replace('*', '').replace('$', '')).strip()
    aliases = {'Orissa': 'Odisha', 'Pondicherry': 'Puducherry', 'NCT of Delhi': 'Delhi',
               'Andaman and Nicobar': 'Andaman and Nicobar Islands'}
    return aliases.get(value, value)


def validate(df):
    required = {'state', 'year', 'source_id', *COUNTS}
    if not required.issubset(df.columns):
        raise ValueError(f'Missing columns: {required - set(df.columns)}')
    df = df.copy().drop_duplicates()
    df['state'] = df.state.map(standardize_state)
    if df.duplicated(['state', 'year']).any():
        raise ValueError('Conflicting state-year duplicates')
    if not df.state.isin(STABLE_STATES + OTHER_REGIONS).all():
        raise ValueError('Unrecognized Indian reporting region')
    for col in ['year'] + COUNTS:
        numeric = pd.to_numeric(df[col], errors='raise')
        if numeric.isna().any() or not np.isfinite(numeric).all():
            raise ValueError(f'Missing/non-finite {col}; counts cannot be imputed')
        if (numeric < 0).any() or (numeric % 1 != 0).any():
            raise ValueError(f'Invalid nonnegative integer {col}')
        df[col] = numeric.astype(int)
    if not df.year.between(1950, 2100).all() or df.source_id.isna().any():
        raise ValueError('Invalid year or source')
    df['forecast_eligible'] = df.state.isin(STABLE_STATES)
    df['fatalities_per_100_accidents'] = np.where(df.accidents > 0,
        df.fatalities / df.accidents * 100, np.nan)
    # This burden ratio is not the probability that an accident is fatal.
    return df.sort_values(['state', 'year']).reset_index(drop=True)
