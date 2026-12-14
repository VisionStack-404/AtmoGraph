
import sys
import unittest
from pathlib import Path

SRC_PATH = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_PATH))

from validate_events import validate_event


class TestEventValidation(unittest.TestCase):

    def setUp(self):
        self.event = {
            "event_id": "TEST001",
            "article_id": "NEWS001",
            "article_title": "Port disruption affects supply chains",
            "source": "Reuters",
            "article_url": "https://example.com/article",
            "publication_date": "2017-06-28",
            "disruption_type": ["port congestion"],
            "explicit_entities": {
                "minerals": [],
                "countries": [],
                "ports_or_facilities": [
                    {
                        "name": "Test Port",
                        "evidence": [
                            {
                                "text": "Test Port",
                                "source_field": "article_title"
                            }
                        ]
                    }
                ],
                "companies_or_organizations": []
            },
            "inferred_entities": {
                "minerals": [],
                "countries": [],
                "ports_or_facilities": [],
                "companies_or_organizations": []
            }
        }

    def test_valid_event(self):
        self.assertEqual(validate_event(self.event), [])

    def test_invalid_url(self):
        self.event["article_url"] = "not-a-url"

        self.assertIn(
            "Invalid article_url.",
            validate_event(self.event)
        )

    def test_blank_article_title(self):
        self.event["article_title"] = " "

        self.assertIn(
            "article_title cannot be blank.",
            validate_event(self.event)
        )

    def test_blank_source(self):
        self.event["source"] = ""

        self.assertIn(
            "source cannot be blank.",
            validate_event(self.event)
        )

    def test_invalid_publication_date(self):
        self.event["publication_date"] = "2017-02-30"

        self.assertIn(
            "Invalid publication_date.",
            validate_event(self.event)
        )

    def test_empty_evidence_text(self):
        self.event["explicit_entities"]["ports_or_facilities"][0]["evidence"][0]["text"] = ""

        errors = validate_event(self.event)

        self.assertTrue(
            any("evidence text cannot be blank" in error.casefold()
                for error in errors)
        )

    def test_duplicate_entities(self):
        self.event["explicit_entities"]["ports_or_facilities"].append({
            "name": "Test Port",
            "evidence": []
        })

        errors = validate_event(self.event)

        self.assertTrue(
            any("duplicate entity" in error.casefold() for error in errors)
        )

    def test_duplicate_entities_with_extra_spaces(self):
        self.event["explicit_entities"]["ports_or_facilities"] = [
            {
                "name": "New York Port",
                "evidence": []
            },
            {
                "name": "New  York Port",
                "evidence": []
            }
        ]

        errors = validate_event(self.event)

        self.assertTrue(
            any("duplicate entity" in error.casefold() for error in errors)
        )

    def test_duplicate_entities_with_tabs_and_case_difference(self):
        self.event["explicit_entities"]["ports_or_facilities"] = [
            {
                "name": "New York Port",
                "evidence": []
            },
            {
                "name": "NEW\tYORK PORT",
                "evidence": []
            }
        ]

        errors = validate_event(self.event)

        self.assertTrue(
            any("duplicate entity" in error.casefold() for error in errors)
        )

    def test_duplicate_evidence_records(self):
        evidence = self.event["explicit_entities"]["ports_or_facilities"][0]["evidence"]

        evidence.append({
            "text": "Test Port",
            "source_field": "article_title"
        })

        errors = validate_event(self.event)

        self.assertTrue(
            any("duplicate evidence" in error.casefold() for error in errors)
        )

    def test_duplicate_evidence_with_case_and_whitespace_differences(self):
        evidence = self.event["explicit_entities"]["ports_or_facilities"][0]["evidence"]

        evidence.append({
            "text": "  TEST   PORT  ",
            "source_field": "ARTICLE_TITLE"
        })

        errors = validate_event(self.event)

        self.assertTrue(
            any("duplicate evidence" in error.casefold() for error in errors)
        )

    def test_distinct_evidence_records_are_allowed(self):
        evidence = self.event["explicit_entities"]["ports_or_facilities"][0]["evidence"]

        evidence.append({
            "text": "The port experienced severe congestion.",
            "source_field": "description"
        })

        errors = validate_event(self.event)

        self.assertFalse(
            any("duplicate evidence" in error.casefold() for error in errors)
        )

    # New tests: Evidence source-field validation

    def test_all_approved_source_fields_are_accepted(self):
        approved_fields = [
            "affected_companies",
            "affected_ports_or_facilities",
            "article_title",
            "description",
            "location"
        ]

        evidence = self.event["explicit_entities"]["ports_or_facilities"][0]["evidence"]

        for field in approved_fields:
            evidence.append({
                "text": f"Evidence for {field}",
                "source_field": field
            })

        errors = validate_event(self.event)

        self.assertFalse(
            any("unsupported evidence source_field" in error.casefold()
                for error in errors)
        )

    def test_unsupported_source_field_is_rejected(self):
        evidence = self.event["explicit_entities"]["ports_or_facilities"][0]["evidence"]

        evidence.append({
            "text": "Test evidence",
            "source_field": "unknown_field"
        })

        errors = validate_event(self.event)

        self.assertTrue(
            any("unsupported evidence source_field" in error.casefold()
                for error in errors)
        )

    def test_missing_source_field_is_rejected(self):
        evidence = self.event["explicit_entities"]["ports_or_facilities"][0]["evidence"]

        evidence.append({
            "text": "Test evidence"
        })

        errors = validate_event(self.event)

        self.assertTrue(
            any("evidence source_field cannot be blank" in error.casefold()
                for error in errors)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
