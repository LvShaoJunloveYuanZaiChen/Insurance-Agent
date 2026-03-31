import importlib.util
import sys
from pathlib import Path


def _load_harness_module():
    root = Path(__file__).resolve().parents[2]
    module_path = root / "harness" / "runner.py"
    spec = importlib.util.spec_from_file_location("harness_runner", module_path)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None

    # dataclass 在某些 Python 版本下会通过 sys.modules 查找模块上下文。
    # 这里提前注册，避免通过 spec 动态加载时出现 NoneType 错误。
    sys.modules["harness_runner"] = mod

    spec.loader.exec_module(mod)
    return mod


def test_harness_runner_executes_and_returns_summary():
    mod = _load_harness_module()

    summary = mod.run_harness("harness/regression_cases.yaml")
    assert "total" in summary
    assert "passed" in summary
    assert "failed" in summary
    assert summary["total"] >= 5

    root = Path(__file__).resolve().parents[2]
    output_file = root / "harness" / "output" / "latest_result.json"
    assert output_file.exists()
