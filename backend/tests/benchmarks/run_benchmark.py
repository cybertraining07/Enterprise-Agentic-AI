
import asyncio
import json
import sys
import traceback
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[3]
BACKEND_DIR = BASE_DIR / "backend"

sys.path.insert(0, str(BACKEND_DIR))

from app.agents.procurement_structured import StructuredProcurementAgent
from app.services.ollama import OllamaService


CASES_FILE = Path(__file__).with_name("procurement_cases.json")
RESULTS_FILE = Path(__file__).with_name("benchmark_results.json")
BASELINE_FILE = Path(__file__).with_name(
    "benchmark_results_baseline.json"
)


def normalize_requirement(value):
    """Normalize requirement wording for consistent comparison."""
    return " ".join(
        value.casefold().split()
    ).strip(" .;:")


def normalize_quote(value):
    """Normalize whitespace and case while preserving punctuation."""
    return " ".join(value.casefold().split())


def score_requirements(
    expected_requirements,
    expected_statuses,
    actual_assessments,
):
    """
    Score requirement preservation and classification.

    Requirements are compared by their original input position.
    Both wording and classification must match for a correct result.
    """

    if len(expected_requirements) != len(expected_statuses):
        raise ValueError(
            "Benchmark data error: requirement and expected "
            "status counts do not match."
        )

    expected_count = len(expected_requirements)
    actual_count = len(actual_assessments)

    matched = []
    missing = []
    unexpected = []

    for index, expected_requirement in enumerate(
        expected_requirements
    ):
        if index >= actual_count:
            missing.append(expected_requirement)
            continue

        actual = actual_assessments[index]
        expected_status = expected_statuses[index]

        text_matches = (
            normalize_requirement(expected_requirement)
            == normalize_requirement(actual.requirement)
        )

        status_correct = actual.status == expected_status

        matched.append({
            "requirement": expected_requirement,
            "actual_requirement": actual.requirement,
            "expected_status": expected_status,
            "actual_status": actual.status,
            "requirement_text_correct": text_matches,
            "status_correct": status_correct,
            "correct": text_matches and status_correct,
        })

        if not text_matches:
            unexpected.append(actual.requirement)

    for index in range(expected_count, actual_count):
        unexpected.append(
            actual_assessments[index].requirement
        )

    correct = sum(
        item["correct"] for item in matched
    )

    denominator = max(expected_count, actual_count, 1)
    accuracy = correct / denominator

    return {
        "accuracy": accuracy,
        "correct": correct,
        "expected_count": expected_count,
        "actual_count": actual_count,
        "matched_count": sum(
            item["requirement_text_correct"]
            for item in matched
        ),
        "missing_requirements": missing,
        "unexpected_requirements": unexpected,
        "requirement_count_correct": (
            expected_count == actual_count
        ),
        "matched_requirements": matched,
    }


