"""Create a repeatable, realistic order dataset with intentional defects."""

from __future__ import annotations

import random
from datetime import date, timedelta

import pandas as pd


def generate_orders(records: int = 2_500, seed: int = 42) -> pd.DataFrame:
    """Generate orders and inject common data quality problems.

    The returned frame always contains at least ``records`` rows. A small
    number of exact copies are appended after defects are injected.
    """
    if records < 2_000:
        raise ValueError("records must be at least 2,000")

    rng = random.Random(seed)
    first_names = ["Avery", "Jordan", "Morgan", "Taylor", "Riley", "Casey", "Jamie", "Drew"]
    last_names = ["Chen", "Patel", "Garcia", "Wilson", "Kim", "Singh", "Brown", "Lopez"]
    domains = ["example.com", "mail.test", "shop.demo"]
    products = ["Wireless Headphones", "Desk Lamp", "Travel Mug", "Notebook Set", "USB-C Hub", "Running Bottle"]
    start = date(2024, 1, 1)
    rows = []
    for i in range(records):
        first, last = rng.choice(first_names), rng.choice(last_names)
        rows.append({
            "order_id": f"ORD-{i + 1:05d}",
            "customer_name": f"{first} {last}",
            "email": f"{first.lower()}.{last.lower()}{i % 97}@{rng.choice(domains)}",
            "order_date": (start + timedelta(days=rng.randrange(730))).isoformat(),
            "product": rng.choice(products),
            "quantity": rng.randint(1, 5),
            "unit_price": round(rng.uniform(8, 450), 2),
            "country": rng.choice(["US", "CA", "GB", "AU", "DE"]),
        })
    frame = pd.DataFrame(rows)
    # Keep columns mixed-type so the intentionally malformed strings remain
    # explicit in the demo input without relying on deprecated coercion.
    frame["quantity"] = frame["quantity"].astype(object)
    frame["unit_price"] = frame["unit_price"].astype(object)

    # Defect groups are deliberately spread through the source file.
    for i in range(0, records, 53):
        frame.loc[i, "email"] = None
    for i in range(7, records, 71):
        frame.loc[i, "customer_name"] = None
    for i in range(11, records, 89):
        frame.loc[i, "email"] = f"invalid-email-{i}"
    for i in range(19, records, 103):
        frame.loc[i, "unit_price"] = -round(rng.uniform(1, 60), 2)
    for i in range(23, records, 127):
        frame.loc[i, "order_date"] = "2024-02-30"
    for i in range(31, records, 149):
        frame.loc[i, "quantity"] = "many"
    for i in range(37, records, 173):
        frame.loc[i, "unit_price"] = "unknown"

    # Include exact duplicate records, common in batch ingestion.
    duplicate_count = max(20, records // 100)
    frame = pd.concat([frame, frame.iloc[:duplicate_count]], ignore_index=True)
    return frame

