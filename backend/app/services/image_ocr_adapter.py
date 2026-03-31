from __future__ import annotations

from app.core.settings import get_settings
from app.services.ocr_providers.base import OcrPageResult
from app.services.ocr_providers.registry import OcrProviderRegistry


class ImageOcrAdapterService:
    """图片 OCR 适配层。

    为什么还需要这层：
    - 文档解析器只关心“给我文本”，不关心 OCR 厂商。
    - 这层把 provider 选择和调用细节封装掉，减少上层耦合。

    当前阶段：
    - 默认走 stub provider（可运行、可测试）。
    - 真实 provider 接入位已预留在 registry。
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    def extract_text_from_image(self, image_path: str) -> tuple[list[OcrPageResult], list[str]]:
        registry = OcrProviderRegistry(settings=self.settings)
        provider = registry.get_provider()
        return provider.extract(image_path)


image_ocr_adapter_service = ImageOcrAdapterService()
