from decimal import Decimal, localcontext

import pytest
from pydantic import TypeAdapter, ValidationError
from pydantic_core import PydanticCustomError

from app.validation import (
    MealDay,
    PantryWriteRequest,
    PathId,
    PreferencesRequest,
    RequestId,
    normalize_quantity,
)


VALID_PREFERENCES = {
    "budget": "1500.00",
    "household_size": 2,
    "dinner_count": 5,
    "dietary_preference": "none",
}


@pytest.mark.parametrize("budget", [
    "0.01",
    "1",
    "1.0",
    "1.00",
    "1500.00",
    "999999999999.99",
])
def test_valid_budget(budget):
    request = PreferencesRequest.model_validate(
        {**VALID_PREFERENCES, "budget": budget}
    )
    assert request.budget == budget
    assert request.budget_decimal == Decimal(budget)


@pytest.mark.parametrize("budget,code", [
    ("0", "OUT_OF_RANGE"),
    ("0.00", "OUT_OF_RANGE"),
    ("-1", "INVALID_FORMAT"),
    ("1.001", "EXCESS_PRECISION"),
    ("1.000", "EXCESS_PRECISION"),
    ("1000000000000", "NUMERIC_CAPACITY_EXCEEDED"),
    ("9999999999999.99", "NUMERIC_CAPACITY_EXCEEDED"),
    ("1e3", "INVALID_FORMAT"),
    ("1,50", "INVALID_FORMAT"),
    ("NaN", "INVALID_FORMAT"),
    ("Infinity", "INVALID_FORMAT"),
    (" 1", "INVALID_FORMAT"),
    ("1 ", "INVALID_FORMAT"),
    ("1\n", "INVALID_FORMAT"),
    ("+1", "INVALID_FORMAT"),
    (".5", "INVALID_FORMAT"),
    ("1.", "INVALID_FORMAT"),
    ("", "INVALID_FORMAT"),
    ("１２", "INVALID_FORMAT"),
    (1500, "INVALID_TYPE"),
    (1500.0, "INVALID_TYPE"),
    (True, "INVALID_TYPE"),
    (None, "INVALID_TYPE"),
    ([], "INVALID_TYPE"),
])
def test_invalid_budget(budget, code):
    with pytest.raises(ValidationError) as exc:
        PreferencesRequest.model_validate(
            {**VALID_PREFERENCES, "budget": budget}
        )

    assert exc.value.errors()[0]["type"] == code


@pytest.mark.parametrize("household", [1, 10])
@pytest.mark.parametrize("dinners", [1, 7])
@pytest.mark.parametrize("diet", ["none", "vegetarian", "vegan"])
def test_preference_boundaries(household, dinners, diet):
    request = PreferencesRequest.model_validate({
        **VALID_PREFERENCES,
        "household_size": household,
        "dinner_count": dinners,
        "dietary_preference": diet,
    })

    assert request.household_size == household
    assert request.dinner_count == dinners
    assert request.dietary_preference == diet


@pytest.mark.parametrize("field,invalid", [
    ("household_size", 0),
    ("household_size", 11),
    ("household_size", -1),
    ("household_size", 1.5),
    ("household_size", 2.0),
    ("household_size", "2"),
    ("household_size", True),
    ("household_size", None),
    ("dinner_count", 0),
    ("dinner_count", 8),
    ("dinner_count", -1),
    ("dinner_count", 2.5),
    ("dinner_count", 2.0),
    ("dinner_count", "5"),
    ("dinner_count", False),
    ("dinner_count", None),
    ("dietary_preference", "keto"),
    ("dietary_preference", "Vegan"),
    ("dietary_preference", ""),
    ("dietary_preference", " none "),
    ("dietary_preference", True),
    ("dietary_preference", None),
    ("dietary_preference", 1),
])
def test_invalid_preferences(field, invalid):
    with pytest.raises(ValidationError) as exc:
        PreferencesRequest.model_validate(
            {**VALID_PREFERENCES, field: invalid}
        )

    assert exc.value.errors()[0]["loc"] == (field,)


@pytest.mark.parametrize("field", list(VALID_PREFERENCES))
def test_missing_preference(field):
    payload = VALID_PREFERENCES.copy()
    del payload[field]

    with pytest.raises(ValidationError) as exc:
        PreferencesRequest.model_validate(payload)

    assert exc.value.errors()[0]["type"] == "missing"


def test_unknown_preference_field():
    with pytest.raises(ValidationError) as exc:
        PreferencesRequest.model_validate(
            {**VALID_PREFERENCES, "unexpected": True}
        )

    assert exc.value.errors()[0]["type"] == "extra_forbidden"


@pytest.mark.parametrize("quantity,unit,canonical,expected", [
    ("0.25", "kg", "g", "250.000"),
    ("0.5", "L", "mL", "500.000"),
    ("0.5", "count", "count", "0.500"),
    ("1", "g", "g", "1.000"),
    ("1.234", "mL", "mL", "1.234"),
    ("0.000001", "kg", "g", "0.001"),
    ("0.000001", "L", "mL", "0.001"),
    ("999999999.999", "g", "g", "999999999.999"),
    ("999999.999999", "kg", "g", "999999999.999"),
    ("0", "g", "g", "0.000"),
    ("0", "kg", "g", "0.000"),
    ("0", "L", "mL", "0.000"),
    ("0", "count", "count", "0.000"),
])
def test_quantity_normalization(quantity, unit, canonical, expected):
    request = PantryWriteRequest.model_validate({
        "quantity": quantity,
        "unit": unit,
    })

    result = request.canonical_quantity(canonical)

    assert result == Decimal(expected)
    assert str(result) == expected
    assert result.as_tuple().exponent == -3


