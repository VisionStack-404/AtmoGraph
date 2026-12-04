import json
from pathlib import Path
from datetime import date

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUT_FILE = PROJECT_ROOT / "graph_engineering" / "data" / "processed" / "nlp_events" / "disruption_events.json"

REQUIRED_FIELDS = [
    "event_id",
    "article_id",
    "article_title",
    "source",
    "article_url",
    "publication_date",
    "disruption_type",
    "explicit_entities",
    "inferred_entities",
]

ENTITY_CATEGORIES = [
    "minerals",
    "countries",
    "ports_or_facilities",
    "companies_or_organizations",
]


def validate_events():
    errors = []
    warnings = []

    if not INPUT_FILE.exists():
        print(f"ERROR: Input file not found: {INPUT_FILE}")
        return False

    try:
        with INPUT_FILE.open("r", encoding="utf-8") as file:
            events = json.load(file)
    except json.JSONDecodeError as error:
        print(f"ERROR: Invalid JSON: {error}")
        return False

    if not isinstance(events, list):
        print("ERROR: Expected the JSON root to be a list.")
        return False

    seen_ids = set()

    for index, event in enumerate(events):
        location = f"Event {index + 1}"

        if not isinstance(event, dict):
            errors.append(f"{location}: Record must be a JSON object.")
            continue

        for field in REQUIRED_FIELDS:
            if field not in event:
                errors.append(f"{location}: Missing required field '{field}'.")

        event_id = event.get("event_id")

        if not isinstance(event_id, str) or not event_id.strip():
            errors.append(f"{location}: Missing or invalid event_id.")
        elif event_id in seen_ids:
            errors.append(f"{location}: Duplicate event_id '{event_id}'.")
        else:
            seen_ids.add(event_id)

        publication_date = event.get("publication_date")
        try:
            date.fromisoformat(publication_date)
        except (TypeError, ValueError):
            errors.append(f"{location}: Invalid publication_date.")

        disruption_types = event.get("disruption_type")
        if not isinstance(disruption_types, list) or not disruption_types:
            errors.append(f"{location}: disruption_type must be a non-empty list.")

        for entity_kind in ["explicit_entities", "inferred_entities"]:
            entities = event.get(entity_kind)

            if not isinstance(entities, dict):
                errors.append(f"{location}: '{entity_kind}' must be an object.")
                continue

            for category in ENTITY_CATEGORIES:
                records = entities.get(category)

                if not isinstance(records, list):
                    errors.append(
                        f"{location}: '{entity_kind}.{category}' must be a list."
                    )
                    continue

                for entity_index, record in enumerate(records):
                    record_location = (
                        f"{location}, {entity_kind}.{category}, "
                        f"record {entity_index + 1}"
                    )

                    if not isinstance(record, dict):
                        errors.append(f"{record_location}: Must be an object.")
                        continue

                    if not isinstance(record.get("name"), str) or not record["name"].strip():
                        errors.append(f"{record_location}: Missing or invalid name.")

                    evidence = record.get("evidence", [])
                    if not isinstance(evidence, list):
                        errors.append(f"{record_location}: evidence must be a list.")

                    if category == "countries" and entity_kind == "explicit_entities":
                        status = record.get("impact_status")
                        if status not in (None, "affected", "mentioned_only"):
                            errors.append(
                                f"{record_location}: Unexpected impact_status '{status}'."
                            )

                        eligible = record.get("relationship_eligible")
                        if eligible is not None and not isinstance(eligible, bool):
                            errors.append(
                                f"{record_location}: relationship_eligible must be boolean."
                            )

        if event.get("nlp_confidence") is None:
            warnings.append(f"{event_id}: NLP confidence is missing.")

        if event.get("disruption_severity") is None:
            warnings.append(f"{event_id}: Disruption severity is missing.")

    print("\n========== NLP EVENT VALIDATION ==========")
    print(f"Total events checked: {len(events)}")
    print(f"Unique event IDs: {len(seen_ids)}")
    print(f"Errors: {len(errors)}")
    print(f"Warnings: {len(warnings)}")

    if errors:
        print("\nERROR DETAILS:")
        for error in errors:
            print("-", error)

    if warnings:
        print("\nWARNINGS:")
        for warning in warnings:
            print("-", warning)

    if errors:
        print("\nVALIDATION FAILED. Please review the errors.")
        return False

    print("\nVALIDATION PASSED. No structural errors found.")
    return True


if __name__ == "__main__":
    success = validate_events()
    raise SystemExit(0 if success else 1)
