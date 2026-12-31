"""Pandas based validation and cleaning rules for order data."""

from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd


REQUIRED_COLUMNS = ["order_id", "customer_name", "email", "order_date", "product", "quantity", "unit_price", "country"]
EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")


@dataclass
class ValidationResult:
    raw: pd.DataFrame
    cleaned: pd.DataFrame
    issues: pd.DataFrame
    metrics: dict[str, float | int]


def validate_orders(data: pd.DataFrame) -> ValidationResult:
    """Validate orders and return cleaned data, row-level issues and metrics."""
    if data.empty:
        raise ValueError("Input data is empty")
    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(data.columns))
    if missing_columns:
        raise ValueError(f"Missing required columns: {', '.join(missing_columns)}")

    raw = data.copy().reset_index(drop=True)
    raw.insert(0, "source_row", range(1, len(raw) + 1))
    cleaned = raw.copy()
    issue_rows: list[dict[str, object]] = []

    def add(mask: pd.Series, column: str, issue_type: str, detail: str) -> None:
        for idx in raw.index[mask.fillna(False)]:
            issue_rows.append({
                "source_row": int(raw.at[idx, "source_row"]),
                "order_id": str(raw.at[idx, "order_id"]),
                "column": column,
                "issue_type": issue_type,
                "value": "<missing>" if pd.isna(raw.at[idx, column]) else str(raw.at[idx, column]),
                "details": detail,
            })

    # Null and whitespace-only values.
    for column in REQUIRED_COLUMNS:
        missing = raw[column].isna() | raw[column].astype("string").str.strip().eq("").fillna(False)
        add(missing, column, "Missing value", "Required field is blank or null")
        cleaned.loc[missing, column] = pd.NA

    email_present = cleaned["email"].notna()
    bad_email = email_present & ~cleaned["email"].astype(str).str.match(EMAIL_RE)
    add(bad_email, "email", "Invalid email", "Email does not match a basic address format")

    parsed_dates = pd.to_datetime(cleaned["order_date"], errors="coerce")
    bad_date = cleaned["order_date"].notna() & parsed_dates.isna()
    add(bad_date, "order_date", "Invalid date", "Date cannot be parsed as a calendar date")
    cleaned["order_date"] = parsed_dates.dt.strftime("%Y-%m-%d")

    quantities = pd.to_numeric(cleaned["quantity"], errors="coerce")
    bad_quantity_type = cleaned["quantity"].notna() & quantities.isna()
    add(bad_quantity_type, "quantity", "Incorrect data type", "Quantity must be a whole number")
    bad_quantity_value = quantities.notna() & ((quantities <= 0) | (quantities % 1 != 0))
    add(bad_quantity_value, "quantity", "Invalid value", "Quantity must be a positive whole number")
    cleaned["quantity"] = quantities.astype("Int64")

    prices = pd.to_numeric(cleaned["unit_price"], errors="coerce")
    bad_price_type = cleaned["unit_price"].notna() & prices.isna()
    add(bad_price_type, "unit_price", "Incorrect data type", "Unit price must be numeric")
    negative_price = prices.notna() & (prices < 0)
    add(negative_price, "unit_price", "Negative price", "Unit price cannot be negative")
    cleaned["unit_price"] = prices

    duplicate_mask = raw.duplicated(subset=REQUIRED_COLUMNS, keep="first")
    add(duplicate_mask, "order_id", "Duplicate record", "Exact duplicate of an earlier source row")

    issues = pd.DataFrame(issue_rows, columns=["source_row", "order_id", "column", "issue_type", "value", "details"])
    invalid_rows = set(issues["source_row"].tolist()) if not issues.empty else set()
    total = len(raw)
    missing_count = sum(
        int((raw[col].isna() | raw[col].astype("string").str.strip().eq("").fillna(False)).sum())
        for col in REQUIRED_COLUMNS
    )
    duplicate_count = int(duplicate_mask.sum())
    invalid_count = len(invalid_rows)
    metrics = {
        "total_records": total,
        "valid_records": total - invalid_count,
        "invalid_records": invalid_count,
        "duplicate_records": duplicate_count,
        "missing_values": missing_count,
        "quality_score": round(100 * (total - invalid_count) / total, 1) if total else 0.0,
        "issue_count": len(issues),
    }
    return ValidationResult(raw=raw, cleaned=cleaned, issues=issues, metrics=metrics)

