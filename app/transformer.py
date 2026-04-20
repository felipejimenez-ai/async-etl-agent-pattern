from __future__ import annotations

from datetime import datetime, timezone


def transform_doctors(raw_records: list[dict]) -> tuple[list[dict], list[dict]]:
    transformed: list[dict] = []
    failures: list[dict] = []

    for record in raw_records:
        try:
            name = record["name"].strip()
            specialty = record["specialty"].strip().lower()
            city = record["city"].strip().lower()
            bio = record.get("bio", "").strip()
            available_in_days = int(record["available_in_days"])

            if not specialty:
                raise ValueError("specialty is required")

            search_text = " ".join([name.lower(), specialty, city, bio.lower()])

            transformed.append(
                {
                    "id": record["id"],
                    "name": name,
                    "specialty": specialty,
                    "city": city,
                    "bio": bio,
                    "search_text": search_text,
                    "available_in_days": available_in_days,
                    "ingested_at": datetime.now(timezone.utc).isoformat(),
                }
            )
        except Exception as exc:
            failures.append({"record": record, "error": str(exc)})

    return transformed, failures
