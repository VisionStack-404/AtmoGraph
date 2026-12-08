
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase


# Load Neo4j configuration from the backend environment file.
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

URI = os.getenv("NEO4J_URI")
USERNAME = os.getenv("NEO4J_USERNAME")
PASSWORD = os.getenv("NEO4J_PASSWORD")
DATABASE = os.getenv("NEO4J_DATABASE", "amtograph")


def test_connection() -> bool:
    """
    Verify Neo4j connectivity and execute read-only graph queries.

    Returns:
        bool: True if authentication and database queries succeed,
              otherwise False.
    """
    if not all([URI, USERNAME, PASSWORD]):
        print("ERROR: Missing Neo4j configuration in backend/.env")
        return False

    driver = None

    try:
        # Establish a connection using the configured credentials.
        driver = GraphDatabase.driver(
            URI,
            auth=(USERNAME, PASSWORD)
        )

        driver.verify_connectivity()
        print("Neo4j authentication successful!")

        # Open a session and retrieve graph statistics.
        with driver.session(database=DATABASE) as session:
            node_record = session.run(
                "MATCH (n) RETURN count(n) AS total_nodes"
            ).single()

            edge_record = session.run(
                "MATCH ()-[r]->() RETURN count(r) AS total_relationships"
            ).single()

            print("Total nodes:", node_record["total_nodes"])
            print("Total relationships:", edge_record["total_relationships"])

        print("Read-only database query successful!")
        return True

    except Exception as error:
        print("Neo4j connection failed:", error)
        return False

    finally:
        # Always close the driver to release database resources.
        if driver is not None:
            driver.close()


if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)
