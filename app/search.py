from __future__ import annotations

from collections import Counter

from app.db import get_connection


def _tokenize(text: str) -> list[str]:
    return [token for token in text.lower().replace(",", " ").split() if token]


def _semantic_score(query: str, search_text: str) -> float:
    query_tokens = Counter(_tokenize(query))
    search_tokens = Counter(_tokenize(search_text))
    overlap = sum((query_tokens & search_tokens).values())
    if overlap == 0:
        return 0.0
    return overlap / max(sum(query_tokens.values()), 1)


def search_doctors(database_path: str, city: str, query: str, limit: int = 5) -> list[dict]:
    normalized_city = city.strip().lower()
    with get_connection(database_path) as connection:
        rows = connection.execute(
            """
            SELECT id, name, specialty, city, bio, search_text, available_in_days, ingested_at
            FROM doctors
            WHERE city = ?
            """,
            (normalized_city,),
        ).fetchall()

    results = []
    for row in rows:
        score = _semantic_score(query=query, search_text=row["search_text"])
        if score <= 0:
            continue
        results.append(
            {
                "id": row["id"],
                "name": row["name"],
                "specialty": row["specialty"],
                "city": row["city"],
                "bio": row["bio"],
                "available_in_days": row["available_in_days"],
                "ingested_at": row["ingested_at"],
                "semantic_score": round(score, 3),
            }
        )

    results.sort(key=lambda item: (item["semantic_score"], -item["available_in_days"]), reverse=True)
    return results[:limit]
