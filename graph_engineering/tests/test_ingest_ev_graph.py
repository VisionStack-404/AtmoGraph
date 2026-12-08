
import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import ingest_ev_graph as ingestion

class ReadCsvTests(unittest.TestCase):

    def test_reads_all_three_real_datasets(self):
        """Verify that the actual project CSV files load successfully."""

        filenames = [
            "ev_minerals.csv",
            "mineral_import_sources.csv",
            "mineral_applications.csv",
        ]

        for filename in filenames:
            with self.subTest(filename=filename):
                rows = ingestion.read_csv(filename)

                self.assertGreater(len(rows), 0)

                required = ingestion.REQUIRED_CSV_COLUMNS[filename]

                self.assertTrue(
                    required.issubset(set(rows[0].keys()))
                )

    def test_missing_file_raises_error(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(
                ingestion,
                "DATA_DIR",
                Path(temp_dir)
            ):
                with self.assertRaises(FileNotFoundError):
                    ingestion.read_csv("ev_minerals.csv")

    def test_unsupported_dataset_raises_error(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(
                ingestion,
                "DATA_DIR",
                Path(temp_dir)
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "Unsupported CSV dataset"
                ):
                    ingestion.read_csv("unknown.csv")

    def test_empty_file_raises_error(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "ev_minerals.csv"
            file_path.write_text("", encoding="utf-8")

            with patch.object(
                ingestion,
                "DATA_DIR",
                Path(temp_dir)
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "empty or has no header"
                ):
                    ingestion.read_csv("ev_minerals.csv")

    def test_header_only_file_raises_error(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "ev_minerals.csv"

            headers = sorted(
                ingestion.REQUIRED_CSV_COLUMNS["ev_minerals.csv"]
            )

            file_path.write_text(
                ",".join(headers) + "\n",
                encoding="utf-8"
            )

            with patch.object(
                ingestion,
                "DATA_DIR",
                Path(temp_dir)
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "no data rows"
                ):
                    ingestion.read_csv("ev_minerals.csv")

    def test_missing_required_columns_raise_error(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "ev_minerals.csv"

            file_path.write_text(
                "Mineral_Group,Source\nCobalt,USGS\n",
                encoding="utf-8"
            )

            with patch.object(
                ingestion,
                "DATA_DIR",
                Path(temp_dir)
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "Missing required columns"
                ):
                    ingestion.read_csv("ev_minerals.csv")

    def test_duplicate_columns_raise_error(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "ev_minerals.csv"

            file_path.write_text(
                "Mineral_Group,Mineral_Group\nCobalt,Cobalt\n",
                encoding="utf-8"
            )

            with patch.object(
                ingestion,
                "DATA_DIR",
                Path(temp_dir)
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "duplicate columns"
                ):
                    ingestion.read_csv("ev_minerals.csv")
    def test_extra_row_values_raise_error(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "ev_minerals.csv"

            headers = sorted(
                ingestion.REQUIRED_CSV_COLUMNS["ev_minerals.csv"]
            )

            with file_path.open(
                "w",
                encoding="utf-8",
                newline=""
            ) as file:
                writer = csv.writer(file)
                writer.writerow(headers)
                writer.writerow(["value"] * len(headers) + ["extra"])

            with patch.object(
                ingestion,
                "DATA_DIR",
                Path(temp_dir)
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "Missing or extra values"
                ):
                    ingestion.read_csv("ev_minerals.csv")

class MineralPreparationTests(unittest.TestCase):

    def test_prepares_mineral_and_preserves_special_values(self):
        rows = [
            {
                "Mineral_Group": " Cobalt ",
                "Primary_prod": "300",
                "Secondary_prod": "W",
                "Net_Import_Reliance": ">50",
            }
        ]

        minerals = ingestion.prepare_minerals(rows)

        self.assertEqual(len(minerals), 1)

        mineral = minerals[0]

        self.assertEqual(mineral["mineral_id"], "COBALT")
        self.assertEqual(mineral["name"], "Cobalt")
        self.assertEqual(mineral["primary_production"], 300)
        self.assertEqual(mineral["secondary_production"], "W")
        self.assertEqual(mineral["net_import_reliance"], ">50")

    def test_clean_value_preserves_source_notations(self):
        self.assertEqual(ingestion.clean_value("W"), "W")
        self.assertEqual(ingestion.clean_value(">50"), ">50")
        self.assertEqual(ingestion.clean_value("--"), "--")
        self.assertIsNone(ingestion.clean_value(""))
        self.assertEqual(ingestion.clean_value("300"), 300)

class ImportPreparationTests(unittest.TestCase):

    def test_aggregate_other_record_does_not_create_source_country(self):
        minerals = [
            {"mineral_id": "COBALT"}
        ]

        rows = [
            {
                "Mineral": "Cobalt",
                "Importing_Country": "United States",
                "Source_Country": "",
                "Source_Category": "Other",
                "Source_Type": "aggregate_other",
                "Import_Share_Percent": "30.0",
                "Net_Import_Reliance_2025": "79",
                "NIR_Figure3": "79.0",
                "Critical_Mineral_Flag": "Y",
                "Data_Period": "2021-2024",
            }
        ]

        countries, records = ingestion.prepare_import_data(
            rows,
            minerals
        )

        self.assertEqual(
            countries,
            {"UNITED_STATES": "United States"}
        )

        self.assertEqual(len(records), 1)

        self.assertIsNone(records[0]["source_country_id"])

        self.assertEqual(
            records[0]["importing_country_id"],
            "UNITED_STATES"
        )

        self.assertEqual(
            records[0]["import_share_percent"],
            30
        )

    def test_import_record_id_is_stable(self):
        minerals = [
            {"mineral_id": "COBALT"}
        ]

        rows = [
            {
                "Mineral": "Cobalt",
                "Importing_Country": "United States",
                "Source_Country": "Canada",
                "Source_Category": "Canada",
                "Source_Type": "country",
                "Import_Share_Percent": "14.0",
            }
        ]

        _, first_result = ingestion.prepare_import_data(
            rows,
            minerals
        )

        _, second_result = ingestion.prepare_import_data(
            rows,
            minerals
        )

        self.assertEqual(
            first_result[0]["record_id"],
            second_result[0]["record_id"]
        )

    def test_unknown_mineral_is_rejected(self):
        minerals = [
            {"mineral_id": "COBALT"}
        ]

        rows = [
            {
                "Mineral": "Unknown Mineral",
                "Importing_Country": "United States",
            }
        ]

        with self.assertRaisesRegex(
            ValueError,
            "Unknown mineral"
        ):
            ingestion.prepare_import_data(rows, minerals)

    def test_missing_importing_country_is_rejected(self):
        minerals = [
            {"mineral_id": "COBALT"}
        ]

        rows = [
            {
                "Mineral": "Cobalt",
                "Importing_Country": "",
            }
        ]

        with self.assertRaisesRegex(
            ValueError,
            "Importing country is missing"
        ):
            ingestion.prepare_import_data(rows, minerals)

class ApplicationPreparationTests(unittest.TestCase):

    def test_prepares_application_for_known_mineral(self):
        minerals = [
            {"mineral_id": "COBALT"}
        ]

        rows = [
            {
                "Mineral": "Cobalt",
                "Critical_Mineral": "Cobalt",
                "Primary_Applications": "Batteries and metallurgy.",
                "Category_Note": "",
                "Data_Source": "USGS MCS 2026",
                "Source_File": "source.csv",
            }
        ]

        applications = ingestion.prepare_applications(
            rows,
            minerals
        )

        self.assertEqual(len(applications), 1)

        self.assertEqual(
            applications[0]["mineral_id"],
            "COBALT"
        )

        self.assertEqual(
            applications[0]["primary_applications"],
            "Batteries and metallurgy."
        )

    def test_unknown_application_mineral_is_rejected(self):
        minerals = [
            {"mineral_id": "COBALT"}
        ]

        rows = [
            {
                "Mineral": "Unknown Mineral",
            }
        ]

        with self.assertRaisesRegex(
            ValueError,
            "Unknown mineral in applications"
        ):
            ingestion.prepare_applications(rows, minerals)

# Add inside ReadCsvTests

def test_short_row_missing_values_raise_error(self):
    with tempfile.TemporaryDirectory() as temp_dir:
        file_path = Path(temp_dir) / "ev_minerals.csv"

        headers = sorted(
            ingestion.REQUIRED_CSV_COLUMNS["ev_minerals.csv"]
        )

        with file_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(headers)
            writer.writerow(["Cobalt"])

        with patch.object(ingestion, "DATA_DIR", Path(temp_dir)):
            with self.assertRaisesRegex(ValueError, "Extra values"):
                ingestion.read_csv("ev_minerals.csv")


# Add inside MineralPreparationTests

def test_blank_mineral_name_is_rejected(self):
    with self.assertRaisesRegex(ValueError, "Mineral name is missing"):
        ingestion.prepare_minerals([{"Mineral_Group": " "}])

def test_duplicate_mineral_identifier_is_rejected(self):
    rows = [
        {"Mineral_Group": "Cobalt"},
        {"Mineral_Group": "cobalt"},
    ]

    with self.assertRaisesRegex(ValueError, "Duplicate mineral"):
        ingestion.prepare_minerals(rows)


# Add inside ImportPreparationTests

def test_blank_mineral_is_rejected(self):
    minerals = [{"mineral_id": "COBALT"}]
    rows = [{
        "Mineral": "",
        "Importing_Country": "United States",
    }]

    with self.assertRaisesRegex(ValueError, "Mineral is missing"):
        ingestion.prepare_import_data(rows, minerals)

def test_duplicate_import_record_is_rejected(self):
    minerals = [{"mineral_id": "COBALT"}]

    row = {
        "Mineral": "Cobalt",
        "Importing_Country": "United States",
        "Source_Country": "Canada",
        "Source_Category": "Canada",
        "Source_Type": "country",
        "Import_Share_Percent": "14.0",
    }

    with self.assertRaisesRegex(ValueError, "Duplicate import source"):
        ingestion.prepare_import_data([row, row.copy()], minerals)


# Add inside ApplicationPreparationTests

def test_blank_application_mineral_is_rejected(self):
    minerals = [{"mineral_id": "COBALT"}]

    with self.assertRaisesRegex(ValueError, "Mineral is missing"):
        ingestion.prepare_applications(
            [{"Mineral": ""}],
            minerals
        )

def test_duplicate_application_mapping_is_rejected(self):
    minerals = [{"mineral_id": "COBALT"}]

    rows = [
        {"Mineral": "Cobalt"},
        {"Mineral": "Cobalt"},
    ]

    with self.assertRaisesRegex(ValueError, "Duplicate application mapping"):
        ingestion.prepare_applications(rows, minerals)

    def test_short_row_missing_values_raise_error(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "ev_minerals.csv"

            headers = sorted(
                ingestion.REQUIRED_CSV_COLUMNS["ev_minerals.csv"]
            )

            with file_path.open("w", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(headers)
                writer.writerow(["Cobalt"])

            with patch.object(ingestion, "DATA_DIR", Path(temp_dir)):
                with self.assertRaisesRegex(
                    ValueError, "Missing or extra values"
                ):
                    ingestion.read_csv("ev_minerals.csv")

    def test_blank_mineral_name_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Mineral name is missing"):
            ingestion.prepare_minerals([{"Mineral_Group": " "}])

    def test_duplicate_mineral_identifier_is_rejected(self):
        rows = [
            {"Mineral_Group": "Cobalt"},
            {"Mineral_Group": "cobalt"},
        ]

        with self.assertRaisesRegex(ValueError, "Duplicate mineral"):
            ingestion.prepare_minerals(rows)

    def test_blank_mineral_is_rejected(self):
        minerals = [{"mineral_id": "COBALT"}]
        rows = [{
            "Mineral": "",
            "Importing_Country": "United States",
        }]

        with self.assertRaisesRegex(ValueError, "Mineral is missing"):
            ingestion.prepare_import_data(rows, minerals)

    def test_duplicate_import_record_is_rejected(self):
        minerals = [{"mineral_id": "COBALT"}]

        row = {
            "Mineral": "Cobalt",
            "Importing_Country": "United States",
            "Source_Country": "Canada",
            "Source_Category": "Canada",
            "Source_Type": "country",
            "Import_Share_Percent": "14.0",
        }

        with self.assertRaisesRegex(ValueError, "Duplicate import source"):
            ingestion.prepare_import_data([row, row.copy()], minerals)

    def test_blank_application_mineral_is_rejected(self):
        minerals = [{"mineral_id": "COBALT"}]

        with self.assertRaisesRegex(ValueError, "Mineral is missing"):
            ingestion.prepare_applications(
                [{"Mineral": ""}],
                minerals
            )

    def test_duplicate_application_mapping_is_rejected(self):
        minerals = [{"mineral_id": "COBALT"}]

        rows = [
            {"Mineral": "Cobalt"},
            {"Mineral": "Cobalt"},
        ]

        with self.assertRaisesRegex(
            ValueError, "Duplicate application mapping"
        ):
            ingestion.prepare_applications(rows, minerals)



if __name__ == "__main__":
    unittest.main()