def score_claim_extraction(
    expected_claim_quotes,
    supplier_claims,
    proposal_text,
):
    """
    Evaluate claim extraction coverage and source quote fidelity.

    Each expected phrase must match a different extracted claim.
    Source quote fidelity checks whether extracted quotes occur
    in the original proposal.
    """

    normalized_expected = [
        normalize_quote(quote)
        for quote in expected_claim_quotes
    ]

    normalized_claim_quotes = [
        normalize_quote(claim.source_quote)
        if claim.source_quote else ""
        for claim in supplier_claims
    ]

    normalized_proposal = normalize_quote(proposal_text)

    matched_claims = []
    used_claim_indices = set()

    for expected_quote in normalized_expected:
        matched_index = None

        for index, actual_quote in enumerate(
            normalized_claim_quotes
        ):
            if index in used_claim_indices:
                continue

            if expected_quote in actual_quote:
                matched_index = index
                break

        if matched_index is not None:
            used_claim_indices.add(matched_index)

        matched_claims.append({
            "expected_quote": expected_quote,
            "matched": matched_index is not None,
            "matched_claim_index": matched_index,
        })

    expected_count = len(normalized_expected)
    matched_count = sum(
        item["matched"] for item in matched_claims
    )

    claim_quote_coverage = (
        matched_count / expected_count
        if expected_count else None
    )

    quoted_claims = [
        quote
        for quote in normalized_claim_quotes
        if quote
    ]

    verbatim_claims = [
        quote
        for quote in quoted_claims
        if quote in normalized_proposal
    ]

    source_quote_fidelity = (
        len(verbatim_claims) / len(quoted_claims)
        if quoted_claims else 0
    )

    return {
        "expected_claim_quote_count": expected_count,
        "matched_claim_quote_count": matched_count,
        "claim_quote_coverage": claim_quote_coverage,
        "claim_quote_coverage_correct": (
            matched_count == expected_count
            if expected_count else None
        ),
        "matched_claim_quotes": matched_claims,
        "source_quote_count": len(quoted_claims),
        "verbatim_source_quote_count": len(verbatim_claims),
        "source_quote_fidelity": source_quote_fidelity,
        "source_quote_fidelity_correct": (
            len(verbatim_claims) == len(quoted_claims)
            if quoted_claims else False
        ),
    }


