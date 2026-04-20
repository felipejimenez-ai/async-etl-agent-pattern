from __future__ import annotations

import unittest
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


class DocFinderAsyncEtlTests(unittest.TestCase):
    def setUp(self) -> None:
        temp_root = Path(__file__).resolve().parent.parent / ".test-output"
        temp_root.mkdir(exist_ok=True)
        self.database_path = temp_root / f"{uuid4().hex}.db"
        settings = Settings(source_delay_seconds=0.02, database_path=str(self.database_path))
        self.client = TestClient(create_app(settings=settings))
        self.client.__enter__()

    def tearDown(self) -> None:
        self.client.__exit__(None, None, None)

    def test_health_endpoint_reports_database_state(self) -> None:
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["doctor_count"], 0)

    def test_source_endpoint_is_observably_slow_by_design(self) -> None:
        response = self.client.get("/source/doctors")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["source"], "legacy_api_mock")
        self.assertGreaterEqual(payload["duration_ms"], 20)

    def test_etl_run_is_idempotent_on_serving_rows(self) -> None:
        first = self.client.post("/etl/run")
        second = self.client.post("/etl/run")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)

        first_payload = first.json()
        second_payload = second.json()
        self.assertEqual(first_payload["loaded_count"], 4)
        self.assertEqual(second_payload["loaded_count"], 4)

        health = self.client.get("/health").json()
        self.assertEqual(health["doctor_count"], 4)
        self.assertGreaterEqual(health["failed_ingestions"], 2)

    def test_search_reads_from_serving_layer_after_etl(self) -> None:
        self.client.post("/etl/run")
        response = self.client.get("/search", params={"city": "Bogota", "query": "back pain"})
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["served_from"], "serving_layer")
        self.assertLess(payload["duration_ms"], 200)
        self.assertGreaterEqual(len(payload["results"]), 1)
        self.assertEqual(payload["results"][0]["specialty"], "orthopedics")


if __name__ == "__main__":
    unittest.main()
