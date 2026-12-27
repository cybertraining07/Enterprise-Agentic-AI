from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


EvidenceStatus = Literal[
    "Supported",
    "Partially supported",
    "Insufficient evidence",
    "Not demonstrated",
]

OverallEvidenceStatus = Literal[
    "Strong",
    "Partial",
    "Insufficient",
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RequirementAssessment(StrictModel):
    requirement: str = Field(min_length=1, max_length=500)

    status: EvidenceStatus

    supplied_information: str = Field(
        min_length=1,
        max_length=3000,
    )

    supporting_evidence: list[str] = Field(
        default_factory=list,
        max_length=20,
    )

    evidence_gap: str = Field(
        min_length=1,
        max_length=2000,
    )


class SupplierClaim(StrictModel):
    claim: str = Field(min_length=1, max_length=1000)

    source_quote: str = Field(
        min_length=1,
        max_length=2000,
    )

    verification_status: Literal[
        "Unverified",
        "Partially supported",
        "Supported",
    ]


class ProcurementRisk(StrictModel):
    title: str = Field(min_length=1, max_length=200)

    description: str = Field(
        min_length=1,
        max_length=2000,
    )

    basis: str = Field(
        min_length=1,
        max_length=1000,
    )


class RecommendedAction(StrictModel):
    action: str = Field(min_length=1, max_length=1000)

    priority: Literal[
        "High",
        "Medium",
        "Low",
    ]


class ProcurementStructuredAnalysis(StrictModel):
    supplier_name: str = Field(min_length=1, max_length=200)

    executive_summary: str = Field(
        min_length=1,
        max_length=3000,
    )

    requirements_assessment: list[RequirementAssessment] = Field(
        min_length=1,
        max_length=50,
    )

    supplier_claims: list[SupplierClaim] = Field(
        default_factory=list,
        max_length=50,
    )

    missing_information: list[str] = Field(
        min_length=1,
        max_length=50,
    )

    potential_risks: list[ProcurementRisk] = Field(
        min_length=1,
        max_length=50,
    )

    recommended_next_steps: list[RecommendedAction] = Field(
        min_length=1,
        max_length=30,
    )

    preliminary_recommendation: str = Field(
        min_length=1,
        max_length=3000,
    )

    overall_evidence_status: OverallEvidenceStatus

    human_review_required: bool = True

    human_review_status: Literal[
        "Pending",
        "Approved",
        "Rejected",
        "Needs more information",
    ] = "Pending"

class StructuredProcurementAnalysisResponse(StrictModel):
    model: str
    analysis: ProcurementStructuredAnalysis
