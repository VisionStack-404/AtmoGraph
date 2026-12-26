# Illustrative Cypher Schema Runner Snippet

**Classification:** Illustrative Example — Not Production Code
**Date:** 2026-12-26
**Repository:** VisionStack-404/AtmoGraph

## Overview

This snippet illustrates a minimal Python helper for reading `graph_engineering/cypher/schema.cypher` and splitting it into individual semicolon-delimited statements for execution against a graph database session. It is intended only as a conceptual reference alongside the repository's `graph_engineering/cypher/` directory.

## Code Example

```python
"""Illustrative Example — Not Production Code.

Demonstrates loading and splitting Cypher statements from a local file
before passing them to a driver session.
"""

from pathlib import Path
from typing import List


def load_cypher_statements(file_path: Path) -> List[str]:
    """Read a .cypher file and return non-empty statements."""
    raw_text = file_path.read_text(encoding="utf-8")
    statements: List[str] = []

    for chunk in raw_text.split(";"):
        lines = [
            line for line in chunk.splitlines()
            if not line.strip().startswith("//")
        ]
        statement = "\n".join(lines).strip()
        if statement:
            statements.append(statement)

    return statements


if __name__ == "__main__":
    schema_path = Path("graph_engineering/cypher/schema.cypher")
    if schema_path.exists():
        for idx, stmt in enumerate(load_cypher_statements(schema_path), start=1):
            print(f"--- Statement {idx} ---")
            print(stmt)
    else:
        print(f"File not found: {schema_path}")
```

## Notes

- **Limitations:** Simple splitting on `;` does not handle semicolons inside string literals or block comments (`/* ... */`).
- **Usage:** Pair with an actual database driver session and transaction error handling before any real deployment.