@pytest.mark.parametrize("quantity,unit,canonical,code", [
    ("-1", "g", "g", "INVALID_FORMAT"),
    ("NaN", "g", "g", "INVALID_FORMAT"),
    ("Infinity", "g", "g", "INVALID_FORMAT"),
    ("1e2", "g", "g", "INVALID_FORMAT"),
    ("0.0001", "g", "g", "EXCESS_PRECISION"),
    ("0.0000001", "kg", "g", "EXCESS_PRECISION"),
    ("1.0000", "count", "count", "EXCESS_PRECISION"),
    ("1000000000", "g", "g", "NUMERIC_CAPACITY_EXCEEDED"),
    ("1000000", "kg", "g", "NUMERIC_CAPACITY_EXCEEDED"),
    ("1", "mL", "g", "INCOMPATIBLE_UNIT"),
    ("0", "kg", "mL", "INCOMPATIBLE_UNIT"),
    ("0", "count", "g", "INCOMPATIBLE_UNIT"),
    ("0", "g", "count", "INCOMPATIBLE_UNIT"),
    ("1", "cup", "mL", "UNSUPPORTED_VALUE"),
    (1, "g", "g", "INVALID_TYPE"),
    (True, "g", "g", "INVALID_TYPE"),
])
def test_invalid_normalization(quantity, unit, canonical, code):
    with pytest.raises(PydanticCustomError) as exc:
        normalize_quantity(quantity, unit, canonical)

    assert exc.value.type == code


@pytest.mark.parametrize("quantity", [
    1,
    1.5,
    True,
    None,
    "",
    "-1",
    "1e3",
    "NaN",
    " 1",
    "0.0001",
    "1000000000",
])
def test_invalid_pantry_quantity(quantity):
    with pytest.raises(ValidationError) as exc:
        PantryWriteRequest.model_validate({
            "quantity": quantity,
            "unit": "g",
        })

    assert exc.value.errors()[0]["loc"] == ("quantity",)


@pytest.mark.parametrize("unit", [
    "G",
    "ml",
    "KG",
    "cup",
    "tbsp",
    "",
    None,
    1,
    True,
])
def test_invalid_pantry_unit(unit):
    with pytest.raises(ValidationError) as exc:
        PantryWriteRequest.model_validate({
            "quantity": "1",
            "unit": unit,
        })

    assert exc.value.errors()[0]["loc"] == ("unit",)


@pytest.mark.parametrize("payload", [
    {},
    {"unit": "g"},
    {"quantity": "1"},
    {"quantity": "1", "unit": "g", "extra": 0},
])
def test_missing_or_extra_pantry_fields(payload):
    with pytest.raises(ValidationError):
        PantryWriteRequest.model_validate(payload)


def test_normalization_is_independent_of_decimal_context():
    with localcontext() as context:
        context.prec = 2

        assert normalize_quantity(
            "999999.999999", "kg", "g"
        ) == Decimal("999999999.999")


@pytest.mark.parametrize("value,expected", [
    ("1", 1),
    ("2147483647", 2147483647),
    ("0001", 1),
])
def test_valid_path_id(value, expected):
    assert TypeAdapter(PathId).validate_python(value) == expected


@pytest.mark.parametrize("value", [
    "0",
    "-1",
    "+1",
    "1.0",
    "1e3",
    " 1",
    "1 ",
    "1\n",
    "abc",
    "",
    "2147483648",
    "9" * 5000,
    "１２",
    1,
    True,
    None,
])
def test_invalid_path_id(value):
    with pytest.raises(ValidationError):
        TypeAdapter(PathId).validate_python(value)


@pytest.mark.parametrize("day", ["1", "7"])
def test_valid_meal_day(day):
    assert TypeAdapter(MealDay).validate_python(day) == int(day)


@pytest.mark.parametrize("day", ["0", "8", "1.5", "-1", "x"])
def test_invalid_meal_day(day):
    with pytest.raises(ValidationError):
        TypeAdapter(MealDay).validate_python(day)


@pytest.mark.parametrize("value", [1, 2147483647])
def test_valid_request_id(value):
    assert TypeAdapter(RequestId).validate_python(value) == value


@pytest.mark.parametrize("value", [
    0,
    -1,
    2147483648,
    True,
    "1",
    1.0,
    None,
])
def test_invalid_request_id(value):
    with pytest.raises(ValidationError):
        TypeAdapter(RequestId).validate_python(value)


def test_automatic_swap_request():
    from app.validation import SwapRequest

    request = SwapRequest.model_validate({
        "expected_recipe_id": 1,
    })

    assert request.expected_recipe_id == 1
    assert request.replacement_recipe_id is None


def test_explicit_swap_request():
    from app.validation import SwapRequest

    request = SwapRequest.model_validate({
        "expected_recipe_id": 1,
        "replacement_recipe_id": 2,
    })

    assert request.replacement_recipe_id == 2


@pytest.mark.parametrize("payload", [
    {},
    {"expected_recipe_id": 0},
    {"expected_recipe_id": True},
    {"expected_recipe_id": "1"},
    {"expected_recipe_id": 2147483648},
    {"expected_recipe_id": 1, "replacement_recipe_id": None},
    {"expected_recipe_id": 1, "replacement_recipe_id": 0},
    {"expected_recipe_id": 1, "replacement_recipe_id": False},
    {"expected_recipe_id": 1, "replacement_recipe_id": "2"},
    {"expected_recipe_id": 1, "replacement_recipe_id": 2.0},
    {"expected_recipe_id": 1, "replacement_recipe_id": 2147483648},
    {"expected_recipe_id": 1, "unexpected": 2},
])
def test_invalid_swap_request(payload):
    from app.validation import SwapRequest

    with pytest.raises(ValidationError):
        SwapRequest.model_validate(payload)
