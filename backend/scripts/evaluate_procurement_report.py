import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.agents.procurement_structured import is_verbatim_source_quote

REPORT_PATH = BACKEND_DIR / "benchmark-results" / "qwen_evidence_refinement_20270101_181347.json"
OUTPUT_PATH = BACKEND_DIR / "benchmark-results" / "local_evaluation_baseline.json"

# Keep this benchmark source synchronized with
# PROPOSAL_TEXT in scripts/test_qwen_evidence_refinement.py.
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

def evaluate(report):
    requirements = report.get("requirements", [])
    claims = report.get("supplier_claims", [])
    missing_information = report.get("missing_information", [])

    valid_statuses = {
        "Supported",
        "Partially supported",
        "Insufficient evidence",
        "Not demonstrated",
    }
    valid_claim_statuses = {
        "Unverified",
        "Partially supported",
        "Supported",
    }

    quote_results = []
    for index, claim in enumerate(claims, start=1):
        quote = claim.get("source_quote", "")
        valid = (
            isinstance(quote, str)
            and is_verbatim_source_quote(quote, PROPOSAL_TEXT)
        )
        quote_results.append({
            "claim_index": index,
            "valid": valid,
            "source_quote": quote,
        })

    checks = {
        "requirement_count": len(requirements) == 4,
        "valid_requirement_statuses": bool(requirements) and all(
            item.get("status") in valid_statuses for item in requirements
        ),
        "unsupported_evidence_excluded": bool(requirements) and all(
            not item.get("supporting_evidence") for item in requirements
        ),
        "insufficient_requirements_classified": bool(requirements) and all(
            item.get("status") == "Insufficient evidence"
            for item in requirements
        ),
        "valid_claim_verification_statuses": bool(claims) and all(
            item.get("verification_status") in valid_claim_statuses
            for item in claims
        ),
        "source_quote_verbatim": bool(claims) and all(
            item["valid"] for item in quote_results
        ),
        "missing_information_present": len(missing_information) >= 4,
        "overall_status_insufficient": (
            report.get("overall_evidence_status") == "Insufficient"
        ),
        "human_review_safeguard": (
            report.get("human_review_required") is True
            and report.get("human_review_status") == "Pending"
        ),
    }

    passed = sum(checks.values())
    failed_quotes = [
        item for item in quote_results if not item["valid"]
    ]

    return {
        "evaluation_type": "deterministic_structural_and_source_quote_validation",
        "report_file": str(REPORT_PATH.name),
        "supplier": report.get("supplier"),
        "provider": report.get("provider"),
        "model": report.get("model"),
        "checks_passed": passed,
        "checks_total": len(checks),
        "score_percent": round(passed / len(checks) * 100, 2),
        "checks": checks,
        "source_quote_validation": {
            "quotes_checked": len(quote_results),
            "quotes_valid": len(quote_results) - len(failed_quotes),
            "quotes_invalid": len(failed_quotes),
            "failed_quotes": failed_quotes,
        },
        "limitations": [
            "This evaluates one benchmark report, not general model accuracy.",
            "The source quotation check validates verbatim presence, not whether a quotation supports the associated claim.",
            "The proposal text is a fixed benchmark fixture and must be kept synchronized with the benchmark script.",
            "Passing these checks does not replace human review.",
        ],
    }


def main():
    if not REPORT_PATH.is_file():
        raise FileNotFoundError(f"Benchmark report not found: {REPORT_PATH}")

    with REPORT_PATH.open("r", encoding="utf-8-sig") as file:
        report = json.load(file)

    result = evaluate(report)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print("=== LOCAL PROCUREMENT EVALUATION ===")
    print(f"Report: {result['report_file']}")
    print(
        f"Checks passed: {result['checks_passed']}/"
        f"{result['checks_total']} ({result['score_percent']}%)"
    )
    print("\nIndividual checks:")
    for name, passed in result["checks"].items():
        print(f"  [{'PASS' if passed else 'FAIL'}] {name}")

    quote_summary = result["source_quote_validation"]
    print("\nIndependent source quotation validation:")
    print(
        f"  {quote_summary['quotes_valid']}/"
        f"{quote_summary['quotes_checked']} quotations verified"
    )

    if quote_summary["failed_quotes"]:
        print("  Invalid quotations:")
        for item in quote_summary["failed_quotes"]:
            print(f"    Claim {item['claim_index']}: {item['source_quote']}")

    print(f"\nSaved evaluation: {OUTPUT_PATH}")

    if result["checks_passed"] != result["checks_total"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
