import csv
import json
from pathlib import Path
from datetime import date

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = PROJECT_ROOT / "my_nlp_work" / "outputs" / "normalized_events.json"
OUTPUT_FILE = PROJECT_ROOT / "my_nlp_work" / "outputs" / "event_features.csv"

FEATURE_COLUMNS = [
    "event_id",
    "publication_year",
    "disruption_type_count",
    "affected_country_count",
    "mentioned_country_count",
    "port_count",
    "company_mention_count",
    "has_impact_evidence",
    "has_port_mentions",
    "has_company_mentions",
    "verified_company_count",
    "nlp_confidence_missing",
    "severity_missing",
    "inferred_entity_count",
]


def build_features(event):
    explicit = event.get("explicit_entities", {})
    inferred = event.get("inferred_entities", {})

    countries = explicit.get("countries", [])
    ports = explicit.get("ports_or_facilities", [])
    companies = explicit.get("companies_or_organizations", [])

    affected_countries = [
        country for country in countries
        if country.get("impact_status") == "affected"
        and country.get("relationship_eligible") is True
    ]

    mentioned_countries = [
        country for country in countries
        if country.get("impact_status") == "mentioned_only"
    ]

    has_impact_evidence = any(
        bool(country.get("impact_evidence"))
        for country in affected_countries
    )

    verified_companies = sum(
        1 for company in companies
        if company.get("verification")
        and "pending" not in company["verification"].lower()
    )

    inferred_entity_count = sum(
        len(entities)
        for entities in inferred.values()
        if isinstance(entities, list)
    )

    publication_year = date.fromisoformat(
        event["publication_date"]
    ).year

    return {
        "event_id": event["event_id"],
        "publication_year": publication_year,
        "disruption_type_count": len(event.get("disruption_type", [])),
        "affected_country_count": len(affected_countries),
        "mentioned_country_count": len(mentioned_countries),
        "port_count": len(ports),
        "company_mention_count": len(companies),
        "has_impact_evidence": int(has_impact_evidence),
        "has_port_mentions": int(bool(ports)),
        "has_company_mentions": int(bool(companies)),
        "verified_company_count": verified_companies,
        "nlp_confidence_missing": int(event.get("nlp_confidence") is None),
        "severity_missing": int(event.get("disruption_severity") is None),
        "inferred_entity_count": inferred_entity_count,
    }


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")

    with INPUT_FILE.open("r", encoding="utf-8-sig") as file:
        events = json.load(file)

    rows = [build_features(event) for event in events]

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FEATURE_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    print("========== ENHANCED EVENT FEATURE REPORT ==========")
    print(f"Events processed: {len(rows)}")
    print(f"Numerical features generated: {len(FEATURE_COLUMNS) - 1}")
    print(f"Output file: {OUTPUT_FILE}")

    for row in rows:
        print(row)

    print("\nFEATURE GENERATION COMPLETED.")


if __name__ == "__main__":
    main()
