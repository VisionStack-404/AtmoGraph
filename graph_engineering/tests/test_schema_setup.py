
"""Automated tests for the AtmoGraph Neo4j schema setup."""

import sys
import tempfile
import unittest
from pathlib import Path

# Add the src directory to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIR = PROJECT_ROOT / "graph_engineering" / "src"

sys.path.insert(0, str(SOURCE_DIR))

from create_schema import load_schema_queries


class TestSchemaSetup(unittest.TestCase):

    def test_project_schema_contains_four_unique_constraints(self):
        """Verify that all four expected uniqueness constraints exist."""

        queries = load_schema_queries()

        expected_constraints = [
            "mineral_id_unique",
            "country_id_unique",
            "import_record_id_unique",
            "disruption_event_id_unique",
        ]

        self.assertEqual(len(queries), 4)

        combined_schema = "\n".join(queries).upper()

        for constraint in expected_constraints:
            with self.subTest(constraint=constraint):
                self.assertIn(constraint.upper(), combined_schema)

        for query in queries:
            normalized_query = " ".join(query.upper().split())

            self.assertIn("CREATE CONSTRAINT", normalized_query)
            self.assertIn("IF NOT EXISTS", normalized_query)
            self.assertIn("IS UNIQUE", normalized_query)

    def test_missing_schema_file_raises_clear_error(self):
        """Verify that a missing schema file raises FileNotFoundError."""

        with tempfile.TemporaryDirectory() as temp_dir:
            missing_file = Path(temp_dir) / "missing.cypher"

            with self.assertRaisesRegex(
                FileNotFoundError,
                "schema file not found"
            ):
                load_schema_queries(missing_file)

    def test_empty_schema_file_raises_clear_error(self):
        """Verify that an empty schema file raises ValueError."""

        with tempfile.TemporaryDirectory() as temp_dir:
            empty_file = Path(temp_dir) / "empty.cypher"
            empty_file.write_text("", encoding="utf-8")

            with self.assertRaisesRegex(
                ValueError,
                "no Cypher statements"
            ):
                load_schema_queries(empty_file)


if __name__ == "__main__":
    unittest.main()
