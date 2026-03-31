"""OCR Provider Registry。"""

from __future__ import annotations

from app.core.settings import Settings
from app.services.ocr_providers.base import OcrProvider
from app.services.ocr_providers.stub_provider import StubOcrProvider


class OcrProviderRegistry:
    """根据 settings 返回 OCR provider。

    当前仅提供 stub，后续可按 provider 名扩展真实实现。
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def get_provider(self) -> OcrProvider:
        # TODO(stage-10): 增加 paddle_ocr / tesseract / 云 OCR provider。
        _ = self.settings.ocr_provider
        return StubOcrProvider()
