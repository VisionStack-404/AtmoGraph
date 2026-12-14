import json
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT / "graph_engineering" / "data" / "processed"
    / "nlp_events" / "disruption_events.json"
)

OUTPUT_FILE = PROJECT_ROOT / "my_nlp_work" / "outputs" / "normalized_events.json"

ENTITY_CATEGORIES = [
    "minerals",
    "countries",
    "ports_or_facilities",
    "companies_or_organizations",
]


def clean_text(value):
    if isinstance(value, str):
        return re.sub(r"\s+", " ", value).strip()
    return value


def normalize_category(value):
    if not isinstance(value, str):
        return value

    value = clean_text(value).lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    return value.strip("_")


def normalize_entity(record):
    if not isinstance(record, dict):
        return record

    normalized = {}

    for key, value in record.items():
        if key == "name":
            normalized[key] = clean_text(value)

        elif key == "evidence" and isinstance(value, list):
            normalized[key] = [
                {
                    evidence_key: clean_text(evidence_value)
                    if isinstance(evidence_value, str)
                    else evidence_value
                    for evidence_key, evidence_value in item.items()
                }
                if isinstance(item, dict)
                else item
                for item in value
            ]

        else:
            normalized[key] = value

    return normalized


def normalize_events():
    with INPUT_FILE.open("r", encoding="utf-8") as file:
        events = json.load(file)

    normalized_events = []

    for event in events:
        normalized = dict(event)

        for field in ["event_id", "article_id", "article_title", "source", "article_url", "evidence_summary"]:
            if isinstance(normalized.get(field), str):
                normalized[field] = clean_text(normalized[field])

        if isinstance(event.get("disruption_type"), list):
            normalized["disruption_type"] = [
                normalize_category(item)
                for item in event["disruption_type"]
            ]

        for entity_kind in ["explicit_entities", "inferred_entities"]:
            original_entities = event.get(entity_kind, {})
            normalized_entities = dict(original_entities)

            for category in ENTITY_CATEGORIES:
                records = original_entities.get(category, [])

                if isinstance(records, list):
                    normalized_entities[category] = [
                        normalize_entity(record)
                        for record in records
                    ]

            normalized[entity_kind] = normalized_entities

        normalized_events.append(normalized)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(normalized_events, file, indent=4, ensure_ascii=False)

    print("========== NORMALIZATION REPORT ==========")
    print(f"Events processed: {len(normalized_events)}")
    print(f"Output file: {OUTPUT_FILE}")
    print("Explicit and inferred entities preserved.")
    print("Evidence and verification fields preserved.")
    print("Missing values were not artificially filled.")
    print("NORMALIZATION COMPLETED.")


if __name__ == "__main__":
    normalize_events()
