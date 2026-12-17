"""Reusable request validation following the accepted SP-08 contract."""

import re
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    field_validator,
)
from pydantic_core import PydanticCustomError


MAX_ID = 2_147_483_647
MAX_BUDGET = Decimal("999999999999.99")
MAX_QUANTITY = Decimal("999999999.999")

DECIMAL_PATTERN = re.compile(r"[0-9]+(?:\.[0-9]+)?", re.ASCII)
ID_PATTERN = re.compile(r"[0-9]+", re.ASCII)

Diet = Literal["none", "vegetarian", "vegan"]
CanonicalUnit = Literal["g", "mL", "count"]
InputUnit = Literal["g", "kg", "mL", "L", "count"]

UNIT_MAPPING = {
    "g": ("g", 0),
    "kg": ("g", 3),
    "mL": ("mL", 0),
    "L": ("mL", 3),
    "count": ("count", 0),
}


def parse_decimal_string(value: object) -> Decimal:
    """Accept only unsigned decimal JSON strings."""
    if not isinstance(value, str):
        raise PydanticCustomError(
            "INVALID_TYPE",
            "Value must be a decimal string.",
        )

    if DECIMAL_PATTERN.fullmatch(value) is None:
        raise PydanticCustomError(
            "INVALID_FORMAT",
            "Use unsigned decimal notation without spaces or exponents.",
        )

    return Decimal(value)


def validate_budget(value: object) -> str:
    amount = parse_decimal_string(value)

    if amount <= 0:
        raise PydanticCustomError(
            "OUT_OF_RANGE",
            "Budget must be greater than zero.",
        )

    if amount.as_tuple().exponent < -2:
        raise PydanticCustomError(
            "EXCESS_PRECISION",
            "Budget supports at most two decimal places.",
        )

    if amount > MAX_BUDGET:
        raise PydanticCustomError(
            "NUMERIC_CAPACITY_EXCEEDED",
            "Budget exceeds the supported numeric capacity.",
        )

    return value


def parse_path_id(value: object) -> int:
    """Validate decimal integer path text without permissive coercion."""
    if not isinstance(value, str):
        raise PydanticCustomError(
            "INVALID_TYPE",
            "Path ID must be decimal integer text.",
        )

    if ID_PATTERN.fullmatch(value) is None:
        raise PydanticCustomError(
            "INVALID_FORMAT",
            "Path ID must contain only decimal digits.",
        )

    digits = value.lstrip("0") or "0"

    if len(digits) > 10:
        raise PydanticCustomError(
            "OUT_OF_RANGE",
            "Path ID exceeds the supported range.",
        )

    identifier = int(digits)

    if not 1 <= identifier <= MAX_ID:
        raise PydanticCustomError(
            "OUT_OF_RANGE",
            "Path ID must be between 1 and 2147483647.",
        )

    return identifier


PathId = Annotated[int, BeforeValidator(parse_path_id)]

HouseholdSize = Annotated[int, Field(strict=True, ge=1, le=10)]
DinnerCount = Annotated[int, Field(strict=True, ge=1, le=7)]
RequestId = Annotated[int, Field(strict=True, ge=1, le=MAX_ID)]


def parse_meal_day(value: object) -> int:
    day = parse_path_id(value)

    if day > 7:
        raise PydanticCustomError(
            "OUT_OF_RANGE",
            "Meal day must be between 1 and 7.",
        )

    return day


MealDay = Annotated[int, BeforeValidator(parse_meal_day)]


def normalize_quantity(
    quantity: str,
    unit: str,
    canonical_unit: str,
) -> Decimal:
    """Normalize exactly before checking precision and storage capacity."""
    amount = parse_decimal_string(quantity)

    if unit not in UNIT_MAPPING:
        raise PydanticCustomError(
            "UNSUPPORTED_VALUE",
            "Unsupported quantity unit.",
        )

    target_unit, exponent_shift = UNIT_MAPPING[unit]

    if target_unit != canonical_unit:
        raise PydanticCustomError(
            "INCOMPATIBLE_UNIT",
            "Quantity unit is incompatible with the ingredient.",
        )

    parts = amount.as_tuple()

    # Shift the Decimal exponent directly to avoid context rounding.
    normalized = Decimal(
        (parts.sign, parts.digits, parts.exponent + exponent_shift)
    )

    if normalized.as_tuple().exponent < -3:
        raise PydanticCustomError(
            "EXCESS_PRECISION",
            "Canonical quantity supports at most three decimal places.",
        )

    if normalized > MAX_QUANTITY:
        raise PydanticCustomError(
            "NUMERIC_CAPACITY_EXCEEDED",
            "Quantity exceeds the supported numeric capacity.",
        )

    # Formatting is exact because precision has already been checked.
    return Decimal(format(normalized, ".3f"))


class StrictRequest(BaseModel):
    model_config = ConfigDict(
        strict=True,
        extra="forbid",
    )


class PreferencesRequest(StrictRequest):
    budget: str
    household_size: HouseholdSize
    dinner_count: DinnerCount
    dietary_preference: Diet

    @field_validator("budget", mode="before")
    @classmethod
    def check_budget(cls, value: object) -> str:
        return validate_budget(value)

    @field_validator("dietary_preference", mode="before")
    @classmethod
    def check_diet_type(cls, value: object) -> str:
        if not isinstance(value, str):
            raise PydanticCustomError(
                "INVALID_TYPE",
                "Dietary preference must be a string.",
            )
        return value

    @property
    def budget_decimal(self) -> Decimal:
        return Decimal(self.budget)


class PantryWriteRequest(StrictRequest):
    unit: InputUnit
    quantity: str

    @field_validator("unit", mode="before")
    @classmethod
    def check_unit_type(cls, value: object) -> str:
        if not isinstance(value, str):
            raise PydanticCustomError(
                "INVALID_TYPE",
                "Unit must be a string.",
            )
        return value

    @field_validator("quantity", mode="before")
    @classmethod
    def check_quantity(cls, value: object, info) -> str:
        parse_decimal_string(value)

        unit = info.data.get("unit")

        if unit is not None:
            normalize_quantity(
                value,
                unit,
                UNIT_MAPPING[unit][0],
            )

        return value

    def canonical_quantity(
        self,
        ingredient_unit: CanonicalUnit,
    ) -> Decimal:
        return normalize_quantity(
            self.quantity,
            self.unit,
            ingredient_unit,
        )


class SwapRequest(StrictRequest):
    """Validate automatic or explicit replacement requests."""

    expected_recipe_id: RequestId
    replacement_recipe_id: RequestId | None = None

    @field_validator("replacement_recipe_id", mode="before")
    @classmethod
    def reject_explicit_null(cls, value: object):
        if value is None:
            raise PydanticCustomError(
                "INVALID_TYPE",
                "Omit replacement_recipe_id for automatic replacement.",
            )

        return value
