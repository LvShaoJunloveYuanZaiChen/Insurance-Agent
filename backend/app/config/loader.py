from pathlib import Path
from typing import Any

import yaml


class YamlConfigLoader:
    """Utility to load YAML configuration files.

    Config files are intentionally externalized under project-level `config/`.
    This keeps business rules and prompts editable without changing Python code.
    """

    def __init__(self, root: Path) -> None:
        self.root = root

    def load_yaml(self, relative_path: str) -> dict[str, Any]:
        """Load one YAML file by relative path from configured root."""

        file_path = self.root / relative_path
        if not file_path.exists():
            return {}
        with file_path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        if not isinstance(data, dict):
            return {"_raw": data}
        return data
