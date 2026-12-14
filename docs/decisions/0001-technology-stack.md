# ADR 0001 — Technology Stack

## Status

Proposed — pending course verification and team approval.

## Context

SofraPlan is a budget-aware meal-planning web application developed as a two-person academic project.

The application requires an interactive user interface, deterministic meal generation, pantry management, ingredient aggregation, estimated grocery costing, and relational data storage.

The technology stack should support maintainability, separation of concerns, testability, and independent frontend and backend development without introducing unnecessary complexity.

## Decision

The following technology stack is proposed.

### Frontend

| Technology | Responsibility |
|---|---|
| React | Component-based user interfaces |
| TypeScript | Static type checking |
| Tailwind CSS | Styling and responsive design |
| React Router | Client-side navigation |
| Vite | Development server and build tooling |

### Backend

| Technology | Responsibility |
|---|---|
| Python | Server-side programming and business logic |
| FastAPI | REST API framework |
| Pydantic | Request and response validation |
| Uvicorn | ASGI application server |
| SQLAlchemy | Database access and object-relational mapping |
| Psycopg 3 | PostgreSQL database driver |
| Alembic | Database schema migrations |

### Database

PostgreSQL will provide relational data storage, integrity constraints, transactions, and exact numeric types.

### Communication

The frontend and backend will communicate using a REST API over HTTP with JSON representations.

### Testing

Pytest will be used for backend unit and integration testing. HTTPX will support API testing through FastAPI's testing infrastructure.

### Version control

Git and GitHub will support version control, feature branches, issue tracking, pull requests, and peer review.

## Architectural pattern

A three-tier architecture with a modular monolithic backend is proposed.

    React frontend
          |
      REST / JSON
          |
      FastAPI
          |
    Business logic
          |
    Data access layer
          |
      PostgreSQL

### Presentation layer

Responsible for rendering the interface, collecting user inputs, displaying results, navigation, and handling API communication.

### Application layer

Responsible for input validation, meal planning, dietary filtering, ingredient aggregation, pantry deduction, and grocery cost calculations.

### Data access layer

Responsible for encapsulating database queries and persistence operations.

### Data layer

Responsible for relational data storage, constraints, and transactional integrity.

## Architectural constraints

- The frontend must never communicate directly with PostgreSQL.
- The backend is authoritative for meal-planning and grocery-cost calculations.
- Business logic should remain independent of HTTP routing.
- Database credentials must not be exposed to the frontend or committed to Git.
- Synchronous database access is proposed to reduce implementation complexity.
- API contracts must be agreed upon by both developers.

## Alternatives and tradeoffs

| Selected technology | Alternative | Reason for preference |
|---|---|---|
| React | Vanilla JavaScript | Reusable components and manageable interactive state |
| TypeScript | JavaScript | Improved compile-time type safety |
| Tailwind CSS | Plain CSS | Consistent styling and responsive development |
| FastAPI | Flask | Integrated validation and OpenAPI documentation |
| FastAPI | Django | Smaller framework scope for an API-oriented application |
| PostgreSQL | SQLite | Strong client-server relational database architecture |
| PostgreSQL | MongoDB | Natural representation of relational recipe and ingredient data |
| SQLAlchemy | Direct SQL | Maintainable database abstraction and transaction management |
| REST | GraphQL | Simpler communication contracts for the MVP |
| Modular monolith | Microservices | Lower deployment and operational complexity |

The selected approach introduces additional dependencies and learning requirements, particularly for database integration. These costs are considered acceptable for the academic and technical objectives, subject to team approval.

## Consequences

- Frontend and backend can be developed independently using an agreed API contract.
- Backend algorithms can be tested independently of the user interface.
- Database changes can be tracked through migrations.
- Dependencies and compatible runtime versions must be recorded during initialization.
- CORS and environment configuration must be addressed during integration.
- Monetary precision and quantity normalization require separate architectural decisions.
- SQLAlchemy and supporting libraries require course approval where applicable.

## Local development environment

Backend developer's verified environment:

- Operating system: Windows
- Python: 3.13.14
- PostgreSQL client: 18.7
- Git: 2.55.0
- GitHub CLI: 2.107.0
- IDE: Visual Studio Code
- Local PostgreSQL host: localhost
- Local PostgreSQL port: 5433

These values describe the current developer environment rather than mandatory configuration for all contributors. Application connection settings must be configurable.

## Outstanding decisions

- Course approval of the proposed technologies.
- Finalized functional requirements.
- Application state and persistence.
- Ingredient units and pricing conventions.
- Relational data model.
- REST API contract.
- Deterministic meal-planning rules.

## Reviewers

- Nouredeen — Backend and architecture: Pending approval.
- Samaher — Frontend and UI/UX: Pending approval.

The decision becomes Accepted only after both developers approve the stack and the relevant course constraints have been verified.