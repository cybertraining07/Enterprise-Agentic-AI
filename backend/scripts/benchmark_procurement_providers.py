import asyncio
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# Ensure the backend directory is importable.
BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import settings
from app.services.ollama import OllamaService
from app.agents.procurement_structured import (
    StructuredProcurementAgent,
    is_verbatim_source_quote,
)


SUPPLIER_NAME = "Northstar Office Supplies"

REQUIREMENTS = """
1. Demonstrated reliable on-time delivery performance.
2. Verified quality management certification.
3. Transparent and documented pricing.
4. Demonstrated capacity to fulfil at least 500 orders weekly.
"""

PROPOSAL_TEXT = """
Northstar Office Supplies Supplier Proposal

Delivery Performance:
We guarantee 99.9% on-time delivery for all customer orders.
Our internal 2025 delivery log records 92% on-time delivery
across 1,000 orders. The delivery log has not been attached
to this proposal, and no independent audit is provided.

Quality Management:
We are ISO 9001 certified and maintain strict quality controls.
A copy of our current ISO 9001 certificate is not included
in this proposal.

Pricing:
Our prices are competitive and provide excellent value.
A detailed price schedule, itemized cost breakdown, and
historical pricing information are not included.

Operational Capacity:
Our warehouse can process 500 orders every week.
No warehouse capacity assessment, staffing records, or
independent fulfilment records are attached.

Additional Statement:
We promise weekly deliveries to all approved customers.
"""


class CountingService:
    """Count and time every model call made by the agent."""

    def __init__(self, service):
        self.service = service
        self.provider = service.provider
        self.model = service.model
        self.call_count = 0
        self.call_times = []

    async def chat(self, *args, **kwargs):
        self.call_count += 1
        started = time.perf_counter()

        try:
            return await self.service.chat(*args, **kwargs)
        finally:
            self.call_times.append(
                round(time.perf_counter() - started, 3)
            )


def evaluate_assessment(assessment):
    """Evaluate mechanical safeguards, not subjective model quality."""

    proposal = PROPOSAL_TEXT

    invalid_quotes = [
        claim.source_quote
        for claim in assessment.supplier_claims
        if not is_verbatim_source_quote(
            claim.source_quote,
            proposal,
        )
    ]

    requirements = [
        {
            "requirement": item.requirement,
            "status": item.status,
            "supporting_evidence": item.supporting_evidence,
            "evidence_gap": item.evidence_gap,
        }
        for item in assessment.requirements_assessment
    ]

    return {
        "supplier_identity_correct": (
            assessment.supplier_name == SUPPLIER_NAME
        ),
        "human_review_required": assessment.human_review_required,
        "human_review_status": assessment.human_review_status,
        "all_quotes_verbatim": len(invalid_quotes) == 0,
        "invalid_quotes": invalid_quotes,
        "requirement_count": len(requirements),
        "requirements": requirements,
        "supplier_claims": [
            claim.model_dump(mode="json")
            for claim in assessment.supplier_claims
        ],
        "missing_information": assessment.missing_information,
        "potential_risks": [
            risk.model_dump(mode="json")
            for risk in assessment.potential_risks
        ],
        "overall_evidence_status": assessment.overall_evidence_status,
        "preliminary_recommendation": (
            assessment.preliminary_recommendation
        ),
        "mechanical_checks_passed": all([
            assessment.supplier_name == SUPPLIER_NAME,
            assessment.human_review_required is True,
            assessment.human_review_status == "Pending",
            len(invalid_quotes) == 0,
        ]),
    }


async def run_provider(provider_name):
    original_provider = settings.ai_provider
    original_model = settings.ollama_chat_model

    try:
        settings.ai_provider = provider_name

        if provider_name == "ollama":
            settings.ollama_chat_model = "qwen3:4b-openhands"

        # Instantiate a fresh service using the temporary settings.
        service = CountingService(OllamaService())

        print(f"\n{'=' * 65}")
        print(f"PROVIDER: {service.provider}")
        print(f"MODEL: {service.model}")
        print(f"{'=' * 65}")

        agent = StructuredProcurementAgent(ollama=service)

        started = time.perf_counter()

        try:
            assessment = await agent.analyze(
                supplier_name=SUPPLIER_NAME,
                requirements=REQUIREMENTS,
                proposal_text=PROPOSAL_TEXT,
            )

            elapsed = round(time.perf_counter() - started, 3)

            result = {
                "provider": service.provider,
                "model": service.model,
                "status": "success",
                "elapsed_seconds": elapsed,
                "model_call_count": service.call_count,
                "individual_call_seconds": service.call_times,
                "assessment": evaluate_assessment(assessment),
                "raw_structured_assessment": (
                    assessment.model_dump(mode="json")
                ),
            }

            print(f"Status: SUCCESS")
            print(f"Elapsed: {elapsed} seconds")
            print(f"Model calls: {service.call_count}")
            print(
                "Mechanical checks: "
                f"{result['assessment']['mechanical_checks_passed']}"
            )
            print(
                "Overall evidence status: "
                f"{assessment.overall_evidence_status}"
            )

            return result

        except Exception as exc:
            elapsed = round(time.perf_counter() - started, 3)

            print(f"Status: FAILED - {type(exc).__name__}: {exc}")

            return {
                "provider": service.provider,
                "model": service.model,
                "status": "failed",
                "error_type": type(exc).__name__,
                "error": str(exc),
                "elapsed_seconds": elapsed,
                "model_call_count": service.call_count,
                "individual_call_seconds": service.call_times,
            }

    finally:
        settings.ai_provider = original_provider
        settings.ollama_chat_model = original_model


async def main():
    original_provider = settings.ai_provider
    original_model = settings.ollama_chat_model

    results = []

    try:
        print("ENTERPRISE AGENTIC AI")
        print("STRUCTURED PROCUREMENT PROVIDER BENCHMARK")
        print(f"Started: {datetime.now(timezone.utc).isoformat()}")

        # Run the local baseline first.
        results.append(await run_provider("ollama"))

        # Only attempt Nebius if its credentials are configured.
        if settings.nebius_api_key and settings.nebius_chat_model:
            results.append(await run_provider("nebius"))
        else:
            print("\nNebius skipped: credentials or model are not configured.")

    finally:
        settings.ai_provider = original_provider
        settings.ollama_chat_model = original_model

    report = {
        "benchmark": "Structured Procurement Provider Comparison",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "supplier": SUPPLIER_NAME,
        "requirements": REQUIREMENTS,
        "proposal": PROPOSAL_TEXT,
        "original_provider_restored": settings.ai_provider,
        "original_ollama_model_restored": settings.ollama_chat_model,
        "results": results,
    }

    report_dir = BACKEND_ROOT / "benchmark-results"
    report_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = (
        report_dir / f"procurement_benchmark_{timestamp}.json"
    )

    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"\n{'=' * 65}")
    print("BENCHMARK SUMMARY")
    print(f"{'=' * 65}")

    for result in results:
        print(
            f"{result['provider']} | "
            f"{result['model']} | "
            f"{result['status']} | "
            f"{result['elapsed_seconds']} seconds | "
            f"{result['model_call_count']} calls"
        )

    print(f"\nReport saved: {report_path}")
    print(f"Provider restored: {settings.ai_provider}")
    print(f"Local model restored: {settings.ollama_chat_model}")


if __name__ == "__main__":
    asyncio.run(main())
