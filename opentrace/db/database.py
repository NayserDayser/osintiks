from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from opentrace.config import DB_URL
from opentrace.db.models import Base

engine = create_engine(DB_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

def init_db():
    Base.metadata.create_all(engine)
