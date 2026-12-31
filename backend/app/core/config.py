
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    app_name: str = "Enterprise Agentic AI"
    app_version: str = "0.1.0"
    app_env: str = "development"
    debug: bool = True

    # AI provider selection
    ai_provider: str = "ollama"

    # Local Ollama configuration
    ollama_base_url: str = "http://localhost:11434"
    ollama_chat_model: str = "qwen3:4b-openhands"
    ollama_embedding_model: str = "nomic-embed-text"

    # Nebius Token Factory configuration
    nebius_base_url: str = (
        "https://api.tokenfactory.nebius.com/v1"
    )
    nebius_api_key: str = ""
    nebius_chat_model: str = ""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
