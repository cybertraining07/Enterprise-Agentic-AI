\# Evaluation and Observability



\## Overview



Enterprise-Agentic-AI uses automated regression tests, a focused evidence-quality benchmark, deterministic evaluation checks, negative controls, and local OpenTelemetry tracing.



The evaluation focuses on distinguishing supplier claims from documentary evidence, assigning appropriate evidence statuses, preserving supporting quotations, and retaining human-review safeguards.



## Regression Tests

The backend test suite currently reports:

- **49 tests passed**
- **2 non-blocking deprecation warnings**

The warnings concern an unset `pytest-asyncio` fixture loop-scope configuration
and Starlette's deprecated integration with `httpx` in `TestClient`.
Neither warning currently causes test failures.


Run from the `backend` directory:



```powershell

$env:PYTHONPATH = (Get-Location).Path

python -m pytest -q

```



\## Evidence-Quality Benchmark



The benchmark uses eight synthetic procurement scenarios to evaluate evidence classification.



\*\*Evaluation configuration:\*\*



\- Provider: Ollama

\- Model: `qwen3:4b-openhands`

\- Paid API fallback: disabled

\- Dataset: `backend/benchmark-results/evidence\_quality\_dataset.json`

\- Runner: `backend/scripts/run\_evidence\_quality\_benchmark.py`

\- Latest report: `backend/benchmark-results/evidence\_quality\_run\_20270102\_054842.json`



\### Results



| Case | Scenario | Expected status | Result |

|---|---|---|---|

| E01 | Attached delivery report supports performance | Supported | Pass |

| E02 | Delivery guarantee without supporting records | Insufficient evidence | Pass |

| E03 | Quality statement; certification not supplied | Insufficient evidence | Pass |

| E04 | Supplier-reported delivery figures; log not attached | Insufficient evidence | Pass |

| E05 | Attached delivery report shows performance below guarantee | Partially supported | Pass |

| E06 | Company background without financial evidence | Not demonstrated | Pass |

| E07 | Attached certificate missing expiry and scope details | Partially supported | Pass |

| E08 | Attached itemized pricing schedule | Supported | Pass |



\*\*Latest benchmark result: 8/8 cases passed (100%).\*\*



This is a small, targeted synthetic benchmark. It demonstrates performance on the tested scenarios, not general accuracy across all procurement proposals.



During E01, the initial model response contained an inaccurate quotation (`025` instead of `2025`). Quotation validation detected the discrepancy and triggered a correction call. The case ultimately passed.



\## Evaluation Checks and Negative Controls



Additional evaluation checks reported:



\- \*\*Deterministic evaluation: 9/9 checks passed.\*\*

\- \*\*Quote validation: 6/6 quotations passed.\*\*

\- \*\*Negative controls: 5/5 injected defects detected.\*\*



The negative controls test detection of:



1\. Fabricated quotations.

2\. Invalid evidence statuses.

3\. Unsupported evidence being accepted.

4\. Removal of required human review.

5\. Removal of missing-information details.



These results apply to the specific checks performed and do not establish that every possible failure will be detected.



\## Local Tracing and Observability



The backend uses OpenTelemetry tracing for important operations:



\- `procurement.analyze` — procurement proposal analysis.

\- `llm.chat` — local language-model interactions.



Trace information includes operation duration, success or failure, exception type, trace identifiers, and selected summary metadata.



Trace events are also written locally to:



`backend/trace-results/procurement-traces.jsonl`



The implementation avoids recording proposal text, prompts, model responses, or function arguments in trace events.



\*\*Integration status:\*\* Local OpenTelemetry tracing is implemented. Export to the Future AGI platform is not yet implemented.



\## Reproducing the Evaluation



From the repository root, activate the virtual environment:



```powershell

.\\.venv\\Scripts\\Activate.ps1

```



Run the regression tests:



```powershell

cd .\\backend

$env:PYTHONPATH = (Get-Location).Path

python -m pytest -q

```



Run a fresh evidence-quality benchmark when needed:



```powershell

python .\\scripts\\run\_evidence\_quality\_benchmark.py

```



The benchmark uses the configured local Ollama model. The recorded eight-case run took approximately 23 minutes.



\## Limitations



\- The evidence-quality benchmark contains only eight synthetic scenarios.

\- Results depend on proposal content and local language-model behavior.

\- Passing tests do not guarantee that every unsupported claim or classification error will be detected.

\- Verbatim quotation checks do not independently establish semantic relevance or the truth of a source document.

\- Human review remains required; the system does not replace procurement decision-makers.

\- Future AGI platform export is not yet implemented.



\## Responsible Use



The system is designed to support procurement reviewers, not make autonomous supplier-selection decisions.



Users should examine the original proposal and supporting documents, verify important claims independently, and review flagged missing information before making procurement decisions.

