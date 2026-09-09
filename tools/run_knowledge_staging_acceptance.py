from __future__ import annotations

"""Run a secret-safe staging smoke, load, or soak acceptance pass.

The runner intentionally talks only to the public read boundary. It reads the
bearer token from an environment variable and never writes the token, query
text, result content, or response bodies to the evidence report.
"""

import argparse
import json
import math
import os
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluate_knowledge_retrieval import load_cases  # noqa: E402


MAX_RESPONSE_BYTES = 1_048_576
PROVENANCE_PREFIXES = ("sources/evidence/", "runtime/knowledge/")
READ_ONLY_TOOLS = {"knowledge_search", "knowledge_get_document", "knowledge_index_status"}
MANAGEMENT_NAMES = {"rebuild", "publish", "promote", "rollback", "sync", "index"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def percentile(values: list[int], fraction: float) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, math.ceil(len(ordered) * fraction) - 1))
    return ordered[index]


def safe_base_url(value: str) -> str:
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("base URL must be an HTTP(S) URL")
    host = parsed.hostname
    if parsed.port:
        host = f"{host}:{parsed.port}"
    return urlunsplit((parsed.scheme, host, parsed.path.rstrip("/"), "", ""))


class StagingProbe:
    def __init__(self, base_url: str, token: str, timeout_seconds: float) -> None:
        self.base_url = safe_base_url(base_url)
        self.token = token
        self.timeout_seconds = timeout_seconds

    def request(self, method: str, path: str, payload: Mapping[str, Any] | None = None, *, authenticate: bool = True) -> dict[str, Any]:
        body = None
        headers = {
            "Accept": "application/json",
            "X-Correlation-ID": f"staging-{uuid.uuid4().hex}",
        }
        if payload is not None:
            body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if authenticate:
            headers["Authorization"] = f"Bearer {self.token}"
        request = Request(f"{self.base_url}{path}", data=body, headers=headers, method=method)
        started = time.perf_counter()
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
                status_code = int(response.getcode())
        except HTTPError as error:
            raw = error.read(MAX_RESPONSE_BYTES + 1)
            status_code = int(error.code)
        except (TimeoutError, URLError, OSError):
            return {
                "status_code": 0,
                "latency_ms": max(0, int((time.perf_counter() - started) * 1000)),
                "payload": {},
                "transport_error": True,
            }
        if len(raw) > MAX_RESPONSE_BYTES:
            return {
                "status_code": status_code,
                "latency_ms": max(0, int((time.perf_counter() - started) * 1000)),
                "payload": {},
                "oversized_response": True,
            }
        try:
            response_payload = json.loads(raw.decode("utf-8")) if raw else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            response_payload = {}
        return {
            "status_code": status_code,
            "latency_ms": max(0, int((time.perf_counter() - started) * 1000)),
            "payload": response_payload if isinstance(response_payload, dict) else {},
        }


