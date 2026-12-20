from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import get_settings

settings = get_settings()

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_sqlite_columns() -> None:
    """Add columns introduced after first create_all, without wiping demo data."""
    if not settings.DATABASE_URL.startswith("sqlite"):
        return
    patches = {
        "users": [
            ("dpdp_consent_at", "DATETIME"),
            ("dpdp_purpose", "TEXT"),
            ("voice_consent_at", "DATETIME"),
            ("voice_consent_purpose", "TEXT"),
        ],
        "cases": [
            ("partner_bank", "VARCHAR(150)"),
            ("bank_submission_status", "VARCHAR(120)"),
            ("bank_submission_at", "DATETIME"),
            ("licensed_route", "VARCHAR(255)"),
        ],
    }
    with engine.begin() as conn:
        for table, cols in patches.items():
            existing = {
                row[1]
                for row in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
            }
            for name, coltype in cols:
                if name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {coltype}"))
