"""Same constrained analytical schema on PostgreSQL and local SQLite."""
import pandas as pd
from sqlalchemy import (create_engine, MetaData, Table, Column, String, Integer,
                        CheckConstraint, ForeignKey, select, delete)
from src.config import database_url

metadata = MetaData()
sources = Table('dataset_sources', metadata,
    Column('source_id', String, primary_key=True), Column('url', String, nullable=False),
    Column('sha256', String(64), nullable=False), Column('downloaded_at', String, nullable=False))
observations = Table('state_year_statistics', metadata,
    Column('state', String, primary_key=True), Column('year', Integer, primary_key=True),
    Column('accidents', Integer, nullable=False), Column('fatalities', Integer, nullable=False),
    Column('injuries', Integer, nullable=False),
    Column('source_id', String, ForeignKey('dataset_sources.source_id'), nullable=False),
    CheckConstraint('accidents >= 0 AND fatalities >= 0 AND injuries >= 0'),
    CheckConstraint('year BETWEEN 1950 AND 2100'))


def engine(url=None):
    return create_engine(url or database_url(), pool_pre_ping=True)


def load_warehouse(df, source, url=None):
    db = engine(url)
    metadata.create_all(db)
    # Transactional replacement of this source only; no DROP TABLE or schema loss.
    with db.begin() as conn:
        conn.execute(delete(observations).where(observations.c.source_id == source['source_id']))
        conn.execute(delete(sources).where(sources.c.source_id == source['source_id']))
        conn.execute(sources.insert(), source)
        cols = [c.name for c in observations.columns]
        conn.execute(observations.insert(), df[cols].to_dict('records'))
    db.dispose()


def read_warehouse(url=None):
    from src.preprocessing.validation import validate
    db = engine(url)
    try:
        with db.connect() as conn:
            return validate(pd.read_sql(select(observations), conn))
    finally:
        db.dispose()
