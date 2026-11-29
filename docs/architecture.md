# Architecture and behavior

- `frontend/`: Vite + React + TypeScript client. `src/api.ts` is the typed API seam.
- `backend/app/`: FastAPI endpoints, Pydantic validation, SQLAlchemy persistence,
  deterministic ingredient calculations, dataset mapping, and optional Gemini service.
- SQLite is the local default. Set `DATABASE_URL` in the backend environment to change it.
- The backend creates its initial tables on startup. A versioned migration system is
  a planned integration task; do not treat automatic table creation as migrations.
- No local dataset means a truthful empty library and zero dashboard counts; there is no
  fabricated production recipe content or seeded database.

## Calculation rules

- Serving quantities are multiplied by `target_servings / original_servings`.
- Conversions only occur within known mass, volume, or count dimensions. There is no
  density-based mass/volume inference. Unknown units are compared only when identical.
- Ingredient aliases are deliberately small and conservative in `services/ingredients.py`.
- Pantry matching consumes available amounts across duplicate pantry entries and returns a
  missing quantity when ingredient and units are known. An unknown recipe amount is treated
  as present when a matching pantry item exists; it cannot report a numeric deficit.
- Shopping-list ingredient rows are merged only when normalized names and units match.
- Recipe search currently searches recipe title; optional pantry ranking sorts by count of
  available ingredients. Broader dietary/time/cuisine relevance ranking remains TODO.
- Nutrition and live prices are never inferred. Missing values stay unknown.

## Dataset import

`scripts/import_dataset.py` maps common RecipeNLG-like CSV headers (`title`/`name`,
`ingredients`, `NER`/`cleaned_ingredients`, and `directions`/`instructions`). Lists can be
Python-list strings or pipe/semicolon-separated values. Raw ingredient text from datasets
without structured quantities is retained as a name with unknown quantity. The importer
accepts a user-supplied path and does not download data.
