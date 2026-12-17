# SofraPlan - Entity Relationship Diagram

Status: Proposed under SP-07.

```mermaid
erDiagram
    RECIPES ||--|{ RECIPE_INGREDIENTS : contains
    INGREDIENTS ||--o{ RECIPE_INGREDIENTS : used_in
    INGREDIENTS ||--o| PANTRY_ITEMS : stocked_as
    MEAL_PLANS ||--|{ PLANNED_MEALS : contains
    RECIPES ||--o{ PLANNED_MEALS : selected_as

    RECIPES {
        integer id PK
        text title
        integer servings
        text instructions
    }

    INGREDIENTS {
        integer id PK
        text name UK
        text unit
        numeric unit_price
        text dietary_class
    }

    RECIPE_INGREDIENTS {
        integer recipe_id PK,FK
        integer ingredient_id PK,FK
        numeric quantity
    }

    PANTRY_ITEMS {
        integer ingredient_id PK,FK
        numeric available_quantity
    }

    MEAL_PLANS {
        integer id PK
        numeric budget
        integer household_size
        integer dinner_count
        text dietary_preference
    }

    PLANNED_MEALS {
        integer plan_id PK,FK
        integer day PK
        integer recipe_id FK
    }
```

## Additional constraints

- MEAL_PLANS permits only id = 1.
- PLANNED_MEALS has UNIQUE(plan_id, recipe_id).
- Dinner positions are contiguous within the active plan.
- Quantities use canonical ingredient units.
- Grocery results are derived, not stored.
- Full constraints and numeric precision are specified in
  data-model-final.md.
