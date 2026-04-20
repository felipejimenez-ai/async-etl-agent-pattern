from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import asdict
from time import perf_counter

from fastapi import FastAPI, HTTPException, Query

from app.config import Settings
from app.db import get_connection, initialize_database
from app.extractor import fetch_doctors
from app.pipeline import run_ingestion_pipeline
from app.scheduler import start_scheduler
from app.search import search_doctors


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        initialize_database(app_settings.database_path)

        async def scheduled_job() -> None:
            await run_ingestion_pipeline(
                database_path=app_settings.database_path,
                source_delay_seconds=app_settings.source_delay_seconds,
            )

        app.state.settings = app_settings
        app.state.scheduler = start_scheduler(
            scheduler_hour_utc=app_settings.scheduler_hour_utc,
            run_job=scheduled_job,
        )
        yield
        scheduler = getattr(app.state, "scheduler", None)
        if scheduler is not None:
            shutdown = getattr(scheduler, "shutdown", None)
            if shutdown is not None:
                shutdown()

    app = FastAPI(
        title="DocFinder Async ETL",
        version="0.1.0",
        lifespan=lifespan,
    )

    @app.get("/health")
    async def health() -> dict:
        with get_connection(app.state.settings.database_path) as connection:
            doctor_count = connection.execute("SELECT COUNT(*) FROM doctors").fetchone()[0]
            failed_count = connection.execute("SELECT COUNT(*) FROM failed_ingestions").fetchone()[0]

        return {
            "status": "ok",
            "database_path": app.state.settings.database_path,
            "doctor_count": doctor_count,
            "failed_ingestions": failed_count,
            "settings": asdict(app.state.settings),
        }

    @app.get("/source/doctors")
    async def source_doctors() -> dict:
        started_at = perf_counter()
        records = await fetch_doctors(source_delay_seconds=app.state.settings.source_delay_seconds)
        duration_ms = round((perf_counter() - started_at) * 1000, 1)
        return {
            "source": "legacy_api_mock",
            "duration_ms": duration_ms,
            "records": records,
            "observed_behavior": "slow_upstream_source",
            "record_count": len(records),
        }

    @app.post("/etl/run")
    async def run_etl() -> dict:
        started_at = perf_counter()
        result = await run_ingestion_pipeline(
            database_path=app.state.settings.database_path,
            source_delay_seconds=app.state.settings.source_delay_seconds,
        )
        duration_ms = round((perf_counter() - started_at) * 1000, 1)
        return {
            "status": "completed",
            "duration_ms": duration_ms,
            **result,
        }

    @app.get("/search")
    async def search(
        city: str = Query(..., min_length=2),
        query: str = Query(..., min_length=2),
    ) -> dict:
        started_at = perf_counter()
        results = search_doctors(
            database_path=app.state.settings.database_path,
            city=city,
            query=query,
        )
        duration_ms = round((perf_counter() - started_at) * 1000, 1)
        if not results:
            raise HTTPException(
                status_code=404,
                detail="No serving-layer results found. Run /etl/run first or broaden the query.",
            )
        return {
            "served_from": "serving_layer",
            "duration_ms": duration_ms,
            "city": city.strip().lower(),
            "query": query,
            "results": results,
        }

    return app


app = create_app()
