"""PostgreSQL catalogue API and frontend CORS verification."""

from decimal import Decimal, ROUND_HALF_UP

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.main import app
from app.db.session import get_db
from sqlalchemy.orm import Session
from test_plan_api import engine, pytestmark


@pytest.fixture
def client(engine):
    def override_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(
            app, raise_server_exceptions=False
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


@pytest.fixture
def seeded(client, engine):
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO ingredients
                (id, name, unit, unit_price, dietary_class)
            VALUES
                (201, 'Rice', 'g', 0.012345, 'plant'),
                (202, 'Water', 'mL', 0, 'plant'),
                (203, 'Egg', 'count', 4.500000, 'vegetarian_only'),
                (204, 'Chicken', 'g', 0.250000, 'non_vegetarian')
        """))
        conn.execute(text("""
            INSERT INTO recipes
                (id, title, servings, instructions)
            VALUES
                (101, 'Rice dinner', 2, 'Cook rice'),
                (102, 'Egg dinner', 2, 'Cook eggs'),
                (103, 'Chicken dinner', 2, 'Cook chicken')
        """))
        conn.execute(text("""
            INSERT INTO recipe_ingredients VALUES
                (101, 201, 300),
                (101, 202, 100),
                (102, 203, 2),
                (103, 204, 200)
        """))
        conn.execute(text("""
            INSERT INTO pantry_items VALUES (201, 120)
        """))
    return client


def test_empty_catalogue(client):
    for path in ("recipes", "ingredients"):
        response = client.get(f"/api/v1/{path}")
        assert response.status_code == 200
        assert response.json() == {"items": []}


def test_ingredient_catalogue(seeded):
    response = seeded.get("/api/v1/ingredients")
    assert response.status_code == 200
    items = response.json()["items"]
    assert [i["id"] for i in items] == [201, 202, 203, 204]
    assert items[0]["unit_price"] == "0.012345"
    assert items[1]["unit_price"] == "0.000000"


def test_recipe_catalogue(seeded):
    response = seeded.get("/api/v1/recipes")
    assert response.status_code == 200
    items = response.json()["items"]
    assert [r["id"] for r in items] == [101, 102, 103]
    assert items[0]["eligible_diets"] == [
        "none", "vegetarian", "vegan"
    ]
    assert items[1]["eligible_diets"] == [
        "none", "vegetarian"
    ]
    assert items[2]["eligible_diets"] == ["none"]
    assert items[0]["estimated_cost"] == "3.70"
    assert items[1]["estimated_cost"] == "9.00"
    assert items[2]["estimated_cost"] == "50.00"
    assert all(r["currency"] == "TRY" for r in items)


def test_recipe_details(seeded):
    response = seeded.get("/api/v1/recipes/101")
    assert response.status_code == 200
    recipe = response.json()
    assert recipe["title"] == "Rice dinner"
    assert recipe["servings"] == 2
    assert recipe["instructions"] == "Cook rice"
    assert recipe["estimated_cost"] == "3.70"
    assert recipe["ingredients"][0]["quantity"] == "300.000"
    assert recipe["ingredients"][0]["ingredient"]["id"] == 201
    assert recipe["ingredients"][1]["quantity"] == "100.000"


def test_unknown_recipe(seeded):
    response = seeded.get("/api/v1/recipes/999")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RECIPE_NOT_FOUND"


@pytest.mark.parametrize("recipe_id", ["0", "-1", "abc", "2147483648"])
def test_invalid_recipe_id(seeded, recipe_id):
    response = seeded.get(f"/api/v1/recipes/{recipe_id}")
    assert response.status_code == 422


def test_catalogue_reads_preserve_pantry(seeded, engine):
    assert seeded.get("/api/v1/recipes").status_code == 200
    assert seeded.get("/api/v1/recipes/101").status_code == 200
    with engine.connect() as conn:
        quantity = conn.scalar(text("""
            SELECT available_quantity
            FROM pantry_items WHERE ingredient_id = 201
        """))
    assert quantity == Decimal("120.000")


def test_invalid_catalogue(seeded, engine):
    with engine.begin() as conn:
        conn.execute(text("""
            DELETE FROM recipe_ingredients WHERE recipe_id = 101
        """))
    for path in ("/recipes", "/recipes/101"):
        response = seeded.get("/api/v1" + path)
        assert response.status_code == 500
        assert response.json()["error"]["code"] == "CATALOGUE_DATA_ERROR"


def test_seeded_application_dataset(client, engine):
    from scripts.seed_catalogue import seed_catalogue

    with Session(engine) as session:
        seed_catalogue(session)

    response = client.get("/api/v1/recipes")
    assert response.status_code == 200
    recipes = response.json()["items"]
    assert len(recipes) == 30

    response = client.get("/api/v1/ingredients")
    assert response.status_code == 200
    assert len(response.json()["items"]) == 41

    for recipe in recipes:
        response = client.get(f"/api/v1/recipes/{recipe['id']}")
        assert response.status_code == 200
        detail = response.json()
        total = sum(
            (
                Decimal(item["quantity"])
                * Decimal(item["ingredient"]["unit_price"])
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            for item in detail["ingredients"]
        )
        assert detail["estimated_cost"] == format(total, ".2f")
        assert detail["estimated_cost"] == recipe["estimated_cost"]


@pytest.mark.parametrize(
    "origin",
    ["http://localhost:5173", "http://127.0.0.1:5173"],
)
@pytest.mark.parametrize("method", ["GET", "POST", "PUT", "DELETE"])
def test_frontend_cors(client, origin, method):
    response = client.options(
        "/api/v1/recipes",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": method,
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin


def test_cors_actual_response(seeded):
    origin = "http://localhost:5173"
    response = seeded.get(
        "/api/v1/recipes", headers={"Origin": origin}
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin


def test_cors_rejects_unapproved_origin(client):
    response = client.options(
        "/api/v1/recipes",
        headers={
            "Origin": "https://unapproved.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers