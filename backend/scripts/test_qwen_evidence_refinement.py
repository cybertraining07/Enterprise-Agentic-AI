import asyncio
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import settings
from app.services.ollama import OllamaService
from app.agents.procurement_structured import StructuredProcurementAgent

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

async def main():
    original_provider = settings.ai_provider
    original_model = settings.ollama_chat_model

    try:
        settings.ai_provider = "ollama"
        settings.ollama_chat_model = "qwen3:4b-openhands"

        service = OllamaService()
        agent = StructuredProcurementAgent(ollama=service)

        print("Provider:", service.provider)
        print("Model:", service.model)
        print("Running updated structured procurement assessment...")

        started = time.perf_counter()

        assessment = await agent.analyze(
            supplier_name=SUPPLIER_NAME,
            requirements=REQUIREMENTS,
            proposal_text=PROPOSAL_TEXT,
        )

        elapsed = round(time.perf_counter() - started, 3)

        result = {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "provider": service.provider,
            "model": service.model,
            "elapsed_seconds": elapsed,
            "supplier": SUPPLIER_NAME,
            "requirements": [
                item.model_dump(mode="json")
                for item in assessment.requirements_assessment
            ],
            "supplier_claims": [
                item.model_dump(mode="json")
                for item in assessment.supplier_claims
            ],
            "missing_information": assessment.missing_information,
            "potential_risks": [
                item.model_dump(mode="json")
                for item in assessment.potential_risks
            ],
            "overall_evidence_status": assessment.overall_evidence_status,
            "preliminary_recommendation": assessment.preliminary_recommendation,
            "human_review_required": assessment.human_review_required,
            "human_review_status": assessment.human_review_status,
        }

        report_dir = BACKEND_ROOT / "benchmark-results"
        report_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = report_dir / f"qwen_evidence_refinement_{timestamp}.json"

        report_path.write_text(
            json.dumps(result, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        print("\nASSESSMENT SUCCESSFUL")
        print("Elapsed:", elapsed, "seconds")
        print("Overall status:", assessment.overall_evidence_status)
        print("Report saved:", report_path)

    finally:
        settings.ai_provider = original_provider
        settings.ollama_chat_model = original_model

if __name__ == "__main__":
    asyncio.run(main())
