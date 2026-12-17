"""Offline SP-13 validation; no database access."""
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data' / 'catalogue'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decimal_value(value, precision, scale, positive=False):
    require(isinstance(value, str) and re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', value), 'Invalid decimal string')
    number = Decimal(value)
    require(number.as_tuple().exponent >= -scale and number < 10 ** (precision-scale), 'Numeric capacity or scale exceeded')
    require(number > 0 if positive else number >= 0, 'Invalid numeric sign or zero')
    return number


def load(directory=DATA):
    return tuple(json.loads((directory / (name+'.json')).read_text(encoding='utf-8')) for name in ('ingredients','recipes','recipe_ingredients'))


def validate(ingredients, recipes, links):
    def index(rows, fields, name_field):
        require(isinstance(rows, list), 'Expected list')
        result, names = {}, set()
        for row in rows:
            require(isinstance(row, dict) and set(row) == fields, 'Unexpected or missing fields')
            ident = row['id']
            require(type(ident) is int and 0 < ident <= 2147483647 and ident not in result, 'Invalid or duplicate ID')
            name = row[name_field]
            require(isinstance(name, str) and bool(name.strip()) and name == ' '.join(name.split()), 'Invalid name/title')
            key = name.casefold()
            require(key not in names, 'Duplicate normalized name/title')
            names.add(key)
            result[ident] = row
        return result
    i = index(ingredients, {'id','name','unit','unit_price','dietary_class'}, 'name')
    r = index(recipes, {'id','title','servings','instructions'}, 'title')
    require(len(r) >= 20, 'At least 20 recipes required')
    for row in i.values():
        require(row['unit'] in ('g','mL','count'), 'Invalid canonical unit')
        require(row['dietary_class'] in ('plant','vegetarian_only','non_vegetarian','unknown'), 'Invalid dietary class')
        decimal_value(row['unit_price'],14,6)
    for row in r.values():
        require(type(row['servings']) is int and 0 < row['servings'] <= 2147483647, 'Invalid servings')
        require(isinstance(row['instructions'],str) and bool(row['instructions'].strip()), 'Missing instructions')
    pairs, used, classes, costs = set(), set(), defaultdict(set), defaultdict(Decimal)
    require(isinstance(links,list), 'Expected link list')
    for row in links:
        require(isinstance(row,dict) and set(row)=={'recipe_id','ingredient_id','quantity'}, 'Invalid relationship fields')
        rid,iid = row['recipe_id'],row['ingredient_id']
        require(type(rid) is int and type(iid) is int and rid in r and iid in i, 'Orphan relationship')
        require((rid,iid) not in pairs, 'Duplicate relationship')
        pairs.add((rid,iid)); used.add(iid)
        q = decimal_value(row['quantity'],12,3,True)
        classes[rid].add(i[iid]['dietary_class'])
        costs[rid] += (q*Decimal(i[iid]['unit_price'])).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
    require(set(classes)==set(r), 'Incomplete recipe')
    require(used==set(i), 'Unused ingredient')
    counts = Counter('vegan' if c=={'plant'} else 'vegetarian_only' if c <= {'plant','vegetarian_only'} else 'unrestricted_only' for c in classes.values())
    require(counts['vegan'] >= 7 and counts['vegetarian_only'] >= 1 and counts['unrestricted_only'] >= 1, 'Insufficient dietary coverage')
    return {'recipes':len(r),'ingredients':len(i),'relationships':len(pairs),'dietary':dict(counts),'base_cost_min':str(min(costs.values())),'base_cost_max':str(max(costs.values()))}


if __name__ == '__main__':
    print(json.dumps(validate(*load()), indent=2))
