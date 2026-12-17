"""Pure pantry deduction and grocery costing (SP-24)."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, Context, ROUND_HALF_UP, localcontext
from collections.abc import Mapping
from app.ingredient_aggregation import IngredientDemand, positive_int, UNITS

@dataclass(frozen=True)
class IngredientPrice:
    unit: str
    unit_price: Decimal | str | int

@dataclass(frozen=True)
class GroceryLine:
    ingredient_id: int
    unit: str
    required_quantity: Decimal
    covered_quantity: Decimal
    purchase_quantity: Decimal
    unit_price: Decimal
    line_cost: Decimal

@dataclass(frozen=True)
class GroceryResult:
    lines: tuple[GroceryLine, ...]
    total: Decimal


def exact(value, places, maximum=None, positive=False):
    if type(value) not in (Decimal, str, int):
        raise ValueError('Expected exact decimal input')
    try:
        d = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError('Invalid decimal') from exc
    if not d.is_finite() or d < 0 or (positive and not d):
        raise ValueError('Invalid numeric value')
    if maximum is not None and d > maximum:
        raise ValueError('Storage capacity exceeded')
    if not d:
        return Decimal((0, (0,), -places))
    t = d.as_tuple()
    excess = -t.exponent - places
    if excess > 0 and (excess >= len(t.digits) or any(t.digits[-excess:])):
        raise ValueError('Excess decimal precision')
    return d


def calculate_grocery_cost(demand, pantry, catalogue):
    """Pantry maps IDs to canonical quantities; catalogue maps IDs to prices.

    Include fully covered lines. Missing stock is zero. No input is mutated.
    Empty demand means zero calculation, not a statement about plan existence.
    """
    if not isinstance(pantry, Mapping) or not isinstance(catalogue, Mapping):
        raise ValueError('Expected pantry and catalogue mappings')
    prices = {}
    for ident, item in catalogue.items():
        positive_int(ident)
        if not isinstance(item, IngredientPrice) or item.unit not in UNITS:
            raise ValueError('Invalid catalogue entry')
        prices[ident] = exact(item.unit_price, 6, Decimal('99999999.999999'))
    stock = {}
    for ident, quantity in pantry.items():
        positive_int(ident)
        if ident not in prices:
            raise ValueError('Unknown pantry ingredient')
        stock[ident] = exact(quantity, 3, Decimal('999999999.999'))
    required = {}
    for row in demand:
        if not isinstance(row, IngredientDemand):
            raise ValueError('Invalid demand row')
        ident = positive_int(row.ingredient_id)
        if ident in required or ident not in prices or row.unit != catalogue[ident].unit:
            raise ValueError('Duplicate, unknown or incompatible demand')
        required[ident] = exact(row.quantity, 3, positive=True)
    # Enough significant digits for exact products and sum, including derived
    # quantities beyond stored column limits. Do not inherit caller traps.
    precision = max((q.adjusted() + 1 for q in required.values()), default=1)
    with localcontext(Context(prec=max(40, precision + 20 + len(str(len(required)))) , rounding=ROUND_HALF_UP)):
        lines = []
        for ident, quantity in sorted(required.items()):
            quantity = quantity.quantize(Decimal('0.001'))
            covered = min(quantity, stock.get(ident, Decimal(0))).quantize(Decimal('0.001'))
            purchase = quantity - covered
            price = prices[ident].quantize(Decimal('0.000001'))
            cost = (purchase * price).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            lines.append(GroceryLine(ident, catalogue[ident].unit, quantity, covered, purchase, price, cost))
        return GroceryResult(tuple(lines), sum((line.line_cost for line in lines), Decimal('0.00')))
