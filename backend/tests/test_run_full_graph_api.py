import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


def _load_fixture(name: str) -> dict:
    fixture_path = Path(__file__).resolve().parents[2] / "fixtures" / "mock_cases" / name
    return json.loads(fixture_path.read_text(encoding="utf-8-sig"))


def test_run_full_graph_integration_mock_mode():
    client = TestClient(app)
    payload = _load_fixture("wealth_case.json")

    response = client.post("/api/run-full-graph?mode=mock", json=payload)
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "completed"
    assert body["execution_id"]
    assert body["thread_id"]
    assert body["extraction_mode"] == "mock"


def test_run_full_graph_integration_real_mode():
    client = TestClient(app)
    payload = _load_fixture("wealth_case.json")

    response = client.post("/api/run-full-graph?mode=real", json=payload)
    assert response.status_code == 200

    body = response.json()
    assert body["status"] in {"completed", "human_review_required"}
    assert body["execution_id"]
    assert body["extraction_mode"] == "real"


def test_execution_query_and_review_request_submit_resume_flow():
    client = TestClient(app)

    # Build a payload likely to trigger review in real mode.
    payload = {
        "case_id": "case-review-001",
        "user_id": "review-user",
        "documents": [
            {
                "document_id": "doc-review-1",
                "filename": "unknown_source.bin",
                "mime_type": "application/octet-stream",
                "content_text": None,
                "source_kind": "upload",
            }
        ],
    }

    run_resp = client.post("/api/run-full-graph?mode=real", json=payload)
    assert run_resp.status_code == 200
    run_body = run_resp.json()
    execution_id = run_body["execution_id"]
    assert execution_id

    # Query execution snapshot.
    q_resp = client.get(f"/api/executions/{execution_id}")
    assert q_resp.status_code == 200

    # Explicitly request review (idempotent for already-pending case).
    req_resp = client.post(
        "/api/review/request",
        json={
            "execution_id": execution_id,
            "reason": "manual_check_required",
            "requested_by": "qa",
        },
    )
    assert req_resp.status_code == 200
    assert req_resp.json()["state"]["review_payload"]["status"] == "pending"

    # Submit review approval and an override for normalized input.
    submit_resp = client.post(
        "/api/review/submit",
        json={
            "execution_id": execution_id,
            "reviewer": "qa_reviewer",
            "decision": "approved",
            "notes": "approved in test",
            "field_overrides": {
                "normalized_input": {
                    "product": {
                        "name": {"value": "Manual Override Product"}
                    }
                }
            },
        },
    )
    assert submit_resp.status_code == 200
    assert submit_resp.json()["state"]["review_payload"]["status"] == "approved"

    # Resume and expect graph to continue.
    resume_resp = client.post("/api/review/resume", json={"execution_id": execution_id})
    assert resume_resp.status_code == 200
    resumed = resume_resp.json()
    assert resumed["status"] in {"completed", "human_review_required", "rules_executed", "report_aggregated"}

    case_resp = client.get(f"/api/case/{payload['case_id']}")
    assert case_resp.status_code == 200
    case_data = case_resp.json()["data"]
    assert "graph_state" in case_data
    # resume path should keep top-level snapshots aligned with graph state for debugging.
    assert "normalized_input" in case_data
    assert "rule_results" in case_data


def test_run_demo_case_endpoint():
    client = TestClient(app)

    response = client.get("/api/demo-cases")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) >= 6

    run_response = client.post("/api/run-demo-case", json={"case_key": "auto"})
    assert run_response.status_code == 200
    body = run_response.json()
    assert body["status"] == "completed"
    assert body["case_key"] == "auto"
    assert "R0_AUTO_TPL_LOW_LIMIT" in body["expected_rule_ids"]


def test_run_full_graph_uses_uploaded_real_files_when_documents_empty():
    client = TestClient(app)
    case_id = "case-real-upload-001"

    upload_response = client.post(
        "/api/upload-real-files",
        data={"case_id": case_id},
        files={"files": ("sample.txt", b"annual premium 2000\nsum assured 500000", "text/plain")},
    )
    assert upload_response.status_code == 200
    upload_body = upload_response.json()
    assert upload_body["documents_count"] == 1

    run_response = client.post(
        "/api/run-full-graph?mode=real",
        json={
            "case_id": case_id,
            "documents": [],
        },
    )
    assert run_response.status_code == 200
    run_body = run_response.json()
    assert run_body["extraction_mode"] == "real"

    case_response = client.get(f"/api/case/{case_id}")
    assert case_response.status_code == 200
    case_body = case_response.json()
    assert case_body["data"]["extraction_mode"] == "real"
    assert len(case_body["data"]["documents"]) == 1
    assert case_body["data"]["documents"][0]["local_path"]
