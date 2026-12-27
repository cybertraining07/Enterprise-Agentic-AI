from pydantic import BaseModel, Field


class ProcurementAnalysisRequest(BaseModel):
    supplier_name: str = Field(min_length=1, max_length=200)
    requirements: str = Field(min_length=1, max_length=5000)
    proposal_text: str = Field(min_length=1, max_length=15000)


class ProcurementAnalysisResponse(BaseModel):
    supplier_name: str
    model: str
    analysis: str
