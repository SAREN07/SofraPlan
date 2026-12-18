import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic_core import PydanticCustomError

from app.errors import (
    APIError,
    field_validation_error,
    install_error_handling,
)
from app.main import app as production_app
from app.validation import (
    PantryWriteRequest,
    PathId,
    PreferencesRequest,
)


VALID = {
    "budget": "1500.00",
    "household_size": 2,
    "dinner_count": 5,
    "dietary_preference": "none",
}


@pytest.fixture
def client():
    app = FastAPI()
    install_error_handling(app)

    @app.post("/api/v1/test/preferences")
    def preferences(payload: PreferencesRequest):
        return payload.model_dump()

    @app.put("/api/v1/test/pantry/{ingredient_id}")
    def pantry(ingredient_id: PathId, payload: PantryWriteRequest):
        try:
            quantity = payload.canonical_quantity("g")
        except PydanticCustomError as exc:
            field = (
                "unit"
                if exc.type == "INCOMPATIBLE_UNIT"
                else "quantity"
            )
            raise field_validation_error(field, exc) from exc

        return {
            "ingredient_id": ingredient_id,
            "quantity": str(quantity),
        }

    @app.get("/api/v1/test/resource/{identifier}")
    def resource(identifier: PathId):
        return {"id": identifier}

    @app.get("/api/v1/test/missing")
    def missing():
        raise APIError(
            404,
            "INGREDIENT_NOT_FOUND",
            "Ingredient not found.",
        )

    @app.get("/api/v1/test/unavailable")
    def unavailable():
        raise APIError(
            503,
            "SERVICE_UNAVAILABLE",
            "Service temporarily unavailable.",
        )

    @app.get("/api/v1/test/failure")
    def failure():
        raise RuntimeError("SECRET_DATABASE_PASSWORD")

    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


def assert_error(response, status, code):
    assert response.status_code == status

    payload = response.json()
    assert set(payload) == {"error"}

    error = payload["error"]
    assert set(error) == {"code", "message", "details"}
    assert error["code"] == code
    assert isinstance(error["message"], str)
    assert isinstance(error["details"], list)

    for detail in error["details"]:
        assert set(detail) == {"field", "code", "message"}

    return error["details"]


def test_valid_preferences(client):
    response = client.post(
        "/api/v1/test/preferences",
        json=VALID,
    )

    assert response.status_code == 200
    assert response.json() == VALID


@pytest.mark.parametrize("field,value,code", [
    ("budget", "0", "OUT_OF_RANGE"),
    ("budget", "1.001", "EXCESS_PRECISION"),
    ("budget", "1e3", "INVALID_FORMAT"),
    ("budget", "1000000000000", "NUMERIC_CAPACITY_EXCEEDED"),
    ("budget", 1500, "INVALID_TYPE"),
    ("household_size", 11, "OUT_OF_RANGE"),
    ("household_size", True, "INVALID_TYPE"),
    ("household_size", "2", "INVALID_TYPE"),
    ("dinner_count", 8, "OUT_OF_RANGE"),
    ("dinner_count", 2.0, "INVALID_TYPE"),
    ("dietary_preference", "keto", "UNSUPPORTED_VALUE"),
    ("dietary_preference", None, "INVALID_TYPE"),
])
def test_field_errors(client, field, value, code):
    response = client.post(
        "/api/v1/test/preferences",
        json={**VALID, field: value},
    )

    details = assert_error(response, 422, "VALIDATION_ERROR")

    assert len(details) == 1
    assert details[0]["field"] == field
    assert details[0]["code"] == code


def test_missing_fields(client):
    response = client.post(
        "/api/v1/test/preferences",
        json={},
    )

    details = assert_error(response, 422, "VALIDATION_ERROR")

    assert {item["field"] for item in details} == set(VALID)
    assert {item["code"] for item in details} == {"REQUIRED"}


def test_unknown_field(client):
    response = client.post(
        "/api/v1/test/preferences",
        json={**VALID, "unexpected": True},
    )

    details = assert_error(response, 422, "VALIDATION_ERROR")
    assert details[0]["field"] == "unexpected"
    assert details[0]["code"] == "UNKNOWN_FIELD"


@pytest.mark.parametrize("payload", [[], "hello", 123, True])
def test_invalid_body_shape(client, payload):
    response = client.post(
        "/api/v1/test/preferences",
        json=payload,
    )

    assert_error(response, 422, "VALIDATION_ERROR")


def test_missing_body(client):
    response = client.post("/api/v1/test/preferences")
    assert_error(response, 422, "VALIDATION_ERROR")


def test_null_body(client):
    response = client.post(
        "/api/v1/test/preferences",
        content="null",
        headers={"Content-Type": "application/json"},
    )
    assert_error(response, 422, "VALIDATION_ERROR")


@pytest.mark.parametrize("body", [
    b'{"budget":',
    b'{"budget": "1",}',
    b'{bad json}',
    b'{"budget": NaN}',
    b'{"budget": Infinity}',
    b'{"budget": -Infinity}',
    b'\xff',
    b'{} {}',
    b' ',
])
def test_malformed_json(client, body):
    response = client.post(
        "/api/v1/test/preferences",
        content=body,
        headers={"Content-Type": "application/json"},
    )

    assert assert_error(response, 400, "MALFORMED_JSON") == []


