# SP-13 — Curated recipe dataset handoff

Owner: Nouredeen. Reviewer: Samaher. Branch: feat/sp-13-recipe-dataset.
Status: Dataset prepared and offline-tested in isolated environment; local verification, commit, PR and peer review pending.

## Baseline
Accepted FR-02 and D02–D04 in docs/requirements.md; ADR 0003 I01–I09; docs/data-model-final.md; SP-12 models and PR #18. Original course proposal alignment unverified upstream. No changes to accepted contracts.

## Deliverables
- backend/data/catalogue/{recipes,ingredients,recipe_ingredients}.json
- backend/data/catalogue/README.md
- backend/scripts/validate_catalogue.py
- backend/tests/test_catalogue.py

30 recipes, 41 ingredients, 260 links. 12 vegan, 8 vegetarian-only, 10 unrestricted-only; 20 total vegetarian eligible. Base serving cost range TRY 40.77–426.04, no pantry. Quantities NUMERIC(12,3), prices NUMERIC(14,6), exact decimal strings. Canonical units g, mL, count. Source IDs map to generated identities in SP-14. All recipe-to-ingredient relationships unique and valid offline.

## Verification
From backend: `python scripts/validate_catalogue.py`; `python -m pytest tests/test_catalogue.py -q`.
Isolated result: 26 passed. Local execution and peer review pending. Automated tests verify structure, coverage, numeric limits and negative fixtures; they cannot verify taste, nutritional completeness, culinary accuracy or actual market pricing. Recipes are original adapted formulations, not independently kitchen-tested; prices synthetic. See catalogue README for assumptions. Turkish titles and English instructions chosen for MVP. No database access or seeding; no API endpoints or planning algorithm.

## Next task
SP-14 after SP-12 and SP-13 acceptance: load exact decimals transactionally, map source IDs to generated IDs, preserve links, use accepted workspace mutation lock, verify counts and no orphans. Design rerun safety as part of SP-14. Do not mark SP-13 accepted before peer review.
