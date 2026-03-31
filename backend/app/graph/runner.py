from __future__ import annotations

from copy import deepcopy
from typing import Any
from uuid import uuid4

from app.core.settings import get_settings
from app.graph.builder import build_workflow_graph
from app.graph.state import build_initial_state
from app.schemas.case import CaseCreateRequest
from app.schemas.document import ExtractionMode
from app.services.execution_store import execution_store

try:
    from langgraph.checkpoint.memory import InMemorySaver
except Exception:  # pragma: no cover - compatibility fallback
    from langgraph.checkpoint.memory import MemorySaver as InMemorySaver  # type: ignore


class GraphRunner:
    """LangGraph runner with execution persistence and resume support.

    This runner keeps workflow deterministic while enabling:
    - execution/thread identifiers
    - checkpoint-aware graph compilation
    - persistent state snapshots for resume and observability
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self._checkpointer = InMemorySaver()
        self._graph = build_workflow_graph(checkpointer=self._checkpointer)

    def run_case(
        self,
        payload: CaseCreateRequest,
        *,
        extraction_mode: ExtractionMode = ExtractionMode.mock,
        execution_id: str | None = None,
        thread_id: str | None = None,
        resume_from: str = "ingest_documents",
        initial_state_patch: dict[str, Any] | None = None,
    ) -> dict:
        """Run one insurance review case through the workflow graph."""

        eid = execution_id or str(uuid4())
        tid = thread_id or eid

        state = build_initial_state(
            case_id=payload.case_id,
            user_id=payload.user_id,
            documents=payload.documents,
            extraction_mode=extraction_mode,
            execution_id=eid,
            thread_id=tid,
            resume_from=resume_from,
        )
        if initial_state_patch:
            state.update(deepcopy(initial_state_patch))

        execution_store.save(
            execution_id=eid,
            thread_id=tid,
            case_id=payload.case_id,
            mode=extraction_mode.value,
            status="running",
            state=state,
        )

        result = self._graph.invoke(
            state,
            config={
                "configurable": {
                    "thread_id": tid,
                }
            },
        )

        result["execution_id"] = eid
        result["thread_id"] = tid
        result["extraction_mode"] = extraction_mode.value

        execution_store.save(
            execution_id=eid,
            thread_id=tid,
            case_id=payload.case_id,
            mode=extraction_mode.value,
            status=result.get("status", "unknown"),
            state=result,
        )
        return result

    def resume_execution(self, execution_id: str) -> dict:
        """Resume one persisted execution after review submit or material patch."""

        snapshot = execution_store.get(execution_id)
        if snapshot is None:
            raise KeyError(f"execution_not_found:{execution_id}")

        state = snapshot["state"]
        review_payload = state.get("review_payload", {}) or {}

        if review_payload.get("status") in {"approved", "confirmed"}:
            state["needs_human_review"] = False
            state["resume_from"] = "compute_derived_features"
        else:
            state["needs_human_review"] = True
            state["resume_from"] = "human_review"

        execution_store.save(
            execution_id=snapshot["execution_id"],
            thread_id=snapshot["thread_id"],
            case_id=snapshot["case_id"],
            mode=snapshot["mode"],
            status="resuming",
            state=state,
        )

        result = self._graph.invoke(
            state,
            config={
                "configurable": {
                    "thread_id": snapshot["thread_id"],
                }
            },
        )

        result["execution_id"] = snapshot["execution_id"]
        result["thread_id"] = snapshot["thread_id"]
        result["extraction_mode"] = snapshot["mode"]

        execution_store.save(
            execution_id=snapshot["execution_id"],
            thread_id=snapshot["thread_id"],
            case_id=snapshot["case_id"],
            mode=snapshot["mode"],
            status=result.get("status", "unknown"),
            state=result,
        )
        return result


# Module-level singleton.
graph_runner = GraphRunner()
