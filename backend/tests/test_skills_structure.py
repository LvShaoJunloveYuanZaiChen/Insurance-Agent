from pathlib import Path


REQUIRED_FILES = [
    "AGENTS.md",
    "skills/backend-rules-skill/SKILL.md",
    "skills/backend-rules-skill/resources/rules_checklist.md",
    "skills/frontend-report-skill/SKILL.md",
    "skills/frontend-report-skill/resources/report_ui_checklist.md",
    "skills/eval-harness-skill/SKILL.md",
    "skills/eval-harness-skill/resources/harness_checklist.md",
]


def test_skills_structure_exists():
    root = Path(__file__).resolve().parents[2]
    missing = []
    for rel in REQUIRED_FILES:
        if not (root / rel).exists():
            missing.append(rel)

    assert not missing, f"缺少 skills 文件: {missing}"
