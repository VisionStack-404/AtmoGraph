# AtmoGraph – NLP Module Execution Guide

## 1. Overview

This guide explains how to execute and verify the NLP event-processing module developed for AtmoGraph.

The module includes event validation, event normalization, numerical feature generation and graph validation.

## 2. Requirements

- Python 3.13
- Pandas and NumPy where required by the project scripts
- Project repository cloned locally
- VS Code or another Python-supported editor

Run commands from the main project directory.

## 3. NLP Pipeline Execution

Execute the following scripts in sequence.

### Step 1: Validate Disruption Events

```powershell
python my_nlp_work/src/validate_events.py
```

Purpose:
- Check required event fields.
- Validate article information and publication dates.
- Detect duplicate entities and evidence records.
- Validate approved evidence source fields.

### Step 2: Normalize Events

```powershell
python my_nlp_work/src/normalize_events.py
```

Purpose:
- Clean text fields.
- Standardize disruption categories.
- Preserve entity and evidence information.

Output:

`my_nlp_work/outputs/normalized_events.json`

### Step 3: Generate Event Features

```powershell
python my_nlp_work/src/build_event_features.py
```

Purpose:
- Extract numerical features from normalized events.
- Generate event-level indicators and entity counts.

Output:

`my_nlp_work/outputs/event_features.csv`

The output contains 13 event-level numerical features.

## 4. Graph Validation

### Validate Graph Node Mapping

```powershell
python my_nlp_work/src/validate_graph_mapping.py
```

Checks event and affected-country mappings against the available graph node mapping.

### Validate Graph Edges

```powershell
python my_nlp_work/src/validate_graph_edges.py
```

Checks expected event-country relationships against the available graph edge data.

## 5. Run Automated Tests

Execute the complete test suite:

```powershell
python -m unittest discover -s my_nlp_work/tests -v
```

The current test suite contains 22 test cases covering event validation and feature generation.

Latest recorded result: 22/22 tests passed.

## 6. Generated Outputs

| File | Description |
|---|---|
| `outputs/normalized_events.json` | Cleaned and normalized disruption events |
| `outputs/event_features.csv` | Numerical event-level features |

## 7. Important Notes

- The current dataset contains five disruption events.
- Missing confidence and severity values should not be replaced with unsupported values.
- Mentioned-only countries should not be treated as affected countries.
- Company mentions should not automatically be treated as verified impacts.
- Graph validation uses the available exported mapping and edge data.
- Successful local validation does not confirm live Neo4j ingestion.
- GNN training and prediction integration remain separate pending tasks.

## 8. Current Integration Status

The NLP module provides validated event data, normalized JSON outputs, numerical event features and graph validation utilities.

Further integration requires coordination with the graph and GNN developers to finalize the graph feature format, training labels and prediction output requirements.