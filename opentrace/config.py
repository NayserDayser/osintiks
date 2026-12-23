import os
from pathlib import Path

ROOT = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local/share") / "OPENTRACE"
DATA_DIR, LOG_DIR = ROOT / "data", ROOT / "logs"
DB_PATH = DATA_DIR / "opentrace.sqlite3"
DB_URL = f"sqlite:///{DB_PATH.as_posix()}"
RETENTION_DAYS_DEFAULT = 30
USER_AGENT = "OPENTRACE/1.0 (desktop research tool)"
