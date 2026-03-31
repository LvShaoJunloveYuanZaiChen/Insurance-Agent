"""OCR Stub Provider。

当前阶段：
- 返回空识别结果
- 给出明确 warning

这样可以保证 real mode 可运行，同时诚实表达“OCR 尚未真实完成”。
"""

from __future__ import annotations

from app.services.ocr_providers.base import OcrPageResult


class StubOcrProvider:
    """默认 OCR stub。"""

    provider_name = "stub_ocr"

    def extract(self, image_path: str) -> tuple[list[OcrPageResult], list[str]]:
        return [], [f"ocr_provider_stub_in_use:{image_path}"]
