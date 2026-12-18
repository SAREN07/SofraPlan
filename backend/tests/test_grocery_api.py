"""SP-27 PostgreSQL grocery list integration tests."""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from test_plan_api import engine, client, pytestmark
from app.api import grocery


URL = "/api/v1/grocery-list"

PREFERENCES = {
    "budget": "100.00",
    "household_size": 2,
    "dinner_count": 1,
    "dietary_preference": "none",
}


@pytest.fixture
def active(client):
    response = client.post(
        "/api/v1/plan/generate",
        json=PREFERENCES,
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_no_active_plan(client):
    response = client.get(URL)
    assert response.status_code == 200
    assert response.json() == {"grocery_list": None}
    assert response.headers["cache-control"] == "no-store"


def test_matches_generation(client, active):
    response = client.get(URL)
    assert response.status_code == 200
    assert response.json()["grocery_list"] == active["grocery_list"]
    assert response.headers["cache-control"] == "no-store"


def test_matches_active_plan(client, active):
    plan = client.get("/api/v1/plan").json()["plan"]
    grocery_list = client.get(URL).json()["grocery_list"]
    assert grocery_list["summary"] == plan["summary"]
    assert grocery_list["plan_id"] == plan["id"]


def test_current_pantry_recalculation(client, active, engine):
    before = client.get(URL).json()["grocery_list"]

    with engine.begin() as conn:
        for item in before["items"]:
            conn.execute(text("""
                INSERT INTO pantry_items
                    (ingredient_id, available_quantity)
                VALUES (:id, :quantity)
                ON CONFLICT (ingredient_id)
                DO UPDATE SET available_quantity =
                    EXCLUDED.available_quantity
            """), {
                "id": item["ingredient_id"],
                "quantity": item["required_quantity"],
            })

    response = client.get(URL)
    assert response.status_code == 200
    result = response.json()["grocery_list"]

    assert result is not None
    assert result["summary"]["estimated_total"] == "0.00"
    assert len(result["items"]) == len(before["items"])
    assert all(
        item["purchase_quantity"] == "0.000"
        for item in result["items"]
    )


def test_current_prices(client, active, engine):
    before = client.get(URL).json()["grocery_list"]

    with engine.begin() as conn:
        conn.execute(text("""
            UPDATE ingredients SET unit_price = 100.000000
        """))

    result = client.get(URL).json()["grocery_list"]
    assert result["summary"]["over_budget"] is True
    assert result["summary"] != before["summary"]
    assert result["summary"] == (
        client.get("/api/v1/plan").json()["plan"]["summary"]
    )


def test_read_does_not_mutate_workspace(client, active, engine):
    def snapshot():
        with engine.connect() as conn:
            return [
                conn.execute(text(
                    f"SELECT * FROM {table} ORDER BY 1, 2"
                )).all()
                for table in (
                    "pantry_items",
                    "meal_plans",
                    "planned_meals",
                )
            ]

    before = snapshot()
    assert client.get(URL).status_code == 200
    assert client.get(URL).status_code == 200
    assert snapshot() == before


def test_database_unavailable(client, monkeypatch):
    def unavailable(db):
        raise OperationalError("SELECT", {}, Exception())

    monkeypatch.setattr(grocery, "read_active", unavailable)

    response = client.get(URL)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert response.headers["cache-control"] == "no-store"


def test_unexpected_error(client, monkeypatch):
    def fail(db):
        raise RuntimeError("Injected failure")

    monkeypatch.setattr(grocery, "read_active", fail)

    response = client.get(URL)
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert response.headers["cache-control"] == "no-store"