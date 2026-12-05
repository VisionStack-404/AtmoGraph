import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

EVENT_FILE = PROJECT_ROOT / "my_nlp_work" / "outputs" / "normalized_events.json"

MAPPING_FILE = (
    PROJECT_ROOT / "my_nlp_work" / "inputs"
    / "node_mapping.json"
)


def validate_mapping():
    with EVENT_FILE.open("r", encoding="utf-8-sig") as file:
        events = json.load(file)

    with MAPPING_FILE.open("r", encoding="utf-8-sig") as file:
        mapping = json.load(file)

    global_mapping = mapping["global_node_to_index"]
    event_mapping = mapping["node_to_index_by_type"]["DisruptionEvent"]
    country_mapping = mapping["global_node_to_index"]

    errors = []

    print("========== GRAPH MAPPING VALIDATION ==========")

    for event in events:
        event_id = event["event_id"]
        graph_key = f"DisruptionEvent:{event_id}"

        if graph_key not in global_mapping:
            errors.append(f"Missing graph node: {graph_key}")
            continue

        global_index = global_mapping[graph_key]
        type_index = event_mapping.get(event_id)

        print(
            f"{event_id}: global_index={global_index}, "
            f"type_index={type_index}"
        )

        if type_index is None:
            errors.append(f"Missing type-specific index: {event_id}")

    print("\nChecking affected-country mappings...")

    for event in events:
        event_id = event["event_id"]

        for country in event.get("explicit_entities", {}).get("countries", []):
            if (
                country.get("impact_status") == "affected"
                and country.get("relationship_eligible") is True
            ):
                country_name = country["name"].upper().replace(" ", "_")
                graph_key = f"Country:{country_name}"

                if graph_key not in country_mapping:
                    errors.append(
                        f"{event_id}: Missing country graph node {graph_key}"
                    )
                else:
                    print(
                        f"{event_id}: {country_name} -> "
                        f"global_index={country_mapping[graph_key]}"
                    )

    print("\nErrors:", len(errors))

    if errors:
        for error in errors:
            print("-", error)
        print("GRAPH MAPPING VALIDATION FAILED.")
        return False

    print("GRAPH MAPPING VALIDATION PASSED.")
    return True


if __name__ == "__main__":
    raise SystemExit(0 if validate_mapping() else 1)




