from __future__ import annotations

import asyncio
import logging
import sqlite3
import time
from collections.abc import Awaitable, Callable
from typing import Any

from app.checks import CheckOutcome, check_dns, check_http
from app.config import Settings
from app.db import Database, isoformat, utc_now

logger = logging.getLogger("netwatch.checks")

CheckRunner = Callable[[dict[str, Any], Settings], Awaitable[CheckOutcome]]


async def run_target_check(target: dict[str, Any], settings: Settings) -> CheckOutcome:
    if target["kind"] == "http":
        return await check_http(
            target["address"],
            float(target["timeout_seconds"]),
            settings.allow_private_targets,
        )
    return await check_dns(
        target["address"],
        target["record_type"] or "A",
        float(target["timeout_seconds"]),
    )


async def check_and_store(
    target: dict[str, Any],
    settings: Settings,
    database: Database,
    runner: CheckRunner = run_target_check,
) -> None:
    started = time.monotonic()
    try:
        outcome = await asyncio.wait_for(
            runner(target, settings), timeout=float(target["timeout_seconds"])
        )
    except TimeoutError:
        outcome = CheckOutcome(False, {}, "Check timed out")
    except Exception:
        # A check failure must not stop other targets or expose a request URL/exception.
        outcome = CheckOutcome(False, {}, "Unexpected check error")
    duration_ms = (time.monotonic() - started) * 1000
    status = "up" if outcome.ok else "down"
    try:
        database.save_result(
            target["id"],
            isoformat(utc_now()),
            status,
            duration_ms,
            outcome.details,
            outcome.error,
        )
    except Exception:
        logger.exception(
            "result_persist_failed",
            extra={"netwatch_fields": {"target_id": target["id"]}},
        )
        return
    logger.info(
        "check_finished",
        extra={
            "netwatch_fields": {
                "target_id": target["id"],
                "status": status,
                "duration_ms": round(duration_ms, 2),
            }
        },
    )


async def scheduler_loop(
    database: Database, settings: Settings, runner: CheckRunner = run_target_check
) -> None:
    semaphore = asyncio.Semaphore(settings.max_concurrent_checks)
    active: set[asyncio.Task[None]] = set()
    max_pending = min(100, settings.max_concurrent_checks * 4)
    last_prune = 0.0

    async def bounded_check(target: dict[str, Any]) -> None:
        async with semaphore:
            await check_and_store(target, settings, database, runner)

    try:
        while True:
            active = {task for task in active if not task.done()}
            available_slots = max(0, max_pending - len(active))
            now = time.monotonic()
            if now - last_prune >= 3600:
                try:
                    database.prune_results(settings.retention_days)
                except sqlite3.Error:
                    logger.exception("retention_cleanup_failed")
                last_prune = now
            if available_slots:
                try:
                    due_targets = database.due_targets(limit=min(100, available_slots))
                except sqlite3.Error:
                    logger.exception("scheduler_query_failed")
                    await asyncio.sleep(1)
                    continue
                for target in due_targets:
                    task = asyncio.create_task(bounded_check(target))
                    active.add(task)
            await asyncio.sleep(1)
    finally:
        if active:
            await asyncio.gather(*active, return_exceptions=True)
