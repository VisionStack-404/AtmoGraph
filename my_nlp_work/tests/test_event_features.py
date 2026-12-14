import sys
import unittest
from pathlib import Path

SRC_PATH = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_PATH))

from build_event_features import build_features


class TestEventFeatures(unittest.TestCase):

    def setUp(self):
        self.event = {
            "event_id": "TEST001",
            "publication_date": "2017-06-28",
            "disruption_type": ["cyberattack", "cargo_delays"],
            "nlp_confidence": None,
            "disruption_severity": None,
            "explicit_entities": {
                "countries": [
                    {
                        "name": "India",
                        "impact_status": "affected",
                        "relationship_eligible": True,
                        "impact_evidence": [
                            {"text": "Cyberattack disrupted port operations"}
                        ]
                    },
                    {
                        "name": "Australia",
                        "impact_status": "mentioned_only",
                        "relationship_eligible": False,
                        "impact_evidence": []
                    }
                ],
                "ports_or_facilities": [
                    {"name": "Test Port"}
                ],
                "companies_or_organizations": [
                    {
                        "name": "Test Company",
                        "verification": "Verified against article"
                    },
                    {
                        "name": "Pending Company",
                        "verification": "Pending full article verification"
                    }
                ]
            },
            "inferred_entities": {
                "minerals": [{"name": "Lithium"}],
                "countries": [],
                "ports_or_facilities": [],
                "companies_or_organizations": []
            }
        }

    def test_feature_counts(self):
        result = build_features(self.event)

        self.assertEqual(result["event_id"], "TEST001")
        self.assertEqual(result["publication_year"], 2017)
        self.assertEqual(result["disruption_type_count"], 2)
        self.assertEqual(result["affected_country_count"], 1)
        self.assertEqual(result["mentioned_country_count"], 1)
        self.assertEqual(result["port_count"], 1)
        self.assertEqual(result["company_mention_count"], 2)

    def test_mentioned_country_not_counted_as_affected(self):
        result = build_features(self.event)

        self.assertEqual(result["affected_country_count"], 1)
        self.assertEqual(result["mentioned_country_count"], 1)

    def test_missing_entity_categories(self):
        event = {
            "event_id": "TEST002",
            "publication_date": "2016-09-14",
            "disruption_type": ["port_congestion"],
            "explicit_entities": {}
        }

        result = build_features(event)

        self.assertEqual(result["affected_country_count"], 0)
        self.assertEqual(result["mentioned_country_count"], 0)
        self.assertEqual(result["port_count"], 0)
        self.assertEqual(result["company_mention_count"], 0)
        self.assertEqual(result["has_impact_evidence"], 0)
        self.assertEqual(result["has_port_mentions"], 0)
        self.assertEqual(result["has_company_mentions"], 0)
        self.assertEqual(result["inferred_entity_count"], 0)

    def test_evidence_and_mention_indicators(self):
        result = build_features(self.event)

        self.assertEqual(result["has_impact_evidence"], 1)
        self.assertEqual(result["has_port_mentions"], 1)
        self.assertEqual(result["has_company_mentions"], 1)

    def test_verified_company_count(self):
        result = build_features(self.event)

        self.assertEqual(result["verified_company_count"], 1)

    def test_missing_confidence_and_severity(self):
        result = build_features(self.event)

        self.assertEqual(result["nlp_confidence_missing"], 1)
        self.assertEqual(result["severity_missing"], 1)

    def test_inferred_entity_count(self):
        result = build_features(self.event)

        self.assertEqual(result["inferred_entity_count"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
