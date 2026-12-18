"""SP-28 PostgreSQL replacement integration tests."""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from test_plan_api import engine, client, pytestmark, generate
from app.api import plan


BASE = "/api/v1/plan"


def swap(client, expected=101, replacement=None, day=1):
    body = {"expected_recipe_id": expected}

    if replacement is not None:
        body["replacement_recipe_id"] = replacement

    return client.post(
        f"{BASE}/meals/{day}/swap", json=body
    )


def assert_error(response, status, code):
    assert response.status_code == status, response.text
    assert response.json()["error"]["code"] == code
    assert response.headers["cache-control"] == "no-store"


@pytest.fixture
def alternatives(client, engine):
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO recipes
                (id, title, servings, instructions)
            VALUES
                (102, 'Water dish', 2, 'Prepare'),
                (103, 'Another water dish', 2, 'Prepare'),
                (104, 'Egg dish', 2, 'Cook'),
                (105, 'Large rice dish', 2, 'Cook'),
                (106, 'Small rice dish', 2, 'Cook'),
                (107, 'Equal rice dish', 2, 'Cook')
        """))

        conn.execute(text("""
            INSERT INTO recipe_ingredients VALUES
                (102, 202, 100),
                (103, 202, 200),
                (104, 203, 2),
                (105, 201, 600),
                (106, 201, 200),
                (107, 201, 300)
        """))

    return client


@pytest.fixture
def active(client, engine):
    response = generate(client, budget="2.22")
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def ready(active, alternatives):
    return alternatives


def test_no_active_plan(client):
    assert_error(
        swap(client), 404, "NO_ACTIVE_PLAN"
    )


def test_missing_day(client, active):
    assert_error(
        swap(client, day=2), 404, "MEAL_NOT_FOUND"
    )


def test_stale_meal(client, active):
    assert_error(
        swap(client, expected=999), 409, "STALE_MEAL"
    )


def test_unknown_replacement(client, active):
    assert_error(
        swap(client, replacement=999),
        404, "RECIPE_NOT_FOUND"
    )


def test_same_recipe(client, active):
    assert_error(
        swap(client, replacement=101),
        409, "INELIGIBLE_REPLACEMENT"
    )


def test_no_alternative(client, active):
    assert_error(
        swap(client), 409, "NO_ELIGIBLE_ALTERNATIVE"
    )


def test_explicit_replacement(ready):
    response = swap(ready, replacement=106)
    assert response.status_code == 200, response.text

    result = response.json()

    assert result["plan"]["meals"][0]["recipe_id"] == 106
    assert result["plan"]["summary"]["estimated_total"] == "0.99"
    assert result["plan"]["summary"] == result["grocery_list"]["summary"]
    assert ready.get(BASE).json()["plan"] == result["plan"]
    assert ready.get("/api/v1/grocery-list").json()["grocery_list"] == result["grocery_list"]


def test_automatic_tie_break(ready):
    response = swap(ready)
    assert response.status_code == 200, response.text

    result = response.json()

    assert result["plan"]["meals"][0]["recipe_id"] == 102
    assert result["plan"]["summary"]["estimated_total"] == "0.00"


@pytest.mark.parametrize("replacement", [104, 105])
def test_diet_and_budget_rejection(ready, replacement):
    before = ready.get(BASE).json()

    assert_error(
        swap(ready, replacement=replacement),
        409, "INELIGIBLE_REPLACEMENT"
    )

    assert ready.get(BASE).json() == before


def test_over_budget_improvement(ready):
    assert ready.delete("/api/v1/pantry/201").status_code == 204

    before = ready.get(BASE).json()["plan"]
    assert before["summary"]["over_budget"] is True

    response = swap(ready, replacement=106)
    assert response.status_code == 200, response.text

    summary = response.json()["plan"]["summary"]

    assert summary["estimated_total"] == "2.47"
    assert summary["over_budget"] is True


@pytest.mark.parametrize("replacement", [105, 107])
def test_over_budget_equal_or_worse(ready, replacement):
    assert ready.delete("/api/v1/pantry/201").status_code == 204
    before = ready.get(BASE).json()

    assert_error(
        swap(ready, replacement=replacement),
        409, "INELIGIBLE_REPLACEMENT"
    )

    assert ready.get(BASE).json() == before


def test_only_selected_meal_changes(ready, engine):
    with engine.begin() as conn:
        conn.execute(text("""
            UPDATE meal_plans SET dinner_count=2
        """))
        conn.execute(text("""
            INSERT INTO planned_meals
                (plan_id, day, recipe_id)
            VALUES (1, 2, 103)
        """))

    before = ready.get(BASE).json()["plan"]

    assert_error(
        swap(ready, replacement=103),
        409, "INELIGIBLE_REPLACEMENT"
    )

    response = swap(ready, replacement=102)
    assert response.status_code == 200, response.text

    after = response.json()["plan"]

    assert after["meals"][0]["recipe_id"] == 102
    assert after["meals"][1] == before["meals"][1]
    assert after["preferences"] == before["preferences"]


def test_pantry_preserved(ready):
    before = ready.get("/api/v1/pantry").json()
    assert swap(ready).status_code == 200
    assert ready.get("/api/v1/pantry").json() == before


def test_inconclusive_search(ready, monkeypatch):
    monkeypatch.setattr("app.meal_planner.SEARCH_LIMIT", 0)

    assert_error(
        swap(ready), 409, "NO_ALTERNATIVE_FOUND"
    )


def test_invalid_catalogue(client, active, engine):
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO recipes
                (id, title, servings, instructions)
            VALUES (108, 'Incomplete dish', 2, 'Prepare')
        """))

    assert_error(
        swap(client), 500, "CATALOGUE_DATA_ERROR"
    )


@pytest.mark.parametrize("body", [
    {},
    {"expected_recipe_id": True},
    {"expected_recipe_id": "101"},
    {"expected_recipe_id": 101, "replacement_recipe_id": None},
    {"expected_recipe_id": 101, "extra": 1},
])
def test_invalid_request(client, body):
    response = client.post(
        BASE + "/meals/1/swap", json=body
    )

    assert_error(response, 422, "VALIDATION_ERROR")


@pytest.mark.parametrize("day", ["0", "8", "abc"])
def test_invalid_day(client, day):
    assert_error(
        swap(client, day=day), 422, "VALIDATION_ERROR"
    )


def test_rollback(ready, monkeypatch):
    before = ready.get(BASE).json()
    original = plan.swap_meal

    def fail(*args):
        original(*args)
        raise RuntimeError("Injected failure")

    monkeypatch.setattr(plan, "swap_meal", fail)

    assert_error(
        swap(ready), 500, "INTERNAL_ERROR"
    )

    assert ready.get(BASE).json() == before


def test_database_unavailable(ready, monkeypatch):
    def fail(*args):
        raise OperationalError("SELECT", {}, Exception())

    monkeypatch.setattr(plan, "swap_meal", fail)

    assert_error(
        swap(ready), 503, "SERVICE_UNAVAILABLE"
    )


def test_concurrent_stale_guard(ready):
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(
            lambda _: swap(ready), range(2)
        ))

    assert sorted(r.status_code for r in results) == [200, 409]

    failed = next(r for r in results if r.status_code == 409)

    assert failed.json()["error"]["code"] == "STALE_MEAL"