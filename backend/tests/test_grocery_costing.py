from decimal import Decimal, localcontext
import pytest
from app.ingredient_aggregation import IngredientDemand as D, IngredientQuantity as I, RecipePortion as R, aggregate_ingredients
from app.grocery_costing import IngredientPrice as P, calculate_grocery_cost as cost

CAT = {1:P('g','0.080'),2:P('g','0.120'),3:P('count','6'),4:P('mL','0.040')}
DEMAND = aggregate_ingredients([R(2,(I(1,200,'g'),I(2,100,'g'),I(3,1,'count'))),R(4,(I(1,400,'g'),I(4,200,'mL')))],3,{i:p.unit for i,p in CAT.items()})
@pytest.mark.parametrize('stock,total',[({},'81.00'),({1:250,2:200,3:1},'37.00'),({2:200,3:1},'57.00'),({1:600,2:150,3:'1.5',4:150},'0.00')])
def test_worked(stock,total):
    before = stock.copy()
    result = cost(DEMAND,stock,CAT)
    assert result.total == Decimal(total)
    assert result.total == sum(x.line_cost for x in result.lines)
    assert all(x.purchase_quantity >= 0 and x.covered_quantity+x.purchase_quantity == x.required_quantity for x in result.lines)
    assert result == cost(reversed(DEMAND),stock,CAT)
    assert stock == before

@pytest.mark.parametrize('stock,buy,total',[(0,300,30),(120,180,18),(300,0,0),(400,0,0)])
def test_deduction(stock,buy,total):
    r = cost([D(1,'g',300)],{1:stock},{1:P('g','0.1')})
    assert r.lines[0].purchase_quantity == buy
    assert r.lines[0].covered_quantity == min(stock,300)
    assert r.total == total

@pytest.mark.parametrize('price,total',[('0.005','0.02'),('12.345','24.70'),('0','0.00')])
def test_round_lines(price,total):
    with localcontext() as ctx:
        ctx.prec=2
        assert cost([D(1,'g',1),D(2,'g',1)],{}, {1:P('g',price),2:P('g',price)}).total == Decimal(total)

def test_canonical_price():
    assert cost([D(1,'g',1000)],{}, {1:P('g','0.084990')}).total == Decimal('84.99')

@pytest.mark.parametrize('bad',[None,True,1.2,'NaN','Infinity','-Infinity','-1','0.0000001','100000000','bad'])
def test_invalid_price(bad):
    with pytest.raises(ValueError): cost([D(1,'g',1)],{}, {1:P('g',bad)})

@pytest.mark.parametrize('bad',[None,True,1.2,'NaN','Infinity','-1','0.0001','1000000000','bad'])
def test_invalid_stock(bad):
    with pytest.raises(ValueError): cost(DEMAND,{1:bad},CAT)

@pytest.mark.parametrize('bad',[0,-1,True,1.2,'NaN','Infinity','0.0001'])
def test_invalid_demand(bad):
    with pytest.raises(ValueError): cost([D(1,'g',bad)],{},CAT)

@pytest.mark.parametrize('rows',[[D(99,'g',1)],[D(True,'g',1)],[D(1,'mL',1)],[D(1,'g',1),D(1,'g',2)]])
def test_invalid_rows(rows):
    with pytest.raises(ValueError): cost(rows,{},CAT)

def test_unknown_stock():
    with pytest.raises(ValueError): cost(DEMAND,{99:1},CAT)

def test_empty():
    assert cost([],{},CAT).lines == ()
    assert cost([],{},CAT).total == Decimal('0.00')

def test_derived_capacity():
    assert cost([D(1,'g','9999999999.990')],{}, {1:P('g','99999999.999999')}).total == Decimal('999999999998990000.00')
