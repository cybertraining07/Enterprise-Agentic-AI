from fastapi import FastAPI

from app.api.chat import router as chat_router
from app.api.procurement import router as procurement_router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    description="A governed platform for enterprise AI agents and workflows.",
    version=settings.app_version,
)

app.include_router(chat_router)
app.include_router(procurement_router)


@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "message": "Enterprise AI platform is running.",
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "enterprise-agentic-ai",
    }
