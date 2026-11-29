"""Lightweight operational metrics collector for RailPilot."""

import time
from collections import defaultdict
from dataclasses import dataclass, field
from threading import Lock
from typing import Any

from railpilot.database.session import get_db_manager


@dataclass
class MetricsCollector:
    """Thread-safe application metrics accumulator."""

    _lock: Lock = field(default_factory=Lock)

    # HTTP Metrics
    http_requests: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    http_errors: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    http_latencies_ms: list[float] = field(default_factory=list)

    # MCP Tool Metrics
    mcp_tool_calls: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    mcp_tool_failures: dict[str, int] = field(default_factory=lambda: defaultdict(int))

    # Domain Operations
    booking_operations: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    tatkal_jobs: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    browser_sessions: dict[str, int] = field(default_factory=lambda: defaultdict(int))

    # Memory Engine
    memory_queries: int = 0
    memory_cache_hits: int = 0
    memory_cache_misses: int = 0

    def record_http_request(
        self, method: str, path: str, status_code: int, duration_ms: float
    ) -> None:
        """Record an incoming HTTP request."""
        with self._lock:
            key = f"{method.upper()}:{path}:{status_code}"
            self.http_requests[key] += 1
            if status_code >= 400:
                self.http_errors[str(status_code)] += 1
            if len(self.http_latencies_ms) > 1000:
                self.http_latencies_ms.pop(0)
            self.http_latencies_ms.append(duration_ms)

    def record_mcp_call(self, tool_name: str) -> None:
        """Record an execution of an MCP domain tool."""
        with self._lock:
            self.mcp_tool_calls[tool_name] += 1

    def record_mcp_failure(self, tool_name: str, error_code: str = "ERROR") -> None:
        """Record a failure of an MCP domain tool."""
        with self._lock:
            self.mcp_tool_failures[f"{tool_name}:{error_code}"] += 1

    def record_booking_op(self, operation: str) -> None:
        """Record a booking domain action."""
        with self._lock:
            self.booking_operations[operation] += 1

    def record_tatkal_job(self, event: str) -> None:
        """Record a Tatkal scheduler job lifecycle event."""
        with self._lock:
            self.tatkal_jobs[event] += 1

    def record_browser_session(self, event: str) -> None:
        """Record a browser session lifecycle event."""
        with self._lock:
            self.browser_sessions[event] += 1

    def record_memory_query(self) -> None:
        """Record a preference memory query."""
        with self._lock:
            self.memory_queries += 1

    def record_memory_cache_hit(self) -> None:
        """Record a preference cache hit."""
        with self._lock:
            self.memory_cache_hits += 1

    def record_memory_cache_miss(self) -> None:
        """Record a preference cache miss."""
        with self._lock:
            self.memory_cache_misses += 1

    def get_summary(self) -> dict[str, Any]:
        """Return a structured summary of current application metrics."""
        with self._lock:
            avg_latency = (
                sum(self.http_latencies_ms) / len(self.http_latencies_ms)
                if self.http_latencies_ms
                else 0.0
            )
            db_status = get_db_manager().get_pool_status()
            return {
                "http": {
                    "total_requests": sum(self.http_requests.values()),
                    "total_errors": sum(self.http_errors.values()),
                    "avg_latency_ms": round(avg_latency, 2),
                },
                "mcp": {
                    "total_calls": sum(self.mcp_tool_calls.values()),
                    "total_failures": sum(self.mcp_tool_failures.values()),
                    "tool_calls": dict(self.mcp_tool_calls),
                },
                "domain": {
                    "booking_operations": dict(self.booking_operations),
                    "tatkal_jobs": dict(self.tatkal_jobs),
                    "browser_sessions": dict(self.browser_sessions),
                },
                "memory": {
                    "queries": self.memory_queries,
                    "cache_hits": self.memory_cache_hits,
                    "cache_misses": self.memory_cache_misses,
                },
                "database_pool": db_status,
                "timestamp": int(time.time()),
            }

    def format_prometheus(self) -> str:
        """Render metrics in Prometheus exposition format without sensitive labels."""
        summary = self.get_summary()
        lines = [
            "# HELP railpilot_http_requests_total Total HTTP requests handled",
            "# TYPE railpilot_http_requests_total counter",
            f"railpilot_http_requests_total {summary['http']['total_requests']}",
            "# HELP railpilot_http_errors_total Total HTTP error responses",
            "# TYPE railpilot_http_errors_total counter",
            f"railpilot_http_errors_total {summary['http']['total_errors']}",
            "# HELP railpilot_http_avg_latency_ms Average HTTP latency in milliseconds",
            "# TYPE railpilot_http_avg_latency_ms gauge",
            f"railpilot_http_avg_latency_ms {summary['http']['avg_latency_ms']}",
            "# HELP railpilot_mcp_tool_calls_total Total FastMCP tool invocations",
            "# TYPE railpilot_mcp_tool_calls_total counter",
            f"railpilot_mcp_tool_calls_total {summary['mcp']['total_calls']}",
            "# HELP railpilot_mcp_tool_failures_total Total FastMCP tool failures",
            "# TYPE railpilot_mcp_tool_failures_total counter",
            f"railpilot_mcp_tool_failures_total {summary['mcp']['total_failures']}",
            "# HELP railpilot_memory_queries_total Total memory preference queries",
            "# TYPE railpilot_memory_queries_total counter",
            f"railpilot_memory_queries_total {summary['memory']['queries']}",
            "# HELP railpilot_memory_cache_hits_total Total memory cache hits",
            "# TYPE railpilot_memory_cache_hits_total counter",
            f"railpilot_memory_cache_hits_total {summary['memory']['cache_hits']}",
            "# HELP railpilot_memory_cache_misses_total Total memory cache misses",
            "# TYPE railpilot_memory_cache_misses_total counter",
            f"railpilot_memory_cache_misses_total {summary['memory']['cache_misses']}",
        ]
        return "\n".join(lines) + "\n"


_metrics_collector: MetricsCollector | None = None


def get_metrics_collector() -> MetricsCollector:
    """Return singleton metrics collector."""
    global _metrics_collector  # noqa: PLW0603
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector()
    return _metrics_collector
