import unittest

import pandas as pd

from data_quality.generator import generate_orders
from data_quality.validator import validate_orders


class ValidatorTests(unittest.TestCase):
    def test_generator_has_required_size_and_defects(self):
        frame = generate_orders()
        self.assertGreaterEqual(len(frame), 2_000)
        result = validate_orders(frame)
        self.assertGreater(result.metrics["duplicate_records"], 0)
        self.assertGreater(result.metrics["missing_values"], 0)
        self.assertIn("Invalid email", set(result.issues["issue_type"]))
        self.assertIn("Negative price", set(result.issues["issue_type"]))
        self.assertIn("Invalid date", set(result.issues["issue_type"]))
        self.assertIn("Incorrect data type", set(result.issues["issue_type"]))

    def test_metrics_are_consistent(self):
        frame = pd.DataFrame([
            {"order_id":"1", "customer_name":"A", "email":"a@example.com", "order_date":"2025-01-01", "product":"Pen", "quantity":1, "unit_price":2.5, "country":"US"},
            {"order_id":"2", "customer_name":None, "email":"bad", "order_date":"not-a-date", "product":"Pen", "quantity":"many", "unit_price":-1, "country":"US"},
            {"order_id":"1", "customer_name":"A", "email":"a@example.com", "order_date":"2025-01-01", "product":"Pen", "quantity":1, "unit_price":2.5, "country":"US"},
        ])
        result = validate_orders(frame)
        self.assertEqual(result.metrics["total_records"], 3)
        self.assertEqual(result.metrics["duplicate_records"], 1)
        self.assertEqual(result.metrics["invalid_records"], 2)
        self.assertEqual(result.metrics["valid_records"] + result.metrics["invalid_records"], 3)
        self.assertEqual(result.metrics["quality_score"], 33.3)


if __name__ == "__main__":
    unittest.main()

