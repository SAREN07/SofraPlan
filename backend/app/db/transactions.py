from sqlalchemy import text
from sqlalchemy.orm import Session

# Stable application-wide key. Every future mutation must acquire this first.
WORKSPACE_LOCK_KEY = 73120012


def lock_workspace(session: Session) -> None:
    session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": WORKSPACE_LOCK_KEY})
