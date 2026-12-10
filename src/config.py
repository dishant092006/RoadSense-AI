import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')
DATA = ROOT / 'data'
REPORTS = ROOT / 'reports'
MODELS = ROOT / 'models'


def database_url():
    return os.getenv('DATABASE_URL', f"sqlite:///{(DATA / 'roadsense.db').as_posix()}")


def ensure_dirs():
    for p in [DATA / 'raw', DATA / 'processed', DATA / 'sources', REPORTS, MODELS]:
        p.mkdir(parents=True, exist_ok=True)
