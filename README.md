# Data Quality Monitoring System

A beginner-friendly data engineering project that generates an imperfect orders dataset, validates it with Pandas, stores pipeline outputs in SQLite, and presents the results in an interactive Streamlit dashboard.

![Data Quality Monitoring Dashboard](images/data-quality-dashboard.png)

## Features

- Generates 2,500+ realistic order rows with reproducible quality defects: nulls, duplicate rows, malformed emails, negative prices, impossible dates, and incorrect numeric types.
- Runs a reusable validation engine that emits one row per detected issue and a cleaned dataset with normalized date, quantity, and price fields.
- Calculates total, valid, invalid, duplicate, and missing-value counts plus an overall quality score.
- Persists raw orders, cleaned orders, validation issues, and run metrics to SQLite.
- Provides a dark dashboard with KPI cards, quality score gauge, issue distribution, missing-value chart, issue filters, and CSV download.
- Includes unit tests for validation and database persistence.

## Architecture

```text
data_quality/generator.py  ->  data_quality/validator.py  ->  data_quality/storage.py
         sample orders             checks + clean data             SQLite tables
                                                                         |
                                                                         v
                                                                    app.py
                                                              Streamlit + Plotly
```

The app creates its initial demo run the first time it starts. Select **Run validation again** in the sidebar to create another stored run. Each run gets a unique ID, so prior runs remain in SQLite.

### SQLite tables

| Table | Purpose |
| --- | --- |
| `raw_orders` | Original values, including malformed data |
| `cleaned_orders` | Parsed and normalized values for downstream use |
| `validation_issues` | Row-level issue type, field, value, and explanation |
| `quality_runs` | Timestamp and JSON metrics for each run |

The quality score is the percentage of input records with no detected issue. A row with multiple issues counts once as an invalid record; duplicate rows are also invalid. Missing values count individual blank cells across required columns.

## Requirements

- macOS with Python 3.10 or newer
- Terminal
- SQLite is included with Python; no separate database server is needed

## Setup and launch on macOS

From the project directory, run:

```bash
cd /Users/dipikaroy/data-quality-monitoring
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Streamlit prints a local URL (usually `http://localhost:8501`) and opens the dashboard in your browser. The SQLite database is created at `data/quality_monitor.db` on first launch.

## Run the tests

With the virtual environment active:

```bash
python -m unittest discover -s tests -v
```

## Project layout

```text
.
├── app.py                    # Streamlit dashboard
├── data_quality/
│   ├── generator.py          # Reproducible demo dataset and defects
│   ├── storage.py            # SQLite schema and persistence functions
│   └── validator.py          # Pandas checks, cleaning, metrics
├── tests/
│   ├── test_storage.py       # SQLite persistence tests
│   └── test_validator.py     # Validation and metric tests
├── requirements.txt
└── .gitignore
```

## Technologies

- **Python** for the pipeline and application
- **Pandas** for validation, cleaning, and analysis
- **SQLite** for local, serverless persistence
- **Streamlit** for the interactive web application
- **Plotly** for interactive visualizations

## Extending the project

Add a rule in `data_quality/validator.py`, append issues using the existing issue format, then add a focused test in `tests/test_validator.py`. A next step for a production pipeline could be adding configurable rules, structured logging, and scheduled ingestion.

