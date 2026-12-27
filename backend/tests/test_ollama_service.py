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
