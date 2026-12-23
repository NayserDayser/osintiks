from opentrace.db.database import SessionLocal
from opentrace.db.models import AuditEvent

def log_event(action: str, details: str = ""):
    with SessionLocal() as session:
        session.add(AuditEvent(action=action, details=details[:4000]))
        session.commit()
