"""SP-26 PostgreSQL plan API integration tests."""

import os
from decimal import Decimal

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session

from app.db.session import database_url, get_db
from app.main import app
from app.api import plan


pytestmark = pytest.mark.skipif(
    os.environ.get("SOFRAPLAN_RUN_DB_TESTS") != "1",
    reason="Explicit isolated PostgreSQL test opt-in required",
)

BASE = "/api/v1/plan"


@pytest.fixture(scope="module")
def engine():
    url = database_url(test=True)
    engine = create_engine(url)

    config = Config("alembic.ini")
    config.attributes["database_url"] = url

    try:
        with engine.connect() as conn:
            assert conn.scalar(
                text("SELECT current_database()")
            ) == url.database

            assert not inspect(conn).get_table_names(), (
                "The isolated test database must be empty."
            )

        command.upgrade(config, "head")

        try:
            yield engine
        finally:
            command.downgrade(config, "base")

            with engine.begin() as conn:
                conn.execute(
                    text("DROP TABLE IF EXISTS alembic_version")
                )
    finally:
        engine.dispose()


@pytest.fixture
def client(engine):
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO ingredients
                (id, name, unit, unit_price, dietary_class)
            VALUES
                (201, 'Rice', 'g', 0.012345, 'plant'),
                (202, 'Water', 'mL', 0, 'plant'),
                (203, 'Egg', 'count', 4.500000, 'vegetarian_only')
        """))

        conn.execute(text("""
            INSERT INTO recipes
                (id, title, servings, instructions)
            VALUES (101, 'Rice dinner', 2, 'Cook')
        """))

        conn.execute(text("INSERT INTO recipe_ingredients VALUES (101, 201, 300)"))
        conn.execute(text("INSERT INTO pantry_items VALUES (201, 120)"))

    def override_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db

    try:
        with TestClient(
            app,
            raise_server_exceptions=False,
        ) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.pop(get_db, None)

        with engine.begin() as conn:
            for table in (
                "planned_meals",
                "meal_plans",
                "pantry_items",
                "recipe_ingredients",
                "recipes",
                "ingredients",
            ):
                conn.execute(text(f"DELETE FROM {table}"))


VALID = dict(budget='100.00', household_size=2, dinner_count=1, dietary_preference='vegan')


def generate(client, **changes):
    return client.post(BASE + '/generate', json={**VALID, **changes})


def test_empty(client):
    response = client.get(BASE)
    assert response.json() == {'plan': None}
    assert response.headers['cache-control'] == 'no-store'


def test_generate_and_restore(client, engine):
    response = generate(client, budget='2.22')
    assert response.status_code == 200, response.text
    body = response.json()
    assert body['plan']['summary'] == dict(budget='2.22', estimated_total='2.22', remaining_budget='0.00', over_budget=False, currency='TRY')
    assert body['grocery_list']['items'] == [dict(ingredient_id=201, name='Rice', unit='g', required_quantity='300.000', available_quantity='120.000', covered_quantity='120.000', purchase_quantity='180.000', unit_price='0.012345', estimated_cost='2.22')]
    assert client.get(BASE).json() == {'plan': body['plan']}
    assert response.headers['cache-control'] == 'no-store'
    with engine.connect() as conn:
        assert conn.scalar(text('SELECT available_quantity FROM pantry_items')) == Decimal('120')
    assert generate(client, household_size=3).status_code == 200
    assert client.get(BASE).json()['plan']['preferences']['household_size'] == 3


@pytest.mark.parametrize('changes', [dict(budget=100), dict(budget='0'), dict(budget='1.001'), dict(household_size=True), dict(household_size=11), dict(dinner_count=0), dict(dietary_preference='other'), dict(extra=1)])
def test_invalid(client, changes):
    response = generate(client, **changes)
    assert response.status_code == 422
    assert response.json()['error']['code'] == 'VALIDATION_ERROR'
    assert response.headers['cache-control'] == 'no-store'


def test_failure_preserves(client, monkeypatch):
    assert generate(client).status_code == 200
    before = client.get(BASE).json()
    response = generate(client, budget='0.01')
    assert response.status_code == 409
    assert response.json()['error']['code'] == 'NO_FEASIBLE_PLAN'
    monkeypatch.setattr('app.meal_planner.SEARCH_LIMIT', 0)
    response = generate(client)
    assert response.status_code == 409
    assert response.json()['error']['code'] == 'NO_PLAN_FOUND'
    assert client.get(BASE).json() == before


def test_rollback(client, monkeypatch):
    assert generate(client).status_code == 200
    before = client.get(BASE).json()
    original = plan.replace_active
    def fail(*args):
        original(*args)
        raise RuntimeError('Injected failure')
    monkeypatch.setattr(plan, 'replace_active', fail)
    response = generate(client, household_size=3)
    assert response.status_code == 500
    assert response.json()['error']['code'] == 'INTERNAL_ERROR'
    assert client.get(BASE).json() == before


def test_recalculate(client):
    assert generate(client, budget='2.22').status_code == 200
    assert client.delete('/api/v1/pantry/201').status_code == 204
    result = client.get(BASE).json()['plan']
    assert result['summary']['over_budget'] is True
    assert result['summary']['remaining_budget'] == '-1.48'


def test_catalogue_error(client, engine):
    with engine.begin() as conn:
        conn.execute(text('DELETE FROM recipe_ingredients'))
    response = generate(client)
    assert response.status_code == 500
    assert response.json()['error']['code'] == 'CATALOGUE_DATA_ERROR'


def test_concurrent_generation(client):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda size: generate(client, household_size=size), [2, 3]))
    assert all(r.status_code == 200 for r in results)
    saved = client.get(BASE).json()['plan']
    assert saved in [r.json()['plan'] for r in results]


def test_shared_lock(client, engine):
    from concurrent.futures import ThreadPoolExecutor, TimeoutError
    with ThreadPoolExecutor(max_workers=1) as pool:
        with engine.begin() as conn:
            conn.execute(text('SELECT pg_advisory_xact_lock(73120012)'))
            conn.execute(text('UPDATE pantry_items SET available_quantity=300'))
            future = pool.submit(generate, client)
            with pytest.raises(TimeoutError):
                future.result(timeout=0.3)
        result = future.result(timeout=10)
    assert result.status_code == 200
    assert result.json()['plan']['summary']['estimated_total'] == '0.00'


@pytest.mark.parametrize(
    "content,media_type,status,code",
    [
        ("{", "application/json", 400, "MALFORMED_JSON"),
        ("{}", "text/plain", 415, "UNSUPPORTED_MEDIA_TYPE"),
    ],
)
def test_generation_transport(client, content, media_type, status, code):
    assert generate(client).status_code == 200
    before = client.get(BASE).json()

    response = client.post(
        BASE + "/generate",
        content=content,
        headers={"Content-Type": media_type},
    )

    assert response.status_code == status
    assert response.json()["error"]["code"] == code
    assert response.headers["cache-control"] == "no-store"
    assert client.get(BASE).json() == before


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_database_unavailable(client, monkeypatch, method):
    from sqlalchemy.exc import OperationalError

    assert generate(client).status_code == 200
    before = client.get(BASE).json()

    def unavailable(*args, **kwargs):
        raise OperationalError(
            None, None, Exception("private database diagnostic")
        )

    with monkeypatch.context() as patch:
        if method == "GET":
            patch.setattr(plan, "read_active", unavailable)
            response = client.get(BASE)
        else:
            patch.setattr(plan, "load_snapshot", unavailable)
            response = generate(client)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert response.json()["error"]["details"] == []
    assert response.headers["cache-control"] == "no-store"
    assert "private database diagnostic" not in response.text
    assert client.get(BASE).json() == before


def test_calculated_read_snapshot(client, engine, monkeypatch):
    from app import plan_service

    assert generate(client, budget="2.22").status_code == 200

    original = plan_service.load_snapshot

    def update_during_read(db):
        with engine.begin() as conn:
            conn.execute(
                text("SELECT pg_advisory_xact_lock(73120012)")
            )
            conn.execute(
                text("UPDATE pantry_items SET available_quantity=300")
            )

        return original(db)

    with monkeypatch.context() as patch:
        patch.setattr(
            plan_service,
            "load_snapshot",
            update_during_read,
        )

        response = client.get(BASE)

    assert response.status_code == 200
    assert response.json()["plan"]["summary"]["estimated_total"] == "2.22"

    refreshed = client.get(BASE)

    assert refreshed.status_code == 200
    assert refreshed.json()["plan"]["summary"]["estimated_total"] == "0.00"


def test_generation_failure_cache_control(client, monkeypatch):
    response = generate(client, budget="0.01")

    assert response.status_code == 409
    assert response.headers["cache-control"] == "no-store"

    def unexpected(*args, **kwargs):
        raise RuntimeError("private application diagnostic")

    monkeypatch.setattr(plan, "replace_active", unexpected)

    response = generate(client)

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert response.headers["cache-control"] == "no-store"
    assert "private application diagnostic" not in response.text
