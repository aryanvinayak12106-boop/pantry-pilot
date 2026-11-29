# PantryPilot TODO

## Completed in this scaffold
- [x] FastAPI + SQLAlchemy + SQLite foundation and live health/dashboard endpoints.
- [x] Local RecipeNLG-compatible CSV import pipeline; production dataset is not bundled.
- [x] Separate, visibly labeled development sample dataset and sample-aware import flag.
- [x] Search, recipe serving scaling, pantry CRUD, favorites/history, shopping lists,
  pantry subtraction, check-off, CSV export, and optional backend-only Gemini endpoint.
- [x] Deterministic unit-conversion, matching, aggregation, import, and API tests.
- [x] React/TypeScript responsive interface wired to the API for dashboard, recipes,
  pantry, favorites, and shopping lists.

## Integration phase / next increment
- [x] Add Alembic migrations; verified the initial SQLite schema applies cleanly with no rows.
- [x] Smoke-test every backend endpoint on a fresh migrated SQLite database, including empty
  dataset behavior and expected validation/not-found/optional-AI responses.
- [x] Add an AI recipe-maker form wired to the backend with allergy/dietary inputs and an
  explicit estimate/safety disclaimer; Gemini remains optional and requires a backend key.
- [x] Add pantry edit UI, ingredient-text recipe search, and manual shopping-list item
  add/remove controls; allow both localhost Vite development origins in CORS.
- [ ] Add automated browser interaction/accessibility tests and verify small-screen layout.
  Manual browser verification covered real-dataset search, detail/scaling, shopping,
  favorites, history, pantry CRUD, and restart persistence.
- [ ] Complete editable local estimated-price catalog and compute list totals from it;
  current cost fields intentionally remain unknown rather than inventing prices.
- [x] Persist validated generated recipes and add them to recipe history; saved recipes
  can be favorited or used to build a pantry-aware shopping list.
- [x] Add a history page backed by recently opened/generated recipes.
- [ ] Add a dedicated substitutions endpoint.
- [ ] Expand cuisine/dietary/time filters and transparent multi-signal ranking.
- [ ] Add optional CSV upload UI and detailed import preview/error reporting.
- [ ] Verify Gemini structured-output behavior against the currently configured SDK/model
  when the developer supplies credentials; no paid API call is part of tests.
- [ ] Add bounded retries for transient Gemini API errors; request timeouts, one malformed
  response repair attempt, and schema/allergy-conflict tests are implemented.
- [ ] Apply conservative hard dietary filters only when dataset ingredient evidence supports
  the filter; do not claim recipe safety for incomplete ingredient data.
- [ ] Add SQLite backup/export and data-retention controls.

## External prerequisites
- [x] Import the user's locally supplied recipe CSV; source/license review remains outstanding.
- [ ] Verify the supplied dataset's source and current license/redistribution terms.
- [ ] Optionally configure a personal Gemini API key in `backend/.env`.
