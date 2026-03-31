from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# 项目根目录：.../保险agent
PROJECT_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ROOT = PROJECT_ROOT / "backend"


class Settings(BaseSettings):
    """应用配置。

    这个类集中管理：
    - 基础运行参数
    - real mode provider 相关参数
    - 持久化路径

    这样做的好处：
    1. 配置统一，不散落在各服务里。
    2. 初学者只要看这一个文件就能知道有哪些环境变量。
    3. 未来切换 provider 或部署环境时，只改 env 不改业务代码。
    """

    app_name: str = Field(default="Insurance Policy Review Agent")
    app_version: str = Field(default="0.1.0")
    app_env: str = Field(default="dev")
    debug: bool = Field(default=True)

    api_prefix: str = Field(default="/api/v1")

    # 抽取模式默认值：mock / real
    default_extraction_mode: str = Field(default="mock")

    # LLM provider 配置
    llm_provider: str = Field(default="mock_heuristic")
    llm_endpoint: str = Field(default="https://api.openai.com/v1")
    llm_model: str = Field(default="gpt-4o-mini")
    llm_api_key: str | None = Field(default=None)
    llm_timeout_seconds: int = Field(default=30)

    # OCR provider 配置
    ocr_provider: str = Field(default="stub_ocr")
    ocr_endpoint: str | None = Field(default=None)
    ocr_api_key: str | None = Field(default=None)

    # 持久化数据库路径（execution store）
    # 使用项目根目录下的 data，避免不同 cwd 导致写入到无权限目录。
    persistence_db_path: Path = Field(default=PROJECT_ROOT / "data" / "executions.sqlite3")
    uploads_root: Path = Field(default=PROJECT_ROOT / "data" / "uploads")

    # 配置目录（规则、提示词、schema）
    config_root: Path = Field(default=PROJECT_ROOT / "config")

    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env", ".env"),
        env_file_encoding="utf-8",
        env_prefix="INS_AGENT_",
        extra="ignore",
    )

    @model_validator(mode="after")
    def _resolve_relative_paths(self) -> "Settings":
        """Resolve relative paths against backend root for backward-compatible env semantics."""

        if not self.persistence_db_path.is_absolute():
            self.persistence_db_path = (BACKEND_ROOT / self.persistence_db_path).resolve()
        if not self.config_root.is_absolute():
            self.config_root = (BACKEND_ROOT / self.config_root).resolve()
        if not self.uploads_root.is_absolute():
            self.uploads_root = (BACKEND_ROOT / self.uploads_root).resolve()
        return self


@lru_cache
def get_settings() -> Settings:
    """返回全局单例配置实例。"""

    return Settings()
