import httpx

from app.core.config import settings
from app.core.tracing import trace_async


class OllamaService:
    def __init__(
        self,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.provider = settings.ai_provider.strip().lower()

        if self.provider not in {"ollama", "nebius"}:
            raise ValueError(
                f"Unsupported AI provider: {self.provider}"
            )

        if self.provider == "nebius":
            if not settings.nebius_api_key:
                raise ValueError(
                    "NEBIUS_API_KEY is required when "
                    "AI_PROVIDER=nebius."
                )

            if not settings.nebius_chat_model:
                raise ValueError(
                    "NEBIUS_CHAT_MODEL is required when "
                    "AI_PROVIDER=nebius."
                )

            self.base_url = settings.nebius_base_url.rstrip("/")
            self.model = settings.nebius_chat_model

        else:
            self.base_url = settings.ollama_base_url.rstrip("/")
            self.model = settings.ollama_chat_model

        self.transport = transport

        self.timeout = httpx.Timeout(
            timeout=600.0,
            connect=10.0,
        )

    @trace_async("llm.chat")
    async def chat(
        self,
        prompt: str,
        system_prompt: str | None = None,
        response_format: str | dict | None = None,
        options: dict | None = None,
    ) -> str:

        messages = []

        if system_prompt:
            if self.provider == "nebius" and response_format is not None:
                system_prompt += (
                    "\nReturn only a valid JSON object. "
                    "Do not include Markdown code fences or "
                    "explanatory text outside the JSON."
                )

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

        if self.provider == "ollama":
            if response_format is not None:
                payload["format"] = response_format

            if options is not None:
                payload["options"] = options

            endpoint = f"{self.base_url}/api/chat"
            headers = {}

        else:
            if response_format is not None:
                payload["response_format"] = {
                    "type": "json_object"
                }

            if options is not None:
                payload.update(options)

            endpoint = f"{self.base_url}/chat/completions"

            headers = {
                "Authorization": (
                    f"Bearer {settings.nebius_api_key}"
                )
            }

        async with httpx.AsyncClient(
            transport=self.transport,
            timeout=self.timeout,
        ) as client:

            response = await client.post(
                endpoint,
                json=payload,
                headers=headers,
            )

            response.raise_for_status()

            result = response.json()

            if self.provider == "ollama":
                return result["message"]["content"]

            return result["choices"][0]["message"]["content"]