@pytest.mark.parametrize("content_type", [
    "text/plain",
    "application/xml",
    "application/x-www-form-urlencoded",
    "multipart/form-data",
    "application/octet-stream",
    None,
])
def test_unsupported_media_type(client, content_type):
    headers = (
        {"Content-Type": content_type}
        if content_type is not None
        else {}
    )

    response = client.post(
        "/api/v1/test/preferences",
        content="{}",
        headers=headers,
    )

    assert assert_error(
        response, 415, "UNSUPPORTED_MEDIA_TYPE"
    ) == []


@pytest.mark.parametrize("content_type", [
    "application/json; charset=utf-8",
    "application/vnd.sofraplan+json",
])
def test_json_content_types(client, content_type):
    import json

    response = client.post(
        "/api/v1/test/preferences",
        content=json.dumps(VALID),
        headers={"Content-Type": content_type},
    )

    assert response.status_code == 200


@pytest.mark.parametrize("identifier", [
    "0",
    "-1",
    "+1",
    "1.0",
    "abc",
    "2147483648",
])
def test_invalid_path(client, identifier):
    response = client.get(
        f"/api/v1/test/resource/{identifier}"
    )

    details = assert_error(response, 422, "VALIDATION_ERROR")
    assert details[0]["field"] == "identifier"


def test_valid_path(client):
    response = client.get("/api/v1/test/resource/2147483647")

    assert response.status_code == 200
    assert response.json() == {"id": 2147483647}


def test_normalized_pantry(client):
    response = client.put(
        "/api/v1/test/pantry/1",
        json={"quantity": "0.25", "unit": "kg"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "ingredient_id": 1,
        "quantity": "250.000",
    }


def test_incompatible_zero_quantity(client):
    response = client.put(
        "/api/v1/test/pantry/1",
        json={"quantity": "0", "unit": "mL"},
    )

    details = assert_error(response, 422, "VALIDATION_ERROR")
    assert details[0]["field"] == "unit"
    assert details[0]["code"] == "INCOMPATIBLE_UNIT"


@pytest.mark.parametrize("quantity,code", [
    ("0.0001", "EXCESS_PRECISION"),
    ("1000000000", "NUMERIC_CAPACITY_EXCEEDED"),
    (-1, "INVALID_TYPE"),
    ("-1", "INVALID_FORMAT"),
])
def test_pantry_field_error(client, quantity, code):
    response = client.put(
        "/api/v1/test/pantry/1",
        json={"quantity": quantity, "unit": "g"},
    )

    details = assert_error(response, 422, "VALIDATION_ERROR")
    assert details[0]["field"] == "quantity"
    assert details[0]["code"] == code


def test_unknown_route(client):
    response = client.get("/api/v1/does-not-exist")
    assert_error(response, 404, "ROUTE_NOT_FOUND")


def test_wrong_method(client):
    response = client.get("/api/v1/test/preferences")
    assert_error(response, 405, "METHOD_NOT_ALLOWED")
    assert "POST" in response.headers["allow"]


def test_explicit_resource_error(client):
    response = client.get("/api/v1/test/missing")
    assert_error(response, 404, "INGREDIENT_NOT_FOUND")


def test_service_unavailable(client):
    response = client.get("/api/v1/test/unavailable")
    assert_error(response, 503, "SERVICE_UNAVAILABLE")


def test_internal_error_does_not_leak_secrets(client):
    response = client.get("/api/v1/test/failure")
    assert_error(response, 500, "INTERNAL_ERROR")
    assert "SECRET_DATABASE_PASSWORD" not in response.text


def test_non_api_route_keeps_default_404(client):
    response = client.get("/outside-api")
    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}


def test_production_health_unchanged():
    with TestClient(production_app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_only_authorized_production_routes():
    with TestClient(production_app) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]

    assert set(paths) == {
        "/health",
        "/api/v1/pantry",
        "/api/v1/pantry/{ingredient_id}",
        "/api/v1/plan",
        "/api/v1/plan/generate",
        "/api/v1/plan/meals/{day}/swap",
        "/api/v1/recipes",
        "/api/v1/recipes/{recipe_id}",
        "/api/v1/ingredients",
        "/api/v1/grocery-list",
    }

    assert set(paths["/api/v1/recipes"]) == {"get"}
    assert set(paths["/api/v1/recipes/{recipe_id}"]) == {"get"}
    assert set(paths["/api/v1/ingredients"]) == {"get"}
    assert set(paths["/api/v1/grocery-list"]) == {"get"}
    assert set(paths["/api/v1/plan"]) == {"get"}
    assert set(paths["/api/v1/plan/generate"]) == {"post"}
    assert set(paths["/api/v1/plan/meals/{day}/swap"]) == {"post"}
    assert set(paths["/health"]) == {"get"}
    assert set(paths["/api/v1/pantry"]) == {"get"}
    assert set(paths["/api/v1/pantry/{ingredient_id}"]) == {
        "put", "delete"
    }


def test_production_api_error_handlers_installed():
    with TestClient(production_app) as client:
        response = client.get("/api/v1/unknown")

    assert_error(response, 404, "ROUTE_NOT_FOUND")
