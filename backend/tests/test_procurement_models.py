import pytest
from pydantic import ValidationError

from app.models.procurement_structured import (
    ProcurementStructuredAnalysis,
    RequirementAssessment,
    SupplierClaim,
)


def valid_assessment():
    return {
        "supplier_name": "Northstar Office Supplies",
        "executive_summary": (
            "The proposal contains supplier claims but lacks "
            "supporting documentation."
        ),
        "requirements_assessment": [
            {
                "requirement": "Reliable delivery",
                "status": "Insufficient evidence",
                "supplied_information": (
                    "The supplier claims to provide weekly deliveries."
                ),
                "supporting_evidence": [],
                "evidence_gap": (
                    "No delivery performance records were supplied."
                ),
            }
        ],
        "supplier_claims": [
            {
                "claim": "Weekly deliveries",
                "source_quote": (
                    "We promise weekly deliveries."
                ),
                "verification_status": "Unverified",
            }
        ],
        "missing_information": [
            "Historical delivery performance records."
        ],
        "potential_risks": [
            {
                "title": "Delivery performance uncertainty",
                "description": (
                    "Actual delivery reliability cannot be established."
                ),
                "basis": (
                    "No delivery performance records were supplied."
                ),
            }
        ],
        "recommended_next_steps": [
            {
                "action": (
                    "Request historical on-time delivery records."
                ),
                "priority": "High",
            }
        ],
        "preliminary_recommendation": (
            "Request additional evidence before making a purchasing decision."
        ),
        "overall_evidence_status": "Insufficient",
    }


def test_structured_assessment_validates():
    result = ProcurementStructuredAnalysis.model_validate(
        valid_assessment()
    )

    assert result.supplier_name == "Northstar Office Supplies"
    assert result.overall_evidence_status == "Insufficient"
    assert result.human_review_required is True
    assert result.human_review_status == "Pending"


def test_requirement_rejects_invalid_evidence_status():
    with pytest.raises(ValidationError):
        RequirementAssessment(
            requirement="Reliable delivery",
            status="Probably supported",
            supplied_information="Weekly deliveries are claimed.",
            supporting_evidence=[],
            evidence_gap="No performance records.",
        )


def test_supplier_claim_requires_source_quote():
    with pytest.raises(ValidationError):
        SupplierClaim(
            claim="Weekly deliveries",
            verification_status="Unverified",
        )


def test_structured_assessment_rejects_unexpected_fields():
    data = valid_assessment()
    data["unapproved_decision"] = "Purchase immediately"

    with pytest.raises(ValidationError):
        ProcurementStructuredAnalysis.model_validate(data)


def test_human_review_is_pending_by_default():
    result = ProcurementStructuredAnalysis.model_validate(
        valid_assessment()
    )

    assert result.human_review_required is True
    assert result.human_review_status == "Pending"


def test_structured_assessment_can_be_serialized_as_json():
    result = ProcurementStructuredAnalysis.model_validate(
        valid_assessment()
    )

    output = result.model_dump_json()

    assert '"supplier_name":"Northstar Office Supplies"' in output
    assert '"overall_evidence_status":"Insufficient"' in output
