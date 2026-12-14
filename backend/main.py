
import os
import json
import logging
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from neo4j import GraphDatabase


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("atmo_graph")

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

load_dotenv(BASE_DIR / ".env")

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "amtograph")

GRAPH_FILE = (
    PROJECT_ROOT
    / "graph_engineering"
    / "data"
    / "exports"
    / "frontend"
    / "graph.json"
)

NLP_EVENTS_FILE = (
    PROJECT_ROOT
    / "my_nlp_work"
    / "outputs"
    / "normalized_events.json"
)

driver = None


# --------------------------------------------------
# NEO4J QUERIES
# --------------------------------------------------

NODE_QUERY = """
MATCH (n)
WITH n, labels(n) AS node_labels, properties(n) AS props

RETURN
    coalesce(
        toString(props.country_id),
        toString(props.mineral_id),
        toString(props.record_id),
        toString(props.event_id),
        elementId(n)
    ) AS id,

    coalesce(
        props.name,
        props.event_id,
        props.record_id,
        props.article_title,
        props.mineral_id,
        props.country_id,
        elementId(n)
    ) AS name,

    node_labels[0] AS type,
    props.location AS location,
    props.status AS status,
    props AS properties

ORDER BY type, name
"""


EDGE_QUERY = """
MATCH (source)-[r]->(target)

RETURN
    coalesce(
        toString(source.country_id),
        toString(source.mineral_id),
        toString(source.record_id),
        toString(source.event_id),
        elementId(source)
    ) AS source,

    coalesce(
        toString(target.country_id),
        toString(target.mineral_id),
        toString(target.record_id),
        toString(target.event_id),
        elementId(target)
    ) AS target,

    elementId(r) AS id,
    type(r) AS type,
    properties(r) AS properties

ORDER BY type
"""


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="AtmoGraph API",
    description="Live Neo4j graph API for AtmoGraph",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_driver():
    global driver

    if not all([NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD]):
        raise RuntimeError(
            "Neo4j configuration missing in backend/.env"
        )

    if driver is None:
        new_driver = GraphDatabase.driver(
            NEO4J_URI,
            auth=(NEO4J_USERNAME, NEO4J_PASSWORD)
        )

        try:
            new_driver.verify_connectivity()
            driver = new_driver
            logger.info("Neo4j connectivity verified.")

        except Exception:
            new_driver.close()
            raise

    return driver


@app.on_event("shutdown")
def close_database_connection():
    global driver

    if driver is not None:
        driver.close()
        driver = None
        logger.info("Neo4j driver closed.")


# --------------------------------------------------
# SERIALIZATION
# --------------------------------------------------

def make_json_safe(value):
    return json.loads(json.dumps(value, default=str))


# --------------------------------------------------
# LIVE NEO4J GRAPH
# --------------------------------------------------

def load_live_graph():

    db_driver = get_driver()

    with db_driver.session(database=NEO4J_DATABASE) as session:

        node_records = session.run(NODE_QUERY)

        nodes = []

        for record in node_records:
            node_id = str(record["id"])

            nodes.append({
                "id": node_id,
                "node_id": node_id,
                "name": str(record["name"]),
                "type": record["type"],
                "location": record["location"],
                "status": record["status"],
                "properties": make_json_safe(
                    record["properties"] or {}
                )
            })

        edge_records = session.run(EDGE_QUERY)

        edges = []

        for record in edge_records:
            edges.append({
                "id": str(record["id"]),
                "source": str(record["source"]),
                "target": str(record["target"]),
                "type": record["type"],
                "properties": make_json_safe(
                    record["properties"] or {}
                )
            })

    return {
        "nodes": nodes,
        "edges": edges,
        "metadata": {
            "data_source": "Neo4j",
            "database": NEO4J_DATABASE,
            "total_nodes": len(nodes),
            "total_edges": len(edges)
        }
    }


# --------------------------------------------------
# JSON FALLBACK
# --------------------------------------------------

def load_fallback_graph():

    if not GRAPH_FILE.exists():
        raise HTTPException(
            status_code=503,
            detail="Neo4j unavailable and graph JSON fallback not found."
        )

    try:
        with GRAPH_FILE.open("r", encoding="utf-8") as file:
            graph_data = json.load(file)

        if not isinstance(graph_data, dict):
            raise ValueError("Graph data must be a JSON object.")

        if not isinstance(graph_data.get("nodes"), list):
            raise ValueError("Graph must contain a nodes list.")

        if not isinstance(graph_data.get("edges"), list):
            raise ValueError("Graph must contain an edges list.")

        existing_metadata = graph_data.get("metadata", {})

        if not isinstance(existing_metadata, dict):
            existing_metadata = {}

        graph_data["metadata"] = {
            **existing_metadata,
            "data_source": "JSON fallback"
        }

        logger.warning(
            "JSON fallback loaded: %s nodes, %s relationships",
            len(graph_data["nodes"]),
            len(graph_data["edges"])
        )

        return graph_data

    except (json.JSONDecodeError, ValueError) as error:
        logger.exception("Invalid JSON fallback graph.")

        raise HTTPException(
            status_code=500,
            detail=f"Invalid fallback graph data: {error}"
        )

    except OSError as error:
        logger.exception("Unable to read JSON fallback graph.")

        raise HTTPException(
            status_code=503,
            detail="Unable to read JSON fallback graph."
        )


# --------------------------------------------------
# API ROUTES
# --------------------------------------------------

@app.get("/")
def root():
    return {
        "message": "AtmoGraph API is running",
        "database": NEO4J_DATABASE
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


@app.get("/health/ready")
def readiness():
    try:
        db_driver = get_driver()

        with db_driver.session(database=NEO4J_DATABASE) as session:
            session.run("RETURN 1").consume()

        return {
            "status": "ready",
            "database": NEO4J_DATABASE,
            "neo4j": "connected"
        }

    except Exception:
        logger.exception("Neo4j readiness check failed.")

        raise HTTPException(
            status_code=503,
            detail={
                "status": "not ready",
                "database": NEO4J_DATABASE,
                "neo4j": "unavailable"
            }
        )


@app.get("/api/graph")
def get_graph():

    try:
        graph_data = load_live_graph()

        logger.info(
            "Live Neo4j graph loaded: %s nodes, %s relationships",
            len(graph_data["nodes"]),
            len(graph_data["edges"])
        )

        return graph_data

    except Exception:
        logger.exception(
            "Live Neo4j query failed. Attempting JSON fallback."
        )

        return load_fallback_graph()


@app.get("/api/graph/{node_id}")
def get_node(node_id: str):

    graph_data = get_graph()

    for node in graph_data["nodes"]:

        if (
            node.get("id") == node_id
            or node.get("node_id") == node_id
        ):
            return node

    raise HTTPException(
        status_code=404,
        detail=f"Node '{node_id}' not found"
    )


@app.get("/api/disruptions")
def get_disruptions():

    if not NLP_EVENTS_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="NLP normalized events file not found"
        )

    try:
        with NLP_EVENTS_FILE.open("r", encoding="utf-8") as file:
            events = json.load(file)

        if not isinstance(events, list):
            raise ValueError("NLP events data must be a JSON list")

        return {
            "total_events": len(events),
            "data_source": "NLP normalized events",
            "events": events
        }

    except json.JSONDecodeError:
        logger.exception("Invalid NLP events JSON file.")
        raise HTTPException(
            status_code=500,
            detail="NLP events JSON file is invalid"
        )

    except Exception:
        logger.exception("Failed to load NLP disruption events.")
        raise HTTPException(
            status_code=500,
            detail="Failed to load NLP disruption events"
        )
