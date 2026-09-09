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

    def record_retrieval(self, *, status: str, backend: str, latency_ms: int) -> None:
        with self._lock:
            self._counters[f"retrieval_requests_total|status={status}|backend={backend}"] += 1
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
            p95_index = max(0, int(len(latencies) * 0.95) - 1) if latencies else 0
            return {
                "counters": dict(sorted(self._counters.items())),
                "retrieval_latency_ms": {
                    "count": len(latencies),
                    "p50": latencies[len(latencies) // 2] if latencies else 0,
                    "p95": latencies[p95_index] if latencies else 0,
                    "max": latencies[-1] if latencies else 0,
                },
                "generated_at_epoch": int(time.time()),
            }
