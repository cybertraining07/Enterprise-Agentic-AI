from app.core.config import settings


def test_application_configuration():
    assert settings.app_name == "Enterprise Agentic AI"
    assert settings.app_version == "0.1.0"


def test_ollama_configuration():
    assert settings.ollama_base_url == "http://localhost:11434"
    assert settings.ollama_chat_model == "qwen3:4b-openhands"
    assert settings.ollama_embedding_model == "nomic-embed-text"
