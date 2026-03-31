from app.core.settings import Settings
from app.services.llm_providers.mock_provider import MockHeuristicLlmProvider
from app.services.llm_providers.openai_compatible_provider import OpenAICompatibleProvider
from app.services.llm_providers.registry import LlmProviderRegistry
from app.services.ocr_providers.registry import OcrProviderRegistry
from app.services.ocr_providers.stub_provider import StubOcrProvider


def test_provider_settings_defaults_and_registry_resolution():
    settings = Settings()

    # 默认 provider 配置应该存在，保证初学者开箱可运行。
    assert settings.llm_provider
    assert settings.ocr_provider
    assert settings.llm_model

    llm_registry = LlmProviderRegistry(settings=settings)
    llm_provider = llm_registry.get_provider()
    if settings.llm_provider == "openai_compatible":
        assert isinstance(llm_provider, OpenAICompatibleProvider)
    else:
        assert isinstance(llm_provider, MockHeuristicLlmProvider)

    ocr_registry = OcrProviderRegistry(settings=settings)
    ocr_provider = ocr_registry.get_provider()
    assert isinstance(ocr_provider, StubOcrProvider)


def test_provider_registry_openai_compatible_resolution():
    settings = Settings(
        llm_provider="openai_compatible",
        llm_endpoint="https://example.com/v1",
        llm_model="demo-model",
        llm_api_key="sk-test",
    )

    registry = LlmProviderRegistry(settings=settings)
    provider = registry.get_provider()

    assert isinstance(provider, OpenAICompatibleProvider)
    assert provider.config.endpoint == "https://example.com/v1"
    assert provider.config.model == "demo-model"


def test_settings_resolve_relative_paths_to_project_root():
    settings = Settings(
        config_root="../config",
        persistence_db_path="../data/executions.sqlite3",
        uploads_root="../data/uploads",
    )

    assert settings.config_root.is_absolute()
    assert settings.persistence_db_path.is_absolute()
    assert settings.uploads_root.is_absolute()
