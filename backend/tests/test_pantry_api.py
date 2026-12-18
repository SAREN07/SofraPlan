"""SP-21 PostgreSQL pantry API integration tests."""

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
from app.api import pantry


pytestmark = pytest.mark.skipif(
    os.environ.get("SOFRAPLAN_RUN_DB_TESTS") != "1",
    reason="Explicit isolated PostgreSQL test opt-in required",
)

BASE = "/api/v1/pantry"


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

        conn.execute(text("""
            INSERT INTO meal_plans
            VALUES (1, 100.00, 2, 1, 'none')
        """))

        conn.execute(text("""
            INSERT INTO planned_meals
            VALUES (1, 1, 101)
        """))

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


def put(client, identifier, quantity, unit):
    return client.put(
        f"{BASE}/{identifier}",
        json={"quantity": quantity, "unit": unit},
    )


def assert_no_store(response):
    assert response.headers["cache-control"] == "no-store"


def assert_error(response, status, code):
    assert response.status_code == status, response.text

    body = response.json()

    assert set(body) == {"error"}
    assert set(body["error"]) == {
        "code", "message", "details"
    }
    assert body["error"]["code"] == code

    assert_no_store(response)

    return body["error"]


def test_empty_pantry(client):
    response = client.get(BASE)

    assert response.status_code == 200
    assert response.json() == {"items": []}
    assert_no_store(response)


def test_create_and_persist(client, engine):
    response = put(client, 201, "1.234567", "kg")

    assert response.status_code == 200
    assert_no_store(response)

    assert response.json() == {
        "item": {
            "ingredient": {
                "id": 201,
                "name": "Rice",
                "unit": "g",
                "unit_price": "0.012345",
                "dietary_class": "plant",
            },
            "available_quantity": "1234.567",
        }
    }

    with engine.connect() as conn:
        assert conn.scalar(text("""
            SELECT available_quantity
            FROM pantry_items
            WHERE ingredient_id = 201
        """)) == Decimal("1234.567")


def test_replace_never_increment(client):
    assert put(client, 201, "10", "g").status_code == 200

    response = put(client, 201, "3", "g")

    assert response.status_code == 200

    assert response.json()["item"][
        "available_quantity"
    ] == "3.000"

    items = client.get(BASE).json()["items"]

    assert len(items) == 1
    assert items[0]["available_quantity"] == "3.000"


def test_ordering(client):
    for identifier, quantity, unit in (
        (203, "1", "count"),
        (201, "2", "g"),
        (202, "3", "mL"),
    ):
        assert put(
            client, identifier, quantity, unit
        ).status_code == 200

    items = client.get(BASE).json()["items"]

    assert [item["ingredient"]["id"] for item in items] == [
        201, 202, 203
    ]


@pytest.mark.parametrize(
    "identifier,quantity,unit,expected",
    [
        (201, "0.001", "g", "0.001"),
        (201, "999999999.999", "g", "999999999.999"),
        (201, "999999.999999", "kg", "999999999.999"),
        (202, "0.000001", "L", "0.001"),
        (202, "2.345678", "L", "2345.678"),
        (203, "0.125", "count", "0.125"),
        (203, "2", "count", "2.000"),
    ],
)
def test_canonical_boundaries(
    client, identifier, quantity, unit, expected
):
    response = put(client, identifier, quantity, unit)

    assert response.status_code == 200, response.text

    assert response.json()["item"][
        "available_quantity"
    ] == expected


@pytest.mark.parametrize("quantity,unit", [
    ("0", "g"),
    ("0.000", "g"),
    ("0.000000", "kg"),
])
def test_zero_removes_stock(client, quantity, unit):
    assert put(client, 201, "10", "g").status_code == 200

    response = put(client, 201, quantity, unit)

    assert response.status_code == 200
    assert response.json() == {"item": None}
    assert_no_store(response)

    assert client.get(BASE).json() == {"items": []}


def test_zero_with_absent_stock(client):
    response = put(client, 201, "0", "g")

    assert response.status_code == 200
    assert response.json() == {"item": None}


def test_delete_is_idempotent(client):
    assert put(client, 201, "10", "g").status_code == 200

    for _ in range(2):
        response = client.delete(f"{BASE}/201")

        assert response.status_code == 204
        assert response.content == b""
        assert_no_store(response)

    assert client.get(BASE).json() == {"items": []}


