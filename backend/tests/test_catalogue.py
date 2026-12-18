import pytest
from scripts.validate_catalogue import load, validate, decimal_value


def test_catalogue():
    result=validate(*load())
    assert result['recipes']==30
    assert result['dietary']=={'vegan':12,'vegetarian_only':8,'unrestricted_only':10}


@pytest.mark.parametrize('value', ['NaN','Infinity','-1','0.0000001','100000000','1e-2',None,0.1])
def test_invalid_price(value):
    with pytest.raises(ValueError): decimal_value(value,14,6)


@pytest.mark.parametrize('value', ['0','-1','0.0001','1000000000'])
def test_invalid_quantity(value):
    with pytest.raises(ValueError): decimal_value(value,12,3,True)


def test_zero_price():
    assert decimal_value('0.000000',14,6)==0


@pytest.mark.parametrize('defect', ['orphan','duplicate_link','duplicate_name','duplicate_id','bad_unit','bad_class','missing_price','missing_instructions','zero_servings','incomplete_recipe','too_few_recipes','unknown_diet'])
def test_invalid_catalogue(defect):
    i,r,l=load()
    if defect=='orphan': l[0]['ingredient_id']=99999
    elif defect=='duplicate_link': l.append(l[0].copy())
    elif defect=='duplicate_name': i[1]['name']=i[0]['name'].upper()
    elif defect=='duplicate_id': i[1]['id']=i[0]['id']
    elif defect=='bad_unit': i[0]['unit']='kg'
    elif defect=='bad_class': i[0]['dietary_class']='vegan'
    elif defect=='missing_price': del i[0]['unit_price']
    elif defect=='missing_instructions': r[0]['instructions']=' '
    elif defect=='zero_servings': r[0]['servings']=0
    elif defect=='incomplete_recipe': l=[x for x in l if x['recipe_id']!=r[0]['id']]
    elif defect=='too_few_recipes': r=r[:19]
    elif defect=='unknown_diet':
        for row in i: row['dietary_class']='unknown'
    with pytest.raises(ValueError): validate(i,r,l)
