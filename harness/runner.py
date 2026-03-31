"""回归评测 Harness Runner。

这个脚本的定位不是替代 pytest，而是提供“业务回归视角”的统一运行入口。

它会做什么：
1. 读取 case-driven 配置（YAML）。
2. 逐个执行 API 场景（mock / real / review / demo）。
3. 汇总每个场景的通过与失败、命中规则差异、关键字段差异。
4. 输出人类可读文本 + JSON 结果文件，方便持续集成或手工回归。

为什么要有它：
- pytest 更适合单元断言。
- harness 更适合“产品链路是否还正常”的集成回归。
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from fastapi.testclient import TestClient

# 让脚本在“项目根目录直接执行”时，也能找到 backend/app 包。
PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.main import app


@dataclass(slots=True)
class CaseResult:
    case_id: str
    passed: bool
    message: str
    details: dict[str, Any]


def _load_fixture_payload(root: Path, fixture_name: str) -> dict[str, Any]:
    fixture = root / "fixtures" / "mock_cases" / fixture_name
    # 兼容历史 fixture 编码差异：优先 utf-8，其次 gb18030。
    try:
        return json.loads(fixture.read_text(encoding="utf-8-sig"))
    except UnicodeDecodeError:
        return json.loads(fixture.read_text(encoding="gb18030"))


def _extract_hit_rule_ids(report: dict[str, Any]) -> set[str]:
    items = report.get("rule_results", []) or []
    return {item.get("rule_id") for item in items if item.get("status") == "hit"}


def _assert_expected_rules(hit_rules: set[str], expected_rules: list[str]) -> tuple[bool, str]:
    missing = [item for item in expected_rules if item not in hit_rules]
    if missing:
        return False, f"缺少预期命中规则: {missing}"
    return True, "规则命中检查通过"


def _run_graph_case(client: TestClient, root: Path, case_cfg: dict[str, Any]) -> CaseResult:
    payload = _load_fixture_payload(root, case_cfg["fixture"])
    mode = case_cfg.get("mode", "mock")

    response = client.post(f"/api/run-full-graph?mode={mode}", json=payload)
    if response.status_code != 200:
        return CaseResult(
            case_id=case_cfg["id"],
            passed=False,
            message=f"接口失败: {response.status_code}",
            details={"body": response.text},
        )

    body = response.json()
    status = body.get("status")
    expected_status = case_cfg.get("expected_status", ["completed"])
    if status not in expected_status:
        return CaseResult(
            case_id=case_cfg["id"],
            passed=False,
            message=f"状态不符合预期: {status}",
            details={"expected_status": expected_status, "actual_status": status},
        )

    report = body.get("report", {})
    hit_rules = _extract_hit_rule_ids(report)
    expected_rules = case_cfg.get("expected_hit_rules", [])
    rules_ok, rule_msg = _assert_expected_rules(hit_rules, expected_rules)

    # 可选：关键字段回归。
    key_fields = case_cfg.get("expected_report_fields", [])
    missing_fields: list[str] = []
    for path in key_fields:
        current: Any = report
        for part in path.split("."):
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                missing_fields.append(path)
                break

    if missing_fields:
        return CaseResult(
            case_id=case_cfg["id"],
            passed=False,
            message=f"报告缺少关键字段: {missing_fields}",
            details={"missing_fields": missing_fields, "status": status, "hit_rules": sorted(hit_rules)},
        )

    if not rules_ok:
        return CaseResult(
            case_id=case_cfg["id"],
            passed=False,
            message=rule_msg,
            details={"status": status, "hit_rules": sorted(hit_rules), "expected_hit_rules": expected_rules},
        )

    return CaseResult(
        case_id=case_cfg["id"],
        passed=True,
        message="通过",
        details={
            "status": status,
            "execution_id": body.get("execution_id"),
            "mode": body.get("extraction_mode"),
            "hit_rules": sorted(hit_rules),
        },
    )


def _run_review_case(client: TestClient, root: Path, case_cfg: dict[str, Any]) -> CaseResult:
    payload = _load_fixture_payload(root, case_cfg["fixture"])

    # 1) 先用 real mode 跑一次，拿 execution_id。
    run_resp = client.post("/api/run-full-graph?mode=real", json=payload)
    if run_resp.status_code != 200:
        return CaseResult(case_id=case_cfg["id"], passed=False, message="real mode 运行失败", details={"body": run_resp.text})

    run_body = run_resp.json()
    execution_id = run_body.get("execution_id")
    if not execution_id:
        return CaseResult(case_id=case_cfg["id"], passed=False, message="缺少 execution_id", details=run_body)

    # 2) 请求 review。
    req_resp = client.post("/api/review/request", json={"execution_id": execution_id, "reason": "harness_review"})
    if req_resp.status_code != 200:
        return CaseResult(case_id=case_cfg["id"], passed=False, message="review/request 失败", details={"body": req_resp.text})

    # 3) 提交 review 通过。
    submit_resp = client.post(
        "/api/review/submit",
        json={
            "execution_id": execution_id,
            "reviewer": "harness",
            "decision": "approved",
            "notes": "harness_auto_approval",
            "field_overrides": case_cfg.get("field_overrides", {}),
        },
    )
    if submit_resp.status_code != 200:
        return CaseResult(case_id=case_cfg["id"], passed=False, message="review/submit 失败", details={"body": submit_resp.text})

    # 4) resume。
    resume_resp = client.post("/api/review/resume", json={"execution_id": execution_id})
    if resume_resp.status_code != 200:
        return CaseResult(case_id=case_cfg["id"], passed=False, message="review/resume 失败", details={"body": resume_resp.text})

    status = resume_resp.json().get("status")
    return CaseResult(
        case_id=case_cfg["id"],
        passed=True,
        message="通过",
        details={"execution_id": execution_id, "final_status": status},
    )


def run_harness(config_path: str = "harness/regression_cases.yaml") -> dict[str, Any]:
    root = PROJECT_ROOT
    config_file = root / config_path
    config = yaml.safe_load(config_file.read_text(encoding="utf-8"))

    client = TestClient(app)
    case_results: list[CaseResult] = []

    for case_cfg in config.get("cases", []):
        case_type = case_cfg.get("type", "graph")
        if case_type == "review":
            result = _run_review_case(client, root, case_cfg)
        else:
            result = _run_graph_case(client, root, case_cfg)
        case_results.append(result)

    passed_count = sum(1 for item in case_results if item.passed)
    total = len(case_results)

    summary = {
        "total": total,
        "passed": passed_count,
        "failed": total - passed_count,
        "cases": [
            {
                "case_id": item.case_id,
                "passed": item.passed,
                "message": item.message,
                "details": item.details,
            }
            for item in case_results
        ],
    }

    output_dir = root / "harness" / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "latest_result.json"
    output_file.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    return summary


def _print_summary(summary: dict[str, Any]) -> None:
    print("=" * 72)
    print("保险验单 Harness 回归结果")
    print("=" * 72)
    print(f"总用例: {summary['total']} | 通过: {summary['passed']} | 失败: {summary['failed']}")
    print("-" * 72)
    for item in summary["cases"]:
        mark = "PASS" if item["passed"] else "FAIL"
        print(f"[{mark}] {item['case_id']} -> {item['message']}")
    print("-" * 72)
    print("详细结果文件: harness/output/latest_result.json")


def main() -> None:
    summary = run_harness()
    _print_summary(summary)


if __name__ == "__main__":
    main()
