
import httpx

from app.core.config import settings


class OllamaService:
    def __init__(
        self,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.ollama_chat_model
        self.transport = transport
        self.timeout = httpx.Timeout(
            timeout=600.0,
            connect=10.0,
        )

    async def chat(
        self,
        prompt: str,
        system_prompt: str | None = None,
        response_format: str | dict | None = None,
        options: dict | None = None,
    ) -> str:
        messages = []

        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt,
            })

        messages.append({
            "role": "user",
            "content": prompt,
        })

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
        }

        if response_format is not None:
            payload["format"] = response_format

        if options is not None:
            payload["options"] = options

        async with httpx.AsyncClient(
            transport=self.transport,
            timeout=self.timeout,
        ) as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )

            response.raise_for_status()
            result = response.json()

            return result["message"]["content"]
