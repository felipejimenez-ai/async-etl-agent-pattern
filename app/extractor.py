from __future__ import annotations

import asyncio

from app.source_data import SOURCE_DOCTORS


async def fetch_doctors(source_delay_seconds: float) -> list[dict]:
    await asyncio.sleep(source_delay_seconds)
    return [dict(record) for record in SOURCE_DOCTORS]
