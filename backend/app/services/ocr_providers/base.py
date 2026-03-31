"""OCR Provider 基础抽象。

和 LLM provider 一样，OCR 也需要标准接口，避免上层被供应商 SDK 绑定。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(slots=True)
class OcrPageResult:
    """OCR 识别结果（单页）。"""

    page_number: int
    text: str


class OcrProvider(Protocol):
    """OCR provider 协议。"""

    provider_name: str

    def extract(self, image_path: str) -> tuple[list[OcrPageResult], list[str]]:
        ...
