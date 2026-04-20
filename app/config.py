from dataclasses import dataclass
import os
from pathlib import Path


@dataclass
class Settings:
    source_delay_seconds: float = float(os.getenv("SOURCE_DELAY_SECONDS", "2.5"))
    scheduler_hour_utc: int = int(os.getenv("SCHEDULER_HOUR_UTC", "2"))
    database_path: str = os.getenv(
        "DATABASE_PATH",
        str(Path(__file__).resolve().parent.parent / "serving.db"),
    )
