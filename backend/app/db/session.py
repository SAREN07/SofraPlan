import os
from functools import lru_cache

from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session


def database_url(*, test: bool = False) -> URL:
    name = os.environ.get("SOFRAPLAN_TEST_DB" if test else "SOFRAPLAN_DB", "sofraplan_test" if test else "sofraplan")
    if test and (not name.endswith("_test") or name == os.environ.get("SOFRAPLAN_DB", "sofraplan")):
        raise RuntimeError("An isolated _test database is required")
    return URL.create(
        "postgresql+psycopg",
        username=os.environ.get("SOFRAPLAN_DB_USER", "sofraplan_app"),
        password=os.environ["SOFRAPLAN_DB_PASSWORD"],
        host=os.environ.get("SOFRAPLAN_DB_HOST", "localhost"),
        port=int(os.environ.get("SOFRAPLAN_DB_PORT", "5433")),
        database=name,
    )


@lru_cache(maxsize=1)
def get_engine():
    return create_engine(database_url(), pool_pre_ping=True)


def get_db():
    with Session(get_engine()) as session:
        yield session
