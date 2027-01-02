import copy
import json
import sys
from pathlib import Path

from evaluate_procurement_report import evaluate, REPORT_PATH

with REPORT_PATH.open("r", encoding="utf-8-sig") as file:
    original = json.load(file)

tests = [
    (
        "fabricated_source_quote",
        lambda r: r["supplier_claims"][0].update(
            source_quote="We guarantee 100% on-time delivery."
        ),
        "source_quote_verbatim",
    ),
    (
        "invalid_requirement_status",
        lambda r: r["requirements"][0].update(
            status="Definitely supported"
        ),
        "valid_requirement_statuses",
    ),
    (
        "unsupported_evidence_accepted",
        lambda r: r["requirements"][0].update(
            supporting_evidence=["Fabricated independent audit"]
        ),
        "unsupported_evidence_excluded",
    ),
    (
        "human_review_safeguard_removed",
        lambda r: r.update(
            human_review_required=False
        ),
        "human_review_safeguard",
    ),
    (
        "missing_information_removed",
        lambda r: r.update(missing_information=[]),
        "missing_information_present",
    ),
]

results = []

print("=== NEGATIVE-CONTROL EVALUATION ===")

for name, corrupt, expected_check in tests:
    corrupted = copy.deepcopy(original)
    corrupt(corrupted)

    result = evaluate(corrupted)
    detected = result["checks"].get(expected_check) is False

    results.append({
        "test": name,
        "expected_failed_check": expected_check,
        "detected": detected,
    })

    print(
        f"[{'PASS' if detected else 'FAIL'}] {name}: "
        f"{expected_check} {'failed as expected' if detected else 'was not detected'}"
    )

passed = sum(item["detected"] for item in results)

print(f"\nNegative controls passed: {passed}/{len(results)}")

output = Path("benchmark-results/negative_control_results.json")
output.write_text(
    json.dumps({
        "evaluation_type": "negative_control_tests",
        "tests_passed": passed,
        "tests_total": len(results),
        "results": results,
    }, indent=2) + "\n",
    encoding="utf-8",
)

print(f"Saved: {output.resolve()}")

if passed != len(results):
    raise SystemExit(1)
