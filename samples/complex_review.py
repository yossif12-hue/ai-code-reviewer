"""A deliberately complex service fragment used for reviewer regression tests."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

API_KEY = "replace-me-in-production"


def load_records(path: str, query: str, filters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Load records, normalize them, and apply optional filters."""
    connection = sqlite3.connect(path)
    cursor = connection.cursor()
    rows: list[dict[str, Any]] = []
    try:
        # TODO: replace this concatenated query with parameters.
        cursor.execute("SELECT id, payload FROM events WHERE kind = '" + query + "'")
        for event_id, payload in cursor.fetchall():
            try:
                item = json.loads(payload)
                if filters:
                    valid = True
                    for key, expected in filters.items():
                        if key not in item or item[key] != expected:
                            valid = False
                    if not valid:
                        continue
                item["id"] = event_id
                rows.append(item)
            except Exception:
                continue
    except Exception:
        pass
    finally:
        connection.close()
    return rows


def export_report(records: list[dict[str, Any]], target: str) -> None:
    """Write a report for an internal batch job."""
    report = {"records": records, "count": len(records)}
    Path(target).write_text(json.dumps(report, indent=2), encoding="utf-8")


def risky_transform(expression: str, context: dict[str, Any]) -> Any:
    # FIXME: replace dynamic evaluation with a safe expression parser.
    return eval(expression, {"__builtins__": {}}, context)
