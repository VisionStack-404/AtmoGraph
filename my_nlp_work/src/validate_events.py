
import json
from pathlib import Path
from datetime import date
from urllib.parse import urlparse

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "graph_engineering"
    / "data"
    / "processed"
    / "nlp_events"
    / "disruption_events.json"
)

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

# Approved evidence source fields for the current dataset
APPROVED_EVIDENCE_SOURCE_FIELDS = {
    "affected_companies",
    "affected_ports_or_facilities",
    "article_title",
    "description",
    "location",
}


def normalize_entity_name(name):
    """Normalize names and text for case-insensitive comparison."""
    return " ".join(name.split()).casefold()


def validate_event(event):
    """Validate individual event metadata and entity evidence."""

    errors = []

    if not isinstance(event, dict):
        return ["Event must be a JSON object."]

    event_id = event.get("event_id", "Unknown event")

    # Required fields
    for field in REQUIRED_FIELDS:
        if field not in event:
            errors.append(f"Missing required field '{field}'.")

    # Article metadata
    for field in ["article_title", "source"]:
        value = event.get(field)

        if not isinstance(value, str) or not value.strip():
            errors.append(f"{field} cannot be blank.")

    # Article URL
    url = event.get("article_url")

    if isinstance(url, str):
        parsed_url = urlparse(url)

        if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
            errors.append("Invalid article_url.")
    else:
        errors.append("Invalid article_url.")

    # Strict ISO publication date
    publication_date = event.get("publication_date")

    try:
        if not isinstance(publication_date, str):
            raise ValueError

        parsed_date = date.fromisoformat(publication_date)

        if parsed_date.isoformat() != publication_date:
            raise ValueError

    except ValueError:
        errors.append("Invalid publication_date.")

    # Entity and evidence validation
    for entity_kind in ["explicit_entities", "inferred_entities"]:

        entities = event.get(entity_kind)

        if not isinstance(entities, dict):
            continue

        for category in ENTITY_CATEGORIES:

            records = entities.get(category)

            if not isinstance(records, list):
                continue

            seen_names = set()

            for record in records:

                if not isinstance(record, dict):
                    continue

                # Duplicate entity names
                name = record.get("name")

                if isinstance(name, str) and name.strip():

                    normalized_name = normalize_entity_name(name)

                    if normalized_name in seen_names:
                        errors.append(
                            f"Duplicate entity '{name}' "
                            f"in {entity_kind}.{category}."
                        )

                    seen_names.add(normalized_name)

                # Evidence validation
                evidence = record.get("evidence", [])

                if isinstance(evidence, list):

                    seen_evidence = set()

                    for item in evidence:

                        if not isinstance(item, dict):
                            errors.append(
                                f"{event_id}: Evidence record for entity "
                                f"'{name}' must be an object."
                            )
                            continue

                        text = item.get("text")

                        if not isinstance(text, str) or not text.strip():
                            errors.append(
                                f"{event_id}: Evidence text cannot be blank "
                                f"for entity '{name}'."
                            )

                        source_field = item.get("source_field")

                        if (
                            not isinstance(source_field, str)
                            or not source_field.strip()
                        ):
                            errors.append(
                                f"{event_id}: Evidence source_field cannot "
                                f"be blank for entity '{name}'."
                            )

                        else:
                            # Validate approved evidence source fields
                            normalized_source_field = (
                                source_field.strip().casefold()
                            )

                            if (
                                normalized_source_field
                                not in APPROVED_EVIDENCE_SOURCE_FIELDS
                            ):
                                errors.append(
                                    f"{event_id}: Unsupported evidence "
                                    f"source_field '{source_field}' "
                                    f"for entity '{name}'."
                                )

                        # Duplicate evidence detection
                        if (
                            isinstance(text, str)
                            and text.strip()
                            and isinstance(source_field, str)
                            and source_field.strip()
                        ):
                            evidence_key = (
                                normalize_entity_name(text),
                                source_field.strip().casefold()
                            )

                            if evidence_key in seen_evidence:
                                errors.append(
                                    f"{event_id}: Duplicate evidence "
                                    f"record for entity '{name}' "
                                    f"in {entity_kind}.{category}."
                                )
                            else:
                                seen_evidence.add(evidence_key)

    return errors


def validate_events():
    """Validate the complete NLP events JSON dataset."""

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

        # Validate individual event
        event_errors = validate_event(event)

        for error in event_errors:
            errors.append(f"{location}: {error}")

        if not isinstance(event, dict):
            continue

        # Event ID validation
        event_id = event.get("event_id")

        if not isinstance(event_id, str) or not event_id.strip():

            errors.append(
                f"{location}: Missing or invalid event_id."
            )

        elif event_id in seen_ids:

            errors.append(
                f"{location}: Duplicate event_id '{event_id}'."
            )

        else:
            seen_ids.add(event_id)

        # Disruption type validation
        disruption_types = event.get("disruption_type")

        if (
            not isinstance(disruption_types, list)
            or not disruption_types
        ):
            errors.append(
                f"{location}: disruption_type must be a non-empty list."
            )

        # Entity structure validation
        for entity_kind in ["explicit_entities", "inferred_entities"]:

            entities = event.get(entity_kind)

            if not isinstance(entities, dict):

                errors.append(
                    f"{location}: '{entity_kind}' must be an object."
                )
                continue

            for category in ENTITY_CATEGORIES:

                records = entities.get(category)

                if not isinstance(records, list):

                    errors.append(
                        f"{location}: "
                        f"'{entity_kind}.{category}' must be a list."
                    )
                    continue

                for entity_index, record in enumerate(records):

                    record_location = (
                        f"{location}, {entity_kind}.{category}, "
                        f"record {entity_index + 1}"
                    )

                    if not isinstance(record, dict):

                        errors.append(
                            f"{record_location}: Must be an object."
                        )
                        continue

                    # Entity name validation
                    name = record.get("name")

                    if not isinstance(name, str) or not name.strip():

                        errors.append(
                            f"{record_location}: "
                            "Missing or invalid name."
                        )

                    # Evidence structure validation
                    evidence = record.get("evidence", [])

                    if not isinstance(evidence, list):

                        errors.append(
                            f"{record_location}: evidence must be a list."
                        )

                    # Country impact validation
                    if (
                        category == "countries"
                        and entity_kind == "explicit_entities"
                    ):

                        status = record.get("impact_status")

                        if status not in (
                            None,
                            "affected",
                            "mentioned_only",
                        ):

                            errors.append(
                                f"{record_location}: "
                                f"Unexpected impact_status '{status}'."
                            )

                        eligible = record.get("relationship_eligible")

                        if (
                            eligible is not None
                            and not isinstance(eligible, bool)
                        ):

                            errors.append(
                                f"{record_location}: "
                                "relationship_eligible must be boolean."
                            )

        # Missing metadata warnings
        if event.get("nlp_confidence") is None:

            warnings.append(
                f"{event_id}: NLP confidence is missing."
            )

        if event.get("disruption_severity") is None:

            warnings.append(
                f"{event_id}: Disruption severity is missing."
            )

    # Final validation report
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
