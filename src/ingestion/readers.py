"""Format adapters. No inferred labels, fake rows, or silent network fallbacks."""
from pathlib import Path
import json
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def session():
    client = requests.Session()
    client.headers['User-Agent'] = 'RoadSenseAI/1.0 (academic data ingestion)'
    client.mount('https://', HTTPAdapter(max_retries=Retry(total=2, backoff_factor=1,
                 status_forcelist=[429, 502, 503, 504])))
    return client


def download(url, destination, refresh=False):
    destination = Path(destination)
    if destination.exists() and not refresh:
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    with session().get(url, timeout=(15, 90)) as response:
        response.raise_for_status()
        content = response.content
    if not content:
        raise ValueError('Empty response')
    temp = destination.with_suffix(destination.suffix + '.tmp')
    temp.write_bytes(content)
    temp.replace(destination)
    return destination


def read_table(path, *, sheet_name=0, records_key=None):
    path = Path(path)
    if path.suffix.lower() == '.csv':
        return pd.read_csv(path)
    if path.suffix.lower() == '.xlsx':
        return pd.read_excel(path, sheet_name=sheet_name)
    if path.suffix.lower() == '.json':
        obj = json.loads(path.read_text(encoding='utf-8'))
        return pd.DataFrame(obj[records_key] if records_key else obj)
    raise ValueError(f'Unsupported table format: {path.suffix}')


def read_api(url, destination, records_key='records'):
    return read_table(download(url, destination), records_key=records_key)


def extract_pdf_tables(path, page_numbers):
    """Explicit one-based pages only; callers must validate headers and totals."""
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        return {n: pdf.pages[n - 1].extract_tables() for n in page_numbers}
