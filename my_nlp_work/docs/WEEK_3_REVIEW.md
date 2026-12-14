# WEEK 3 – NLP EVENT VALIDATION, NORMALIZATION AND FEATURE PREPARATION

During Week 3, I focused on improving the quality of structured NLP events and preparing numerical features for graph-based processing.

### Work Completed

- Reviewed the five structured disruption events generated from historical news articles.
- Developed `validate_events.py` to check required fields, event IDs, publication dates, URLs and entity structures.
- Implemented validation for country impact status, relationship eligibility and supporting evidence.
- Added duplicate event ID and duplicate entity detection.
- Improved entity normalization using case-insensitive and whitespace-aware comparison.
- Added duplicate evidence detection to prevent repeated evidence records.
- Introduced an approved evidence source-field allowlist.
- Improved validation error messages to identify the affected event and entity.
- Developed `normalize_events.py` to clean text fields and standardise disruption categories.
- Preserved explicit and inferred entities, evidence and verification information during normalization.
- Generated `normalized_events.json`.
- Developed `build_event_features.py` to extract numerical features from normalized events.
- Generated 13 event-level features, including publication year, disruption type count, affected country count, mentioned country count, port count and company mention count.
- Added evidence indicators, verified company count, missing confidence and severity indicators, and inferred entity count.
- Generated `event_features.csv`.
- Created and expanded automated unit tests for event validation and feature generation.
- Preserved missing confidence and severity values instead of assigning unsupported scores.

### Verification Results

- All 22 automated unit tests passed.
- Actual disruption event dataset validation passed.
- Five structured events were processed.
- Thirteen numerical event-level features were generated.

### Outcome

Successfully improved the NLP event validation, normalization and feature-generation pipeline. The resulting structured JSON and CSV outputs provide a foundation for graph mapping and downstream GNN integration. Live Neo4j ingestion and GNN prediction integration remain separate pending tasks.