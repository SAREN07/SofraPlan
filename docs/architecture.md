# Architecture — Phase 1 working draft

**Proposed architecture (subject to review):**

```text
React client  <->  FastAPI REST API  <->  PostgreSQL
                        |
                 Meal-planning logic
                 Grocery cost logic
```

The frontend should not query PostgreSQL directly.

## Decisions still required

- Confirm technology stack against course expectations.
- Decide whether pantry and preferences persist for a demo user or live only in a browser session.
- Agree on ingredient units, pricing conventions, and how servings scale.
- Define API routes and response/error formats after reviewing the UI user flow.
- Document tradeoffs in `docs/decisions/`.

**Owner:** Noureldin · **Reviewer:** Samaher