def test_unknown_ingredient(client):
    for quantity in ("1", "0"):
        response = put(client, 999, quantity, "g")

        assert_error(
            response, 404, "INGREDIENT_NOT_FOUND"
        )

    assert_error(
        client.delete(f"{BASE}/999"),
        404,
        "INGREDIENT_NOT_FOUND",
    )


@pytest.mark.parametrize("quantity", ["1", "0"])
@pytest.mark.parametrize(
    "identifier,unit",
    [(201, "L"), (202, "kg"), (203, "g")],
)
def test_incompatible_units(
    client, quantity, identifier, unit
):
    response = put(client, identifier, quantity, unit)

    error = assert_error(
        response, 422, "VALIDATION_ERROR"
    )

    assert error["details"][0]["field"] == "unit"
    assert error["details"][0]["code"] == "INCOMPATIBLE_UNIT"


@pytest.mark.parametrize("quantity,unit", [
    (1, "g"),
    (True, "g"),
    (None, "g"),
    ("-1", "g"),
    ("1e3", "g"),
    ("NaN", "g"),
    ("Infinity", "g"),
    (" 1", "g"),
    ("1,2", "g"),
    ("0.0001", "g"),
    ("0.0000001", "kg"),
    ("1000000000", "g"),
    ("1000000", "kg"),
    ("1", "ml"),
    ("1", "KG"),
])
def test_invalid_input(client, quantity, unit):
    assert_error(
        put(client, 201, quantity, unit),
        422,
        "VALIDATION_ERROR",
    )


@pytest.mark.parametrize("payload", [
    {},
    {"quantity": "1"},
    {"unit": "g"},
    {"quantity": "1", "unit": "g", "extra": True},
])
def test_missing_and_unknown_fields(client, payload):
    assert_error(
        client.put(f"{BASE}/201", json=payload),
        422,
        "VALIDATION_ERROR",
    )


@pytest.mark.parametrize(
    "identifier",
    ["0", "-1", "1.5", "abc", "2147483648"],
)
@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_invalid_path_ids(client, identifier, method):
    if method == "PUT":
        response = put(client, identifier, "1", "g")
    else:
        response = client.delete(f"{BASE}/{identifier}")

    assert_error(response, 422, "VALIDATION_ERROR")


def test_leading_zero_id(client):
    response = put(client, "000201", "1", "g")

    assert response.status_code == 200
    assert response.json()["item"]["ingredient"]["id"] == 201


def test_invalid_update_preserves_stock(client):
    assert put(client, 201, "100", "g").status_code == 200

    assert_error(
        put(client, 201, "0", "L"),
        422,
        "VALIDATION_ERROR",
    )

    items = client.get(BASE).json()["items"]

    assert items[0]["available_quantity"] == "100.000"


def test_plan_preserved(client, engine):
    assert put(client, 201, "10", "g").status_code == 200
    assert put(client, 201, "5", "g").status_code == 200

    with engine.connect() as conn:
        assert conn.scalar(text("""
            SELECT available_quantity FROM pantry_items
            WHERE ingredient_id = 201
        """)) == Decimal("5.000")

    assert client.delete(f"{BASE}/201").status_code == 204

    with engine.connect() as conn:
        assert conn.execute(text("""
            SELECT id, budget, household_size,
                   dinner_count, dietary_preference
            FROM meal_plans
        """)).one() == (
            1, Decimal("100.00"), 2, 1, "none"
        )

        assert conn.execute(text("""
            SELECT plan_id, day, recipe_id
            FROM planned_meals
        """)).one() == (1, 1, 101)


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_lock_before_authoritative_reads(
    client, monkeypatch, method
):
    events = []

    original_lock = pantry.lock_workspace
    original_get = Session.get

    def tracked_lock(session):
        original_lock(session)
        events.append("lock")

    def tracked_get(self, *args, **kwargs):
        events.append("read")
        return original_get(self, *args, **kwargs)

    monkeypatch.setattr(
        pantry, "lock_workspace", tracked_lock
    )
    monkeypatch.setattr(Session, "get", tracked_get)

    if method == "PUT":
        response = put(client, 201, "1", "g")
        assert response.status_code == 200
    else:
        response = client.delete(f"{BASE}/201")
        assert response.status_code == 204

    assert events[0] == "lock"
    assert "read" in events


