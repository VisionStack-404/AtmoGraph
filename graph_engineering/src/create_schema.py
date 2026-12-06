
"""Create the AtmoGraph Neo4j schema and uniqueness constraints."""

import os
from pathlib import Path

from dotenv import load_dotenv


# Locate the Graph Engineering directory regardless of the working directory.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_FILE = PROJECT_ROOT / "cypher" / "schema.cypher"

# Load Neo4j configuration from graph_engineering/.env.
load_dotenv(PROJECT_ROOT / ".env")

URI = os.getenv("NEO4J_URI")
USERNAME = os.getenv("NEO4J_USERNAME")
PASSWORD = os.getenv("NEO4J_PASSWORD")
DATABASE = os.getenv("NEO4J_DATABASE", "amtograph")


def load_schema_queries(schema_file: Path = SCHEMA_FILE) -> list[str]:
    """Load non-empty Cypher statements from the schema file."""

    if not schema_file.is_file():
        raise FileNotFoundError(
            f"Neo4j schema file not found: {schema_file}"
        )

    cypher_text = schema_file.read_text(encoding="utf-8")

    # Ignore full-line Cypher comments.
    cypher_lines = [
        line
        for line in cypher_text.splitlines()
        if not line.lstrip().startswith("//")
    ]

    cypher_text = "\n".join(cypher_lines)

    # Split the file into individual Cypher statements.
    queries = [
        statement.strip()
        for statement in cypher_text.split(";")
        if statement.strip()
    ]

    if not queries:
        raise ValueError(
            f"Neo4j schema file contains no Cypher statements: {schema_file}"
        )

    return queries


def create_schema() -> None:
    """Connect to Neo4j and execute all schema statements."""

    # Validate required database credentials.
    missing = [
        name
        for name, value in (
            ("NEO4J_URI", URI),
            ("NEO4J_USERNAME", USERNAME),
            ("NEO4J_PASSWORD", PASSWORD),
        )
        if not value
    ]

    if missing:
        raise ValueError(
            "Missing Neo4j configuration in graph_engineering/.env: "
            + ", ".join(missing)
        )

    # Import Neo4j driver only when a database connection is required.
    from neo4j import GraphDatabase

    queries = load_schema_queries()

    driver = GraphDatabase.driver(
        URI,
        auth=(USERNAME, PASSWORD)
    )

    try:
        driver.verify_connectivity()

        print(
            f"Successfully connected to Neo4j database '{DATABASE}'."
        )

        with driver.session(database=DATABASE) as session:

            for index, query in enumerate(queries, start=1):
                session.run(query).consume()

                first_line = next(
                    (
                        line.strip()
                        for line in query.splitlines()
                        if line.strip()
                        and not line.strip().startswith("//")
                    ),
                    "Cypher statement",
                )

                print(
                    f"[{index}/{len(queries)}] Executed: {first_line}"
                )

        print(
            f"Graph schema created successfully in '{DATABASE}'."
        )

    finally:
        # Always close the Neo4j driver.
        driver.close()


if __name__ == "__main__":
    create_schema()
