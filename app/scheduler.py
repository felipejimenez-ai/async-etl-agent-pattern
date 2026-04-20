from __future__ import annotations

from typing import Callable

try:
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
except ImportError:  # pragma: no cover
    class AsyncIOScheduler:  # type: ignore[override]
        def __init__(self):
            self.jobs = []

        def add_job(self, func, trigger, hour, minute, id, replace_existing):
            self.jobs.append(
                {
                    "func": func,
                    "trigger": trigger,
                    "hour": hour,
                    "minute": minute,
                    "id": id,
                    "replace_existing": replace_existing,
                }
            )

        def start(self):
            return None

        def shutdown(self):
            return None


def start_scheduler(*, scheduler_hour_utc: int, run_job: Callable[[], object]) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        run_job,
        trigger="cron",
        hour=scheduler_hour_utc,
        minute=0,
        id="doctor-sync-nightly",
        replace_existing=True,
    )
    scheduler.start()
    return scheduler