def test_transaction_rollback(client, engine, monkeypatch):
    assert put(client, 201, "10", "g").status_code == 200

    original_flush = Session.flush

    def failing_flush(self, *args, **kwargs):
        original_flush(self, *args, **kwargs)
        raise RuntimeError("Injected failure after flush")

    with monkeypatch.context() as patch:
        patch.setattr(Session, "flush", failing_flush)

        response = put(client, 201, "20", "g")

        assert_error(response, 500, "INTERNAL_ERROR")

    with engine.connect() as conn:
        assert conn.scalar(text("""
            SELECT available_quantity
            FROM pantry_items
            WHERE ingredient_id = 201
        """)) == Decimal("10.000")


def test_malformed_json(client):
    response = client.put(
        f"{BASE}/201",
        content='{"quantity":',
        headers={"Content-Type": "application/json"},
    )

    assert_error(response, 400, "MALFORMED_JSON")


def test_unsupported_media_type(client):
    response = client.put(
        f"{BASE}/201",
        content="quantity=1",
        headers={"Content-Type": "text/plain"},
    )

    assert_error(response, 415, "UNSUPPORTED_MEDIA_TYPE")


def test_database_unavailable(client, monkeypatch):
    from sqlalchemy.exc import OperationalError

    def unavailable(session):
        raise OperationalError(
            None,
            None,
            RuntimeError("Simulated database outage"),
        )

    monkeypatch.setattr(
        pantry, "lock_workspace", unavailable
    )

    assert_error(
        put(client, 201, "1", "g"),
        503,
        "SERVICE_UNAVAILABLE",
    )


def test_real_workspace_lock_contention(client, engine, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from app.db.transactions import WORKSPACE_LOCK_KEY

    assert put(client, 201, "10", "g").status_code == 200

    entered = Event()
    acquired = Event()

    original_lock = pantry.lock_workspace

    def tracked_lock(session):
        entered.set()
        original_lock(session)
        acquired.set()

    monkeypatch.setattr(
        pantry, "lock_workspace", tracked_lock
    )

    with ThreadPoolExecutor(max_workers=1) as executor:
        with engine.begin() as conn:
            conn.execute(
                text("SELECT pg_advisory_xact_lock(:key)"),
                {"key": WORKSPACE_LOCK_KEY},
            )

            future = executor.submit(
                put, client, 201, "25", "g"
            )

            assert entered.wait(timeout=5)

            assert not acquired.wait(timeout=0.25)
            assert not future.done()

            # Simulate an earlier serialized workspace mutation.
            conn.execute(text("""
                UPDATE pantry_items
                SET available_quantity = 15.000
                WHERE ingredient_id = 201
            """))

        # Releasing the transaction releases its advisory lock.
        response = future.result(timeout=10)

    assert acquired.is_set()
    assert response.status_code == 200

    assert response.json()["item"][
        "available_quantity"
    ] == "25.000"

    with engine.connect() as conn:
        assert conn.scalar(text("""
            SELECT available_quantity
            FROM pantry_items
            WHERE ingredient_id = 201
        """)) == Decimal("25.000")


def test_zero_price_serialization(client):
    response = put(client, 202, "1.5", "L")

    assert response.status_code == 200

    item = response.json()["item"]

    assert item["ingredient"]["unit_price"] == "0.000000"
    assert item["available_quantity"] == "1500.000"


def test_connection_acquisition_failure(client, engine, monkeypatch):
    from sqlalchemy.exc import OperationalError

    def unavailable(*args, **kwargs):
        raise OperationalError(
            None,
            None,
            RuntimeError("Simulated connection failure"),
        )

    with monkeypatch.context() as patch:
        patch.setattr(engine, "connect", unavailable)

        assert_error(
            client.get(BASE),
            503,
            "SERVICE_UNAVAILABLE",
        )

        assert_error(
            put(client, 201, "1", "g"),
            503,
            "SERVICE_UNAVAILABLE",
        )

        assert_error(
            client.delete(f"{BASE}/201"),
            503,
            "SERVICE_UNAVAILABLE",
        )


def test_commit_failure_rolls_back(client, engine):
    from sqlalchemy import event
    from sqlalchemy.exc import OperationalError

    assert put(client, 201, "10", "g").status_code == 200

    def fail_commit(connection):
        raise OperationalError(
            None,
            None,
            RuntimeError("Simulated pre-commit failure"),
        )

    event.listen(engine, "commit", fail_commit)

    try:
        response = put(client, 201, "50", "g")

        assert_error(
            response, 503, "SERVICE_UNAVAILABLE"
        )
    finally:
        event.remove(engine, "commit", fail_commit)

    with engine.connect() as conn:
        assert conn.scalar(text("""
            SELECT available_quantity
            FROM pantry_items
            WHERE ingredient_id = 201
        """)) == Decimal("10.000")
