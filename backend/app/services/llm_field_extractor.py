from __future__ import annotations

from app.core.settings import get_settings
from app.schemas.document import ClassifiedDocument, ParsedDocumentChunk
from app.services.llm_providers.base import LlmExtractionOutput
from app.services.llm_providers.registry import LlmProviderRegistry


class LlmFieldExtractorService:
    """字段抽取服务（provider 路由层）。

    设计定位：
    - 这个服务只负责“挑选 provider 并调用”。
    - 真正的抽取逻辑在 provider 内部实现。

    输入：
    - chunks: 文档文本分块
    - classified_documents: 文档分类结果
    - provider_name: 可选，允许请求时临时覆盖 settings 默认 provider

    输出：
    - LlmExtractionOutput（统一结构）
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    def extract(
        self,
        *,
        chunks: list[ParsedDocumentChunk],
        classified_documents: list[ClassifiedDocument],
        provider_name: str | None = None,
    ) -> LlmExtractionOutput:
        # 1) 优先使用调用方显式传入 provider_name。
        # 2) 否则使用系统配置中的默认 provider。
        selected_provider_name = (provider_name or self.settings.llm_provider).strip()

        # 通过 registry 根据配置创建 provider 实例。
        registry = LlmProviderRegistry(settings=self.settings)
        provider = registry.get_provider() if provider_name is None else registry.get_provider_by_name(selected_provider_name)

        return provider.extract(chunks=chunks, classified_documents=classified_documents)


llm_field_extractor_service = LlmFieldExtractorService()
