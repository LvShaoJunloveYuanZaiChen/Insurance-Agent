from pathlib import Path
from uuid import uuid4

from app.services.execution_store import ExecutionStore


def test_execution_store_save_get_and_list_recent():
    temp_dir = Path(__file__).resolve().parent / ".tmp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    db_path = temp_dir / f"executions-{uuid4()}.sqlite3"
    store = ExecutionStore(db_path=db_path)

    store.save(
        execution_id="exec-1",
        thread_id="thread-1",
        case_id="case-1",
        mode="mock",
        status="running",
        state={"status": "running"},
    )
    store.save(
        execution_id="exec-2",
        thread_id="thread-2",
        case_id="case-2",
        mode="real",
        status="completed",
        state={"status": "completed"},
    )

    one = store.get("exec-1")
    assert one is not None
    assert one["thread_id"] == "thread-1"

    recent = store.list_recent(limit=5)
    assert len(recent) == 2
    assert {item["execution_id"] for item in recent} == {"exec-1", "exec-2"}
