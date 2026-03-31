from __future__ import annotations

from copy import deepcopy
from typing import Any


class InMemoryCaseStore:
    """In-memory case snapshot storage for phase-2 API workflows.

    TODO(stage-3): replace with persistent repository layer.
    """

    def __init__(self) -> None:
        self._data: dict[str, dict[str, Any]] = {}

    def upsert(self, case_id: str, patch: dict[str, Any]) -> dict[str, Any]:
        """Merge patch into existing case snapshot."""

        existing = self._data.get(case_id, {})
        existing.update(patch)
        self._data[case_id] = existing
        return deepcopy(existing)

    def get(self, case_id: str) -> dict[str, Any] | None:
        """Fetch case snapshot by id."""

        item = self._data.get(case_id)
        return deepcopy(item) if item is not None else None


case_store = InMemoryCaseStore()
