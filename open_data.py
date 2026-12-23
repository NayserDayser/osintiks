"""Доступ только на чтение к rf_open_data.sqlite3. Рабочую базу приложения не затрагивает."""
import os, sqlite3
from contextlib import closing
from pathlib import Path
from opentrace.config import DATA_DIR
from opentrace.services.matching import normalize_name

TABLES = {"organization": "organizations", "government_entity": "government_entities", "settlement": "settlements",
          "municipality": "municipalities", "address": "addresses"}

def default_path() -> Path:
    return Path(os.environ.get("OPENTRACE_OPEN_DB") or DATA_DIR / "rf_open_data.sqlite3")

class OpenDataRepository:
    def __init__(self, path=None):
        self.path = Path(path or default_path())
        if not self.path.is_file():
            raise FileNotFoundError(f"База открытых данных не найдена: {self.path}")

    def _query(self, sql, args=()):
        with closing(sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            return [dict(r) for r in db.execute(sql, args)]

    def regions(self):
        return self._query("SELECT id,name,status_note FROM regions WHERE is_active=1 ORDER BY name")

    def search(self, text, entity_type=None, region_id=None, limit=100):
        words = normalize_name(text).split()
        if not words:
            return []
        sql = ("SELECT s.entity_type,s.entity_id,s.name,r.name AS region FROM search_index s "
               "LEFT JOIN regions r ON r.id=s.region_id WHERE search_index MATCH ?")
        args = [" ".join(f'"{w}"*' for w in words)]
        if entity_type:
            sql += " AND s.entity_type=?"; args.append(entity_type)
        if region_id:
            sql += " AND s.region_id=?"; args.append(region_id)
        # сначала точное название, затем крупные населённые пункты, затем текстовая релевантность
        pop = ("(SELECT max(value) FROM statistics st WHERE s.entity_type='settlement' AND st.settlement_id=s.entity_id)")
        sql += f" ORDER BY (s.name=? COLLATE NOCASE) DESC, (s.entity_type='settlement' AND (SELECT type FROM settlements x WHERE x.id=s.entity_id)='г') DESC, {pop} DESC, bm25(search_index,10.0,1.0) LIMIT ?"
        exact = text.strip().replace("ё", "е").replace("Ё", "Е")
        return self._query(sql, args + [exact, limit])

    def card(self, entity_type, entity_id):
        table = TABLES[entity_type]
        rows = self._query(f"SELECT t.*,s.name AS source_name,s.attribution FROM {table} t JOIN sources s ON s.id=t.source_id WHERE t.id=?", (entity_id,))
        if not rows:
            return None
        card = rows[0]
        card["identifiers"] = self._query("SELECT scheme,value FROM entity_identifiers WHERE entity_type=? AND entity_id=?", (entity_type, entity_id))
        if card.get("region_id"):
            region = self._query("SELECT name,status_note FROM regions WHERE id=?", (card["region_id"],))[0]
            card["region"], card["status_note"] = region["name"], region["status_note"]
        return card

    def sources(self):
        return self._query("SELECT name,url,license,attribution,coverage FROM sources ORDER BY name")

    def as_record(self, entity_type, entity_id) -> dict:
        """Адаптер к модели opentrace.db.models.Record (для save_record)."""
        c = self.card(entity_type, entity_id)
        name = c.get("name") or c.get("full_address")
        return {"name": name[:500], "normalized_name": normalize_name(name)[:500], "source": c["source_name"][:200],
                "source_url": c["source_url"], "external_id": f"{entity_type}:{c['original_id']}"[:300],
                "description": ", ".join(filter(None, (c.get("region"), c.get("address"), "лицензия " + c["data_license"]))),
                "score": 0.0, "is_organization": entity_type in ("organization", "government_entity")}
