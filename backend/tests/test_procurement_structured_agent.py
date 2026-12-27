import json

import pytest

from app.agents.procurement_structured import (
    StructuredAnalysisError,
    StructuredProcurementAgent,
)


def valid_response():
    return {
        "supplier_name": "Northstar Office Supplies",
        "executive_summary": (
            "The proposal contains claims without sufficient evidence."
        ),
        "requirements_assessment": [
            {
                "requirement": "Reliable delivery",
                "status": "Insufficient evidence",
                "supplied_information": (
                    "The supplier claims weekly deliveries."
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
                "source_quote": "We promise weekly deliveries.",
                "verification_status": "Unverified",
            }
        ],
        "missing_information": [
            "Historical delivery performance records."
        ],
        "potential_risks": [
            {
                "title": "Delivery uncertainty",
                "description": (
                    "Delivery reliability cannot be established."
                ),
                "basis": (
                    "No historical delivery records were supplied."
                ),
            }
        ],
        "recommended_next_steps": [
            {
                "action": "Request delivery performance records.",
                "priority": "High",
            }
        ],
        "preliminary_recommendation": (
            "Request additional evidence before making a decision."
        ),
        "overall_evidence_status": "Insufficient",
        "human_review_required": True,
        "human_review_status": "Pending",
    }


class MockOllama:
    def __init__(self, response):
        self.response = response
        self.received_format = None
        self.received_prompt = None

    async def chat(
        self,
        prompt,
        system_prompt=None,
        response_format=None,
    ):
        self.received_prompt = prompt
        self.received_format = response_format
        self.system_prompt = system_prompt
        return self.response


@pytest.mark.asyncio
async def test_structured_agent_returns_validated_assessment():
    mock = MockOllama(json.dumps(valid_response()))
    agent = StructuredProcurementAgent(ollama=mock)

    result = await agent.analyze(
        supplier_name="Northstar Office Supplies",
        requirements="Reliable delivery",
        proposal_text="We promise weekly deliveries.",
    )

    assert isinstance(mock.received_format, dict)
    assert "properties" in mock.received_format
    assert "requirements_assessment" in mock.received_format["properties"]
    assert "missing_information" in mock.received_format["required"]
    assert "potential_risks" in mock.received_format["required"]
    assert "recommended_next_steps" in mock.received_format["required"]


@pytest.mark.asyncio
async def test_structured_agent_rejects_malformed_json():
    mock = MockOllama("{invalid json")
    agent = StructuredProcurementAgent(ollama=mock)

    with pytest.raises(StructuredAnalysisError):
        await agent.analyze(
            supplier_name="Northstar Office Supplies",
            requirements="Reliable delivery",
            proposal_text="Weekly deliveries.",
        )


@pytest.mark.asyncio
async def test_structured_agent_rejects_invalid_status():
    data = valid_response()
    data["requirements_assessment"][0]["status"] = "Probably supported"

    mock = MockOllama(json.dumps(data))
    agent = StructuredProcurementAgent(ollama=mock)

    with pytest.raises(StructuredAnalysisError):
        await agent.analyze(
            supplier_name="Northstar Office Supplies",
            requirements="Reliable delivery",
            proposal_text="Weekly deliveries.",
        )


@pytest.mark.asyncio
async def test_structured_agent_rejects_wrong_supplier_name():
    data = valid_response()
    data["supplier_name"] = "Another Supplier"

    mock = MockOllama(json.dumps(data))
    agent = StructuredProcurementAgent(ollama=mock)

    with pytest.raises(StructuredAnalysisError):
        await agent.analyze(
            supplier_name="Northstar Office Supplies",
            requirements="Reliable delivery",
            proposal_text="Weekly deliveries.",
        )


@pytest.mark.asyncio
async def test_structured_agent_rejects_missing_human_review():
    data = valid_response()
    data["human_review_required"] = False

    mock = MockOllama(json.dumps(data))
    agent = StructuredProcurementAgent(ollama=mock)

    with pytest.raises(StructuredAnalysisError):
        await agent.analyze(
            supplier_name="Northstar Office Supplies",
            requirements="Reliable delivery",
            proposal_text="Weekly deliveries.",
        )
