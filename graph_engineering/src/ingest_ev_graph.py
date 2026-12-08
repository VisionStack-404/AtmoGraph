
import csv
import os
import re
import hashlib
import json
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase


# --------------------------------------------------
# 1. Project and database configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "processed"

load_dotenv(PROJECT_ROOT / ".env")

URI = os.getenv("NEO4J_URI")
USERNAME = os.getenv("NEO4J_USERNAME")
PASSWORD = os.getenv("NEO4J_PASSWORD")
DATABASE = os.getenv("NEO4J_DATABASE", "amtograph")


# Required columns for each input dataset.
REQUIRED_CSV_COLUMNS = {
    "ev_minerals.csv": {
        "Mineral_Group",
        "Source",
        "Year",
        "Units",
        "Critical_mineral",
        "Primary_prod",
        "Secondary_prod",
        "Prod_notes",
        "Apparent_Consumption",
        "Consumption_Notes",
        "Net_Import_Reliance",
        "Primary_import_sources_2021-24",
        "Import_source_notes",
        "Leading_source_country",
        "Leading_country_prod",
        "Leading_source_precent_world",
        "World_total_prod",
        "World_prod_notes",
    },

    "mineral_import_sources.csv": {
        "Mineral",
        "Importing_Country",
        "Source_Country",
        "Source_Category",
        "Source_Type",
        "Import_Share_Percent",
        "Net_Import_Reliance_2025",
        "NIR_Figure3",
        "Critical_Mineral_Flag",
        "Data_Period",
    },

    "mineral_applications.csv": {
        "Mineral",
        "Critical_Mineral",
        "Primary_Applications",
        "Category_Note",
        "Data_Source",
        "Source_File",
    },
}


# --------------------------------------------------
# 2. Helper functions
# --------------------------------------------------


