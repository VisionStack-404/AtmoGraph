import copy
import unittest
from unittest.mock import patch

import ingest_disruption_events as ingestion


class DisruptionEventValidationTests(unittest.TestCase):

    def setUp(self):
        self.events = copy.deepcopy(ingestion.read_json())

    def test_real_disruption_dataset_passes_validation(self):
        self.assertTrue(ingestion.validate_events(self.events))

    def test_duplicate_event_id_is_rejected(self):
        events = copy.deepcopy(self.events)
        events.append(copy.deepcopy(events[0]))

        with self.assertRaisesRegex(ValueError, "Duplicate event ID"):
            ingestion.validate_events(events)

    def test_event_id_must_match_article_id(self):
        events = copy.deepcopy(self.events)
        events[0]["event_id"] = "DISRUPTION_WRONG"

        with self.assertRaisesRegex(ValueError, "does not match"):
            ingestion.validate_events(events)

    def test_invalid_country_impact_status_is_rejected(self):
        events = copy.deepcopy(self.events)
        country = events[0]["explicit_entities"]["countries"][0]
        country["impact_status"] = "unknown_status"

        with self.assertRaisesRegex(ValueError, "Invalid impact status"):
            ingestion.validate_events(events)

    def test_relationship_eligible_country_must_be_affected(self):
        events = copy.deepcopy(self.events)
        country = events[0]["explicit_entities"]["countries"][0]
        country["impact_status"] = "mentioned_only"
        country["relationship_eligible"] = True

        with self.assertRaisesRegex(ValueError, "Ineligible country"):
            ingestion.validate_events(events)

    def test_created_relationships_are_manually_allowlisted(self):
        rows = ingestion.prepare_events(self.events)

        created_pairs = {
            (row["event_id"], country["country_id"])
            for row in rows
            for country in row["verified_countries"]
        }

        self.assertTrue(created_pairs)
        self.assertTrue(
            created_pairs.issubset(
                ingestion.VERIFIED_COUNTRY_RELATIONSHIPS
            )
        )

    def test_empty_allowlist_blocks_all_country_relationships(self):
        with patch.object(
            ingestion,
            "VERIFIED_COUNTRY_RELATIONSHIPS",
            set()
        ):
            rows = ingestion.prepare_events(self.events)

        candidate_count = sum(
            len(row["eligible_countries"]) for row in rows
        )
        verified_count = sum(
            len(row["verified_countries"]) for row in rows
        )

        self.assertGreater(candidate_count, 0)
        self.assertEqual(verified_count, 0)

    def test_mentioned_only_country_is_not_a_relationship_candidate(self):
        events = copy.deepcopy(self.events)
        country = events[0]["explicit_entities"]["countries"][0]
        country["impact_status"] = "mentioned_only"
        country["relationship_eligible"] = False

        rows = ingestion.prepare_events(events)

        self.assertEqual(rows[0]["eligible_countries"], [])


if __name__ == "__main__":
    unittest.main()
