"""SQLite persistence helpers for each pipeline run."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from .validator import ValidationResult


def initialize_database(path: str | Path) -> None:
    """Create database parent directory and tables if they do not exist."""
    db_path = Path(path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path)) as connection:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS raw_orders (
                run_id TEXT NOT NULL, source_row INTEGER NOT NULL, order_id TEXT,
                customer_name TEXT, email TEXT, order_date TEXT, product TEXT,
                quantity TEXT, unit_price TEXT, country TEXT
            );
            CREATE TABLE IF NOT EXISTS cleaned_orders (
                run_id TEXT NOT NULL, source_row INTEGER NOT NULL, order_id TEXT,
                customer_name TEXT, email TEXT, order_date TEXT, product TEXT,
                quantity INTEGER, unit_price REAL, country TEXT
            );
            CREATE TABLE IF NOT EXISTS validation_issues (
                run_id TEXT NOT NULL, source_row INTEGER, order_id TEXT, column_name TEXT,
                issue_type TEXT, value TEXT, details TEXT
            );
            CREATE TABLE IF NOT EXISTS quality_runs (
                run_id TEXT PRIMARY KEY, created_at TEXT NOT NULL, metrics_json TEXT NOT NULL
            );
        """)
        connection.commit()


def save_result(path: str | Path, result: ValidationResult, run_id: str) -> None:
    """Persist raw rows, cleaned rows, issue details and run metrics."""
    initialize_database(path)
    with closing(sqlite3.connect(path)) as connection:
        with connection:
            result.raw.assign(run_id=run_id).to_sql("raw_orders", connection, if_exists="append", index=False)
            result.cleaned.assign(run_id=run_id).to_sql("cleaned_orders", connection, if_exists="append", index=False)
            if not result.issues.empty:
                issues = result.issues.rename(columns={"column": "column_name"}).assign(run_id=run_id)
                issues.to_sql("validation_issues", connection, if_exists="append", index=False)
            connection.execute(
                "INSERT OR REPLACE INTO quality_runs(run_id, created_at, metrics_json) VALUES (?, datetime('now'), ?)",
                (run_id, json.dumps(result.metrics)),
            )


def load_latest_result(path: str | Path) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]] | None:
    """Load latest issues and raw rows plus metrics; return None for an empty DB."""
    if not Path(path).exists():
        return None
    with closing(sqlite3.connect(path)) as connection:
        row = connection.execute("SELECT run_id, metrics_json FROM quality_runs ORDER BY created_at DESC, rowid DESC LIMIT 1").fetchone()
        if row is None:
            return None
        run_id, metrics_json = row
        issues = pd.read_sql_query("SELECT source_row, order_id, column_name AS column, issue_type, value, details FROM validation_issues WHERE run_id = ?", connection, params=(run_id,))
        raw = pd.read_sql_query("SELECT * FROM raw_orders WHERE run_id = ?", connection, params=(run_id,))
        return raw, issues, json.loads(metrics_json)

