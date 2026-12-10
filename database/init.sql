-- PostgreSQL primary analytical schema. SQLite is created through SQLAlchemy.
CREATE TABLE IF NOT EXISTS dataset_sources (
    source_id TEXT PRIMARY KEY,
    url TEXT NOT NULL,
    sha256 VARCHAR(64) NOT NULL,
    downloaded_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS state_year_statistics (
    state TEXT NOT NULL,
    year INTEGER NOT NULL CHECK(year BETWEEN 1950 AND 2100),
    accidents INTEGER NOT NULL CHECK(accidents >= 0),
    fatalities INTEGER NOT NULL CHECK(fatalities >= 0),
    injuries INTEGER NOT NULL CHECK(injuries >= 0),
    source_id TEXT NOT NULL REFERENCES dataset_sources(source_id),
    PRIMARY KEY(state, year)
);
CREATE INDEX IF NOT EXISTS ix_state_year ON state_year_statistics(year, state);
