# ADR 0002 — Application State and Persistence

## Status

Accepted for implementation under delegated team authority.

Task: SP-03. Owners: Nouredeen and Samaher. Date: 2026-12-15.

## Context

SofraPlan requires consistent pantry, preferences, meal plans and grocery estimates across screens. Authentication is outside the academic MVP. The proposed three-tier architecture makes FastAPI authoritative for business calculations and PostgreSQL responsible for relational persistence.

Sources reviewed: `docs/architecture.md`, `docs/data-model.md`, `docs/user-flow.md`, `docs/README.md`, `docs/decisions/0001-technology-stack.md` on main, and the proposed requirements revision in PR #9 (especially D04–D06). The Orchestrator SP-03 specification defines the acceptance criteria. The original course proposal PDF was not directly available. SP-01 and SP-02 are accepted for implementation, with verification limitations recorded in their respective documents.

## Alternatives

| Alternative | Benefits | Tradeoffs |
| --- | --- | --- |
| React memory | Minimal complexity | User state lost on refresh |
| Browser storage | No server identity; localStorage survives browser closure, sessionStorage generally survives refresh within a tab | Browser-owned mutable data, synchronization and validation overhead; no relational persistence of user state |
| Single database-backed demo workspace | Durable relational state, simple API ownership, reproducible local demonstration | All clients of one backend share state; unsuitable for independent public users |
| Anonymous browser-specific database workspace | Durable isolated workspaces without accounts | Identifier security, isolation, lifecycle and cleanup complexity |

## Accepted decision

Use a single persistent demo workspace per backend/database installation for the controlled academic MVP. No registration, login, user accounts or anonymous identity infrastructure. This choice is conditional on the demonstration not requiring independent concurrent users. If isolation is required, revisit this ADR before implementation. Do not expose the unauthenticated mutable workspace as a public multi-user service.

### Accepted decision register

| ID | Accepted decision | Nouredeen | Samaher |
| --- | --- | --- | --- |
| P01 | Single shared PostgreSQL demo workspace | Approved | Accepted under delegated authority |
| P02 | One active plan only | Approved | Accepted under delegated authority |
| P03 | Persist successfully applied preferences only | Approved | Accepted under delegated authority |
| P04 | Reset pantry, preferences and plan; preserve catalogue | Approved | Accepted under delegated authority |

Nouredeen confirmed these choices on 2026-12-15. Formal acceptance was recorded on 2026-12-17 under delegated team authority. The reset interface is a developer-only local command for the controlled academic demonstration.

### State ownership

| Data | Authority and persistence |
| --- | --- |
| Recipe catalogue, ingredients, prices | PostgreSQL; seeded data |
| Pantry quantities | PostgreSQL; current workspace |
| Last successfully applied preferences (budget, household size, dinner count, dietary preference) | PostgreSQL; associated with active plan |
| Current plan and ordered dinners | PostgreSQL; one active plan, no history required |
| Grocery quantities, total and budget indicator | Derived by backend from current plan, pantry and price data; no independent persistent grocery list |
| Unsaved preference edits, loading/errors, navigation and transient controls | React memory; not durable |
| Displayed server state | React shared snapshot, refreshed from API; not authoritative |

No direct browser access to PostgreSQL. No localStorage or sessionStorage is required for domain data. No frontend state library is mandated.

### Lifecycle and consistency

