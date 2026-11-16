# Backward-compatibility alias: re-export from backend.core.database
from backend.core.database import Base, engine, SessionLocal, get_db

__all__ = ["Base", "engine", "SessionLocal", "get_db"]
