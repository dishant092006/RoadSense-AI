# System architecture

RoadSense is a modular Python application. Network ingestion is a separate batch operation; page loads and API requests do not download datasets or train models. SQLite is the lightweight local warehouse. Docker Compose configures PostgreSQL as the primary analytical store. The dashboard and API share validated domain services rather than duplicating prediction logic.

```mermaid
flowchart LR
  P[PIB / MoRTH official release] --> R[Raw HTML + SHA-256]
  R --> V[Parse annexures / normalize names / validate totals]
  V --> W[(PostgreSQL or local SQLite)]
  V --> S[Versioned processed CSV]
  G[DataMeet via geoBoundaries] --> M[Licensed state polygons]
  W --> D[Streamlit analytics]
  M --> D
  W --> A[FastAPI / OpenAPI]
  S --> T[Temporal CV / model training]
  T --> E[MLflow experiment records]
  T --> C[Immutable candidate + metadata]
  C --> Q{Acceptance gate + explicit promotion}
  Q --> B[Champion pointer]
  B --> A
  B --> D
  S --> N[Annual drift and backtest monitoring]
  N --> T
```

## DFD level 0

```mermaid
flowchart LR
  Publisher[Government publisher] -->|Annual statistics| System((RoadSense AI))
  Analyst[Student / analyst] -->|Filters and forecast request| System
  System -->|Charts, exports, historical forecast| Analyst
  Operator[Maintainer] -->|Validated source config / promotion decision| System
  System -->|Quality and model reports| Operator
```

## DFD level 1

```mermaid
flowchart LR
  Source[Official source] --> P1((1. Ingest))
  P1 --> D1[(Raw snapshots)]
  D1 --> P2((2. Validate and transform))
  P2 --> D2[(Analytical warehouse)]
  P2 --> D3[(Processed versions)]
  D3 --> P3((3. Train and evaluate))
  P3 --> D4[(Candidate models / experiments)]
  D4 --> P4((4. Approve and serve))
  D2 --> P5((5. Analyze and export))
  P4 --> User[Analyst]
  P5 --> User
```

## DFD level 2: ETL

```mermaid
flowchart TD
  Fetch[2.1 Fetch or read cached source] --> Parse[2.2 Identify exact annexure headers]
  Parse --> Normalize[2.3 Normalize numeric and state fields]
  Normalize --> Boundaries[2.4 Preserve reporting-boundary changes]
  Boundaries --> Check[2.5 Check keys, counts and national totals]
  Check -->|Invalid| Fail[Fail with diagnostic; retain processed snapshot]
  Check -->|Valid| Load[2.6 Transactional warehouse load]
  Load --> Snapshot[2.7 CSV version + manifest + quality report]
```

## Use cases

```mermaid
flowchart LR
  Analyst[Analyst] --> Explore([Filter and explore statistics])
  Analyst --> Map([Compare regional burden])
  Analyst --> Forecast([Request historical forecast])
  Analyst --> Export([Export CSV])
  Analyst --> Explain([Inspect evaluation and model dependence])
  Maintainer[Maintainer] --> Ingest([Review source and run ETL])
  Maintainer --> Train([Train candidate])
  Maintainer --> Monitor([Review drift and errors])
  Maintainer --> Promote([Promote passing candidate])
  Promote --> Gate{Validation gate}
```

## Database ER diagram

```mermaid
erDiagram
  DATASET_SOURCES ||--o{ STATE_YEAR_STATISTICS : supplies
  DATASET_SOURCES {
    text source_id PK
    text url
    varchar sha256
    text downloaded_at
  }
  STATE_YEAR_STATISTICS {
    text state PK
    integer year PK
    integer accidents
    integer fatalities
    integer injuries
    text source_id FK
  }
```

The natural fact key is `(state, year)`. Input totals cannot be negative or missing. Provenance is normalized into `dataset_sources`. Model and run metadata live in immutable artifact directories, with an atomic JSON champion pointer. MLflow has its own SQLite tracking database in local mode. API request schemas are separate from the storage schema, allowing a future Flutter client to use stable JSON contracts.

## ML and MLOps workflow

```mermaid
flowchart TD
  Data[Stable-region annual observations] --> Lag[Group by state; exact one-year lag]
  Lag --> CV[Expanding validation: 2020 and 2021]
  CV --> Choose[Choose lowest mean validation MAE]
  Choose --> Test[One held-out 2022 evaluation]
  Test --> Refit[Refit serving model through 2022]
  Refit --> Candidate[Versioned candidate / checksum / model card]
  Candidate --> Gate{Pass baseline and integrity criteria?}
  Gate -->|No| Retain[Retain deployed model]
  Gate -->|Yes| Review[Explicit maintainer promotion]
  Review --> Pointer[Atomic champion pointer; previous version retained]
  Pointer --> Serve[Historical 2023 estimate]
```

Airflow runs monthly ingestion of the configured historical publication, followed by monitoring and optional candidate retraining. It does not automatically discover new official publications or promote a model. GitHub Actions defines tests, import compilation and container checks; CI was authored but has not run remotely. Docker's Airflow service is an optional development profile, not a production scheduler topology.

## Consistency and deployment boundaries

Warehouse writes are transactional; processed files and JSON metadata use atomic replacement. Database and filesystem writes are not a single distributed transaction. Run batch updates during a maintenance window and restart serving processes after controlled promotion. This laptop-oriented implementation does not provide multi-writer artifact locking, distributed atomic publication, authentication, TLS termination or high availability. Bind to loopback locally; put a properly configured authenticated gateway in front of a public deployment.
