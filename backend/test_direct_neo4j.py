import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase


# Load Neo4j configuration.
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

URI = os.getenv("NEO4J_URI")
USERNAME = os.getenv("NEO4J_USERNAME")
PASSWORD = os.getenv("NEO4J_PASSWORD")
DATABASE = os.getenv("NEO4J_DATABASE", "amtograph")


def test_disruption_events() -> bool:
    """Verify Neo4j connectivity and count disruption events."""

    if not all([URI, USERNAME, PASSWORD]):
        print("ERROR: Missing Neo4j configuration.")
        return False

    driver = None

    try:
        driver = GraphDatabase.driver(
            URI,
            auth=(USERNAME, PASSWORD)
        )

        driver.verify_connectivity()
        print("Authentication successful!")

        with driver.session(database=DATABASE) as session:
            result = session.run(
                "MATCH (e:DisruptionEvent) RETURN count(e) AS total"
            )

            print("Disruption events:", result.single()["total"])

        print("Disruption event query successful!")
        return True

    except Exception as error:
        print("Neo4j diagnostic failed:", error)
        return False

    finally:
        if driver is not None:
            driver.close()


if __name__ == "__main__":
    sys.exit(0 if test_disruption_events() else 1)