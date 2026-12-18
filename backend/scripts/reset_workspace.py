import argparse

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.db.models import MealPlan, PantryItem
from app.db.session import get_engine
from app.db.transactions import lock_workspace


def main():
    parser = argparse.ArgumentParser(description="Clear shared pantry and plan; preserve catalogue")
    parser.add_argument("--confirm", action="store_true")
    if not parser.parse_args().confirm:
        parser.error("Explicit --confirm required")
    with Session(get_engine()) as session, session.begin():
        lock_workspace(session)
        session.execute(delete(MealPlan))
        session.execute(delete(PantryItem))
    print("Workspace reset committed.")


if __name__ == "__main__":
    main()
