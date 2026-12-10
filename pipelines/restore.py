"""Load the bundled, checksum-verified processed snapshot without network access."""
import json
import pandas as pd
from src.config import DATA
from src.preprocessing.validation import validate
from src.database import load_warehouse
from src.utils import digest


def run():
    manifest = json.loads((DATA/'sources/ingestion_manifest.json').read_text())
    path = DATA/'processed/state_year.csv'
    if digest(path) != manifest['processed_sha256']:
        raise ValueError('Bundled snapshot checksum mismatch')
    df = validate(pd.read_csv(path))
    load_warehouse(df,{key:manifest[key] for key in ['source_id','url','sha256','downloaded_at']})
    print(f'Restored {len(df)} verified historical rows; no network or retraining.')


if __name__ == '__main__':
    run()
