# PantryPilot AI

PantryPilot is a local-first recipe and pantry application. It has a real SQLite-backed
dashboard, an importable recipe library, ingredient-aware pantry matching, recipe scaling,
favorites/history, and shopping lists. Dashboard counts come from SQLite. The recipe CSV
provided for this workspace has been imported locally; dataset files are not bundled in the
repository.

## Requirements

- Python 3.11+
- Alembic 1.16+ (included in `backend/requirements.txt`)
- Node.js 20+ and npm
- Optional personal Gemini API key for AI recipe generation
- A RecipeNLG-compatible CSV obtained and licensed by you (not included)

## Run on Windows PowerShell

From the repository root, create a backend environment and start the API:

```powershell
py -3.11 -m venv backend\.venv
backend\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
Set-Location backend
python -m alembic -c alembic.ini upgrade head
python -m uvicorn app.main:app --reload
```

In another PowerShell terminal, start the frontend:

```powershell
if (-not (Test-Path frontend\.env)) { Copy-Item frontend\.env.example frontend\.env }
Set-Location frontend
npm install
npm run dev
```

Open the Vite URL (normally `http://localhost:5173`). The API is at
`http://localhost:8000`; interactive API documentation is at `/docs`.

## Import a local recipe dataset

First review the dataset source and its terms. Place your CSV outside version control.
Apply migrations first, then from the `backend/` directory:

```powershell
python ..\scripts\import_dataset.py C:\path\to\your-recipes.csv
```

To replace previously imported (non-sample) recipe rows:

```powershell
python ..\scripts\import_dataset.py C:\path\to\your-recipes.csv --replace
```

For the supplied local file, the verified import command was:

```powershell
python ..\scripts\import_dataset.py "$env:USERPROFILE\Downloads\13k-recipes.csv" --replace
```

This produced **13,481** recipe records after skipping rows without titles and exact
normalized duplicates. **13,435** imported recipes contain at least one parsed ingredient
quantity; unsupported or absent quantities remain unknown. Replacing imports removes
existing non-sample recipes, so only use `--replace` when that is intended. The CSV's
original source/license was not included or independently verified; review its terms before
redistributing the dataset or derived content.

For the explicitly labeled development fixture, run
`python ..\scripts\import_dataset.py ..\data\sample\sample_recipes.csv --sample`.
This keeps sample records separate from production imports; use `--replace` with
`--sample` to replace only sample rows. See [data instructions](data/README.md).

The importer maps common recipe CSV columns, skips rows without titles, and removes exact
duplicates based on normalized titles and ingredients. It parses common leading amounts
and units when possible, leaving other quantities unknown. It performs no automatic
download and does not assert redistribution rights. See [Dataset and privacy notes](docs/dataset.md).

## Optional Gemini

Set `GEMINI_API_KEY` only in `backend/.env`; `GEMINI_MODEL` defaults to
`gemini-3.5-flash-lite`. Never place a secret in a `VITE_` frontend variable. AI is optional;
recipe search, pantry, and shopping features do not depend on it. If the key is missing,
the endpoint responds with HTTP 503 and a clear configuration message. AI outputs are
schema-validated; generated nutrition is not verified. The tests do not call a paid API.
Gemini 2.0 Flash was shut down on June 1, 2026; see Google's
[model lifecycle documentation](https://ai.google.dev/gemini-api/docs/deprecations).

## Features and current limits

- Pantry entries persist with categories and best-before dates; dashboard expiry count is
  computed from stored dates (today through three days ahead).
- Pantry entries can be added, edited, and removed. Recipe search matches titles and
  ingredient text from the imported recipe records.
- Recipe serving quantities scale deterministically. Unit conversions are dimension-limited;
  the app never guesses density or converts mass to volume.
- The AI recipe-maker page accepts pantry ingredients, exclusions, allergies, dietary
  preferences, serving count, cuisine, meal type, time, budget, and a free-text request.
  Gemini runs only on the backend, output is validated, and generated cost/nutrition are
  identified as estimates. Allergy labels and cross-contamination still require user review.
- Pantry ranking is a transparent count of matched ingredients, not an AI recommendation.
- Shopping list entries aggregate exact normalized names and units, subtract compatible
  pantry quantities, can be manually added/removed or checked off, and export as CSV.
- Unknown nutrition and price stay unknown. A configurable estimated-price catalog and
  shopping totals are not implemented yet; they are tracked in `TODO.md`.
- Recipe dataset dietary labels, nutrition claims, broader filters/ranking, the substitution
  workflow, and automated browser/accessibility tests are still incomplete. Generated recipes
  are saved locally after successful AI validation. Consult `TODO.md`.
- Single-user local development only. No authentication or multi-user controls.

## Tests

Backend tests and schema migration:

```powershell
python -m pip install -r backend\requirements.txt
Set-Location backend
python -m alembic -c alembic.ini upgrade head
python -m pytest tests -q
```

Frontend production build:

```powershell
Set-Location frontend
npm install
npm run build
```

## Final local verification (2026-11-27)

Verified against the local development services using the documented Uvicorn and Vite
commands. The browser loaded the frontend and `/docs` loaded the FastAPI Swagger UI;
`GET /api/health` returned HTTP 200. Pantry add/edit/delete and persistence across a backend
restart were exercised in the browser.

After importing the supplied dataset, recipe search by ingredient, recipe detail/history,
serving scaling, recipe-based shopping-list creation, manual shopping-item add/check/remove,
and favorite add/remove were exercised using a real imported recipe. The local database
contains the imported recipes and a shopping list created from one of them; no sample or
fabricated recipe content was added.

The browser AI form was submitted without a Gemini key and displayed the API's HTTP 503
configuration message. A successful Gemini request could not be verified because no key
was configured. The dataset source/license was not provided, so its redistribution terms
remain unverified.

The initial browser check exposed a CORS mismatch for Vite's `127.0.0.1` origin. The
development allow-list now includes both `localhost:5173` and `127.0.0.1:5173`. After the
fix, dataset-backed browser workflows completed; the AI no-key path produced the expected
HTTP 503 and actionable in-page message.

Verification fixes also added pantry editing, ingredient-text recipe search, and manual
shopping-item add/remove controls; isolated backend API tests cover those endpoints and
favorites removal. The real database remained empty after verification.

Latest automated checks: `python -m pytest tests -q` from `backend/` — **13 passed**;
`npm run test` (TypeScript check) and `npm run build` from `frontend/` — **passed**;
`python -m compileall -q app ..\scripts\import_dataset.py` and `python -m alembic check`
from `backend/` — **passed**. No live Gemini call was made.

## Security and dataset caveats

Use only a dataset you are authorized to process. No raw downloads, production dataset,
database file, or credentials belong in source control. The local API has no authentication;
bind it only to trusted local development environments. The CORS defaults are local Vite
development origins only.
Do not expose it directly to the public internet. Gemini requests send recipe prompt data
to Google's service when configured. Review your provider terms and avoid entering sensitive
personal information.

See [architecture](docs/architecture.md), [API reference](docs/api.md), and
[dataset notes](docs/dataset.md).