- First use: empty pantry and no active plan; form defaults follow accepted requirements. Missing plan is distinct from a valid zero-cost plan.
- Navigation retains current UI state as appropriate; refresh, browser reopening and backend restart reload durable state through the API, assuming the database remains intact. Unsaved form edits may be lost on refresh. Clearing browser storage does not reset database state.
- Successful generation atomically replaces the active plan, ordered dinners and applied preferences. Failed or infeasible generation preserves previous saved state; unsaved inputs remain available for retry while the form is mounted.
- Successful swap atomically updates the selected dinner, preserving other dinners and applied preferences. Failed swaps preserve prior state. Apply the accepted version of D05; the accepted rule permits strictly cost-reducing swaps when already over budget and requires within-budget candidates otherwise.
- Pantry changes persist independently of plan generation; no automatic inventory consumption. Recompute grocery estimates using current pantry and prices without changing selected meals. Flag over-budget plans, in accordance with accepted D04–D06.
- Weekly Plan and Grocery List use authoritative results for the same plan, pantry and price snapshot. After successful mutations, refresh/invalidate dependent frontend snapshots. Do not present stale estimates as current after a failed refresh; distinguish loading, failure and missing state.
- Use database transactions for multi-record changes. Concurrent requests must not create multiple active plans or partially update meals; validate mutations against current authoritative state. Other open browsers may be stale until refresh/re-fetch; live synchronization is not required. Exact concurrency mechanism belongs to SP-07/SP-08.
- A deliberate, confirmed demo reset clears pantry, applied preferences and active plan/dinners atomically while retaining seeded catalogue and prices. Reset is shared across all clients. Failed reset preserves prior state. Reload UI after success; do not silently reset on startup. No undo or history is required. Reset is exposed through a developer-only local command, not a frontend button or public API endpoint.
- Network failures must not be represented as empty successful state. If a mutation outcome is uncertain, reload authoritative state before retrying or reporting its outcome.

## Consequences and downstream boundaries

SP-04: define returning-user, missing-plan and reset flows. SP-07: review the six initial entities, active-plan uniqueness, preference fields, relationships and transactional constraints; no final schema is defined here. SP-08: specify state retrieval, mutation and error contracts. Demo reset remains a developer-only local command. SP-09: finalize planning rules. SP-06: finalize units and price precision. No new infrastructure, authentication, plan history or cross-device personal accounts are required.

## Acceptance scenarios (not executed)

| ID | Scenario | Expected result |
| --- | --- | --- |
| ST-01 | Save pantry and generate plan; navigate, refresh, close/reopen browser and restart API | Same saved pantry, applied preferences and ordered meals restored |
| ST-02 | Open second browser against same backend | Same workspace visible after retrieval; no claim of isolation |
| ST-03 | Edit form without successful generation; refresh | Saved plan/preferences unchanged; unsaved edits need not survive |
| ST-04 | Fail generation or swap, including injected transactional failure | No partial persisted changes; prior valid plan preserved |
| ST-05 | Edit pantry with active plan; reload both result screens | Meals unchanged, current estimates agree, over-budget warning follows accepted requirements; no stock consumption |
| ST-06 | Successfully swap then reload | Only selected dinner changes; derived results consistent |
| ST-07 | Confirm reset and reload | Empty pantry, no plan or applied preferences; catalogue unchanged; missing-plan state distinct from zero-cost plan |
| ST-08 | API unavailable or response lost during mutation | Clear error/unknown outcome; re-fetch before claiming success or retrying; no fabricated empty state |
| ST-09 | Concurrent generation requests | At most one complete active plan; no mixed dinners/preferences |
| ST-10 | Inspect MVP design and later implementation | No account/login requirement or direct frontend database access |


## Review and acceptance gate

- [x] Single shared PostgreSQL workspace accepted.
- [x] Durable applied preferences and one active plan accepted.
- [x] Reset scope and developer-only local command accepted.
- [x] Controlled academic demonstration and shared-state limitations accepted.
- [x] SP-01 and SP-02 accepted for implementation.
- [ ] Original proposal alignment independently verified.
- [x] ADR 0002 accepted under delegated team authority.

## Formal acceptance record

- Date: 2026-12-17
- Approved by: Nouredeen under delegated team authority.
- Scope: P01-P04.
- Reset interface: Developer-only local command.
- Deployment: Controlled academic demonstration.
- Original proposal alignment and course compatibility remain unverified.
- Related pull request: #12.

## Handoff

SP-03 is accepted for implementation. Downstream tasks may use
the documented persistence decisions. No runtime tests, database
schema or application implementation are claimed by this ADR.
