from __future__ import annotations

import json
from typing import Iterable

from app.db import get_connection


UPSERT_SQL = """
INSERT INTO doctors (
    id,
    name,
    specialty,
    city,
    bio,
    search_text,
    available_in_days,
    ingested_at
)
VALUES (?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(id) DO UPDATE SET
    name = excluded.name,
    specialty = excluded.specialty,
    city = excluded.city,
    bio = excluded.bio,
    search_text = excluded.search_text,
    available_in_days = excluded.available_in_days,
    ingested_at = excluded.ingested_at
"""


def upsert_doctors(database_path: str, records: Iterable[dict]) -> int:
    row_count = 0
    with get_connection(database_path) as connection:
        for record in records:
            connection.execute(
                UPSERT_SQL,
                (
                    record["id"],
                    record["name"],
                    record["specialty"],
                    record["city"],
                    record["bio"],
                    record["search_text"],
                    record["available_in_days"],
                    record["ingested_at"],
                ),
            )
            row_count += 1
        connection.commit()
    return row_count


def log_failed_records(database_path: str, failures: Iterable[dict]) -> int:
    row_count = 0
    with get_connection(database_path) as connection:
        for failure in failures:
            connection.execute(
                """
                INSERT INTO failed_ingestions (record_payload, error_message)
                VALUES (?, ?)
                """,
                (
                    json.dumps(failure["record"], sort_keys=True),
                    failure["error"],
                ),
            )
            row_count += 1
        connection.commit()
    return row_count