def read_csv(filename):
    """
    Read and validate a CSV input file.
    """

    # First check whether the dataset is supported.
    required_columns = REQUIRED_CSV_COLUMNS.get(filename)

    if required_columns is None:
        raise ValueError(
            f"Unsupported CSV dataset: {filename}"
        )

    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(
            f"CSV file not found: {file_path}"
        )

    with file_path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)
        headers = reader.fieldnames

        if not headers:
            raise ValueError(
                f"CSV file is empty or has no header: {filename}"
            )

        if any(
            not header or not header.strip()
            for header in headers
        ):
            raise ValueError(
                f"CSV contains an empty column name: {filename}"
            )

        duplicates = sorted({
            header
            for header in headers
            if headers.count(header) > 1
        })

        if duplicates:
            raise ValueError(
                f"CSV contains duplicate columns in "
                f"{filename}: {duplicates}"
            )

        missing_columns = sorted(
            required_columns - set(headers)
        )

        if missing_columns:
            raise ValueError(
                f"Missing required columns in "
                f"{filename}: {missing_columns}"
            )

        rows = list(reader)

        if not rows:
            raise ValueError(
                f"CSV contains headers but no data rows: {filename}"
            )

        for row_number, row in enumerate(rows, start=2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Missing or extra values found in {filename} at row {row_number}")

        return rows

def clean_value(value):
    """
    Convert numeric strings to numbers and preserve other values.

    Examples:
    '300'  -> 300
    '74.5' -> 74.5
    'W'    -> 'W'
    '>50'  -> '>50'
    ''     -> None
    """

    if value is None:
        return None

    value = value.strip()

    if not value:
        return None

    if re.fullmatch(r"[+-]?\d+(?:\.\d+)?", value):
        number = float(value)

        return int(number) if number.is_integer() else number

    # Preserve values such as W, >50 and --
    return value


def make_id(name):
    """Create a consistent ID from a name."""

    return re.sub(
        r"[^A-Za-z0-9]+",
        "_",
        name.strip()
    ).strip("_").upper()


# --------------------------------------------------
# 3. Prepare Mineral nodes
# --------------------------------------------------


def prepare_minerals(rows):

    minerals = []
    seen_ids = set()

    for row_number, row in enumerate(rows, start=2):

        name = (row.get("Mineral_Group") or "").strip()

        if not name:
            raise ValueError(
                f"Mineral name is missing in mineral data at row {row_number}."
            )

        mineral_id = make_id(name)

        if not mineral_id:
            raise ValueError(
                f"Invalid mineral name at row {row_number}."
            )

        if mineral_id in seen_ids:
            raise ValueError(
                f"Duplicate mineral identifier: {mineral_id}"
            )

        seen_ids.add(mineral_id)

        minerals.append({

            "mineral_id": mineral_id,
            "name": name,
            "source": clean_value(row.get("Source")),
            "year": clean_value(row.get("Year")),
            "units": clean_value(row.get("Units")),
            "critical_mineral": clean_value(row.get("Critical_mineral")),
            "primary_production": clean_value(row.get("Primary_prod")),
            "secondary_production": clean_value(row.get("Secondary_prod")),
            "production_notes": clean_value(row.get("Prod_notes")),
            "apparent_consumption": clean_value(row.get("Apparent_Consumption")),
            "consumption_notes": clean_value(row.get("Consumption_Notes")),
            "net_import_reliance": clean_value(row.get("Net_Import_Reliance")),
            "primary_import_sources_2021_24": clean_value(
                row.get("Primary_import_sources_2021-24")
            ),
            "import_source_notes": clean_value(row.get("Import_source_notes")),
            "leading_source_country": clean_value(row.get("Leading_source_country")),
            "leading_country_production": clean_value(row.get("Leading_country_prod")),
            "leading_source_percent_world": clean_value(
                row.get("Leading_source_precent_world")
            ),
            "world_total_production": clean_value(row.get("World_total_prod")),
            "world_production_notes": clean_value(row.get("World_prod_notes")),
        })

    return minerals



# --------------------------------------------------
# 4. Prepare Country nodes and import records
# --------------------------------------------------


def prepare_import_data(rows, minerals):

    mineral_ids = {m["mineral_id"] for m in minerals}
    countries = {}
    import_records = []
    seen_record_ids = set()

    for row_number, row in enumerate(rows, start=2):

        mineral_name = (row.get("Mineral") or "").strip()

        if not mineral_name:
            raise ValueError(
                f"Mineral is missing in import data at row {row_number}."
            )

        mineral_id = make_id(mineral_name)

        if mineral_id not in mineral_ids:
            raise ValueError(
                f"Unknown mineral in import data: {mineral_name}"
            )

        importer = (row.get("Importing_Country") or "").strip()

        if not importer:
            raise ValueError(
                f"Importing country is missing at row {row_number}."
            )

        importer_id = make_id(importer)
        countries[importer_id] = importer

        source_country = (
            row.get("Source_Country") or ""
        ).strip()

        is_aggregate = (
            (row.get("Source_Type") or "").strip().lower()
            == "aggregate_other"
            or
            (row.get("Source_Category") or "").strip().lower()
            == "other"
        )

        if is_aggregate:
            source_country = ""

        source_country_id = (
            make_id(source_country)
            if source_country
            else None
        )

        if source_country_id:
            countries[source_country_id] = source_country

        row_text = json.dumps(
            row,
            sort_keys=True,
            ensure_ascii=False
        )

        record_id = hashlib.sha256(
            row_text.encode("utf-8")
        ).hexdigest()

        if record_id in seen_record_ids:
            raise ValueError(
                f"Duplicate import source record at row {row_number}."
            )

        seen_record_ids.add(record_id)

        import_records.append({

            "record_id": record_id,
            "mineral_id": mineral_id,
            "importing_country_id": importer_id,
            "source_country_id": source_country_id,
            "source_category": clean_value(row.get("Source_Category")),
            "source_type": clean_value(row.get("Source_Type")),
            "import_share_percent": clean_value(row.get("Import_Share_Percent")),
            "net_import_reliance_2025": clean_value(
                row.get("Net_Import_Reliance_2025")
            ),
            "nir_figure3": clean_value(row.get("NIR_Figure3")),
            "critical_mineral_flag": clean_value(
                row.get("Critical_Mineral_Flag")
            ),
            "data_period": clean_value(row.get("Data_Period")),
        })

    return countries, import_records



# --------------------------------------------------
# 5. Prepare application properties
# --------------------------------------------------


def prepare_applications(rows, minerals):

    mineral_ids = {m["mineral_id"] for m in minerals}
    applications = []
    seen_mineral_ids = set()

    for row_number, row in enumerate(rows, start=2):

        mineral_name = (row.get("Mineral") or "").strip()

        if not mineral_name:
            raise ValueError(
                f"Mineral is missing in applications at row {row_number}."
            )

        mineral_id = make_id(mineral_name)

        if mineral_id not in mineral_ids:
            raise ValueError(
                f"Unknown mineral in applications: {mineral_name}"
            )

        if mineral_id in seen_mineral_ids:
            raise ValueError(
                f"Duplicate application mapping for mineral: {mineral_name}"
            )

        seen_mineral_ids.add(mineral_id)

        applications.append({

            "mineral_id": mineral_id,

            "application_critical_mineral": clean_value(
                row.get("Critical_Mineral")
            ),

            "primary_applications": clean_value(
                row.get("Primary_Applications")
            ),

            "category_note": clean_value(
                row.get("Category_Note")
            ),

            "applications_data_source": clean_value(
                row.get("Data_Source")
            ),

            "applications_source_file": clean_value(
                row.get("Source_File")
            ),
        })

    return applications



# --------------------------------------------------
# 6. Neo4j Cypher queries
# --------------------------------------------------

CREATE_MINERALS = """
UNWIND $rows AS row

MERGE (m:Mineral {mineral_id: row.mineral_id})

SET m += row
"""


CREATE_COUNTRIES = """
UNWIND $rows AS row

MERGE (c:Country {country_id: row.country_id})

SET c.name = row.name
"""


CREATE_IMPORT_RECORDS = """
UNWIND $rows AS row

MATCH (importer:Country {
    country_id: row.importing_country_id
})

MATCH (m:Mineral {
    mineral_id: row.mineral_id
})

MERGE (r:ImportSourceRecord {
    record_id: row.record_id
})

SET r += row

MERGE (importer)-[:HAS_IMPORT_RECORD]->(r)

MERGE (r)-[:FOR_MINERAL]->(m)
"""


CREATE_SOURCE_RELATIONSHIPS = """
UNWIND $rows AS row

WITH row

WHERE row.source_country_id IS NOT NULL

MATCH (r:ImportSourceRecord {
    record_id: row.record_id
})

MATCH (c:Country {
    country_id: row.source_country_id
})

MERGE (r)-[:SOURCE_COUNTRY]->(c)
"""


CREATE_LEADING_PRODUCER_RELATIONSHIPS = """
UNWIND $rows AS row

MATCH (c:Country {
    country_id: row.country_id
})

MATCH (m:Mineral {
    mineral_id: row.mineral_id
})

MERGE (c)-[r:LEADING_PRODUCER_FOR]->(m)

SET r.production = row.production,
    r.share_of_world_percent = row.share_of_world_percent,
    r.world_total_production = row.world_total_production,
    r.year = row.year,
    r.units = row.units
"""


UPDATE_APPLICATIONS = """
UNWIND $rows AS row

MATCH (m:Mineral {
    mineral_id: row.mineral_id
})

SET m.application_critical_mineral = row.application_critical_mineral,
    m.primary_applications = row.primary_applications,
    m.category_note = row.category_note,
    m.applications_data_source = row.applications_data_source,
    m.applications_source_file = row.applications_source_file
"""


# --------------------------------------------------
# 7. Main ingestion function
# --------------------------------------------------

def ingest_graph():

    if not all([URI, USERNAME, PASSWORD]):
        raise ValueError(
            "Neo4j credentials are missing from .env"
        )

    # Read and validate all three CSV files.
    mineral_rows = read_csv(
        "ev_minerals.csv"
    )

    import_rows = read_csv(
        "mineral_import_sources.csv"
    )

    application_rows = read_csv(
        "mineral_applications.csv"
    )

    # Prepare mineral nodes.
    minerals = prepare_minerals(
        mineral_rows
    )

    # Prepare country nodes and import records.
    countries, import_records = prepare_import_data(
        import_rows,
        minerals
    )

    # Prepare application properties.
    applications = prepare_applications(
        application_rows,
        minerals
    )

    # Add leading production countries to Country nodes.
    leading_relationships = []

    for mineral in minerals:

        country_name = mineral["leading_source_country"]

        if country_name:

            country_id = make_id(country_name)

            countries[country_id] = country_name

            leading_relationships.append({

                "country_id": country_id,

                "mineral_id": mineral["mineral_id"],

                "production": mineral[
                    "leading_country_production"
                ],

                "share_of_world_percent": mineral[
                    "leading_source_percent_world"
                ],

                "world_total_production": mineral[
                    "world_total_production"
                ],

                "year": mineral["year"],

                "units": mineral["units"],
            })

    # Prepare country rows for Neo4j.
    country_rows = [

        {
            "country_id": country_id,
            "name": name
        }

        for country_id, name in countries.items()
    ]

    # Display ingestion summary.
    print("CSV files loaded and validated successfully.")

    print("Minerals:", len(minerals))

    print("Countries:", len(country_rows))

    print("Import records:", len(import_records))

    print("Applications:", len(applications))

    print(
        "Leading producer relationships:",
        len(leading_relationships)
    )

    # Connect to Neo4j.
    driver = GraphDatabase.driver(
        URI,
        auth=(USERNAME, PASSWORD)
    )

    try:

        driver.verify_connectivity()

        with driver.session(database=DATABASE) as session:

            def write_graph(tx):

                # Create Mineral nodes.
                tx.run(
                    CREATE_MINERALS,
                    rows=minerals
                ).consume()

                # Create Country nodes.
                tx.run(
                    CREATE_COUNTRIES,
                    rows=country_rows
                ).consume()

                # Create ImportSourceRecord nodes and relationships.
                tx.run(
                    CREATE_IMPORT_RECORDS,
                    rows=import_records
                ).consume()

                # Connect source countries to import records.
                tx.run(
                    CREATE_SOURCE_RELATIONSHIPS,
                    rows=import_records
                ).consume()

                # Connect leading producer countries to minerals.
                tx.run(
                    CREATE_LEADING_PRODUCER_RELATIONSHIPS,
                    rows=leading_relationships
                ).consume()

                # Add application information to Mineral nodes.
                tx.run(
                    UPDATE_APPLICATIONS,
                    rows=applications
                ).consume()

            # Execute all graph writes in one transaction.
            session.execute_write(write_graph)

            print(
                "\nGraph ingestion completed successfully!"
            )

            # Display node counts.
            print("\nNode counts:")

            result = session.run("""
                MATCH (n)
                UNWIND labels(n) AS label
                RETURN label, count(n) AS total
                ORDER BY label
            """)

            for record in result:

                print(
                    f"{record['label']}: {record['total']}"
                )

            # Display relationship counts.
            print("\nRelationship counts:")

            result = session.run("""
                MATCH ()-[r]->()
                RETURN type(r) AS relationship,
                       count(r) AS total
                ORDER BY relationship
            """)

            for record in result:

                print(
                    f"{record['relationship']}: {record['total']}"
                )

    finally:

        driver.close()


# --------------------------------------------------
# 8. Run script
# --------------------------------------------------

if __name__ == "__main__":
    ingest_graph()
