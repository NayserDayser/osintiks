import hashlib, json, logging, sqlite3, subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
log = logging.getLogger("opendata")

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def git_fetch(repo):
    """Клонирует или обновляет публичный репозиторий; возвращает папку."""
    dest = RAW / repo.split("/")[1]
    cmd = ["git", "-C", str(dest), "pull", "-q", "--ff-only"] if dest.exists() else \
          ["git", "clone", "-q", "--depth", "1", f"https://github.com/{repo}", str(dest)]
    subprocess.run(cmd, check=True, timeout=280)
    return dest

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()

def connect(path):
    db = sqlite3.connect(path)
    db.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))
    db.execute("PRAGMA journal_mode=WAL")
    return db

class Run:
    """Один запуск импортёра: происхождение, upsert и статистика."""
    def __init__(self, db, key, meta):
        self.db, self.key, self.meta, self.at = db, key, meta, now()
        db.execute("INSERT INTO sources(key,name,url,license,attribution,coverage) VALUES(?,?,?,?,?,?) "
                   "ON CONFLICT(key) DO UPDATE SET name=excluded.name,url=excluded.url,license=excluded.license,attribution=excluded.attribution,coverage=excluded.coverage",
                   (key, meta["name"], meta["url"], meta["license"], meta["attribution"], meta["coverage"]))
        self.sid = db.execute("SELECT id FROM sources WHERE key=?", (key,)).fetchone()[0]
        self.received = self.imported = self.skipped = self.errors = 0
        self.messages = []
        self._seen = set()

    def upsert(self, table, oid, *, raw=None, url=None, confidence=None, **f):
        if table not in self._seen:   # не виденное в этом запуске останется is_active=0
            self.db.execute(f"UPDATE {table} SET is_active=0 WHERE source_id=?", (self.sid,))
            self._seen.add(table)
        f.update(source_id=self.sid, source_url=url or self.meta["url"], collected_at=self.at, updated_at=self.at,
                 data_license=self.meta["license"], original_id=str(oid), is_active=1,
                 confidence=confidence or self.meta.get("confidence", 0.7),
                 raw_data=json.dumps(raw, ensure_ascii=False, separators=(",", ":")) if raw is not None else None)
        cols = list(f)
        upd = ",".join(f"{c}=excluded.{c}" for c in cols if c not in ("source_id", "original_id", "collected_at", "updated_at"))
        # updated_at меняется только при изменении содержимого
        same = " AND ".join(f"{c} IS excluded.{c}" for c in f if c not in ("collected_at", "updated_at", "is_active", "source_id", "original_id"))
        sql = (f"INSERT INTO {table}({','.join(cols)}) VALUES({','.join('?' * len(cols))}) ON CONFLICT(source_id,original_id) DO UPDATE SET {upd},"
               f"updated_at=CASE WHEN {same} THEN {table}.updated_at ELSE excluded.updated_at END RETURNING id")
        return self.db.execute(sql, list(f.values())).fetchone()[0]

    def bad(self, msg):
        self.errors += 1
        if len(self.messages) < 20:
            self.messages.append(msg)
