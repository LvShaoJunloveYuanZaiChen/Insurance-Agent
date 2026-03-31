"""OpenAI Compatible Provider（骨架）。

这个 provider 的作用是给“真实接入”准备好参数和调用位。
当前阶段我们不会伪造“已经真实连通”，因此默认返回 stub 警告。

后续接入点：
- _call_remote_api 方法里替换为真实 HTTP 请求（例如 OpenAI Responses API 或兼容 API）。
- 增加更严格的输出 schema 约束和重试策略。
"""

from __future__ import annotations

from dataclasses import dataclass

from app.schemas.document import ClassifiedDocument, ParsedDocumentChunk
from app.services.llm_providers.base import LlmExtractionOutput
from app.services.llm_providers.mock_provider import MockHeuristicLlmProvider


@dataclass(slots=True)
class OpenAICompatibleConfig:
    """OpenAI 兼容 provider 配置。

    - endpoint: 服务地址（例如 https://api.openai.com/v1 ）
    - model: 模型名
    - api_key: 密钥（可为空，空时会走 stub 提示）
    - timeout_seconds: 请求超时秒数
    """

    endpoint: str
    model: str
    api_key: str | None
    timeout_seconds: int = 30


class OpenAICompatibleProvider:
    """OpenAI 兼容 provider 骨架实现。"""

    provider_name = "openai_compatible"

    def __init__(self, config: OpenAICompatibleConfig) -> None:
        self.config = config
        self._fallback_provider = MockHeuristicLlmProvider()

    def extract(self, *, chunks: list[ParsedDocumentChunk], classified_documents: list[ClassifiedDocument]) -> LlmExtractionOutput:
        """执行字段抽取。

        说明：
        - 当前版本为了保证离线可跑，不发起真实外部请求。
        - 当 api_key 缺失时，返回明确 warning。
        - 即便未来接入真实请求，也必须只返回“字段抽取结果”，不能输出风险结论。
        """

        dominant_line = next((doc.insurance_line_guess.value for doc in classified_documents if doc.is_primary), "unknown")

        if not self.config.api_key:
            return LlmExtractionOutput(
                extracted_fields={
                    "product": {"name": None, "product_type": dominant_line},
                    "material_completeness": {"missing_items": ["openai_api_key_missing"]},
                },
                provider_name=self.provider_name,
                warnings=["openai_compatible_provider_not_configured"],
                raw_preview=None,
            )

        # TODO(stage-10): 在这里接入真实请求，并做 JSON schema 校验。
        fallback = self._fallback_provider.extract(chunks=chunks, classified_documents=classified_documents)
        return LlmExtractionOutput(
            extracted_fields=fallback.extracted_fields,
            provider_name=self.provider_name,
            warnings=["openai_compatible_provider_stub_in_use"],
            raw_preview=fallback.raw_preview,
        )
