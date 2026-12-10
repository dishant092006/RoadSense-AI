"""Verified PIB/MoRTH release 2042509: annual state/UT totals, 2018-2022."""
import pandas as pd
from src.preprocessing.validation import COUNTS, standardize_state, validate

URL = 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2042509'
SOURCE_ID = 'pib-morth-2042509'


def parse_release(path):
    # The page repeats accessible text. Select exactly the first three annexures.
    tables = pd.read_html(path)
    selected = []
    for table in tables:
        if table.shape == (40, 7) and 'State-wise details' in str(table.iloc[0, 0]):
            selected.append(table)
        if len(selected) == 3:
            break
    if len(selected) != 3:
        raise ValueError('PIB table layout changed; manual review required')
    rows = {}
    totals = {}
    for metric, table in zip(COUNTS, selected):
        if list(table.iloc[1, 2:].astype(str)) != [str(y) for y in range(2018, 2023)]:
            raise ValueError('Unexpected year headers')
        for _, row in table.iloc[2:-1].iterrows():
            state = standardize_state(row.iloc[1])
            for i, year in enumerate(range(2018, 2023), 2):
                value = row.iloc[i]
                if pd.isna(value) or str(value).strip() == '':
                    continue  # Missing reporting units are NOT zero observations.
                label = state
                if state == 'Dadra and Nagar Haveli' and year >= 2020:
                    label = 'Dadra and Nagar Haveli and Daman and Diu'
                if state == 'Jammu and Kashmir' and year <= 2020:
                    label = 'Jammu and Kashmir (including Ladakh)'
                record = rows.setdefault((label, year), {'state': label, 'year': year, 'source_id': SOURCE_ID})
                record[metric] = int(str(value).replace(',', ''))
        for i, year in enumerate(range(2018, 2023), 2):
            totals.setdefault(year, {})[metric] = int(str(table.iloc[-1, i]).replace(',', ''))
    df = validate(pd.DataFrame(rows.values()))
    for year, values in totals.items():
        for metric, expected in values.items():
            actual = int(df.loc[df.year == year, metric].sum())
            if actual != expected:
                raise ValueError(f'{year} {metric}: {actual} != published total {expected}')
    return df, totals
