import asyncio
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import settings
from app.agents.procurement_structured import StructuredProcurementAgent


BACKEND_DIR = Path(__file__).resolve().parents[1]
DATASET_PATH = BACKEND_DIR / "benchmark-results" / "evidence_quality_dataset.json"


async def run_benchmark():
    with DATASET_PATH.open("r", encoding="utf-8-sig") as file:
        dataset = json.load(file)

    original_provider = settings.ai_provider
    settings.ai_provider = "ollama"

    model = settings.ollama_chat_model
    if not model:
        settings.ai_provider = original_provider
        raise RuntimeError("OLLAMA_CHAT_MODEL is not configured.")

    print("=== EVIDENCE QUALITY BENCHMARK ===")
    print(f"Provider: ollama")
    print(f"Model: {model}")
    print(f"Cases: {len(dataset['cases'])}")
    print("Paid API fallback: disabled")
    print()

    agent = StructuredProcurementAgent()
    results = []

    try:
        for index, case in enumerate(dataset["cases"], start=1):
            print(
                f"[{index}/{len(dataset['cases'])}] "
                f"Running {case['id']}: {case['supplier_name']}",
                flush=True,
            )

            started = time.perf_counter()

            try:
                assessment = await agent.analyze(
                    supplier_name=case["supplier_name"],
                    requirements=case["requirement"],
                    proposal_text=case["proposal_text"],
                )

                elapsed = round(time.perf_counter() - started, 2)

                results.append({
                    "case_id": case["id"],
                    "expected_status": case["expected_status"],
                    "expected_evidence_present": case["expected_evidence_present"],
                    "expected_missing_document": case["expected_missing_document"],
                    "elapsed_seconds": elapsed,
                    "success": True,
                    "actual_assessment": assessment.model_dump(mode="json"),
                })

                actual = assessment.requirements_assessment[0].status
                print(
                    f"  Completed in {elapsed}s | "
                    f"Expected: {case['expected_status']} | "
                    f"Actual: {actual}",
                    flush=True,
                )

            except Exception as exc:
                elapsed = round(time.perf_counter() - started, 2)

                results.append({
                    "case_id": case["id"],
                    "expected_status": case["expected_status"],
                    "elapsed_seconds": elapsed,
                    "success": False,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                })

                print(
                    f"  FAILED after {elapsed}s: "
                    f"{type(exc).__name__}: {exc}",
                    flush=True,
                )

    finally:
        settings.ai_provider = original_provider

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    output_path = (
        BACKEND_DIR
        / "benchmark-results"
        / f"evidence_quality_run_{timestamp}.json"
    )

    successful = sum(item["success"] for item in results)

    report = {
        "benchmark": dataset["dataset_name"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "provider": "ollama",
        "model": model,
        "dataset_cases": len(dataset["cases"]),
        "successful_cases": successful,
        "failed_cases": len(results) - successful,
        "results": results,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print("\n=== BENCHMARK RUN SUMMARY ===")
    print(f"Successful: {successful}/{len(results)}")
    print(f"Failed: {len(results) - successful}")
    print(f"Report: {output_path}")

    if successful != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(run_benchmark())
