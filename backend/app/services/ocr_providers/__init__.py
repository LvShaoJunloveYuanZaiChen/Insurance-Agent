"""OCR providers 包导出。"""

from app.services.ocr_providers.base import OcrPageResult, OcrProvider
from app.services.ocr_providers.registry import OcrProviderRegistry
from app.services.ocr_providers.stub_provider import StubOcrProvider

__all__ = [
    "OcrPageResult",
    "OcrProvider",
    "StubOcrProvider",
    "OcrProviderRegistry",
]
