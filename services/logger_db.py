# services/logger_db.py
import logging
from logging.handlers import RotatingFileHandler
import os
from sqlalchemy import create_engine, Column, Integer, Text, String, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
import datetime

# Setup file logging
os.makedirs("logs", exist_ok=True)
logger = logging.getLogger("llm_app")
logger.setLevel(logging.INFO)
fh = RotatingFileHandler("logs/app.log", maxBytes=10*1024*1024, backupCount=5)
formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
fh.setFormatter(formatter)
logger.addHandler(fh)

# SQLite for sessions
Base = declarative_base()
engine = create_engine("sqlite:///llm_sessions.db", echo=False, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)

class ChatSession(Base):
    __tablename__ = "chat_sessions"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    messages = Column(Text)  # JSON dump of messages

Base.metadata.create_all(bind=engine)

def persist_session(name, messages_json):
    db = SessionLocal()
    try:
        rec = ChatSession(name=name, messages=messages_json)
        db.add(rec)
        db.commit()
        logger.info("Saved session %s", name)
    except Exception as e:
        logger.exception("Could not persist session %s: %s", name, e)
    finally:
        db.close()