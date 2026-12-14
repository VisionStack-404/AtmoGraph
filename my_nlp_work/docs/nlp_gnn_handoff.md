# AtmoGraph – NLP-to-GNN Integration Handoff

**Module:** NLP Event Processing and Feature Preparation
**Owner:** Srushti

## 1. Project Overview

AtmoGraph is a Supply Chain Ripple Effect Predictor that aims to identify how disruptions in one part of a supply chain can affect connected entities.

The NLP module processes historical supply-chain disruption news, extracts structured event information, validates and normalizes the data, and generates numerical features for future Graph Neural Network integration.

## 2. Input Dataset

**Original Input:**

`graph_engineering/data/processed/nlp_events/disruption_events.json`

- Total disruption events: 5
- Format: JSON
- Event IDs: DISRUPTION_NEWS001 to DISRUPTION_NEWS005

Each event contains article information, publication details, disruption categories, explicit and inferred entities, confidence and severity fields, evidence summaries and entity verification information.

## 3. NLP Processing Pipeline

### 3.1 Event Validation

Script: `src/validate_events.py`

- Checks required event fields and structures.
- Detects duplicate event IDs.
- Validates publication dates and article URLs.
- Checks entity structures and country impact information.
- Detects duplicate entities using case-insensitive and whitespace-aware comparison.
- Detects duplicate evidence records.
- Validates evidence source fields against an approved allowlist.
- Identifies missing NLP confidence and disruption severity values.
- Provides event-specific and entity-specific validation error messages.

### 3.2 Event Normalization

Script: `src/normalize_events.py`

- Cleans text fields.
- Standardizes disruption category names.
- Preserves explicit and inferred entities.
- Maintains evidence and verification information.
- Does not artificially fill missing values.

**Output:** `outputs/normalized_events.json`

### 3.3 Event Feature Generation

Script: `src/build_event_features.py`

Generates 13 numerical event-level features:

1. publication_year
2. disruption_type_count
3. affected_country_count
4. mentioned_country_count
5. port_count
6. company_mention_count
7. has_impact_evidence
8. has_port_mentions
9. has_company_mentions
10. verified_company_count
11. nlp_confidence_missing
12. severity_missing
13. inferred_entity_count

**Output:** `outputs/event_features.csv`

The event ID is retained as an identifier and is not counted as a numerical feature.

## 4. Graph Mapping

Reference files:

- `inputs/node_mapping.json`
- `inputs/graph_export_report.json`

Five disruption events were mapped to the available graph node indices.

| Event ID | Global Index | Event Type Index |
|---|---:|---:|
| DISRUPTION_NEWS001 | 19 | 0 |
| DISRUPTION_NEWS002 | 20 | 1 |
| DISRUPTION_NEWS003 | 21 | 2 |
| DISRUPTION_NEWS004 | 22 | 3 |
| DISRUPTION_NEWS005 | 23 | 4 |

Affected-country mappings were also validated:

| Event ID | Country | Global Index |
|---|---|---:|
| NEWS001 | United States | 18 |
| NEWS002 | China | 5 |
| NEWS003 | United States | 18 |
| NEWS004 | India | 10 |
| NEWS005 | Dominican Republic | 7 |

Countries marked `mentioned_only` are not treated as affected countries.

## 5. Entity Handling Rules

- Explicit and inferred entities are maintained separately.
- Mentioned-only countries are not treated as affected.
- Company mentions are not automatically considered verified company impacts.
- Supporting evidence and verification information are preserved.
- Duplicate entities and duplicate evidence records are checked during validation.
- Evidence source fields are checked against approved values.
- Unsupported mineral and company relationships are not invented.
- Missing confidence and severity values remain explicitly missing.

## 6. Automated Testing

The automated test suite is maintained in:

- `tests/test_event_features.py`
- `tests/test_validate_events.py`

The suite contains 22 test cases.

**Event feature tests: 7**

- Feature counts.
- Evidence and mention indicators.
- Inferred entity counts.
- Mentioned-country handling.
- Missing confidence and severity.
- Missing entity categories.
- Verified company counts.

**Event validation tests: 15**

- Valid event structure.
- Blank article title and source.
- Invalid publication date and URL.
- Duplicate entity detection.
- Duplicate entity detection with whitespace and case differences.
- Duplicate evidence detection.
- Duplicate evidence detection with case and whitespace differences.
- Empty evidence text.
- Approved evidence source fields.
- Missing and unsupported evidence source fields.

**Latest result: 22/22 tests passed.**

The actual disruption event dataset validation also passed.

## 7. Graph Validation Results

### Graph Mapping Validation

Script: `src/validate_graph_mapping.py`

- Five event mappings checked.
- Affected-country mappings checked.
- Errors: 0.
- Result: Passed.

### Graph Edge Validation

Script: `src/validate_graph_edges.py`

- Expected relationships: 5.
- Actual relationships: 5.
- Missing relationships: 0.
- Unexpected relationships: 0.
- Errors: 0.
- Result: Passed.

These results validate the available graph mapping and exported edge data; they do not confirm live Neo4j ingestion.

## 8. Current Data Limitations

- Only five historical disruption events are available.
- NLP confidence is missing for all five events.
- Disruption severity is missing for all five events.
- Inferred entity lists are empty.
- Company impact verification is incomplete.
- The generated CSV contains event-level features, not a complete graph-wide feature matrix.
- Feature scaling has not been performed.
- Supervised training labels are not available in this NLP dataset.

The current dataset alone is not sufficient to train a reliable supervised delay-prediction GNN.

## 9. Requirements for Future GNN Integration

The following details need confirmation with the GNN developer:

1. Required node feature matrix format.
2. Feature dimensions and ordering.
3. Whether global or type-specific indices are expected.
4. Feature scaling and normalization method.
5. Prediction target and delay unit.
6. Training label source and format.
7. Missing-value handling strategy.
8. Expected prediction output schema.
9. Method of attaching event features to graph nodes.

## 10. Current Deliverables

**Source scripts**

- `src/validate_events.py`
- `src/normalize_events.py`
- `src/build_event_features.py`
- `src/validate_graph_mapping.py`
- `src/validate_graph_edges.py`

**Automated tests**

- `tests/test_event_features.py`
- `tests/test_validate_events.py`

**Generated outputs**

- `outputs/normalized_events.json`
- `outputs/event_features.csv`

**Graph reference inputs**

- `inputs/node_mapping.json`
- `inputs/graph_export_report.json`
- `inputs/graph_edges.csv`

**Documentation**

- `docs/WEEK_1_REVIEW.md`
- `docs/WEEK_2_REVIEW.md`
- `docs/WEEK_3_REVIEW.md`
- `docs/WEEK_4_REVIEW.md`
- `docs/nlp_gnn_handoff.md`

## 11. Integration Status

The NLP event-processing, normalization, feature-generation and graph validation stages have been implemented and validated locally.

The module provides structured event data and 13 event-level numerical features for future coordination with the graph and GNN modules.

Event validation includes duplicate entity checks, duplicate evidence checks and approved evidence source-field validation.

The latest automated test suite passed all 22 tests, and the actual disruption event dataset validation passed.

Live Neo4j ingestion, GNN model training, prediction generation and dashboard integration are not confirmed as completed by this module.

## 12. Future Development Tasks

- Expand the historical disruption event dataset.
- Improve company and port entity verification.
- Obtain evidence-based confidence and severity values.
- Confirm the GNN feature requirements.
- Prepare graph-aligned feature matrices after the feature contract is finalized.
- Coordinate downstream prediction integration.