def _result_failures(payload: Mapping[str, Any], case: Mapping[str, Any], profile: str) -> tuple[list[str], dict[str, Any]]:
    failures: list[str] = []
    results = payload.get("results")
    if not isinstance(results, list):
        failures.append("results_missing")
        results = []
    status = str(payload.get("status") or "")
    expected_documents = {str(value) for value in case.get("expectedDocuments", [])}
    expected_document_mode = str(case.get("expectedDocumentsMode") or "any")
    expected_status = str(case.get("expectedStatus") or "")
    is_negative = case.get("answerable") is False or not expected_documents
    returned_documents = [str(item.get("document_id")) for item in results if isinstance(item, Mapping) and item.get("document_id")]
    if expected_status and status != expected_status:
        failures.append(f"unexpected_status:{status or 'missing'}")
    if expected_status in {"blocked", "partial", "stale", "unavailable"} and results:
        failures.append("unexpected_results_for_non_success_status")
    if not expected_status:
        if is_negative:
            if status != "empty" or results:
                failures.append("negative_query_returned_evidence")
        else:
            if status != "success":
                failures.append(f"unexpected_status:{status or 'missing'}")
            returned_set = set(returned_documents)
            documents_match = (
                expected_documents.issubset(returned_set)
                if expected_document_mode == "all"
                else bool(expected_documents.intersection(returned_set))
            )
            if not documents_match:
                failures.append("expected_document_missing")
    expected_units = {str(value) for value in case.get("expectedSourceUnits", [])}
    if expected_units and not any(
        expected_units.intersection({str(unit) for unit in item.get("source_units", [])})
        for item in results
        if isinstance(item, Mapping)
    ):
        failures.append("expected_source_unit_missing")
    expected_revisions = {str(value) for value in case.get("expectedSourceRevisions", [])}
    if expected_revisions and not any(
        str(item.get("source_revision") or "") in expected_revisions
        for item in results
        if isinstance(item, Mapping)
    ):
        failures.append("expected_source_revision_missing")
    provenance_complete = True
    for item in results:
        if not isinstance(item, Mapping):
            provenance_complete = False
            continue
        provenance = item.get("provenance")
        workspace = str(provenance.get("workspace_path") or "") if isinstance(provenance, Mapping) else ""
        evidence_id = str(provenance.get("evidence_id") or "") if isinstance(provenance, Mapping) else ""
        if not workspace.startswith(PROVENANCE_PREFIXES) or not evidence_id:
            provenance_complete = False
    if results and not provenance_complete:
        failures.append("provenance_incomplete")
    diagnostics = payload.get("diagnostics")
    if not isinstance(diagnostics, Mapping) or not diagnostics.get("trace_id"):
        failures.append("trace_id_missing")
    safe = {
        "case_id": str(case.get("id") or "unknown"),
        "kind": str(case.get("kind") or "unknown"),
        "profile": profile,
        "status": status,
        "expected_status": expected_status or None,
        "expected_status_hit": not expected_status or status == expected_status,
        "returned_count": len(results),
        "document_ids": returned_documents[:20],
        "expected_documents_mode": expected_document_mode,
        "expected_document_count": len(expected_documents),
        "returned_expected_document_count": len(expected_documents.intersection(set(returned_documents))),
        "expected_documents_hit": (
            expected_documents.issubset(set(returned_documents))
            if expected_document_mode == "all"
            else bool(expected_documents.intersection(set(returned_documents)))
        ) if expected_documents else True,
        "expected_source_revision_hit": bool(
            expected_revisions
            and any(
                str(item.get("source_revision") or "") in expected_revisions
                for item in results
                if isinstance(item, Mapping)
            )
        ) if expected_revisions else True,
        "index_revision": payload.get("index_revision"),
        "provenance_complete": provenance_complete,
        "passed": not failures,
        "failures": failures,
    }
    return failures, safe


def probe_case(probe: StagingProbe, case: Mapping[str, Any], profile: str) -> dict[str, Any]:
    response = probe.request(
        "POST",
        "/v1/knowledge/search",
        {
            "query": str(case.get("query") or ""),
            "top_k": int(case.get("topK", 5)),
            "retrieval_profile": profile,
        },
    )
    payload = response["payload"]
    failures: list[str] = []
    safe: dict[str, Any]
    if response["status_code"] != 200:
        failures.append(f"http_status:{response['status_code']}")
        safe = {
            "case_id": str(case.get("id") or "unknown"),
            "kind": str(case.get("kind") or "unknown"),
            "profile": profile,
            "status": "transport_or_http_failure",
            "returned_count": 0,
            "document_ids": [],
            "index_revision": None,
            "provenance_complete": False,
            "passed": False,
            "failures": failures,
        }
    else:
        failures, safe = _result_failures(payload, case, profile)
    safe["http_status"] = response["status_code"]
    safe["latency_ms"] = response["latency_ms"]
    return safe


def probe_health(probe: StagingProbe) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    for path, expected_status in (("/livez", 200), ("/readyz", 200), ("/v1/knowledge/health", 200)):
        response = probe.request("GET", path, authenticate=False)
        payload = response["payload"]
        health = payload.get("health") if isinstance(payload.get("health"), Mapping) else payload
        checks.append(
            {
                "path": path,
                "http_status": response["status_code"],
                "latency_ms": response["latency_ms"],
                "passed": response["status_code"] == expected_status,
                "ready": health.get("ready") if isinstance(health, Mapping) else None,
                "state": health.get("state") if isinstance(health, Mapping) else None,
                "index_revision": health.get("index_revision") if isinstance(health, Mapping) else None,
                "backend": health.get("backend") if isinstance(health, Mapping) else None,
            }
        )
    return {"passed": all(bool(check["passed"]) for check in checks), "checks": checks}