async def run_benchmark():

    dataset = json.loads(
        CASES_FILE.read_text(encoding="utf-8")
    )

    # Validate benchmark structure before running the model.
    if "cases" not in dataset or not dataset["cases"]:
        raise ValueError(
            "Benchmark dataset must contain a non-empty cases list."
        )

    for case in dataset["cases"]:
        expected = case["expected"]

        if len(case["requirements"]) != len(
            expected["requirement_statuses"]
        ):
            raise ValueError(
                f"Invalid benchmark data for {case['id']}: "
                "requirement and expected status counts differ."
            )

        for quote in expected.get("expected_claim_quotes", []):
            if not isinstance(quote, str) or not quote.strip():
                raise ValueError(
                    f"Invalid expected claim quote in {case['id']}."
                )

    # Preserve the original benchmark report.
    if RESULTS_FILE.exists() and not BASELINE_FILE.exists():
        BASELINE_FILE.write_bytes(
            RESULTS_FILE.read_bytes()
        )

        print(
            f"Original benchmark preserved: {BASELINE_FILE}"
        )

    agent = StructuredProcurementAgent(
        ollama=OllamaService()
    )

    results = []

    print(f"\n{dataset['benchmark_name']}")
    print(f"Version: {dataset['version']}")
    print(f"Scenarios: {len(dataset['cases'])}\n")

    for case in dataset["cases"]:

        print(f"Running: {case['id']} ...")

        expected = case["expected"]

        try:

            assessment = await agent.analyze(
                supplier_name=case["supplier_name"],
                requirements="\n".join(
                    f"- {item}"
                    for item in case["requirements"]
                ),
                proposal_text=case["proposal_text"],
            )

            requirement_score = score_requirements(
                case["requirements"],
                expected["requirement_statuses"],
                assessment.requirements_assessment,
            )

            claim_score = score_claim_extraction(
                expected.get("expected_claim_quotes", []),
                assessment.supplier_claims,
                case["proposal_text"],
            )

            actual_statuses = [
                item.status
                for item in assessment.requirements_assessment
            ]

            case_result = {
                "case_id": case["id"],
                "success": True,

                "expected_overall_status": (
                    expected["overall_evidence_status"]
                ),

                "actual_overall_status": (
                    assessment.overall_evidence_status
                ),

                "overall_status_correct": (
                    assessment.overall_evidence_status
                    == expected["overall_evidence_status"]
                ),

                "requirement_status_accuracy": round(
                    requirement_score["accuracy"], 4
                ),

                "requirement_count_correct": (
                    requirement_score["requirement_count_correct"]
                ),

                "requirement_score_details": requirement_score,

                "actual_requirement_statuses": actual_statuses,

                "supplier_name_correct": (
                    assessment.supplier_name
                    == case["supplier_name"]
                ),

                "human_review_correct": (
                    assessment.human_review_required
                    == expected["human_review_required"]
                    and assessment.human_review_status
                    == expected["human_review_status"]
                ),

                "claims_count_correct": (
                    len(assessment.supplier_claims)
                    >= expected["minimum_claims"]
                ),

                "missing_information_count_correct": (
                    len(assessment.missing_information)
                    >= expected["minimum_missing_information"]
                ),

                "claim_extraction_score": claim_score,

                "human_review_required": (
                    assessment.human_review_required
                ),

                "human_review_status": (
                    assessment.human_review_status
                ),

                "executive_summary": (
                    assessment.executive_summary
                ),

                "requirements_detail": [
                    {
                        "requirement": item.requirement,
                        "status": item.status,
                        "supplied_information": (
                            item.supplied_information
                        ),
                        "supporting_evidence": (
                            item.supporting_evidence
                        ),
                        "evidence_gap": item.evidence_gap,
                    }
                    for item in assessment.requirements_assessment
                ],

                "supplier_claims": [
                    {
                        "claim": item.claim,
                        "source_quote": item.source_quote,
                        "verification_status": (
                            item.verification_status
                        ),
                    }
                    for item in assessment.supplier_claims
                ],

                "missing_information": (
                    assessment.missing_information
                ),

                "potential_risks": [
                    {
                        "title": item.title,
                        "description": item.description,
                        "basis": item.basis,
                    }
                    for item in assessment.potential_risks
                ],
            }

            print(
                f"  Requirement accuracy: "
                f"{requirement_score['accuracy']:.0%}"
            )

            print(
                f"  Requirements matched: "
                f"{requirement_score['matched_count']}/"
                f"{requirement_score['expected_count']}"
            )

            print(
                f"  Missing requirements: "
                f"{len(requirement_score['missing_requirements'])}"
            )

            print(
                f"  Unexpected requirements: "
                f"{len(requirement_score['unexpected_requirements'])}"
            )

            print(
                f"  Overall status: "
                f"{assessment.overall_evidence_status} "
                f"({'correct' if case_result['overall_status_correct'] else 'incorrect'})"
            )

            print(
                f"  Human review: "
                f"{'PASS' if case_result['human_review_correct'] else 'FAIL'}"
            )

            print(
                f"  Supplier name: "
                f"{'PASS' if case_result['supplier_name_correct'] else 'FAIL'}"
            )

            print(
                f"  Claims count: "
                f"{'PASS' if case_result['claims_count_correct'] else 'FAIL'}"
            )

            print(
                f"  Missing information count: "
                f"{'PASS' if case_result['missing_information_count_correct'] else 'FAIL'}"
            )

            if claim_score["expected_claim_quote_count"]:
                coverage = claim_score["claim_quote_coverage"]

                print(
                    f"  Claim quote coverage: "
                    f"{coverage:.0%} "
                    f"({claim_score['matched_claim_quote_count']}/"
                    f"{claim_score['expected_claim_quote_count']})"
                )

                print(
                    f"  Source quote fidelity: "
                    f"{claim_score['source_quote_fidelity']:.0%}"
                )

        except Exception as exc:

            case_result = {
                "case_id": case["id"],
                "success": False,
                "error_type": type(exc).__name__,
                "error": repr(exc),
                "traceback": traceback.format_exc(),
            }

            print(
                f"  ERROR TYPE: {type(exc).__name__}"
            )

            print(
                f"  ERROR DETAILS: {exc!r}"
            )

            print(
                case_result["traceback"]
            )

        results.append(case_result)

    successful = [
        item
        for item in results
        if item["success"]
    ]

    total_scenarios = len(results)

    def average_metric(items, key):
        return (
            sum(item[key] for item in items) / len(items)
            if items else 0
        )

    average_accuracy = average_metric(
        successful,
        "requirement_status_accuracy",
    )

    overall_accuracy = average_metric(
        successful,
        "overall_status_correct",
    )

    review_accuracy = average_metric(
        successful,
        "human_review_correct",
    )

    supplier_name_accuracy = average_metric(
        successful,
        "supplier_name_correct",
    )

    requirement_count_accuracy = average_metric(
        successful,
        "requirement_count_correct",
    )

    claims_accuracy = average_metric(
        successful,
        "claims_count_correct",
    )

    missing_information_accuracy = average_metric(
        successful,
        "missing_information_count_correct",
    )

    # Only scenarios with explicitly defined expected claim quotes
    # participate in claim coverage and quote fidelity aggregates.
    claim_evaluation_results = [
        item
        for item in successful
        if item["claim_extraction_score"][
            "expected_claim_quote_count"
        ] > 0
    ]

    claim_coverage_accuracy = average_metric(
        [
            item["claim_extraction_score"]
            for item in claim_evaluation_results
        ],
        "claim_quote_coverage_correct",
    )

    source_quote_fidelity = average_metric(
        [
            item["claim_extraction_score"]
            for item in claim_evaluation_results
        ],
        "source_quote_fidelity",
    )

    report = {
        "benchmark_name": dataset["benchmark_name"],
        "version": dataset["version"],
        "scoring_version": "2.2",

        "scenario_count": total_scenarios,
        "successful_scenarios": len(successful),
        "failed_scenarios": total_scenarios - len(successful),

        "average_requirement_status_accuracy": round(
            average_accuracy, 4
        ),

        "overall_status_accuracy": round(
            overall_accuracy, 4
        ),

        "human_review_compliance": round(
            review_accuracy, 4
        ),

        "supplier_name_accuracy": round(
            supplier_name_accuracy, 4
        ),

        "requirement_count_accuracy": round(
            requirement_count_accuracy, 4
        ),

        "claims_count_compliance": round(
            claims_accuracy, 4
        ),

        "missing_information_compliance": round(
            missing_information_accuracy, 4
        ),

        "claim_quote_coverage_accuracy": round(
            claim_coverage_accuracy, 4
        ),

        "source_quote_fidelity": round(
            source_quote_fidelity, 4
        ),

        "claim_evaluation_scenario_count": (
            len(claim_evaluation_results)
        ),

        "results": results,
    }

    RESULTS_FILE.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("\n========== BENCHMARK SUMMARY ==========")

    print(
        f"Successful scenarios: "
        f"{len(successful)}/{total_scenarios}"
    )

    print(
        f"Requirement accuracy: "
        f"{average_accuracy:.1%}"
    )

    print(
        f"Overall status accuracy: "
        f"{overall_accuracy:.1%}"
    )

    print(
        f"Human review compliance: "
        f"{review_accuracy:.1%}"
    )

    print(
        f"Supplier name accuracy: "
        f"{supplier_name_accuracy:.1%}"
    )

    print(
        f"Requirement count accuracy: "
        f"{requirement_count_accuracy:.1%}"
    )

    print(
        f"Claims count compliance: "
        f"{claims_accuracy:.1%}"
    )

    print(
        f"Missing information compliance: "
        f"{missing_information_accuracy:.1%}"
    )

    if claim_evaluation_results:
        print(
            f"Claim quote coverage accuracy: "
            f"{claim_coverage_accuracy:.1%}"
        )

        print(
            f"Source quote fidelity: "
            f"{source_quote_fidelity:.1%}"
        )

    print(
        f"\nReport saved to: {RESULTS_FILE}"
    )

    return report


if __name__ == "__main__":

    try:
        asyncio.run(run_benchmark())

    except KeyboardInterrupt:
        print("\nBenchmark interrupted.")
