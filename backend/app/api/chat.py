import httpx

from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.models.chat import ChatRequest, ChatResponse
from app.services.ollama import OllamaService

router = APIRouter(prefix="/api/v1", tags=["AI Chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    service = OllamaService()

    try:
        answer = await service.chat(request.prompt)

        return ChatResponse(
            model=settings.ollama_chat_model,
            response=answer,
        )

    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Unable to communicate with the local AI service: {exc}",
        ) from exc

    except (KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=502,
            detail="The local AI service returned an unexpected response.",
        ) from exc
