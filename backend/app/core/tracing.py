import json
import logging
import threading
import time
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from typing import Callable, ParamSpec, TypeVar

from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    ConsoleSpanExporter,
    SimpleSpanProcessor,
)
from opentelemetry.trace import Status, StatusCode


logger = logging.getLogger(__name__)

P = ParamSpec("P")
R = TypeVar("R")

_TRACE_DIR = Path(__file__).resolve().parents[2] / "trace-results"
_TRACE_FILE = _TRACE_DIR / "procurement-traces.jsonl"

_write_lock = threading.Lock()

_provider = TracerProvider(
    resource=Resource.create({
        "service.name": "enterprise-agentic-ai",
        "service.version": "0.1.0",
    })
)

_provider.add_span_processor(
    SimpleSpanProcessor(ConsoleSpanExporter())
)

_tracer = _provider.get_tracer("enterprise-agentic-ai")


def _summarize_result(result: object) -> dict:
    """Extract safe metadata without recording business document content."""

    summary = {
        "result_type": type(result).__name__,
    }

    if isinstance(result, str):
        summary["response_characters"] = len(result)
        return summary

    requirements = getattr(result, "requirements_assessment", None)

    if requirements is not None:
        counts = {}

        for item in requirements:
            status = str(getattr(item, "status", "Unknown"))
            counts[status] = counts.get(status, 0) + 1

        summary["requirement_count"] = len(requirements)
        summary["requirement_status_counts"] = counts

    claims = getattr(result, "supplier_claims", None)
    if claims is not None:
        summary["supplier_claim_count"] = len(claims)

    missing = getattr(result, "missing_information", None)
    if missing is not None:
        summary["missing_information_count"] = len(missing)

    overall_status = getattr(
        result,
        "overall_evidence_status",
        None,
    )
    if overall_status is not None:
        summary["overall_evidence_status"] = str(overall_status)

    human_review = getattr(
        result,
        "human_review_required",
        None,
    )
    if human_review is not None:
        summary["human_review_required"] = bool(human_review)

    review_status = getattr(
        result,
        "human_review_status",
        None,
    )
    if review_status is not None:
        summary["human_review_status"] = str(review_status)

    return summary


def _write_event(event: dict) -> None:
    """Append one sanitized trace event to the local JSONL file."""

    try:
        _TRACE_DIR.mkdir(parents=True, exist_ok=True)

        with _write_lock:
            with _TRACE_FILE.open("a", encoding="utf-8") as file:
                file.write(
                    json.dumps(event, ensure_ascii=False) + "\n"
                )

    except OSError:
        logger.exception("Could not write local trace event.")


def trace_async(operation_name: str) -> Callable:
    """Trace an async operation without recording its input arguments."""

    def decorator(func: Callable[P, R]) -> Callable[P, R]:

        @wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs):
            started = time.perf_counter()
            event = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "operation": operation_name,
                "success": False,
            }

            with _tracer.start_as_current_span(operation_name) as span:
                try:
                    result = await func(*args, **kwargs)

                    duration_ms = round(
                        (time.perf_counter() - started) * 1000,
                        2,
                    )

                    summary = _summarize_result(result)

                    event.update({
                        "success": True,
                        "duration_ms": duration_ms,
                        **summary,
                    })

                    span.set_attribute("operation.success", True)
                    span.set_attribute(
                        "operation.duration_ms",
                        duration_ms,
                    )

                    for key, value in summary.items():
                        if isinstance(value, (str, int, float, bool)):
                            span.set_attribute(
                                f"result.{key}",
                                value,
                            )

                    if "requirement_count" in summary:
                        span.set_attribute(
                            "result.requirement_count",
                            summary["requirement_count"],
                        )

                    if "supplier_claim_count" in summary:
                        span.set_attribute(
                            "result.supplier_claim_count",
                            summary["supplier_claim_count"],
                        )

                    if "missing_information_count" in summary:
                        span.set_attribute(
                            "result.missing_information_count",
                            summary["missing_information_count"],
                        )

                    return result

                except Exception as exc:
                    duration_ms = round(
                        (time.perf_counter() - started) * 1000,
                        2,
                    )

                    event.update({
                        "duration_ms": duration_ms,
                        "exception_type": type(exc).__name__,
                    })

                    span.set_attribute("operation.success", False)
                    span.set_attribute(
                        "operation.duration_ms",
                        duration_ms,
                    )
                    span.set_attribute(
                        "error.type",
                        type(exc).__name__,
                    )
                    span.set_status(
                        Status(StatusCode.ERROR)
                    )

                    raise

                finally:
                    span_context = span.get_span_context()

                    event["trace_id"] = format(
                        span_context.trace_id,
                        "032x",
                    )
                    event["span_id"] = format(
                        span_context.span_id,
                        "016x",
                    )

                    _write_event(event)

        return wrapper

    return decorator
