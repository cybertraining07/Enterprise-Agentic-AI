import httpx

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.agents.procurement import ProcurementAgent
from app.agents.procurement_structured import (
    StructuredAnalysisError,
    StructuredProcurementAgent,
)
from app.core.config import settings
from app.models.procurement import (
    ProcurementAnalysisRequest,
    ProcurementAnalysisResponse,
)
from app.models.procurement_structured import (
    StructuredProcurementAnalysisResponse,
)
from app.services.document_extractor import (
    DocumentExtractor,
    DocumentExtractionError,
    MAX_FILE_SIZE,
)

MAX_PROPOSAL_CHARACTERS = 15000

router = APIRouter(prefix="/api/v1/procurement", tags=["Procurement"])

def _get_active_model(agent) -> str:
    service = getattr(agent, "ollama", None)

    if service is not None and getattr(service, "model", None):
        return service.model

    if settings.ai_provider.strip().lower() == "nebius":
        return settings.nebius_chat_model

    return settings.ollama_chat_model


@router.post("/analyze", response_model=ProcurementAnalysisResponse)
async def analyze_supplier(request: ProcurementAnalysisRequest):
    agent = ProcurementAgent()

    try:
        analysis = await agent.analyze(
            supplier_name=request.supplier_name,
            requirements=request.requirements,
            proposal_text=request.proposal_text,
        )

        return ProcurementAnalysisResponse(
            supplier_name=request.supplier_name,
            model=_get_active_model(agent),
            analysis=analysis,
        )

    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail="The AI service could not complete the analysis.",
        ) from exc


@router.post(
    "/analyze-structured",
    response_model=StructuredProcurementAnalysisResponse,
)
async def analyze_supplier_structured(
    request: ProcurementAnalysisRequest,
):
    agent = StructuredProcurementAgent()

    try:
        analysis = await agent.analyze(
            supplier_name=request.supplier_name,
            requirements=request.requirements,
            proposal_text=request.proposal_text,
        )

        return StructuredProcurementAnalysisResponse(
            model=_get_active_model(agent),
            analysis=analysis,
        )

    except StructuredAnalysisError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc

    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail="The AI service could not complete the analysis.",
        ) from exc


@router.post("/analyze-document")
async def analyze_supplier_document(
    supplier_name: str = Form(..., min_length=1, max_length=200),
    requirements: str = Form(..., min_length=1, max_length=5000),
    file: UploadFile = File(...),
):
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="A filename is required.",
        )

    try:
        content = await file.read(MAX_FILE_SIZE + 1)

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="The uploaded file exceeds the 10 MB limit.",
            )

        extractor = DocumentExtractor()
        document = extractor.extract(file.filename, content)

        if len(document["text"]) > MAX_PROPOSAL_CHARACTERS:
            raise HTTPException(
                status_code=413,
                detail=(
                    "The extracted proposal exceeds the 15,000-character "
                    "analysis limit. Document chunking will be supported "
                    "in a later milestone."
                ),
            )

        agent = ProcurementAgent()

        analysis = await agent.analyze(
            supplier_name=supplier_name,
            requirements=requirements,
            proposal_text=document["text"],
        )

        return {
            "supplier_name": supplier_name,
            "filename": document["filename"],
            "file_type": document["file_type"],
            "model": _get_active_model(agent),
            "analysis": analysis,
        }

    except DocumentExtractionError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail="The AI service could not complete the analysis.",
        ) from exc

    finally:
        await file.close()
