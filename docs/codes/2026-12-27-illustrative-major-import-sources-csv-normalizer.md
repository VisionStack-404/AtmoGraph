# Illustrative Major Import Sources CSV Normalizer

> **Classification:** Illustrative Example — Not Production Code  
> **Date:** 2026-12-27  
> **Repository:** VisionStack-404/AtmoGraph

## Purpose

Demonstrates a minimal, standard-library Python helper for reading `graph_engineering/data/processed/USGS_MCS_2026_Filtered/MCS2026_Fig3_Major_Import_Sources.csv`, stripping whitespace, normalizing column keys, and grouping major import source countries by commodity.

## Illustrative Example — Not Production Code

```python
from collections import defaultdict
import csv
from pathlib import Path


def load_import_sources(csv_path: Path) -> dict[str, list[dict[str, str]]]:
    """Load and group major import source rows by commodity.

    Note: Column names are normalized to lowercase with underscores.
    Inspect the actual CSV headers before using in a real pipeline.
    """
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)

    with csv_path.open(mode="r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for raw_row in reader:
            row = {
                key.strip().lower().replace(" ", "_"): (value or "").strip()
                for key, value in raw_row.items()
                if key is not None
            }
            commodity = row.get("commodity") or row.get("mineral") or "unknown"
            if commodity and any(row.values()):
                grouped[commodity].append(row)

    return dict(grouped)


if __name__ == "__main__":
    target = Path(
        "graph_engineering/data/processed/USGS_MCS_2026_Filtered/"
        "MCS2026_Fig3_Major_Import_Sources.csv"
    )
    if not target.exists():
        raise FileNotFoundError(f"Dataset not found: {target}")

    sources_by_commodity = load_import_sources(target)
    for commodity, rows in list(sources_by_commodity.items())[:5]:
        print(f"{commodity}: {len(rows)} row(s)")
```

## Notes

- Uses only the Python standard library (`collections`, `csv`, `pathlib`).
- Verify the exact header names in `MCS2026_Fig3_Major_Import_Sources.csv` before mapping fields to graph nodes or Cypher parameters.
- This snippet is standalone documentation only and does not modify repository data or graph loaders.
