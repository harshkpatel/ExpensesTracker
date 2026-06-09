import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DEFAULT_ALLOWED_ORIGINS = (
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3001",
)


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    database_url: str = "sqlite:///./data/expenses.db"
    receipt_storage_dir: str = "./data/receipts"
    allowed_origins: tuple[str, ...] = DEFAULT_ALLOWED_ORIGINS
    default_currency: str = "CAD"
    max_receipt_upload_mb: int = 10

    @property
    def receipt_storage_path(self) -> Path:
        return Path(self.receipt_storage_dir)


@lru_cache
def get_settings() -> Settings:
    return Settings(
        database_url=os.getenv("DATABASE_URL", "sqlite:///./data/expenses.db"),
        receipt_storage_dir=os.getenv("RECEIPT_STORAGE_DIR", "./data/receipts"),
        allowed_origins=tuple(
            _split_csv(os.getenv("ALLOWED_ORIGINS", ",".join(DEFAULT_ALLOWED_ORIGINS)))
        ),
        default_currency=os.getenv("DEFAULT_CURRENCY", "CAD"),
        max_receipt_upload_mb=int(os.getenv("MAX_RECEIPT_UPLOAD_MB", "10")),
    )
