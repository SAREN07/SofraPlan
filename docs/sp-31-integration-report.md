# SofraPlan — Integration Test Report

**Tester:** Samaher Gargabou  
**Date:** 18 December 2026  
**Environment:** Windows, React, FastAPI, PostgreSQL 18 (Docker)

## Verified functionality

- [x] Frontend and backend communication
- [x] PostgreSQL connection and database migration
- [x] Dataset seeding: 30 recipes, 41 ingredients, 260 relationships
- [x] Recipe catalogue retrieval
- [x] Recipe details and ingredient display
- [x] Pantry ingredient addition
- [x] Meal planning preferences
- [x] Five-dinner meal plan generation
- [x] Household serving allocation
- [x] Meal replacement
- [x] Meal plan persistence after refreshing
- [x] Grocery list generation
- [x] Pantry quantity deduction
- [x] Grocery purchase cost calculation for the verified rice example
- [x] Shopping checklist interaction
- [x] Purchased-item counter

## Known issues and limitations

- Meal generation exhibited noticeable response delays.
- The budget input can change unexpectedly while scrolling; the suspected cause requires confirmation.
- Recipe cards currently use placeholder illustrations.
- The local backend uses port 8001 as a workaround for an unresolved issue on port 8000.

## Remaining verification

- Dietary filtering and restrictions
- Recipe preparation instructions
- Pantry editing and deletion
- Full budget summary and grocery total accuracy
- Invalid input handling
- Responsive layout testing

## Conclusion

The core end-to-end application workflow was successfully demonstrated using a real PostgreSQL database. Additional acceptance checks and usability improvements remain outstanding.