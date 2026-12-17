"""Exact, database-independent ingredient demand calculations (SP-23)."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from collections import defaultdict

UNITS = ('g', 'mL', 'count')
MAX_INT = 2147483647
MAX_QUANTITY = Fraction(999999999999, 1000)


def positive_int(value, maximum=MAX_INT):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError('Invalid positive integer')
    return value


def normalize_quantity(value, unit, canonical_unit):
    if canonical_unit not in UNITS:
        raise ValueError('Invalid canonical unit')
    if type(value) not in (str, int, Decimal):
        raise ValueError('Expected exact decimal quantity')
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError('Invalid quantity') from exc
    if not number.is_finite() or number <= 0:
        raise ValueError('Quantity must be finite and positive')
    factor = 1 if unit == canonical_unit else 1000 if (unit, canonical_unit) in (('kg', 'g'), ('L', 'mL')) else None
    if factor is None:
        raise ValueError('Incompatible unit')
    quantity = Fraction(number) * factor
    if quantity > MAX_QUANTITY or (quantity * 1000).denominator != 1:
        raise ValueError('Quantity exceeds storage capacity or precision')
    return quantity


@dataclass(frozen=True)
class IngredientQuantity:
    ingredient_id: int
    quantity: Decimal | str | int
    unit: str


@dataclass(frozen=True)
class RecipePortion:
    servings: int
    ingredients: tuple[IngredientQuantity, ...]


@dataclass(frozen=True)
class IngredientDemand:
    ingredient_id: int
    unit: str
    quantity: Decimal


def aggregate_ingredients(recipes, household_size, canonical_units):
    """Return ID-sorted immutable demand rows; empty selection returns ().

    canonical_units maps authoritative ingredient IDs to their canonical units.
    Recipe rows must be unique by ingredient ID within each recipe.
    """
    positive_int(household_size, 10)
    totals = defaultdict(Fraction)
    for recipe in recipes:
        servings = positive_int(recipe.servings)
        seen = set()
        for row in recipe.ingredients:
            ident = positive_int(row.ingredient_id)
            if ident in seen or ident not in canonical_units:
                raise ValueError('Duplicate or unknown ingredient ID')
            seen.add(ident)
            quantity = normalize_quantity(row.quantity, row.unit, canonical_units[ident])
            totals[ident] += quantity * household_size / servings
        if not seen:
            raise ValueError('Incomplete recipe')
    result = []
    for ident, total in sorted(totals.items()):
        scaled = total * 1000
        whole, remainder = divmod(scaled.numerator, scaled.denominator)
        whole += int(2 * remainder >= scaled.denominator)
        if whole == 0:
            raise ValueError('Positive demand below supported resolution')
        # String construction avoids dependence on the Decimal context.
        quantity = Decimal(f'{whole // 1000}.{whole % 1000:03d}')
        result.append(IngredientDemand(ident, canonical_units[ident], quantity))
    return tuple(result)
