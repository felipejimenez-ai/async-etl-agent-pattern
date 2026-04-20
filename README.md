# Async ETL Agent Pattern

A portfolio project that shows why a live AI agent should not call a slow upstream API during a user conversation, and how asynchronous ETL transforms that dependency into a fast serving layer.

## Related Article

This mini-project proves the execution claims in the article: [Asynchronous ETL Pipelines for AI Agents](https://github.com/felipehbr14/professional-aura/blob/main/topics/01-asynchronous-etl-pipelines/01-asynchronous-etl-pipelines-article.md)

## What recruiters should see in 30 seconds

- Problem: AI agent depends on slow legacy API during live chat
- Architecture decision: decouple with async ETL pipeline (extract → transform → load)
- Execution proof: FastAPI + ETL pipeline + SQLite + APScheduler + automated tests
- Measurable outcome: `/search` returns in under 200ms vs. `/source` takes 3+ seconds

## Architecture

![alt text](assets\images\architecture.png)

```mermaid
flowchart LR
    U[User query] --> S[Fast /search endpoint]
    S --> DB[(SQLite serving layer)]
    Legacy[Slow /source/doctors mock] --> E[Extractor]
    E --> T[Transformer]
    T --> L[Loader with upsert]
    L --> DB
    T --> DLQ[(failed_ingestions)]
    Job[APScheduler nightly job] --> E
```

## Before vs. After

| Path | Purpose | Expected behavior |
|---|---|---|
| `/source/doctors` | Simulated legacy upstream | Intentionally slow; represents the live dependency you should decouple |
| `/etl/run` | Background ingestion | Fetches, normalizes, upserts, and logs failed records |
| `/search` | Runtime serving path | Reads only from the prepared serving layer and returns quickly |

## Quickstart

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open:

- `http://127.0.0.1:8000/health`
- `http://127.0.0.1:8000/source/doctors`
- `http://127.0.0.1:8000/search?city=bogota&query=back pain`

Run ETL:

```bash
curl -X POST http://127.0.0.1:8000/etl/run
```

## Test command

```bash
python -m unittest discover -s tests -v
```

## Public API

- `GET /health`: service health plus serving-layer counts
- `GET /source/doctors`: mocked slow upstream API with intentional delay
- `POST /etl/run`: manual ETL trigger for demos and tests
- `GET /search?city=&query=`: fast serving-layer retrieval using strict city filtering plus lightweight semantic scoring

## Implementation notes

- The source system is mocked inside the repo so the demo is self-contained.
- SQLite stands in for the production serving database to keep setup under five minutes.
- Semantic retrieval uses deterministic token-overlap scoring instead of external embeddings in v1. That is an intentional demo simplification to avoid API-key friction while preserving the retrieval concept.
- The scheduler layer uses APScheduler when installed and falls back to a no-op scheduler in constrained environments.
