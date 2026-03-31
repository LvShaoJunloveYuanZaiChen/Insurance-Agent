from fastapi.testclient import TestClient

from app.main import app


def test_mcp_tools_list_and_call_list_demo_cases():
    client = TestClient(app)

    list_resp = client.get("/api/mcp/tools")
    assert list_resp.status_code == 200
    tools = list_resp.json()
    names = {item["name"] for item in tools}
    assert "run_policy_review" in names
    assert "get_execution_status" in names

    call_resp = client.post(
        "/api/mcp/tools/call",
        json={"tool_name": "list_demo_cases", "args": {}},
    )
    assert call_resp.status_code == 200
    body = call_resp.json()
    assert body["ok"] is True
    assert body["data"]["items"]


def test_mcp_tool_unknown_tool():
    client = TestClient(app)

    resp = client.post(
        "/api/mcp/tools/call",
        json={"tool_name": "unknown_tool", "args": {}},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["ok"] is False
    assert body["error"].startswith("unknown_tool:")
