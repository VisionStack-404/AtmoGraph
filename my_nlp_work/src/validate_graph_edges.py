import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

EVENT_FILE = ROOT / "my_nlp_work" / "outputs" / "normalized_events.json"
MAPPING_FILE = ROOT / "my_nlp_work" / "inputs" / "node_mapping.json"
EDGE_FILE = ROOT / "my_nlp_work" / "inputs" / "graph_edges.csv"


def load_json(path):
    with path.open("r", encoding="utf-8-sig") as file:
        return json.load(file)


def validate_edges():
    events = load_json(EVENT_FILE)
    mapping = load_json(MAPPING_FILE)

    global_mapping = mapping["global_node_to_index"]
    event_mapping = mapping["node_to_index_by_type"]["DisruptionEvent"]

    with EDGE_FILE.open("r", encoding="utf-8-sig", newline="") as file:
        edges = list(csv.DictReader(file))

    errors = []
    expected = set()

    print("========== GRAPH EDGE VALIDATION ==========")

    # Build expected event-country relationships from NLP data.
    for event in events:
        event_id = event["event_id"]
        event_key = f"DisruptionEvent:{event_id}"

        if event_key not in global_mapping:
            errors.append(f"Missing event mapping: {event_key}")
            continue

        for country in event.get("explicit_entities", {}).get("countries", []):
            if (
                country.get("impact_status") == "affected"
                and country.get("relationship_eligible") is True
            ):
                country_key = "Country:" + country["name"].upper().replace(" ", "_")

                if country_key not in global_mapping:
                    errors.append(
                        f"{event_id}: Missing country mapping {country_key}"
                    )
                    continue

                expected.add((event_id, country_key.split(":", 1)[1]))

    actual = set()

    for edge in edges:
        if (
            edge.get("source_type") != "DisruptionEvent"
            or edge.get("relationship_type") != "AFFECTS_COUNTRY"
        ):
            continue

        source_id = edge["source_id"]
        target_id = edge["target_id"]

        actual.add((source_id, target_id))

        source_key = f"DisruptionEvent:{source_id}"
        target_key = f"Country:{target_id}"

        if source_key not in global_mapping:
            errors.append(f"Missing source node mapping: {source_key}")
            continue

        if target_key not in global_mapping:
            errors.append(f"Missing target node mapping: {target_key}")
            continue

        if int(edge["source_global_index"]) != global_mapping[source_key]:
            errors.append(f"{source_id}: Incorrect source global index")

        if int(edge["target_global_index"]) != global_mapping[target_key]:
            errors.append(f"{source_id}: Incorrect target global index")

        if event_mapping.get(source_id) != int(edge["source_type_index"]):
            errors.append(f"{source_id}: Incorrect source type index")

        country_type_mapping = mapping["node_to_index_by_type"]["Country"]

        if country_type_mapping.get(target_id) != int(edge["target_type_index"]):
            errors.append(f"{target_id}: Incorrect target type index")

        try:
            properties = json.loads(edge["properties_json"])
        except (KeyError, json.JSONDecodeError):
            errors.append(f"{source_id}: Invalid edge properties JSON")
            continue

        if not properties.get("impact_evidence_json"):
            errors.append(f"{source_id}: Missing impact evidence")

        if properties.get("impact_status") != "affected":
            errors.append(f"{source_id}: Edge impact status is not affected")

    missing = expected - actual
    unexpected = actual - expected

    for item in sorted(missing):
        errors.append(f"Missing expected relationship: {item}")

    for item in sorted(unexpected):
        errors.append(f"Unexpected relationship: {item}")

    print("Expected eligible relationships:", len(expected))
    print("Actual event-country relationships:", len(actual))
    print("Missing relationships:", len(missing))
    print("Unexpected relationships:", len(unexpected))
    print("Errors:", len(errors))

    if errors:
        for error in errors:
            print("-", error)
        print("GRAPH EDGE VALIDATION FAILED.")
        return False

    print("GRAPH EDGE VALIDATION PASSED.")
    return True


if __name__ == "__main__":
    raise SystemExit(0 if validate_edges() else 1)
