import json

import pytest

from app.agents.procurement_structured import (
    StructuredAnalysisError,
    StructuredProcurementAgent,
    is_verbatim_source_quote,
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
        self.responses = (
            list(response)
            if isinstance(response, (list, tuple))
            else [response]
        )
        self.calls = []
        self.received_format = None
        self.received_prompt = None
        self.received_options = None
        self.system_prompt = None

    async def chat(
        self,
        prompt,
        system_prompt=None,
        response_format=None,
        options=None,
    ):
        self.calls.append({
            "prompt": prompt,
            "system_prompt": system_prompt,
            "response_format": response_format,
            "options": options,
        })

        self.received_prompt = prompt
        self.received_format = response_format
        self.received_options = options
        self.system_prompt = system_prompt

        if not self.responses:
            raise AssertionError(
                "MockOllama received more calls than expected."
            )

        return self.responses.pop(0)


@pytest.mark.asyncio
async def test_structured_agent_corrects_altered_source_quote():
    data = valid_response()
    data["supplier_claims"][0]["source_quote"] = (
        "We promise weekly deliveries"
    )

    mock = MockOllama([
        json.dumps(data),
        json.dumps({"corrections": {"0": 0}}),
    ])
    agent = StructuredProcurementAgent(ollama=mock)

    result = await agent.analyze(
        supplier_name="Northstar Office Supplies",
        requirements="Reliable delivery",
        proposal_text="We provide weekly deliveries.",
    )

    assert result.supplier_claims[0].source_quote == (
        "We provide weekly deliveries."
    )





@pytest.mark.asyncio
async def test_structured_agent_rejects_invalid_source_sentence_index():
    data = valid_response()
    data["supplier_claims"][0]["source_quote"] = (
        "We guarantee daily deliveries."
    )

    mock = MockOllama([
        json.dumps(data),
        json.dumps({"corrections": {"0": 99}}),
    ])
    agent = StructuredProcurementAgent(ollama=mock)

    with pytest.raises(
        StructuredAnalysisError,
        match="selected sentence index.*invalid",
    ):
        await agent.analyze(
            supplier_name="Northstar Office Supplies",
            requirements="Reliable delivery",
            proposal_text="We promise weekly deliveries.",
        )





@pytest.mark.asyncio


async def test_structured_agent_allows_whitespace_differences():
    mock = MockOllama(json.dumps(valid_response()))
    agent = StructuredProcurementAgent(ollama=mock)

    result = await agent.analyze(
        supplier_name="Northstar Office Supplies",
        requirements="Reliable delivery",
        proposal_text="We promise\nweekly   deliveries.",
    )

    assert len(result.supplier_claims) == 1


@pytest.mark.asyncio


async def test_structured_agent_rejects_partial_when_no_requirement_has_support():
    data = valid_response()
    data["overall_evidence_status"] = "Partial"

    mock = MockOllama(json.dumps(data))
    agent = StructuredProcurementAgent(ollama=mock)

    with pytest.raises(
        StructuredAnalysisError,
        match="overall evidence status",
    ):
        await agent.analyze(
            supplier_name="Northstar Office Supplies",
            requirements="Reliable delivery",
            proposal_text="We promise weekly deliveries.",
        )


def test_source_quote_rejects_partial_word_at_end():
    assert not is_verbatim_source_quote(
        "deliver",
        "We delivered the order on time.",
    )


def test_source_quote_rejects_partial_word_at_start():
    assert not is_verbatim_source_quote(
        "quality",
        "The product has highquality materials.",
    )


def test_source_quote_accepts_complete_words():
    assert is_verbatim_source_quote(
        "delivered the order",
        "We delivered the order on time.",
    )


def test_source_quote_accepts_quote_without_sentence_punctuation():
    assert is_verbatim_source_quote(
        "We delivered the order",
        "We delivered the order.",
    )


def test_source_quote_checks_repeated_matches():
    assert is_verbatim_source_quote(
        "deliver",
        "We delivered the order. We deliver reliable service.",
    )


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


async def test_structured_agent_rejects_malformed_json():
    mock = MockOllama("{invalid json")
    agent = StructuredProcurementAgent(ollama=mock)

    with pytest.raises(StructuredAnalysisError):
        await agent.analyze(
            supplier_name="Northstar Office Supplies",
            requirements="Reliable delivery",
            proposal_text="Weekly deliveries.",
        )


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
async def test_quote_correction_preserves_abbreviations_and_decimal_numbers():
    data = valid_response()
    data["supplier_claims"][0]["source_quote"] = (
        "We guarantee daily deliveries."
    )

    proposal = (
        "Northstar Office Supplies Ltd. supplies office products. "
        "pricing starts at $12.50 per unit. "
        "We provide weekly deliveries."
    )

    mock = MockOllama([
        json.dumps(data),
        json.dumps({"corrections": {"0": 2}}),
    ])
    agent = StructuredProcurementAgent(ollama=mock)

    result = await agent.analyze(
        supplier_name="Northstar Office Supplies",
        requirements="Reliable delivery",
        proposal_text=proposal,
    )

    assert result.supplier_claims[0].source_quote == (
        "We provide weekly deliveries."
    )

@pytest.mark.asyncio
async def test_excludes_supplier_reported_unattached_evidence():
    data = valid_response()
    data["requirements_assessment"][0].update({
        "status": "Partially supported",
        "supporting_evidence": [
            (
                "Supplier-reported 92% on-time delivery "
                "from an internal delivery log (not attached)."
            )
        ],
    })

    mock = MockOllama(json.dumps(data))
    agent = StructuredProcurementAgent(ollama=mock)

    result = await agent.analyze(
        supplier_name="Northstar Office Supplies",
        requirements="Reliable delivery",
        proposal_text=(
            "We report 92% on-time delivery from an internal "
            "delivery log. The delivery log is not attached. "
            "We promise weekly deliveries."
        ),
    )

    assert result.requirements_assessment[0].supporting_evidence == []
    assert result.requirements_assessment[0].status == (
        "Insufficient evidence"
    )


@pytest.mark.asyncio
async def test_preserves_supplier_reported_evidence_without_missing_marker():
    data = valid_response()
    data["requirements_assessment"][0].update({
        "status": "Supported",
        "supporting_evidence": [
            "Supplier-reported 92% on-time delivery in the supplied delivery log."
        ],
    })

    mock = MockOllama(json.dumps(data))
    agent = StructuredProcurementAgent(ollama=mock)

    result = await agent.analyze(
        supplier_name="Northstar Office Supplies",
        requirements="Reliable delivery",
        proposal_text=(
            "The supplied delivery log records 92% on-time delivery. "
            "We promise weekly deliveries."
        ),
    )

    assert len(result.requirements_assessment[0].supporting_evidence) == 1
    assert result.requirements_assessment[0].status == "Supported"

@pytest.mark.asyncio
async def test_excludes_evidence_for_document_explicitly_missing_from_proposal():
    data = valid_response()
    data["requirements_assessment"][0].update({
        "status": "Partially supported",
        "supporting_evidence": [
            "Internal 2025 delivery log showing 92% on-time delivery "
            "across 1,000 orders."
        ],
    })

    mock = MockOllama(json.dumps(data))
    agent = StructuredProcurementAgent(ollama=mock)

    result = await agent.analyze(
        supplier_name="Northstar Office Supplies",
        requirements="Reliable delivery",
        proposal_text=(
            "We guarantee 99.9% on-time delivery for all customer orders. "
            "Our internal 2025 delivery log records 92% on-time delivery "
            "across 1,000 orders. The delivery log has not been attached "
            "to this proposal. We promise weekly deliveries."
        ),
    )

    assert result.requirements_assessment[0].supporting_evidence == []
    assert result.requirements_assessment[0].status == (
        "Insufficient evidence"
    )
