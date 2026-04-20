from __future__ import annotations

from app.extractor import fetch_doctors
from app.loader import log_failed_records, upsert_doctors
from app.transformer import transform_doctors


async def run_ingestion_pipeline(*, database_path: str, source_delay_seconds: float) -> dict:
    raw_records = await fetch_doctors(source_delay_seconds=source_delay_seconds)
    transformed, failures = transform_doctors(raw_records)
    loaded_count = upsert_doctors(database_path=database_path, records=transformed)
    failed_count = log_failed_records(database_path=database_path, failures=failures)
    return {
        "source_count": len(raw_records),
        "loaded_count": loaded_count,
        "failed_count": failed_count,
    }
