import copy
import unittest

import export_graph as exporter


class GraphExportValidationTests(unittest.TestCase):

    def setUp(self):
        self.nodes = [
            {
                "node_id": "INDIA",
                "node_type": "Country",
                "properties": {"name": "India"}
            },
            {
                "node_id": "RECORD_1",
                "node_type": "ImportSourceRecord",
                "properties": {}
            }
        ]

        self.edges = [
            {
                "source_id": "INDIA",
                "source_type": "Country",
                "relationship_type": "HAS_IMPORT_RECORD",
                "target_id": "RECORD_1",
                "target_type": "ImportSourceRecord",
                "properties": {}
            }
        ]

    def test_valid_graph_passes_validation(self):
        self.assertTrue(
            exporter.validate_graph(self.nodes, self.edges)
        )

    def test_empty_graph_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "No graph nodes"):
            exporter.validate_graph([], [])

    def test_duplicate_node_identity_is_rejected(self):
        nodes = copy.deepcopy(self.nodes)
        nodes.append(copy.deepcopy(nodes[0]))

        with self.assertRaisesRegex(ValueError, "Duplicate node identity"):
            exporter.validate_graph(nodes, self.edges)

    def test_missing_source_node_is_rejected(self):
        edges = copy.deepcopy(self.edges)
        edges[0]["source_id"] = "UNKNOWN_COUNTRY"

        with self.assertRaisesRegex(ValueError, "Missing source node"):
            exporter.validate_graph(self.nodes, edges)

    def test_missing_target_node_is_rejected(self):
        edges = copy.deepcopy(self.edges)
        edges[0]["target_id"] = "UNKNOWN_RECORD"

        with self.assertRaisesRegex(ValueError, "Missing target node"):
            exporter.validate_graph(self.nodes, edges)

    def test_missing_relationship_type_is_rejected(self):
        edges = copy.deepcopy(self.edges)
        edges[0]["relationship_type"] = None

        with self.assertRaisesRegex(ValueError, "Relationship type"):
            exporter.validate_graph(self.nodes, edges)

    def test_node_mapping_is_stable_across_input_order(self):
        first = exporter.create_node_mapping(self.nodes)
        second = exporter.create_node_mapping(list(reversed(self.nodes)))

        self.assertEqual(first, second)
        self.assertEqual(first["total_nodes"], 2)
        self.assertEqual(
            first["global_node_to_index"]["Country:INDIA"], 0
        )
        self.assertEqual(
            first["global_node_to_index"]["ImportSourceRecord:RECORD_1"], 1
        )


if __name__ == "__main__":
    unittest.main()
