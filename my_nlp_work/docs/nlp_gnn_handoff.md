# NLP-to-GNN Integration Handoff

## 1. Project Overview

Project: AtmoGraph - Supply Chain Ripple Effect Predictor

Module: NLP Event Processing and Feature Preparation

Owner: Srushti

Purpose:
Extract supply-chain disruption information from news articles,
validate and normalize event records, and prepare event-level
features for integration with the Graph Neural Network.

## 2. Input Dataset

Original input:
graph_engineering/data/processed/nlp_events/disruption_events.json

Number of events: 5

Input format: JSON

Each event contains:
- event_id
- article_id
- article_title
- source
- article_url
- publication_date
- disruption_type
- explicit_entities
- inferred_entities
- nlp_confidence
- disruption_severity
- evidence_summary
- entity_verification_status

## 3. NLP Processing Pipeline

The current pipeline contains three scripts:

1. validate_events.py
   - Checks required fields.
   - Checks duplicate event IDs.
   - Checks publication dates.
   - Checks entity record structures.
   - Reports missing confidence and severity.

2. normalize_events.py
   - Standardizes disruption category names.
   - Cleans text fields.
   - Preserves explicit and inferred entities.
   - Preserves evidence and verification information.
   - Writes a separate normalized JSON file.

3. build_event_features.py
   - Extracts event-level numerical features.
   - Generates a CSV file.
   - Preserves original event IDs.

## 4. Generated Feature Dataset

Output:
my_nlp_work/outputs/event_features.csv

Current columns:

| Feature | Description |
|---|---|
| event_id | Original disruption event ID |
| publication_year | Year from publication date |
| disruption_type_count | Number of disruption categories |
| affected_country_count | Eligible countries marked affected |
| mentioned_country_count | Countries marked mentioned_only |
| port_count | Number of extracted port/facility mentions |
| company_mention_count | Number of extracted company/organisation mentions |

These are descriptive event-level features.
They are not delay predictions or verified severity measurements.

## 5. Graph Node Mapping

Reference file:
graph_engineering/data/exports/gnn_handoff/node_mapping.json

Source branch inspected:
upstream/Sanju

Total graph nodes: 52

Node distribution:
- Country: 19
- DisruptionEvent: 5
- ImportSourceRecord: 23
- Mineral: 5

### Event mapping

| Event ID | Global index | DisruptionEvent type index |
|---|---:|---:|
| DISRUPTION_NEWS001 | 19 | 0 |
| DISRUPTION_NEWS002 | 20 | 1 |
| DISRUPTION_NEWS003 | 21 | 2 |
| DISRUPTION_NEWS004 | 22 | 3 |
| DISRUPTION_NEWS005 | 23 | 4 |

Global indices refer to the complete graph.
Type-specific indices refer only to the DisruptionEvent category.

### Affected-country mapping

| Event ID | Country | Country global index |
|---|---|---:|
| DISRUPTION_NEWS001 | United States | 18 |
| DISRUPTION_NEWS002 | China | 5 |
| DISRUPTION_NEWS003 | United States | 18 |
| DISRUPTION_NEWS004 | India | 10 |
| DISRUPTION_NEWS005 | Dominican Republic | 7 |

NEWS002 also mentions Australia, whose global index is 1.
Its impact status is mentioned_only, not affected.

## 6. Entity Handling Rules

1. Explicit and inferred entities must remain separate.
2. A country marked affected is not automatically eligible unless its relationship_eligible flag is true.
3. mentioned_only countries must not be treated as affected.
4. Company mentions must not be treated as verified company impacts.
5. Company records currently indicate pending full article verification.
6. Entity evidence and verification information must be retained.
7. Empty mineral entity lists must not be filled with invented associations.

## 7. Current Data Limitations

- Only five disruption events are currently available.
- NLP confidence is missing for all five events.
- Disruption severity is missing for all five events.
- All inferred entity lists are empty.
- All explicit mineral entity lists are empty.
- Company relationships require further verification.
- The current feature CSV contains event-level features only.
- Numerical feature scaling has not yet been performed.
- No supervised training labels are available in this NLP dataset.

The current dataset is not sufficient by itself to train a reliable
supervised delay-prediction GNN.

## 8. Requirements for GNN Integration

The following details must be confirmed with the GNN developer:

1. Required node feature matrix format.
2. Required feature dimensions and ordering.
3. Whether global indices or type-specific indices are expected.
4. Feature normalization and scaling method.
5. Prediction target and unit of delay.
6. Training label source and format.
7. Expected prediction output schema.
8. How event-level features will be attached to graph nodes.
9. How missing values should be handled.

## 9. Expected Integration Workflow

Original NLP JSON
        |
        v
Event Validation
        |
        v
Event Normalization
        |
        v
Event Feature Generation
        |
        v
Graph Node ID Mapping
        |
        v
GNN Input Preparation
        |
        v
GNN Prediction
        |
        v
Prediction Output for Dashboard

The GNN input and prediction stages require coordination
with the graph and ML developers.

## 10. Current Deliverables

- validate_events.py
- normalize_events.py
- build_event_features.py
- test_event_features.py
- normalized_events.json
- event_features.csv
- This integration handoff document

## 11. Testing Status

Event validation:
- 5 events checked.
- 5 unique event IDs.
- 0 structural errors.
- 10 warnings for missing confidence and severity.

Feature generation:
- 5 event records generated.
- 7 CSV columns.
- 5 unique event IDs.

Automated tests:
- 3 tests passed.
- 0 test failures.

## 12. Next Development Tasks

- Add graph mapping validation.
- Expand automated test coverage.
- Confirm GNN feature contract with Varun.
- Prepare graph-aligned event feature inputs.
- Coordinate prediction output integration.
