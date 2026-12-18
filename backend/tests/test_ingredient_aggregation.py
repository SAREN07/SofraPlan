from decimal import Decimal, localcontext
import pytest
from app.ingredient_aggregation import IngredientQuantity as I, RecipePortion as R, aggregate_ingredients as aggregate

UNITS = {1:'g', 2:'g', 3:'count', 4:'mL'}

def run(recipes, household=1):
    return aggregate(recipes, household, UNITS)

def test_worked_example():
    a = R(2, (I(1,200,'g'), I(2,100,'g'), I(3,1,'count')))
    b = R(4, (I(1,400,'g'), I(4,200,'mL')))
    result = run([a,b],3)
    assert [(x.ingredient_id,x.quantity) for x in result] == [(1,Decimal('600.000')),(2,Decimal('150.000')),(3,Decimal('1.500')),(4,Decimal('150.000'))]
    assert result == run([b,a],3)

@pytest.mark.parametrize('quantity,servings,household,expected', [('200',2,4,'400.000'),('1',3,1,'0.333'),('0.001',2,1,'0.001'),('999999999.999',1,10,'9999999999.990')])
def test_scaling(quantity,servings,household,expected):
    with localcontext() as ctx:
        ctx.prec = 2
        assert run([R(servings,(I(1,quantity,'g'),))],household)[0].quantity == Decimal(expected)

def test_round_after_sum():
    r = R(3,(I(1,1,'g'),))
    assert run([r,r])[0].quantity == Decimal('0.667')

def test_normalization():
    result = run([R(1,(I(1,'0.25','kg'),I(4,'0.5','L'),I(3,'0.5','count')))])
    assert [x.quantity for x in result] == list(map(Decimal,['250.000','0.500','500.000']))

@pytest.mark.parametrize('q', [0,-1,'NaN','Infinity','-Infinity','0.0001','1000000000',1.2,True,'bad'])
def test_invalid_quantity(q):
    with pytest.raises(ValueError): run([R(1,(I(1,q,'g'),))])

@pytest.mark.parametrize('h',[0,11,True,1.5])
def test_invalid_household(h):
    with pytest.raises(ValueError): run([],h)

@pytest.mark.parametrize('s',[0,-1,True,1.5,2147483648])
def test_invalid_servings(s):
    with pytest.raises(ValueError): run([R(s,(I(1,1,'g'),))])

@pytest.mark.parametrize('rows', [(),(I(99,1,'g'),),(I(True,1,'g'),),(I(1,1,'mL'),),(I(1,1,'g'),I(1,2,'g'))])
def test_invalid_rows(rows):
    with pytest.raises(ValueError): run([R(1,rows)])

def test_below_resolution():
    with pytest.raises(ValueError): run([R(3,(I(1,'0.001','g'),))])

def test_empty():
    assert run([]) == ()

def test_normalize_before_precision():
    assert run([R(1,(I(1,'0.000001','kg'),))])[0].quantity == Decimal('0.001')
