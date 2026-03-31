"""LLM Provider 基础抽象模块。

这个文件的目的：
1. 定义所有 LLM 字段抽取 provider 必须遵守的统一接口。
2. 把“字段抽取结果”的数据结构固定下来，避免每个 provider 返回不同 shape。
3. 让上层服务（`llm_field_extractor.py`）只依赖抽象，而不是依赖某个具体厂商 SDK。

为什么这样做：
- 保险验单系统未来可能切换 OpenAI、兼容 API、本地模型。
- 如果没有统一抽象，上层流程会被 provider 差异污染，维护成本会非常高。
- 当前阶段我们先提供可运行 stub，但接口已经对齐后续真实接入需求。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.schemas.document import ClassifiedDocument, ParsedDocumentChunk


@dataclass(slots=True)
class LlmExtractionOutput:
    """LLM 字段抽取统一输出结构。

    字段说明：
    - extracted_fields: 抽取出来的原始字段字典（后续会被 normalize 层消费）。
    - provider_name: 实际执行抽取的 provider 名称，方便调试和审计。
    - warnings: 非致命警告信息，例如“当前使用的是 stub provider”。
    - raw_preview: 可选，保留少量模型原始输出预览，便于排错。
    """

    extracted_fields: dict
    provider_name: str
    warnings: list[str]
    raw_preview: str | None = None


class LlmFieldExtractorProvider(Protocol):
    """所有 LLM provider 必须实现的协议。

    输入：
    - chunks: 文档分块（来自 document_text_extractor）。
    - classified_documents: 文档分类结果（用于帮助抽取时做险种上下文判断）。

    输出：
    - LlmExtractionOutput
    """

    provider_name: str

    def extract(self, *, chunks: list[ParsedDocumentChunk], classified_documents: list[ClassifiedDocument]) -> LlmExtractionOutput:
        ...
