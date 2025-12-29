from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings
import logging

logger = logging.getLogger(__name__)

# Create database engine with conditional connect_args
connect_args = {}
if "sqlite" in settings.database_url.lower():
    connect_args = {"check_same_thread": False}
    logger.info("Using SQLite database with check_same_thread=False")
else:
    logger.info(f"Using database: {settings.database_url.split('@')[-1] if '@' in settings.database_url else 'configured'}")

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    pool_pre_ping=True,  # Verify connections before using
    pool_recycle=3600  # Recycle connections after 1 hour
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()