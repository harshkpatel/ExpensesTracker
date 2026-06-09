from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from alembic import command
from alembic.config import Config

from src.core.config import get_settings


def reset_db() -> None:
    settings = get_settings()
    if settings.database_url.startswith("sqlite:///"):
        db_path = Path(settings.database_url.replace("sqlite:///", "", 1))
        if not db_path.is_absolute():
            db_path = PROJECT_ROOT / db_path
        if db_path.exists():
            db_path.unlink()
    command.upgrade(Config(PROJECT_ROOT / "alembic.ini"), "head")


if __name__ == "__main__":
    reset_db()
