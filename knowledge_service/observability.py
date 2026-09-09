from __future__ import annotations

"""Low-cardinality, content-free service metrics."""

import threading
import time
from collections import Counter
from typing import Any


class KnowledgeMetrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counters: Counter[str] = Counter()
        self._latency_ms: list[int] = []

    def record_retrieval(
        self,
        *,
        status: str,
        backend: str,
        latency_ms: int,
        filtered_count: int = 0,
        error_code: str | None = None,
    ) -> None:
        with self._lock:
            self._counters[f"retrieval_requests_total|status={status}|backend={backend}"] += 1
            self._counters["retrieval_acl_filtered_total"] += max(0, int(filtered_count))
            if error_code:
                self._counters[f"retrieval_errors_total|code={error_code}"] += 1
            self._latency_ms.append(max(0, int(latency_ms)))
            if len(self._latency_ms) > 2048:
                del self._latency_ms[: len(self._latency_ms) - 2048]

    def record_sync(self, *, status: str, changed: int, failed: int, blocked: int) -> None:
        with self._lock:
            self._counters[f"sync_runs_total|status={status}"] += 1
            self._counters["sync_changed_total"] += max(0, changed)
            self._counters["sync_failed_total"] += max(0, failed)
            self._counters["sync_blocked_total"] += max(0, blocked)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            latencies = sorted(self._latency_ms)
            def percentile(fraction: float) -> int:
                if not latencies:
                    return 0
                index = min(len(latencies) - 1, max(0, int(len(latencies) * fraction) - 1))
                return latencies[index]

            return {
                "counters": dict(sorted(self._counters.items())),
                "retrieval_latency_ms": {
                    "count": len(latencies),
                    "p50": percentile(0.50),
                    "p95": percentile(0.95),
                    "p99": percentile(0.99),
                    "max": latencies[-1] if latencies else 0,
                },
                "generated_at_epoch": int(time.time()),
            }
