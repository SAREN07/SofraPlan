import os
from decimal import Decimal

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.db.models import Ingredient, Recipe
from app.db.session import database_url
from app.db.transactions import lock_workspace

pytestmark = pytest.mark.skipif(os.environ.get("SOFRAPLAN_RUN_DB_TESTS") != "1", reason="Explicit isolated PostgreSQL test opt-in required")

TABLES = {"recipes", "ingredients", "recipe_ingredients", "pantry_items", "meal_plans", "planned_meals"}


@pytest.fixture(scope="module")
def engine():
    url = database_url(test=True)
    config = Config("alembic.ini")
    config.attributes["database_url"] = url
    engine = create_engine(url)
    try:
        # Never downgrade an existing populated database; require a fresh test DB.
        with engine.connect() as conn:
            assert conn.scalar(text("SELECT current_database()")) == url.database
            existing = set(inspect(conn).get_table_names())
            assert not existing, f"Test database must be empty, found {existing}"
        command.upgrade(config, "head")
        assert set(inspect(engine).get_table_names()) == TABLES | {"alembic_version"}
        command.check(config)
        command.downgrade(config, "base")
        assert not TABLES.intersection(inspect(engine).get_table_names())
        command.upgrade(config, "head")
        try:
            yield engine
        finally:
            command.downgrade(config, "base")
            with engine.begin() as conn:
                conn.execute(text("DROP TABLE IF EXISTS alembic_version"))
    finally:
        engine.dispose()


@pytest.fixture
def conn(engine):
    with engine.connect() as conn:
        tx = conn.begin()
        conn.execute(text("INSERT INTO recipes(id,title,servings,instructions) VALUES (101,'Soup',2,'Cook'), (102,'Rice',2,'Boil')"))
        conn.execute(text("INSERT INTO ingredients(id,name,unit,unit_price,dietary_class) VALUES (201,'Rice','g',0.012345,'plant')"))
        conn.execute(text("INSERT INTO recipe_ingredients VALUES (101,201,12.345)"))
        conn.execute(text("INSERT INTO pantry_items VALUES (201,1.234)"))
        conn.execute(text("INSERT INTO meal_plans VALUES (1,100.00,2,1,'none')"))
        conn.execute(text("INSERT INTO planned_meals VALUES (1,1,101)"))
        try:
            yield conn
        finally:
            tx.rollback()


@pytest.mark.parametrize("sql", [
    "INSERT INTO ingredients(name,unit,unit_price,dietary_class) VALUES ('Rice','g',0,'plant')",
    "INSERT INTO ingredients(name,unit,unit_price,dietary_class) VALUES (' ','g',0,'plant')",
    "UPDATE recipes SET title = ' ' WHERE id=101",
    "UPDATE recipes SET instructions = '' WHERE id=101",
    "UPDATE recipes SET servings = 0 WHERE id=101",
    "UPDATE ingredients SET unit='kg' WHERE id=201",
    "UPDATE ingredients SET dietary_class='invalid' WHERE id=201",
    "UPDATE ingredients SET unit_price=-1 WHERE id=201",
    "UPDATE ingredients SET unit_price='NaN' WHERE id=201",
    "UPDATE ingredients SET unit_price='Infinity' WHERE id=201",
    "UPDATE ingredients SET unit_price=100000000 WHERE id=201",
    "INSERT INTO recipe_ingredients VALUES (101,201,1)",
    "INSERT INTO recipe_ingredients VALUES (102,999,1)",
    "UPDATE recipe_ingredients SET quantity=0",
    "UPDATE recipe_ingredients SET quantity='NaN'",
    "UPDATE recipe_ingredients SET quantity='-Infinity'",
    "UPDATE recipe_ingredients SET quantity=1000000000",
    "INSERT INTO pantry_items VALUES (201,1)",
    "UPDATE pantry_items SET available_quantity=0",
    "UPDATE pantry_items SET available_quantity=-1",
    "UPDATE pantry_items SET available_quantity='NaN'",
    "INSERT INTO meal_plans VALUES (2,100,2,1,'none')",
    "UPDATE meal_plans SET budget=0",
    "UPDATE meal_plans SET budget='NaN'",
    "UPDATE meal_plans SET household_size=11",
    "UPDATE meal_plans SET dinner_count=8",
    "UPDATE meal_plans SET dietary_preference='invalid'",
    "INSERT INTO planned_meals VALUES (1,2,101)",
    "INSERT INTO planned_meals VALUES (1,1,102)",
    "INSERT INTO planned_meals VALUES (1,8,102)",
    "INSERT INTO planned_meals VALUES (1,2,999)",
    "DELETE FROM ingredients WHERE id=201",
    "DELETE FROM recipes WHERE id=101",
])
def test_invalid_relational_data(conn, sql):
    with pytest.raises(DBAPIError) as caught:
        with conn.begin_nested():
            conn.execute(text(sql))
    assert caught.value.orig.sqlstate in {"23503", "23001", "23505", "23514", "22003"}


def test_orm_decimal_and_identity(conn):
    with Session(bind=conn, join_transaction_mode="create_savepoint") as session:
        ingredient = Ingredient(name="Free water", unit="mL", unit_price=Decimal("0"), dietary_class="unknown")
        recipe = Recipe(title="Tea", servings=1, instructions="Boil")
        session.add_all([ingredient, recipe])
        session.flush()
        assert ingredient.id is not None and recipe.id is not None
        session.expire_all()
        assert ingredient.unit_price == Decimal("0.000000")
        assert session.scalar(select(Ingredient.unit_price).where(Ingredient.id == 201)) == Decimal("0.012345")
        session.commit()


def test_cascades(conn):
    conn.execute(text("DELETE FROM meal_plans WHERE id=1"))
    assert conn.scalar(text("SELECT count(*) FROM planned_meals")) == 0
    conn.execute(text("DELETE FROM recipes WHERE id=101"))
    assert conn.scalar(text("SELECT count(*) FROM recipe_ingredients")) == 0
    assert conn.scalar(text("SELECT count(*) FROM pantry_items")) == 1


def test_rollback_preserves_plan(conn):
    with pytest.raises(RuntimeError):
        with conn.begin_nested():
            conn.execute(text("DELETE FROM meal_plans"))
            raise RuntimeError("simulated failure")
    assert conn.scalar(text("SELECT count(*) FROM meal_plans")) == 1
    assert conn.scalar(text("SELECT count(*) FROM planned_meals")) == 1


def test_workspace_lock(conn):
    with Session(bind=conn, join_transaction_mode="create_savepoint") as session:
        lock_workspace(session)
        assert conn.scalar(text("SELECT count(*) FROM pg_locks WHERE locktype='advisory' AND pid=pg_backend_pid()")) >= 1
