import os
from decimal import Decimal

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, func, inspect, select, text
from sqlalchemy.orm import Session

from app.db.models import Ingredient, Recipe, RecipeIngredient
from app.db.session import database_url
from scripts.seed_catalogue import seed_catalogue
from scripts.validate_catalogue import load


pytestmark = pytest.mark.skipif(
    os.environ.get("SOFRAPLAN_RUN_DB_TESTS") != "1",
    reason="Dedicated PostgreSQL tests require explicit opt-in",
)


@pytest.fixture
def engine(monkeypatch):
    url = database_url(test=True)
    engine = create_engine(url)

    try:
        with engine.connect() as conn:
            assert conn.scalar(text("SELECT current_database()")) == url.database
            assert not inspect(conn).get_table_names(), (
                "Test database must be empty before migrations"
            )

        original = database_url

        monkeypatch.setattr(
            "app.db.session.database_url",
            lambda **kwargs: original(test=True),
        )

        config = Config("alembic.ini")
        command.upgrade(config, "head")

        try:
            yield engine
        finally:
            command.downgrade(config, "base")
            with engine.begin() as conn:
                conn.execute(text("DROP TABLE IF EXISTS alembic_version"))
    finally:
        engine.dispose()


def counts(engine):
    with Session(engine) as session:
        return tuple(
            session.scalar(select(func.count()).select_from(model))
            for model in (Recipe, Ingredient, RecipeIngredient)
        )


def test_seed_complete_catalogue(engine):
    with Session(engine) as session:
        result = seed_catalogue(session)

    assert result["recipes"] == 30
    assert counts(engine) == (30, 41, 260)


def test_seed_preserves_relationships(engine):
    ingredients, recipes, links = load()

    ingredient_names = {row["id"]: row["name"] for row in ingredients}
    recipe_titles = {row["id"]: row["title"] for row in recipes}

    expected = {
        (
            recipe_titles[row["recipe_id"]],
            ingredient_names[row["ingredient_id"]],
            Decimal(row["quantity"]),
        )
        for row in links
    }

    with Session(engine) as session:
        seed_catalogue(session)

    with Session(engine) as session:
        actual = set(
            session.execute(
                select(
                    Recipe.title,
                    Ingredient.name,
                    RecipeIngredient.quantity,
                )
                .select_from(RecipeIngredient)
                .join(Recipe, Recipe.id == RecipeIngredient.recipe_id)
                .join(
                    Ingredient,
                    Ingredient.id == RecipeIngredient.ingredient_id,
                )
            ).all()
        )

    assert actual == expected


def test_seed_rejects_duplicate_execution(engine):
    with Session(engine) as session:
        seed_catalogue(session)

    with Session(engine) as session:
        with pytest.raises(ValueError, match="not empty"):
            seed_catalogue(session)

    assert counts(engine) == (30, 41, 260)


def test_seed_rollback(engine, monkeypatch):
    with Session(engine) as session:
        original_flush = session.flush
        calls = 0

        def fail_second_flush(*args, **kwargs):
            nonlocal calls
            calls += 1
            original_flush(*args, **kwargs)
            if calls == 2:
                raise RuntimeError("Simulated insertion failure")

        monkeypatch.setattr(session, "flush", fail_second_flush)

        with pytest.raises(RuntimeError, match="Simulated"):
            seed_catalogue(session)

    assert counts(engine) == (0, 0, 0)


def test_invalid_dataset_preserves_database(engine, monkeypatch):
    ingredients, recipes, links = load()
    links[0]["ingredient_id"] = 999999

    monkeypatch.setattr(
        "scripts.seed_catalogue.load",
        lambda: (ingredients, recipes, links),
    )

    with Session(engine) as session:
        with pytest.raises(ValueError):
            seed_catalogue(session)

    assert counts(engine) == (0, 0, 0)
