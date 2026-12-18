"""Plan generation and retrieval endpoints (SP-26)."""
from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.exc import OperationalError, TimeoutError

from app.api.pantry import Database, database_unavailable, catalogue_error
from app.db.transactions import lock_workspace
from app.errors import APIError
from app.meal_planner import generate_plan
from app.plan_service import load_snapshot, read_active, replace_active, serialize_result
from app.validation import PreferencesRequest, SwapRequest, MealDay
from app.swap_service import swap_meal

router = APIRouter(prefix='/api/v1/plan', tags=['Plan'])


@router.get('')
def get_plan(db: Database):
    try:
        with db.begin():
            db.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY'))
            result = read_active(db)
        return {'plan': None if result is None else result['plan']}
    except (OperationalError, TimeoutError) as exc:
        raise database_unavailable() from exc


@router.post('/generate')
def generate(payload: PreferencesRequest, db: Database):
    try:
        with db.begin():
            db.execute(text('SET TRANSACTION ISOLATION LEVEL READ COMMITTED'))
            lock_workspace(db)
            snapshot = load_snapshot(db)
            result = generate_plan(snapshot.recipes.values(), payload.budget_decimal,
                                   payload.household_size, payload.dinner_count, payload.dietary_preference,
                                   snapshot.pantry, snapshot.catalogue, snapshot.dietary_classes)
            if result.status == 'CATALOGUE_DATA_ERROR':
                raise catalogue_error()
            if result.status == 'NO_FEASIBLE_PLAN':
                raise APIError(409, result.status, 'No plan satisfies the submitted constraints.')
            if result.status == 'NO_PLAN_FOUND':
                raise APIError(409, result.status, 'No matching plan was found by the search.')
            if result.status != 'SUCCESS' or result.grocery is None:
                raise RuntimeError('Unexpected planner outcome')
            response = serialize_result(snapshot, payload, result.recipe_ids, result.grocery)
            replace_active(db, payload, result.recipe_ids)
        return response
    except (OperationalError, TimeoutError) as exc:
        raise database_unavailable() from exc


@router.post('/meals/{day}/swap')
def swap(day: MealDay, payload: SwapRequest, db: Database):
    try:
        with db.begin():
            db.execute(text(
                'SET TRANSACTION ISOLATION LEVEL READ COMMITTED'
            ))
            lock_workspace(db)
            response = swap_meal(db, day, payload)
        return response
    except (OperationalError, TimeoutError) as exc:
        raise database_unavailable() from exc