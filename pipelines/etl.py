import argparse
import json
import logging
from src.config import DATA, REPORTS, ensure_dirs
from src.ingestion.readers import download
from src.ingestion.pib import parse_release, URL, SOURCE_ID
from src.database import load_warehouse
from src.utils import digest, utcnow, write_json, setup_logging


def run(refresh=False):
    ensure_dirs()
    path = DATA / 'raw/pib_2018_2022.html'
    existed = path.exists()
    download(URL, path, refresh)
    df, totals = parse_release(path)
    checksum = digest(path)
    previous = DATA / 'sources/ingestion_manifest.json'
    old = json.loads(previous.read_text()) if previous.exists() else {}
    downloaded_at = old.get('downloaded_at', utcnow()) if existed and not refresh else utcnow()
    source = {'source_id': SOURCE_ID, 'url': URL, 'sha256': checksum, 'downloaded_at': downloaded_at}
    load_warehouse(df, source)
    out = DATA / 'processed/state_year.csv'
    temp = out.with_suffix('.tmp')
    df.to_csv(temp, index=False)
    temp.replace(out)
    version = digest(out)
    version_path = DATA / f'processed/versions/{version[:16]}.csv'
    version_path.parent.mkdir(exist_ok=True)
    if not version_path.exists():
        version_path.write_bytes(out.read_bytes())
    report = {**source, 'processed_sha256': version, 'validated_at': utcnow(),
              'rows': len(df), 'years': sorted(df.year.unique().tolist()),
              'published_totals_verified': totals,
              'missing_values': df.isna().sum().to_dict(),
              'forecast_regions': int(df.loc[df.forecast_eligible, 'state'].nunique()),
              'outlier_policy': 'Keep legitimate high counts; flag using per-year IQR only.',
              'outliers': []}
    for year, group in df.groupby('year'):
        q1, q3 = group.accidents.quantile([.25, .75])
        report['outliers'].extend(group.loc[group.accidents > q3 + 1.5*(q3-q1),
                                     ['state', 'year', 'accidents']].to_dict('records'))
    write_json(previous, report)
    write_json(REPORTS / 'data_quality.json', report)
    logging.getLogger(__name__).info('ETL succeeded: %s rows, version %s', len(df), version[:16])
    return report


if __name__ == '__main__':
    setup_logging()
    parser = argparse.ArgumentParser()
    parser.add_argument('--refresh', action='store_true')
    args = parser.parse_args()
    run(args.refresh)
