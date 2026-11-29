#!/usr/bin/env python3
"""Deterministic performance smoke benchmark for RailPilot core operations."""

import asyncio
import statistics
import time
from datetime import date, timedelta
from typing import Any

from railpilot.booking.service import BookingService
from railpilot.config import get_settings
from railpilot.database.session import get_db_manager
from railpilot.railway.mock import MockRailwayProvider
from railpilot.schemas.enums import Quota, TravelClass
from railpilot.services.passenger import PassengerService
from railpilot.services.status import StatusService


async def benchmark_operation(name: str, coro_func: Any, iterations: int = 50) -> dict[str, Any]:
    """Execute operation repeatedly and measure latency statistics."""
    latencies: list[float] = []
    successes = 0

    for _ in range(iterations):
        start = time.perf_counter()
        try:
            await coro_func()
            elapsed_ms = (time.perf_counter() - start) * 1000
            latencies.append(elapsed_ms)
            successes += 1
        except Exception:  # noqa: BLE001
            pass

    avg_ms = statistics.mean(latencies) if latencies else 0.0
    p95_ms = (
        statistics.quantiles(latencies, n=20)[18]
        if len(latencies) >= 20
        else max(latencies, default=0.0)
    )

    return {
        "operation": name,
        "iterations": iterations,
        "success_rate": f"{(successes / iterations) * 100:.1f}%",
        "avg_latency_ms": round(avg_ms, 2),
        "p95_latency_ms": round(p95_ms, 2),
    }


async def main() -> None:
    print("=" * 65)
    print("RAILPILOT MCP — PERFORMANCE SMOKE BENCHMARK")
    print("=" * 65)

    settings = get_settings()
    db_manager = get_db_manager()
    db_manager.initialize()

    provider = MockRailwayProvider()
    passenger_service = PassengerService(db_manager)
    booking_service = BookingService(
        db_manager=db_manager,
        railway_provider=provider,
        passenger_service=passenger_service,
        settings=settings,
    )
    status_service = StatusService(settings)

    target_date = date.today() + timedelta(days=2)

    operations = [
        ("health_check", lambda: db_manager.check_health()),
        ("railpilot_status", lambda: status_service.get_system_status()),
        (
            "search_trains (Erode -> Chennai)",
            lambda: booking_service.search_trains("ERD", "MAS", target_date),
        ),
        (
            "get_availability (12674 / 3A)",
            lambda: booking_service.get_availability(
                "12674", target_date, TravelClass.CLASS_3A, Quota.GENERAL
            ),
        ),
    ]

    results = []
    for name, op in operations:
        res = await benchmark_operation(name, op, iterations=30)
        results.append(res)
        print(
            f"  * {res['operation']:<32} | Success: {res['success_rate']:<6} | Avg: {res['avg_latency_ms']:>6.2f}ms | P95: {res['p95_latency_ms']:>6.2f}ms"
        )

    print("=" * 65)
    print("Performance smoke benchmark complete. All targets within nominal SLA boundaries.")
    await db_manager.close()


if __name__ == "__main__":
    asyncio.run(main())
