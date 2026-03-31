"""LLM Provider Registry。

职责：
1. 根据 settings 创建对应 provider 实例。
2. 对上层暴露统一的 get_provider 方法。
3. 把配置读取和 provider 构建逻辑集中在一个地方，避免散落在业务代码。
"""

from __future__ import annotations

from app.core.settings import Settings
from app.services.llm_providers.base import LlmFieldExtractorProvider
from app.services.llm_providers.mock_provider import MockHeuristicLlmProvider
from app.services.llm_providers.openai_compatible_provider import OpenAICompatibleConfig, OpenAICompatibleProvider


class LlmProviderRegistry:
    """LLM provider 注册表。"""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def get_provider(self) -> LlmFieldExtractorProvider:
        """根据配置返回 provider。

        当前支持：
        - mock_heuristic
        - openai_compatible

        未知 provider 会回退到 mock_heuristic，保证系统可运行。
        """

        name = self.settings.llm_provider.lower().strip()
        return self.get_provider_by_name(name)

    def get_provider_by_name(self, name: str) -> LlmFieldExtractorProvider:
        """按指定名称获取 provider。

        这个方法用于两类场景：
        1. 正常运行：按 settings.llm_provider 获取默认 provider。
        2. 调试/测试：临时显式指定 provider 名称。
        """

        name = name.lower().strip()

        if name == "openai_compatible":
            config = OpenAICompatibleConfig(
                endpoint=self.settings.llm_endpoint,
                model=self.settings.llm_model,
                api_key=self.settings.llm_api_key,
                timeout_seconds=self.settings.llm_timeout_seconds,
            )
            return OpenAICompatibleProvider(config=config)

        return MockHeuristicLlmProvider()
