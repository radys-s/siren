"""Report building for reportkit."""

from __future__ import annotations

from collections.abc import Iterable, Mapping


def summarize(rows: Iterable[Mapping[str, object]], key: str) -> dict[object, int]:
    """Count how many rows fall into each distinct value of ``key``."""
    counts: dict[object, int] = {}
    for row in rows:
        value = row.get(key)
        counts[value] = counts.get(value, 0) + 1
    return counts