def probe_security(probe: StagingProbe, query: str) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    unauthenticated = probe.request("POST", "/v1/knowledge/search", {"query": query, "top_k": 1}, authenticate=False)
    checks.append({"name": "search_requires_auth", "http_status": unauthenticated["status_code"], "passed": unauthenticated["status_code"] == 401})

    body_identity = probe.request("POST", "/v1/knowledge/search", {"query": query, "top_k": 1, "subject": "attacker"})
    checks.append({"name": "body_identity_rejected", "http_status": body_identity["status_code"], "passed": body_identity["status_code"] == 403})

    management = probe.request("POST", "/v1/knowledge/rebuild", {})
    checks.append({"name": "management_api_not_exposed", "http_status": management["status_code"], "passed": management["status_code"] == 404})

    mcp_list = probe.request("POST", "/mcp", {"jsonrpc": "2.0", "id": "tools-list", "method": "tools/list", "params": {}}, authenticate=False)
    tool_names: set[str] = set()
    result = mcp_list["payload"].get("result") if isinstance(mcp_list["payload"], Mapping) else None
    structured = result.get("structuredContent") if isinstance(result, Mapping) else None
    tools = structured.get("tools") if isinstance(structured, Mapping) else None
    if isinstance(tools, list):
        tool_names = {str(tool.get("name")) for tool in tools if isinstance(tool, Mapping) and tool.get("name")}
    checks.append(
        {
            "name": "mcp_read_only_tools",
            "http_status": mcp_list["status_code"],
            "tool_names": sorted(tool_names),
            "passed": mcp_list["status_code"] == 200 and tool_names == READ_ONLY_TOOLS and not tool_names.intersection(MANAGEMENT_NAMES),
        }
    )

    mcp_call = probe.request(
        "POST",
        "/mcp",
        {
            "jsonrpc": "2.0",
            "id": "knowledge-search",
            "method": "tools/call",
            "params": {"name": "knowledge_search", "arguments": {"query": query, "top_k": 1, "retrieval_profile": "hybrid_v1"}},
        },
    )
    checks.append({"name": "mcp_search_call", "http_status": mcp_call["status_code"], "passed": mcp_call["status_code"] == 200})
    return {"passed": all(bool(check["passed"]) for check in checks), "checks": checks}


def run_cases(probe: StagingProbe, cases: list[Mapping[str, Any]], profile: str, request_count: int, concurrency: int) -> list[dict[str, Any]]:
    jobs = [cases[index % len(cases)] for index in range(request_count)]
    if concurrency <= 1:
        return [probe_case(probe, case, profile) for case in jobs]
    records: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(probe_case, probe, case, profile) for case in jobs]
        for future in as_completed(futures):
            records.append(future.result())
    return records


