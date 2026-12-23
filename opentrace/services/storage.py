from datetime import datetime, timedelta, timezone
from sqlalchemy import select, delete
from opentrace.db.database import SessionLocal
from opentrace.db.models import Record

def save_record(item: dict):
    with SessionLocal() as s:
        existing = s.scalar(select(Record).where(
            Record.source == item.get("source", ""),
            Record.external_id == item.get("external_id", "")
        ))
        if existing:
            existing.name = item["name"]
            existing.normalized_name = item.get("normalized_name", item["name"].casefold())
            existing.description = item.get("description", "")
            existing.source_url = item.get("source_url", "")
            existing.score = item.get("score", 0.0)
        else:
            s.add(Record(**item))
        s.commit()

def all_records():
    with SessionLocal() as s:
        return list(s.scalars(select(Record).order_by(Record.created_at.desc())).all())

def delete_record(record_id: int):
    with SessionLocal() as s:
        s.execute(delete(Record).where(Record.id == record_id))
        s.commit()

def purge_old(days: int):
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    with SessionLocal() as s:
        rows = s.scalars(select(Record)).all()
        count = 0
        for row in rows:
            created = row.created_at
            if created and created.replace(tzinfo=timezone.utc) < cutoff:
                s.delete(row); count += 1
        s.commit()
        return count
