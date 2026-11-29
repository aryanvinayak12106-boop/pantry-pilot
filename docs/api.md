# API reference (prefix `/api`)

- `GET /health`, `GET /dashboard`
- `GET /recipes?q=&cuisine=&limit=&offset=&pantry_rank=`
- `GET /recipes/{id}`, `GET /recipes/{id}/scale?servings=`,
  `GET /recipes/{id}/pantry-match`
- `GET|POST /pantry`, `PATCH|DELETE /pantry/{id}`
- `POST /shopping-lists/{id}/items`, `DELETE /shopping-items/{id}`
- `GET /favorites`, `PUT|DELETE /favorites/{recipe_id}`
- `GET /history`
- `POST /ai/recipes` accepts ingredients, avoid-list, allergies, dietary
  restrictions, servings, cuisine, meal type, time, budget, difficulty, and an
  optional natural-language prompt. Its validated response labels nutrition and
  cost as estimates.
- `POST /shopping-lists/from-recipes` (JSON array of recipe IDs),
  `GET /shopping-lists`, `PATCH /shopping-items/{id}?checked=true|false`,
  `GET /shopping-lists/{id}/export`
The AI recipe-maker page calls the optional Gemini endpoint; it returns
actionable HTTP 503 when not configured.

Errors use FastAPI's JSON `detail`; invalid request shapes receive HTTP 422. Recipe detail
requests are added to view history. This is a local single-user API, not an authenticated
internet-facing service.
