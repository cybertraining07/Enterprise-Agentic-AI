
import json

import httpx
import pytest

from app.services.ollama import OllamaService


@pytest.mark.asyncio
async def test_ollama_chat_service():
    def mock_response(request):
        body = json.loads(request.content)

        assert request.url.path == "/api/chat"
        assert body["model"] == "qwen3:4b-openhands"
        assert body["stream"] is False

        return httpx.Response(
            200,
            json={
                "message": {
                    "role": "assistant",
                    "content": "Procurement analysis is ready.",
                }
            },
        )

    transport = httpx.MockTransport(mock_response)
    service = OllamaService(transport=transport)

    result = await service.chat("Analyze this supplier.")

    assert result == "Procurement analysis is ready."


@pytest.mark.asyncio
async def test_nebius_chat_service(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "ai_provider", "nebius")
    monkeypatch.setattr(
        settings, "nebius_api_key", "test-nebius-key"
    )
    monkeypatch.setattr(
        settings, "nebius_chat_model", "test-nebius-model"
    )
    monkeypatch.setattr(
        settings,
        "nebius_base_url",
        "https://api.tokenfactory.nebius.com/v1",
    )

    def mock_response(request):
        body = json.loads(request.content)

        assert request.url.path == "/v1/chat/completions"
        assert request.headers["Authorization"] == (
            "Bearer test-nebius-key"
        )
        assert body["model"] == "test-nebius-model"
        assert body["stream"] is False
        assert body["response_format"] == {
            "type": "json_object"
        }
        assert "JSON" in body["messages"][0]["content"]

        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": '{"status": "ready"}',
                        }
                    }
                ]
            },
        )

    transport = httpx.MockTransport(mock_response)
    service = OllamaService(transport=transport)

    result = await service.chat(
        "Analyze this supplier.",
        system_prompt="Return a procurement analysis.",
        response_format={"type": "object"},
        options={"temperature": 0, "seed": 42},
    )

    assert result == '{"status": "ready"}'


@pytest.mark.asyncio
async def test_nebius_options_are_sent_at_top_level(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "ai_provider", "nebius")
    monkeypatch.setattr(settings, "nebius_api_key", "test-key")
    monkeypatch.setattr(settings, "nebius_chat_model", "test-model")

    def mock_response(request):
        body = json.loads(request.content)

        assert body["temperature"] == 0
        assert body["seed"] == 42
        assert "options" not in body

        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "Analysis complete.",
                        }
                    }
                ]
            },
        )

    transport = httpx.MockTransport(mock_response)
    service = OllamaService(transport=transport)

    result = await service.chat(
        "Analyze.",
        options={"temperature": 0, "seed": 42},
    )

    assert result == "Analysis complete."


def test_nebius_requires_api_key(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "ai_provider", "nebius")
    monkeypatch.setattr(settings, "nebius_api_key", "")
    monkeypatch.setattr(settings, "nebius_chat_model", "test-model")

    with pytest.raises(ValueError, match="NEBIUS_API_KEY"):
        OllamaService()


def test_nebius_requires_model(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "ai_provider", "nebius")
    monkeypatch.setattr(settings, "nebius_api_key", "test-key")
    monkeypatch.setattr(settings, "nebius_chat_model", "")

    with pytest.raises(ValueError, match="NEBIUS_CHAT_MODEL"):
        OllamaService()
