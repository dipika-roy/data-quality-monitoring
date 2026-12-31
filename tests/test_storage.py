import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from data_quality.generator import generate_orders
from data_quality.storage import load_latest_result, save_result
from data_quality.validator import validate_orders


class StorageTests(unittest.TestCase):
    def test_save_and_load_result(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "quality.db"
            result = validate_orders(generate_orders(2_000, seed=7))
            save_result(path, result, "test-run")
            loaded = load_latest_result(path)
            self.assertIsNotNone(loaded)
            raw, issues, metrics = loaded
            self.assertEqual(len(raw), result.metrics["total_records"])
            self.assertFalse(issues.empty)
            self.assertEqual(metrics["quality_score"], result.metrics["quality_score"])
            with closing(sqlite3.connect(path)) as connection:
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM cleaned_orders").fetchone()[0], len(raw))


if __name__ == "__main__":
    unittest.main()