def summarize_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    latencies = [int(record.get("latency_ms", 0)) for record in records]
    failures = [record for record in records if not record.get("passed")]
    by_case: dict[str, dict[str, Any]] = {}
    for record in records:
        case_id = str(record.get("case_id") or "unknown")
        bucket = by_case.setdefault(case_id, {"requests": 0, "passed": 0, "failed": 0, "latencies_ms": []})
        bucket["requests"] += 1
        bucket["passed"] += int(bool(record.get("passed")))
        bucket["failed"] += int(not record.get("passed"))
        bucket["latencies_ms"].append(int(record.get("latency_ms", 0)))
    for bucket in by_case.values():
        values = bucket.pop("latencies_ms")
        bucket["p50_ms"] = percentile(values, 0.50)
        bucket["p95_ms"] = percentile(values, 0.95)
        bucket["p99_ms"] = percentile(values, 0.99)
    return {
        "requests": len(records),
        "passed": len(records) - len(failures),
        "failed": len(failures),
        "latency_ms": {
            "p50": percentile(latencies, 0.50),
            "p95": percentile(latencies, 0.95),
            "p99": percentile(latencies, 0.99),
            "max": max(latencies, default=0),
        },
        "by_case": by_case,
        "failure_samples": [
            {
                "case_id": item.get("case_id"),
                "failures": item.get("failures", [])[:10],
                "http_status": item.get("http_status"),
            }
            for item in failures[:20]
        ],
        "sample_results": records[:20],
        "passed": not failures,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run secret-safe staging acceptance for the Knowledge retrieval boundary")
    parser.add_argument("--base-url", default=os.environ.get("KNOWLEDGE_BASE_URL", ""))
    parser.add_argument("--token-env", default="KNOWLEDGE_SMOKE_TOKEN")
    parser.add_argument("--cases", type=Path, default=ROOT / "catalog/knowledge-evaluation.json")
    parser.add_argument("--profile", default="hybrid_v1")
    parser.add_argument("--environment", default="staging")
    parser.add_argument("--mode", choices=("smoke", "load", "soak"), default="smoke")
    parser.add_argument("--requests", type=int, default=100, help="Number of requests for load mode")
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--duration-seconds", type=float, default=0, help="Required positive duration for soak mode")
    parser.add_argument("--interval-seconds", type=float, default=60)
    parser.add_argument("--timeout-seconds", type=float, default=10)
    parser.add_argument("--p95-slo-ms", type=int, default=0, help="Optional p95 threshold; zero disables the threshold")
    parser.add_argument(
        "--permission-token-env",
        default="",
        help="Optional environment variable for a low-privilege bearer token used only by permission cases",
    )
    parser.add_argument("--skip-security-tests", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    if not args.base_url:
        parser.error("--base-url or KNOWLEDGE_BASE_URL is required")
    if args.mode == "load" and args.requests < 1:
        parser.error("--requests must be positive in load mode")
    if args.mode == "soak" and (args.duration_seconds <= 0 or args.interval_seconds < 0):
        parser.error("soak mode requires --duration-seconds > 0 and --interval-seconds >= 0")
    if args.concurrency < 1 or args.timeout_seconds <= 0:
        parser.error("concurrency and timeout must be positive")
    token = os.environ.get(args.token_env, "").strip()
    if not token:
        parser.error(f"the bearer token must be supplied through {args.token_env}; it is never accepted as a CLI argument")
    cases = load_cases(args.cases)
    active_cases = [case for case in cases if not bool(case.get("skipStagingAcceptance"))]
    if not active_cases:
        parser.error("the evaluation case file must contain at least one staging case")
    skipped_case_ids = [str(case.get("id") or "unknown") for case in cases if case not in active_cases]
    permission_cases = [case for case in cases if str(case.get("kind") or "") == "permission"]
    permission_token = ""
    if args.permission_token_env:
        permission_token = os.environ.get(args.permission_token_env, "").strip()
        if not permission_token:
            parser.error(f"the permission bearer token must be supplied through {args.permission_token_env}")

    started_at = utc_now()
    probe = StagingProbe(args.base_url, token, args.timeout_seconds)
    health = probe_health(probe)
    security = {"passed": True, "checks": []}
    if not args.skip_security_tests:
        security = probe_security(probe, str(active_cases[0].get("query") or "health check"))

    if args.mode == "smoke":
        records = run_cases(probe, active_cases, args.profile, len(active_cases), 1)
    elif args.mode == "load":
        records = run_cases(probe, active_cases, args.profile, args.requests, args.concurrency)
    else:
        records = []
        deadline = time.monotonic() + args.duration_seconds
        batch_size = max(len(active_cases), args.concurrency)
        while time.monotonic() < deadline or not records:
            records.extend(run_cases(probe, active_cases, args.profile, batch_size, args.concurrency))
            remaining = deadline - time.monotonic()
            if remaining > 0 and args.interval_seconds > 0:
                time.sleep(min(args.interval_seconds, remaining))

    workload = summarize_records(records)
    if args.p95_slo_ms > 0 and workload["latency_ms"]["p95"] > args.p95_slo_ms:
        workload["passed"] = False
        workload.setdefault("failure_samples", []).append(
            {"case_id": "__slo__", "failures": [f"p95_above_slo:{args.p95_slo_ms}"], "http_status": 200}
        )
    permission_workload: dict[str, Any] = {
        "configured": bool(permission_token),
        "case_ids": [str(case.get("id") or "unknown") for case in permission_cases],
        "passed": True,
        "workload": None,
    }
    if permission_token and permission_cases:
        permission_probe = StagingProbe(args.base_url, permission_token, args.timeout_seconds)
        permission_records = run_cases(permission_probe, permission_cases, args.profile, len(permission_cases), 1)
        permission_workload["workload"] = summarize_records(permission_records)
        permission_workload["passed"] = bool(permission_workload["workload"]["passed"])
    report = {
        "schemaVersion": "1.0.0",
        "tool": "knowledge-staging-acceptance-v1",
        "environment": args.environment,
        "mode": args.mode,
        "base_url": probe.base_url,
        "profile": args.profile,
        "case_count": len(active_cases),
        "skipped_case_ids": skipped_case_ids,
        "started_at": started_at,
        "finished_at": utc_now(),
        "health": health,
        "security": security,
        "workload": workload,
        "permission_acceptance": permission_workload,
        "passed": bool(
            health["passed"]
            and security["passed"]
            and workload["passed"]
            and permission_workload["passed"]
        ),
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
